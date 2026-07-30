import { useEffect, useRef } from 'react';
import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type { RouteWaypoint, ISSRPolygon, RouteScenario } from '../../../../../../packages/types';

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------
interface ContrailMapProps {
  currentRoute: RouteWaypoint[];
  recommendedRoute: RouteWaypoint[];
  issrPolygon: ISSRPolygon;
  selectedScenario: RouteScenario;
  showWeather?: boolean;
  showWaypoints?: boolean;
  showAircraftMarker?: boolean;
  flightNumber?: string;
  className?: string;
}

function waypointsToCoords(waypoints: RouteWaypoint[]): [number, number][] {
  return waypoints.map(w => [w.longitude, w.latitude]);
}

export function ContrailMap({
  currentRoute,
  recommendedRoute,
  issrPolygon,
  selectedScenario,
  showWeather = true,
  showWaypoints = true,
  showAircraftMarker = true,
  flightNumber = 'FLIGHT',
  className = '',
}: ContrailMapProps) {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const popupRef = useRef<maplibregl.Popup | null>(null);

  // -------------------------------------------------------------------------
  // Main map initialisation
  // Runs once per mount. All route data is captured from the closure here —
  // the parent uses key= to force a remount when mission changes.
  // -------------------------------------------------------------------------
  useEffect(() => {
    const container = mapContainerRef.current;
    if (!container || mapRef.current) return;

    // Compute centre of the route for initial camera
    const allWps = [...currentRoute, ...recommendedRoute];
    const avgLat = allWps.reduce((s, w) => s + w.latitude, 0) / allWps.length;
    const avgLon = allWps.reduce((s, w) => s + w.longitude, 0) / allWps.length;

    const map = new maplibregl.Map({
      container,
      style: {
        version: 8,
        sources: {
          'carto-dark': {
            type: 'raster',
            tiles: ['https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png'],
            tileSize: 256,
            attribution: '© OpenStreetMap contributors © CARTO',
          },
        },
        layers: [{ id: 'background', type: 'raster', source: 'carto-dark' }],
      },
      center: [avgLon, avgLat],
      zoom: 3.5,
      attributionControl: false,
    });

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right');

    // -----------------------------------------------------------------------
    // ResizeObserver — forces map canvas to fill its container correctly.
    // Without this, if the container is measured before layout is complete
    // the canvas is 0×0 and all layers render invisibly.
    // -----------------------------------------------------------------------
    const ro = new ResizeObserver(() => {
      map.resize();
    });
    ro.observe(container);

    map.on('load', () => {
      // Final resize once tiles start loading
      map.resize();

      const issrCoords = issrPolygon.coordinates.map(
        c => [c.longitude, c.latitude] as [number, number],
      );
      const currentCoords = waypointsToCoords(currentRoute);
      const recommendedCoords = waypointsToCoords(recommendedRoute);

      // -----------------------------------------------------------------------
      // Layer 1 — ISSR polygon (below all routes)
      // -----------------------------------------------------------------------
      if (showWeather && issrCoords.length >= 3) {
        map.addSource('issr-polygon', {
          type: 'geojson',
          data: {
            type: 'Feature',
            geometry: { type: 'Polygon', coordinates: [issrCoords] },
            properties: {
              title: issrPolygon.tooltip_title,
              description: issrPolygon.tooltip_description,
            },
          },
        });
        map.addLayer({
          id: 'issr-fill',
          type: 'fill',
          source: 'issr-polygon',
          paint: { 'fill-color': '#E53935', 'fill-opacity': 0.22 },
        });
        // Border as separate layer — no dasharray+opacity conflict
        map.addLayer({
          id: 'issr-border',
          type: 'line',
          source: 'issr-polygon',
          paint: { 'line-color': '#FF5252', 'line-width': 1.5 },
        });

        map.on('mouseenter', 'issr-fill', (e: maplibregl.MapMouseEvent & { features?: maplibregl.MapGeoJSONFeature[] }) => {
          map.getCanvas().style.cursor = 'pointer';
          const props = e.features?.[0]?.properties;
          if (!props || !e.lngLat) return;
          popupRef.current?.remove();
          popupRef.current = new maplibregl.Popup({ closeButton: false })
            .setLngLat(e.lngLat)
            .setHTML(
              `<div style="background:#102A43;border:1px solid #E53935;border-radius:4px;padding:10px;min-width:200px;font-family:monospace">` +
              `<div style="color:#E53935;font-weight:bold;font-size:11px;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:6px">${props['title']}</div>` +
              `<div style="color:#94a3b8;font-size:11px;line-height:1.6">${props['description']}</div>` +
              `</div>`,
            )
            .addTo(map);
        });
        map.on('mouseleave', 'issr-fill', () => {
          map.getCanvas().style.cursor = '';
          popupRef.current?.remove();
        });
      }

      // -----------------------------------------------------------------------
      // Layer 2 — Current (filed) route
      // Rendered as TWO layers: a wide semi-transparent glow underneath,
      // then a thinner dashed line on top. This ensures the blue route is
      // always visible even when it runs close to the teal recommended route.
      // -----------------------------------------------------------------------
      if (currentCoords.length >= 2) {
        map.addSource('current-route', {
          type: 'geojson',
          data: {
            type: 'Feature',
            geometry: { type: 'LineString', coordinates: currentCoords },
            properties: {},
          },
        });
        // Glow layer — wide, semi-transparent blue
        map.addLayer({
          id: 'current-route-glow',
          type: 'line',
          source: 'current-route',
          paint: {
            'line-color': '#3B82F6',
            'line-width': 8,
            'line-blur': 4,
            'line-opacity': 0.35,
          },
        });
        // Dash layer — crisp dashed blue on top of glow
        map.addLayer({
          id: 'current-route-line',
          type: 'line',
          source: 'current-route',
          paint: {
            'line-color': '#60A5FA',
            'line-width': 2.5,
            'line-dasharray': [6, 4],
          },
        });
      }

      // -----------------------------------------------------------------------
      // Layer 3 — Recommended / selected route — solid teal with glow
      // -----------------------------------------------------------------------
      if (recommendedCoords.length >= 2) {
        map.addSource('recommended-route', {
          type: 'geojson',
          data: {
            type: 'Feature',
            geometry: { type: 'LineString', coordinates: recommendedCoords },
            properties: {},
          },
        });
        // Glow layer
        map.addLayer({
          id: 'recommended-route-glow',
          type: 'line',
          source: 'recommended-route',
          paint: {
            'line-color': '#00BFA6',
            'line-width': 10,
            'line-blur': 5,
            'line-opacity': 0.3,
          },
        });
        // Main line
        map.addLayer({
          id: 'recommended-route-line',
          type: 'line',
          source: 'recommended-route',
          paint: {
            'line-color': '#00BFA6',
            'line-width': 3.5,
          },
        });
      }

      // -----------------------------------------------------------------------
      // Layer 4 — Intermediate waypoint dots
      // -----------------------------------------------------------------------
      if (showWaypoints && recommendedRoute.length > 4) {
        const midWaypoints = recommendedRoute.slice(2, -2);
        map.addSource('waypoints', {
          type: 'geojson',
          data: {
            type: 'FeatureCollection',
            features: midWaypoints.map(w => ({
              type: 'Feature' as const,
              geometry: { type: 'Point' as const, coordinates: [w.longitude, w.latitude] },
              properties: { altitude: w.altitude_ft, time: w.timestamp_min },
            })),
          },
        });
        map.addLayer({
          id: 'waypoints-circle',
          type: 'circle',
          source: 'waypoints',
          paint: {
            'circle-radius': 3,
            'circle-color': '#FFFFFF',
            'circle-stroke-color': '#00BFA6',
            'circle-stroke-width': 1.5,
          },
        });
      }

      // -----------------------------------------------------------------------
      // Markers — origin, destination, aircraft label
      // -----------------------------------------------------------------------
      if (currentCoords.length >= 2) {
        const originCoord = currentCoords[0];
        const destCoord = currentCoords[currentCoords.length - 1];

        new maplibregl.Marker({ color: '#00BFA6' })
          .setLngLat(originCoord)
          .setPopup(
            new maplibregl.Popup({ offset: 25 }).setHTML(
              `<div style="color:#071C2C;font-weight:bold;font-size:12px">Origin</div>`,
            ),
          )
          .addTo(map);

        new maplibregl.Marker({ color: '#FF5252' })
          .setLngLat(destCoord)
          .setPopup(
            new maplibregl.Popup({ offset: 25 }).setHTML(
              `<div style="color:#071C2C;font-weight:bold;font-size:12px">Destination</div>`,
            ),
          )
          .addTo(map);
      }

      if (showAircraftMarker && recommendedRoute.length > 0) {
        const midIdx = Math.floor(recommendedRoute.length / 2);
        const mid = recommendedRoute[midIdx];
        const fl = mid.altitude_ft > 0 ? `FL${Math.round(mid.altitude_ft / 100)}` : 'GND';
        const el = document.createElement('div');
        el.innerHTML =
          `<div style="background:#102A43;border:1px solid #00BFA6;border-radius:4px;` +
          `padding:4px 8px;font-family:monospace;font-size:11px;color:#00BFA6;` +
          `white-space:nowrap;cursor:default;line-height:1.5">` +
          `✈ ${flightNumber}<br/><span style="color:#94a3b8">${fl}</span></div>`;
        new maplibregl.Marker({ element: el })
          .setLngLat([mid.longitude, mid.latitude])
          .addTo(map);
      }

      // -----------------------------------------------------------------------
      // Fit viewport to encompass both routes + ISSR polygon
      // -----------------------------------------------------------------------
      const allCoords = [
        ...currentCoords,
        ...recommendedCoords,
        ...issrPolygon.coordinates.map(c => [c.longitude, c.latitude] as [number, number]),
      ];
      if (allCoords.length > 0) {
        const lngs = allCoords.map(c => c[0]);
        const lats = allCoords.map(c => c[1]);
        map.fitBounds(
          [
            [Math.min(...lngs) - 3, Math.min(...lats) - 3],
            [Math.max(...lngs) + 3, Math.max(...lats) + 3],
          ],
          { padding: 50, duration: 800, maxZoom: 7 },
        );
      }
    });

    mapRef.current = map;

    return () => {
      ro.disconnect();
      map.remove();
      mapRef.current = null;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // -------------------------------------------------------------------------
  // Scenario switch — update both recommended route layers without remounting
  // -------------------------------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;
    const newData: maplibregl.GeoJSONSourceSpecification['data'] = {
      type: 'Feature',
      geometry: {
        type: 'LineString',
        coordinates: waypointsToCoords(selectedScenario.waypoints),
      },
      properties: {},
    };
    (map.getSource('recommended-route') as maplibregl.GeoJSONSource | undefined)?.setData(newData);
  }, [selectedScenario]);

  return (
    <div
      ref={mapContainerRef}
      className={`w-full h-full min-h-[300px] ${className}`}
      style={{ position: 'absolute', inset: 0 }}
    />
  );
}
