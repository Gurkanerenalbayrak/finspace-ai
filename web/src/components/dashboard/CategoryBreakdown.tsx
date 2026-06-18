import { Card, CardHeader, CardTitle, CardContent } from "../ui/card";
import { Skeleton } from "../ui/skeleton";
import { parseMoney, formatMoney } from "../../lib/money";
import type { CategoryFlowRow } from "../../lib/apiTypes";

interface Props {
  data: CategoryFlowRow[] | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
}

const BAR_COLORS = [
  "bg-indigo-500",
  "bg-violet-500",
  "bg-blue-500",
  "bg-cyan-500",
  "bg-teal-500",
  "bg-emerald-500",
  "bg-amber-500",
  "bg-orange-500",
];

export function CategoryBreakdown({ data, isLoading, isError, onRetry }: Props) {
  if (isLoading) {
    return (
      <Card>
        <CardHeader><Skeleton className="h-4 w-32" /></CardHeader>
        <CardContent className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="space-y-1.5">
              <Skeleton className="h-3 w-24" />
              <Skeleton className="h-2 w-full rounded-full" />
            </div>
          ))}
        </CardContent>
      </Card>
    );
  }

  if (isError) {
    return (
      <Card>
        <CardContent className="pt-5">
          <p className="text-sm text-red-500 mb-2">Kategori verisi yüklenemedi.</p>
          <button onClick={onRetry} className="text-xs text-indigo-600 hover:underline">Tekrar dene</button>
        </CardContent>
      </Card>
    );
  }

  const rows = data ?? [];
  const tryRows = rows.filter((r) => r.currency === "TRY");
  const relevant = tryRows.length > 0 ? tryRows : rows;
  const currency = relevant[0]?.currency ?? "TRY";

  if (relevant.length === 0) {
    return (
      <Card>
        <CardHeader><CardTitle>Kategori Kırılımı</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm text-slate-400 text-center py-8">Bu dönem için veri yok.</p>
        </CardContent>
      </Card>
    );
  }

  const items = relevant
    .map((r) => ({ name: r.category || "Diğer", value: parseMoney(r.total_inflow) }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 8);

  const max = items[0]?.value ?? 1;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Kategori Kırılımı</CardTitle>
      </CardHeader>
      <CardContent className="pt-0 space-y-3">
        {items.map(({ name, value }, i) => (
          <div key={name}>
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs text-slate-600 font-medium truncate max-w-[60%]">{name}</span>
              <span className="text-xs text-slate-500 font-mono">{formatMoney(value, currency)}</span>
            </div>
            <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full ${BAR_COLORS[i % BAR_COLORS.length]} transition-all duration-500`}
                style={{ width: `${Math.round((value / max) * 100)}%` }}
              />
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
