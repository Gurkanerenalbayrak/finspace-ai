import { Card } from "@tremor/react";

export function SkeletonCard() {
  return (
    <Card>
      <div className="animate-pulse space-y-3">
        <div className="h-3 bg-gray-200 rounded w-1/2" />
        <div className="h-7 bg-gray-200 rounded w-3/4" />
        <div className="h-3 bg-gray-200 rounded w-1/3" />
      </div>
    </Card>
  );
}

export function SkeletonChartCard({ height = "h-48" }: { height?: string }) {
  return (
    <Card>
      <div className="animate-pulse space-y-3">
        <div className="h-4 bg-gray-200 rounded w-1/4" />
        <div className={`${height} bg-gray-100 rounded mt-4`} />
      </div>
    </Card>
  );
}
