import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Search, Filter, AlertTriangle, ArrowRight, Plane, Clock, ExternalLink } from "lucide-react";
import type { Mission } from '../../../../../../packages/types';

const STATUS_STYLES: Record<string, string> = {
  PENDING_REVIEW: 'bg-primary/10 text-primary border-primary/20',
  IN_PROGRESS: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
  DISPATCHED: 'bg-muted text-muted-foreground border-border',
  ANALYZING: 'bg-warning/10 text-warning border-warning/20',
  DRAFT: 'bg-muted text-muted-foreground border-border',
  CLOSED: 'bg-muted text-muted-foreground border-border',
};

export function MissionQueue() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');

  const { data: missions, isLoading } = useQuery<Mission[]>({
    queryKey: ['missions'],
    queryFn: async () => {
      const res = await fetch('http://localhost:8000/api/v1/missions');
      if (!res.ok) throw new Error('Failed to fetch missions');
      return res.json();
    }
  });

  const filtered = missions?.filter(m =>
    !search ||
    m.flight.flight_number.toLowerCase().includes(search.toLowerCase()) ||
    m.flight.origin.toLowerCase().includes(search.toLowerCase()) ||
    m.flight.destination.toLowerCase().includes(search.toLowerCase())
  );

  if (isLoading) {
    return <div className="p-8 text-center text-muted-foreground animate-pulse">Loading mission queue...</div>;
  }

  return (
    <div className="h-full flex flex-col">
      {/* Search and Filters */}
      <div className="flex gap-4 mb-4 shrink-0">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search by flight, origin, or destination..."
            className="w-full bg-background border border-border rounded-md py-2 pl-9 pr-4 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
          />
        </div>
        <button className="flex items-center gap-2 px-4 py-2 bg-background border border-border rounded-md text-sm font-medium hover:bg-muted/50 transition-colors">
          <Filter className="h-4 w-4" />
          Filters
        </button>
      </div>

      {/* Mission Count */}
      <div className="text-xs text-muted-foreground mb-3 shrink-0">
        {filtered?.length ?? 0} missions
        {search && ` matching "${search}"`}
      </div>

      {/* Rich Cards */}
      <div className="flex-1 overflow-y-auto pr-1 space-y-3">
        {filtered?.map((mission) => (
          <div
            key={mission.id}
            className="bg-background border border-border rounded-lg p-4 hover:border-primary/40 transition-colors group"
          >
            {/* Card Header */}
            <div className="flex justify-between items-start mb-3">
              <div className="flex items-center gap-3">
                <div className="bg-card px-2 py-1 rounded text-sm font-bold tracking-wider border border-border flex items-center gap-2">
                  <Plane className="h-3 w-3 text-muted-foreground" />
                  {mission.flight.flight_number}
                </div>
                <div className="text-sm font-medium flex items-center gap-1.5">
                  {mission.flight.origin}
                  <ArrowRight className="h-3 w-3 text-muted-foreground" />
                  {mission.flight.destination}
                </div>
              </div>

              <div className="flex items-center gap-2">
                {mission.priority === 'Critical' && (
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-destructive/10 text-destructive border border-destructive/20">
                    Critical
                  </span>
                )}
                {mission.contrail_analysis?.risk_level === 'HIGH' && (
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-warning/10 text-warning border border-warning/20 flex items-center gap-1">
                    <AlertTriangle className="h-3 w-3" />
                    ISSR Risk
                  </span>
                )}
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider border ${STATUS_STYLES[mission.status] ?? 'bg-muted text-muted-foreground border-border'}`}>
                  {mission.status.replace(/_/g, ' ')}
                </span>
              </div>
            </div>

            {/* Card Body */}
            <div className="grid grid-cols-4 gap-4 text-sm text-muted-foreground mb-3">
              <div>
                <div className="text-[10px] uppercase tracking-wider mb-1">Departure (UTC)</div>
                <div className="flex items-center gap-1.5 text-foreground">
                  <Clock className="h-3.5 w-3.5" />
                  {new Date(mission.flight.departure_time).toISOString().substring(11, 16)}
                </div>
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-wider mb-1">Aircraft</div>
                <div className="text-foreground text-xs">
                  {mission.aircraft?.model ?? 'Unassigned'}
                  <span className="text-muted-foreground ml-1">({mission.aircraft?.tail_number ?? 'N/A'})</span>
                </div>
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-wider mb-1">Priority</div>
                <div className="text-foreground">{mission.priority}</div>
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-wider mb-1">Analysis</div>
                <div className="text-foreground">{mission.analysisStatus ?? '—'}</div>
              </div>
            </div>

            {mission.weatherSummary && (
              <div className="text-xs text-muted-foreground bg-card border border-border/50 rounded px-3 py-1.5 mb-3 truncate">
                {mission.weatherSummary}
              </div>
            )}

            {/* Card Footer */}
            <div className="flex justify-end pt-3 border-t border-border/50">
              <button
                id={`review-${mission.id}`}
                onClick={() => navigate(`/ops/missions/${mission.id}`)}
                className="flex items-center gap-1.5 text-sm font-medium bg-primary text-primary-foreground px-4 py-1.5 rounded hover:bg-primary/90 transition-colors opacity-0 group-hover:opacity-100 focus:opacity-100"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                Review Mission
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
