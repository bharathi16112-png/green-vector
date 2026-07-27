import { Loader2 } from 'lucide-react';

export function TimelineSkeleton() {
  return (
    <div className="flex-1 flex flex-col items-center justify-center p-12">
      <Loader2 className="h-8 w-8 text-primary animate-spin mb-4" />
      <div className="text-sm text-muted-foreground animate-pulse">
        Loading execution timeline...
      </div>
    </div>
  );
}
