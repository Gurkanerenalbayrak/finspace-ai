import { useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { AlertTriangle } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "../ui/card";
import { Tabs, TabsList, TabsTrigger } from "../ui/tabs";
import { Input } from "../ui/input";
import { Skeleton } from "../ui/skeleton";
import { formatMoney, parseMoney } from "../../lib/money";
import type { ForecastWeek } from "../../lib/apiTypes";

type Scenario = "base" | "optimistic" | "pessimistic";

interface Props {
  data: ForecastWeek[] | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
}

const SCENARIO_LABELS: Record<Scenario, string> = {
  base: "Baz",
  optimistic: "İyimser",
  pessimistic: "Kötümser",
};

const CLOSING_KEY: Record<Scenario, keyof ForecastWeek> = {
  base: "base_closing",
  optimistic: "optimistic_closing",
  pessimistic: "pessimistic_closing",
};

const SCENARIO_COLOR: Record<Scenario, string> = {
  base: "#6366F1",
  optimistic: "#10B981",
  pessimistic: "#EF4444",
};

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-lg p-3 text-sm min-w-[180px]">
      <p className="text-slate-500 mb-2 text-xs font-medium">{label}</p>
      {payload.map((p: { name: string; color: string; value: number }) => (
        <div key={p.name} className="flex items-center justify-between gap-3 mb-1">
          <div className="flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-full" style={{ background: p.color }} />
            <span className="text-xs text-slate-600">{p.name}</span>
          </div>
          <span className="text-xs font-semibold text-slate-900">{formatMoney(p.value, "TRY")}</span>
        </div>
      ))}
    </div>
  );
}

export function ForecastChart({ data, isLoading, isError, onRetry }: Props) {
  const [scenario, setScenario] = useState<Scenario>("base");
  const [threshold, setThreshold] = useState("");

  if (isLoading) {
    return (
      <Card>
        <CardHeader><Skeleton className="h-4 w-48" /></CardHeader>
        <CardContent><Skeleton className="h-64 w-full rounded-lg" /></CardContent>
      </Card>
    );
  }

  if (isError) {
    return (
      <Card>
        <CardContent className="pt-5">
          <p className="text-sm text-red-500 mb-2">Forecast verisi yüklenemedi.</p>
          <button onClick={onRetry} className="text-xs text-indigo-600 hover:underline">Tekrar dene</button>
        </CardContent>
      </Card>
    );
  }

  const rows = data ?? [];
  if (rows.length === 0) {
    return (
      <Card>
        <CardHeader><CardTitle>13 Haftalık Nakit Projeksiyonu</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm text-slate-400 text-center py-8">Veri yok.</p>
        </CardContent>
      </Card>
    );
  }

  const currency = rows[0].currency;
  const closingKey = CLOSING_KEY[scenario];
  const thresholdNum = parseFloat(threshold) || null;

  const chartData = rows.map((r) => ({
    Hafta: r.week_start,
    "Kapanış": parseMoney(r[closingKey] as string),
    "Planlı Net": parseMoney(r.planned_net),
  }));

  const belowThreshold =
    thresholdNum !== null &&
    rows.some((r) => parseMoney(r[closingKey] as string) < thresholdNum);

  return (
    <>
    {belowThreshold && (
      <div className="flex items-center gap-3 bg-amber-50 border border-amber-200 rounded-xl px-4 py-3.5 mb-5">
        <div className="w-9 h-9 rounded-lg bg-amber-100 text-amber-700 flex items-center justify-center flex-shrink-0">
          <AlertTriangle className="h-5 w-5" />
        </div>
        <div className="flex-1">
          <p className="text-sm font-semibold text-amber-800">Eşik altı nakit uyarısı</p>
          <p className="text-sm text-amber-700 mt-0.5">
            {scenario === "base" ? "Baz" : scenario === "optimistic" ? "İyimser" : "Kötümser"} senaryoda nakit eşiğin altına düşüyor.
          </p>
        </div>
        <button className="bg-indigo-500 hover:bg-indigo-600 text-white text-sm font-semibold px-3.5 py-2 rounded-lg transition-colors flex-shrink-0">
          Aksiyon öner
        </button>
      </div>
    )}
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>13 Haftalık Nakit Projeksiyonu</CardTitle>
          <Tabs value={scenario} onValueChange={(v) => setScenario(v as Scenario)}>
            <TabsList>
              {(Object.keys(SCENARIO_LABELS) as Scenario[]).map((s) => (
                <TabsTrigger key={s} value={s} className="text-xs px-2.5 py-1">
                  {SCENARIO_LABELS[s]}
                </TabsTrigger>
              ))}
            </TabsList>
          </Tabs>
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        {/* Threshold input */}
        <div className="flex items-center gap-3 mb-5">
          <span className="text-xs font-medium text-slate-500 whitespace-nowrap">Uyarı eşiği:</span>
          <Input
            type="number"
            placeholder="örn. 50000"
            value={threshold}
            onChange={(e) => setThreshold(e.target.value)}
            className="w-36 h-8 text-xs"
          />
          {belowThreshold && (
            <div className="flex items-center gap-1.5 bg-amber-50 border border-amber-200 rounded-lg px-3 py-1.5">
              <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
              <span className="text-xs text-amber-700 font-medium">Nakit eşiğin altına düşüyor!</span>
            </div>
          )}
        </div>

        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
            <XAxis
              dataKey="Hafta"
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
              width={42}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend
              iconType="circle"
              iconSize={8}
              wrapperStyle={{ fontSize: 12, paddingTop: 12 }}
            />
            {thresholdNum !== null && (
              <ReferenceLine
                y={thresholdNum}
                stroke="#F59E0B"
                strokeDasharray="6 3"
                strokeWidth={1.5}
                label={{ value: `Eşik: ${formatMoney(thresholdNum, currency)}`, position: "insideTopRight", fill: "#F59E0B", fontSize: 10 }}
              />
            )}
            <Line
              type="monotone"
              dataKey="Kapanış"
              stroke={SCENARIO_COLOR[scenario]}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, strokeWidth: 0 }}
            />
            <Line
              type="monotone"
              dataKey="Planlı Net"
              stroke="#F59E0B"
              strokeWidth={1.5}
              strokeDasharray="4 2"
              dot={false}
              activeDot={{ r: 3, strokeWidth: 0 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
    </>
  );
}
