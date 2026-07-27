import { useEffect, useRef } from 'react';
import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type { RouteWaypoint, ISSRPolygon, RouteScenario } from '../../../../../../packages/types';

// ---------------------------------------------------------------------------
// Props API — designed for reuse in Mission Replay, Analytics, Demo Mode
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
  flightNumber = 'BA117',
  className = '',
}: ContrailMapProps) {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const popupRef = useRef<maplibregl.Popup | null>(null);

  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      // Free dark aviation-style tile (no API key required)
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
      center: [-36.0, 52.0],
      zoom: 3.2,
      attributionControl: false,
    });

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right');

    map.on('load', () => {
      const issrCoords = issrPolygon.coordinates.map(c => [c.longitude, c.latitude] as [number, number]);
      const currentCoords = waypointsToCoords(currentRoute);
      const recommendedCoords = waypointsToCoords(recommendedRoute);

      // Layer 1: ISSR Polygon (weather layer — below routes)
      if (showWeather) {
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
          paint: { 'fill-color': '#E53935', 'fill-opacity': 0.25 },
        });
        map.addLayer({
          id: 'issr-border',
          type: 'line',
          source: 'issr-polygon',
          paint: { 'line-color': '#E53935', 'line-width': 1.5, 'line-dasharray': [4, 2] },
        });

        // ISSR hover popup
        map.on('mouseenter', 'issr-fill', (e: any) => {
          map.getCanvas().style.cursor = 'pointer';
          const props = e.features?.[0]?.properties;
          if (!props) return;
          popupRef.current = new maplibregl.Popup({ closeButton: false, className: 'issr-popup' })
            .setLngLat(e.lngLat)
            .setHTML(`
              <div style="background:#102A43;border:1px solid #E53935;border-radius:4px;padding:10px;min-width:200px;font-family:monospace">
                <div style="color:#E53935;font-weight:bold;font-size:11px;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:6px">${props.title}</div>
                <div style="color:#94a3b8;font-size:11px;line-height:1.6">${props.description}</div>
              </div>
            `)
            .addTo(map);
        });
        map.on('mouseleave', 'issr-fill', () => {
          map.getCanvas().style.cursor = '';
          popupRef.current?.remove();
        });
      }

      // Layer 2: Current Route (blue)
      map.addSource('current-route', {
        type: 'geojson',
        data: { type: 'Feature', geometry: { type: 'LineString', coordinates: currentCoords }, properties: {} },
      });
      map.addLayer({
        id: 'current-route-line',
        type: 'line',
        source: 'current-route',
        paint: { 'line-color': '#3B82F6', 'line-width': 2.5, 'line-opacity': 0.8, 'line-dasharray': [6, 3] },
      });

      // Layer 3: Recommended Route (green / selected accent)
      map.addSource('recommended-route', {
        type: 'geojson',
        data: { type: 'Feature', geometry: { type: 'LineString', coordinates: recommendedCoords }, properties: {} },
      });
      map.addLayer({
        id: 'recommended-route-line',
        type: 'line',
        source: 'recommended-route',
        paint: { 'line-color': '#00BFA6', 'line-width': 3, 'line-opacity': 1 },
      });

      // Layer 4: Waypoints (white dots)
      if (showWaypoints) {
        const midWaypoints = recommendedRoute.slice(2, -2);
        map.addSource('waypoints', {
          type: 'geojson',
          data: {
            type: 'FeatureCollection',
            features: midWaypoints.map(w => ({
              type: 'Feature',
              geometry: { type: 'Point', coordinates: [w.longitude, w.latitude] },
              properties: { altitude: w.altitude_ft, time: w.timestamp_min },
            })),
          },
        });
        map.addLayer({
          id: 'waypoints-circle',
          type: 'circle',
          source: 'waypoints',
          paint: { 'circle-radius': 3, 'circle-color': '#FFFFFF', 'circle-opacity': 0.7, 'circle-stroke-color': '#00BFA6', 'circle-stroke-width': 1 },
        });
      }

      // Layer 5: Origin marker (LHR)
      new maplibregl.Marker({ color: '#00BFA6' })
        .setLngLat([-0.461, 51.477])
        .setPopup(new maplibregl.Popup().setHTML('<div style="color:#071C2C;font-weight:bold">LHR — London Heathrow</div>'))
        .addTo(map);

      // Layer 6: Destination marker (JFK)
      new maplibregl.Marker({ color: '#00BFA6' })
        .setLngLat([-73.778, 40.641])
        .setPopup(new maplibregl.Popup().setHTML('<div style="color:#071C2C;font-weight:bold">JFK — New York JFK</div>'))
        .addTo(map);

      // Layer 7: Aircraft marker (mid-route)
      if (showAircraftMarker) {
        const midIdx = Math.floor(recommendedRoute.length / 2);
        const mid = recommendedRoute[midIdx];
        const el = document.createElement('div');
        el.innerHTML = `
          <div style="background:#102A43;border:1px solid #00BFA6;border-radius:4px;padding:4px 8px;font-family:monospace;font-size:11px;color:#00BFA6;white-space:nowrap;cursor:pointer">
            ✈ ${flightNumber}<br/><span style="color:#94a3b8">FL${Math.round(mid.altitude_ft / 100)}</span>
          </div>`;
        new maplibregl.Marker({ element: el })
          .setLngLat([mid.longitude, mid.latitude])
          .addTo(map);
      }

      // Fit bounds to encompass full route
      const allCoords = [...currentCoords, ...recommendedCoords];
      const lngs = allCoords.map(c => c[0]);
      const lats = allCoords.map(c => c[1]);
      map.fitBounds(
        [[Math.min(...lngs) - 2, Math.min(...lats) - 2], [Math.max(...lngs) + 2, Math.max(...lats) + 2]],
        { padding: 40, duration: 800 }
      );
    });

    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Update selected route highlight when scenario changes
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;
    const selectedCoords = waypointsToCoords(selectedScenario.waypoints);
    const src = map.getSource('recommended-route') as maplibregl.GeoJSONSource | undefined;
    src?.setData({ type: 'Feature', geometry: { type: 'LineString', coordinates: selectedCoords }, properties: {} });
  }, [selectedScenario]);

  return <div ref={mapContainerRef} className={`w-full h-full ${className}`} />;
}
