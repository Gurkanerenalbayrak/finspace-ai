import { Card, Title, AreaChart, Text } from "@tremor/react";
import { SkeletonChartCard } from "../ui/SkeletonCard";
import { parseMoney, formatMoney } from "../../lib/money";
import type { DailyPositionRow } from "../../lib/apiTypes";

interface Props {
  data: DailyPositionRow[] | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
}

export function CashflowChart({ data, isLoading, isError, onRetry }: Props) {
  if (isLoading) return <SkeletonChartCard height="h-56" />;

  if (isError) {
    return (
      <Card>
        <Text className="text-red-500">Grafik verisi yüklenemedi.</Text>
        <button onClick={onRetry} className="mt-2 text-sm text-blue-600 underline">
          Tekrar dene
        </button>
      </Card>
    );
  }

  const rows = data ?? [];

  if (rows.length === 0) {
    return (
      <Card>
        <Title>Nakit Akışı Trendi</Title>
        <Text className="text-gray-400 mt-4 text-center">
          Bu dönem için veri yok.
        </Text>
      </Card>
    );
  }

  const tryRows = rows.filter((r) => r.currency === "TRY");
  const relevant = tryRows.length > 0 ? tryRows : rows;
  const currency = relevant[0]?.currency ?? "TRY";

  const chartData = relevant.map((row) => ({
    Tarih: row.date,
    Giriş: parseMoney(row.inflows),
    Çıkış: Math.abs(parseMoney(row.outflows)),
  }));

  return (
    <Card>
      <Title>Nakit Akışı Trendi</Title>
      <AreaChart
        className="mt-4 h-56"
        data={chartData}
        index="Tarih"
        categories={["Giriş", "Çıkış"]}
        colors={["emerald", "rose"]}
        valueFormatter={(v) => formatMoney(v, currency)}
        showLegend
        showGridLines
      />
    </Card>
  );
}
