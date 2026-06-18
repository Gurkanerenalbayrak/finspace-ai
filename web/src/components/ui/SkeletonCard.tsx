// Legacy file — use src/components/ui/skeleton.tsx instead.
// Kept to avoid breaking any remaining references during migration.
import { Card } from "./card";

export function SkeletonCard() {
  return (
    <Card>
      <div className="p-6 animate-pulse space-y-3">
        <div className="h-3 bg-slate-100 rounded w-1/2" />
        <div className="h-7 bg-slate-100 rounded w-3/4" />
        <div className="h-3 bg-slate-100 rounded w-1/3" />
      </div>
    </Card>
  );
}

export function SkeletonChartCard({ height = "h-48" }: { height?: string }) {
  return (
    <Card>
      <div className="p-6 animate-pulse space-y-3">
        <div className="h-4 bg-slate-100 rounded w-1/4" />
        <div className={`${height} bg-slate-50 rounded mt-4`} />
      </div>
    </Card>
  );
}
