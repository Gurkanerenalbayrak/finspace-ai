import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Card, CardHeader, CardTitle, CardContent } from "../ui/card";
import { Skeleton } from "../ui/skeleton";
import { parseMoney, formatMoney } from "../../lib/money";
import type { DailyPositionRow } from "../../lib/apiTypes";

interface Props {
  data: DailyPositionRow[] | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  const currency = "TRY";
  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-lg p-3 text-sm">
      <p className="text-slate-500 mb-2 text-xs font-medium">{label}</p>
      {payload.map((p: { name: string; color: string; value: number }) => (
        <div key={p.name} className="flex items-center gap-2 mb-1 last:mb-0">
          <div className="w-2 h-2 rounded-full" style={{ background: p.color }} />
          <span className="text-slate-600 text-xs">{p.name}:</span>
          <span className="font-semibold text-slate-900 text-xs">
            {formatMoney(p.value ?? 0, currency)}
          </span>
        </div>
      ))}
    </div>
  );
}

export function CashflowChart({ data, isLoading, isError, onRetry }: Props) {
  if (isLoading) {
    return (
      <Card>
        <CardHeader><Skeleton className="h-4 w-36" /></CardHeader>
        <CardContent><Skeleton className="h-52 w-full rounded-lg" /></CardContent>
      </Card>
    );
  }

  if (isError) {
    return (
      <Card>
        <CardContent className="pt-5">
          <p className="text-sm text-red-500 mb-2">Grafik verisi yüklenemedi.</p>
          <button onClick={onRetry} className="text-xs text-indigo-600 hover:underline">Tekrar dene</button>
        </CardContent>
      </Card>
    );
  }

  const rows = data ?? [];
  const tryRows = rows.filter((r) => r.currency === "TRY");
  const relevant = tryRows.length > 0 ? tryRows : rows;

  if (relevant.length === 0) {
    return (
      <Card>
        <CardHeader><CardTitle>Nakit Akışı Trendi</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm text-slate-400 text-center py-8">Bu dönem için veri yok.</p>
        </CardContent>
      </Card>
    );
  }

  const chartData = relevant.map((row) => ({
    Tarih: row.date,
    Giriş: parseMoney(row.inflows),
    Çıkış: Math.abs(parseMoney(row.outflows)),
  }));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Nakit Akışı Trendi</CardTitle>
      </CardHeader>
      <CardContent className="pt-0">
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="gradIn" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#6366F1" stopOpacity={0.15} />
                <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="gradOut" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#EF4444" stopOpacity={0.12} />
                <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
            <XAxis
              dataKey="Tarih"
              tick={{ fontSize: 11, fill: "#94a3b8" }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => v.slice(5)}
            />
            <YAxis
              tick={{ fontSize: 11, fill: "#94a3b8" }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => `${(v / 1000).toFixed(0)}K`}
              width={40}
            />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone"
              dataKey="Giriş"
              stroke="#6366F1"
              strokeWidth={2}
              fill="url(#gradIn)"
              dot={false}
              activeDot={{ r: 4, strokeWidth: 0, fill: "#6366F1" }}
            />
            <Area
              type="monotone"
              dataKey="Çıkış"
              stroke="#EF4444"
              strokeWidth={2}
              fill="url(#gradOut)"
              dot={false}
              activeDot={{ r: 4, strokeWidth: 0, fill: "#EF4444" }}
            />
          </AreaChart>
        </ResponsiveContainer>
        <div className="flex items-center gap-4 mt-2 justify-center">
          {[{ color: "#6366F1", label: "Giriş" }, { color: "#EF4444", label: "Çıkış" }].map(({ color, label }) => (
            <div key={label} className="flex items-center gap-1.5">
              <div className="w-2.5 h-2.5 rounded-full" style={{ background: color }} />
              <span className="text-xs text-slate-500">{label}</span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
