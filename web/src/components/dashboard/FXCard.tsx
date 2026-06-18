import { TrendingUp, TrendingDown, Minus } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "../ui/card";
import { Badge } from "../ui/badge";
import { Skeleton } from "../ui/skeleton";
import { formatMoney, parseMoney } from "../../lib/money";
import { useFXExposure } from "../../hooks/useFXExposure";

export function FXCard() {
  const { data, isLoading } = useFXExposure();

  if (isLoading) {
    return (
      <Card>
        <CardHeader><Skeleton className="h-4 w-32" /></CardHeader>
        <CardContent className="space-y-3">
          {[0, 1].map((i) => <Skeleton key={i} className="h-10 w-full rounded-lg" />)}
        </CardContent>
      </Card>
    );
  }

  const foreignRows = (data ?? []).filter((r) => r.currency !== "TRY");
  if (foreignRows.length === 0) return null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Döviz Maruziyeti</CardTitle>
      </CardHeader>
      <CardContent className="pt-0 space-y-2">
        {foreignRows.map((row) => {
          const net = parseMoney(row.net_exposure);
          const isPositive = net >= 0;
          const isZero = net === 0;

          return (
            <div
              key={row.currency}
              className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border border-slate-100"
            >
              <div className="flex items-center gap-3">
                <Badge variant="secondary" className="font-mono font-semibold text-xs">
                  {row.currency}
                </Badge>
                <div>
                  <p className="text-xs text-slate-500">
                    Alacak <span className="font-medium text-slate-700">{formatMoney(row.receivable, row.currency)}</span>
                  </p>
                  <p className="text-xs text-slate-500">
                    Borç <span className="font-medium text-slate-700">{formatMoney(row.payable, row.currency)}</span>
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-1.5">
                {isZero ? (
                  <Minus className="h-4 w-4 text-slate-400" />
                ) : isPositive ? (
                  <TrendingUp className="h-4 w-4 text-emerald-500" />
                ) : (
                  <TrendingDown className="h-4 w-4 text-red-500" />
                )}
                <span className={`text-sm font-semibold ${isZero ? "text-slate-500" : isPositive ? "text-emerald-600" : "text-red-600"}`}>
                  {formatMoney(row.net_exposure, row.currency)}
                </span>
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
