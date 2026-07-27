import { Leaf } from 'lucide-react';

export function ClimateGauge({ score, co2eAvoided }: { score: number; co2eAvoided: number }) {
  // Score is 0-100
  const normalizedScore = Math.max(0, Math.min(100, score));
  const circumference = 2 * Math.PI * 40; // r=40
  const strokeDashoffset = circumference - (normalizedScore / 100) * circumference;

  let color = 'text-primary';
  if (score < 40) color = 'text-destructive';
  else if (score < 70) color = 'text-warning';

  return (
    <div className="bg-card border border-border rounded-lg p-4 flex items-center justify-between">
      <div>
        <h4 className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">Climate Benefit Score</h4>
        <div className="flex items-end gap-2">
           <span className={`text-3xl font-bold font-mono ${color}`}>{score}</span>
           <span className="text-sm text-muted-foreground mb-1">/ 100</span>
        </div>
        <div className="text-xs text-muted-foreground mt-2 flex items-center gap-1">
            <Leaf className="h-3 w-3 text-primary" />
            Equivalent: <span className="font-medium text-foreground">{co2eAvoided > 0 ? (co2eAvoided / 1000).toFixed(1) : 0} t CO₂e Avoided</span>
        </div>
      </div>
      
      <div className="relative w-20 h-20 flex-shrink-0">
        {/* Background circle */}
        <svg className="w-full h-full transform -rotate-90">
          <circle
            cx="40"
            cy="40"
            r="36"
            stroke="currentColor"
            strokeWidth="8"
            fill="transparent"
            className="text-border"
          />
          {/* Progress circle */}
          <circle
            cx="40"
            cy="40"
            r="36"
            stroke="currentColor"
            strokeWidth="8"
            fill="transparent"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            className={`${color} transition-all duration-1000 ease-out`}
            strokeLinecap="round"
          />
        </svg>
      </div>
    </div>
  );
}
