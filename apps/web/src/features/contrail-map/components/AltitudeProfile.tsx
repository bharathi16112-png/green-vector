import type { AltitudeProfilePoint } from '../../../../../../packages/types';

export function AltitudeProfile({ profile, baseProfile }: { profile: AltitudeProfilePoint[], baseProfile?: AltitudeProfilePoint[] }) {
  // Simple SVG drawing for altitude profile.
  // X axis: distance. Y axis: altitude.
  
  if (!profile.length) return null;

  const maxDist = Math.max(...profile.map(p => p.distance_nm));
  const maxAlt = 45000; // Fixed max altitude for scale
  
  const width = 400;
  const height = 120;
  
  const getX = (dist: number) => (dist / maxDist) * width;
  const getY = (alt: number) => height - ((alt / maxAlt) * height);
  
  const createPath = (data: AltitudeProfilePoint[]) => {
      if (!data.length) return '';
      let path = `M ${getX(data[0].distance_nm)},${getY(data[0].altitude_ft)}`;
      for (let i = 1; i < data.length; i++) {
          path += ` L ${getX(data[i].distance_nm)},${getY(data[i].altitude_ft)}`;
      }
      return path;
  };

  const currentPath = createPath(profile);
  const basePath = baseProfile ? createPath(baseProfile) : '';

  return (
    <div className="bg-card border border-border rounded-lg p-4">
       <h4 className="text-[10px] uppercase tracking-wider text-muted-foreground mb-4">Altitude Profile Comparison</h4>
       
       <div className="relative w-full h-[120px]">
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" className="overflow-visible">
              
              {/* Grid lines */}
              <line x1="0" y1={getY(40000)} x2={width} y2={getY(40000)} stroke="currentColor" className="text-border" strokeWidth="1" strokeDasharray="4 4" />
              <line x1="0" y1={getY(30000)} x2={width} y2={getY(30000)} stroke="currentColor" className="text-border" strokeWidth="1" strokeDasharray="4 4" />
              <line x1="0" y1={getY(20000)} x2={width} y2={getY(20000)} stroke="currentColor" className="text-border" strokeWidth="1" strokeDasharray="4 4" />
              
              {/* Labels */}
              <text x="0" y={getY(40000) - 4} className="text-[9px] fill-muted-foreground font-mono">FL400</text>
              <text x="0" y={getY(30000) - 4} className="text-[9px] fill-muted-foreground font-mono">FL300</text>
              <text x="0" y={getY(20000) - 4} className="text-[9px] fill-muted-foreground font-mono">FL200</text>

              {/* Base Profile (Current Plan) - Dotted line */}
              {basePath && (
                  <path d={basePath} fill="none" stroke="currentColor" className="text-muted-foreground/40" strokeWidth="2" strokeDasharray="4 4" />
              )}

              {/* Active Profile - Solid Line */}
              <path d={currentPath} fill="none" stroke="#00BFA6" strokeWidth="3" />
              
              {/* Nodes for Active Profile */}
              {profile.map((p, i) => (
                  <circle 
                    key={i} 
                    cx={getX(p.distance_nm)} 
                    cy={getY(p.altitude_ft)} 
                    r="3" 
                    fill="#102A43" 
                    stroke="#00BFA6" 
                    strokeWidth="2" 
                  />
              ))}
          </svg>
       </div>
       <div className="flex justify-between mt-2 text-[10px] text-muted-foreground uppercase font-mono">
           <span>Departure</span>
           <span>Cruise</span>
           <span>Arrival</span>
       </div>
    </div>
  );
}
