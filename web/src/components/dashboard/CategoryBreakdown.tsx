import { Card, Title, BarList, Text } from "@tremor/react";
import { SkeletonChartCard } from "../ui/SkeletonCard";
import { parseMoney, formatMoney } from "../../lib/money";
import type { CategoryFlowRow } from "../../lib/apiTypes";

interface Props {
  data: CategoryFlowRow[] | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
}

export function CategoryBreakdown({ data, isLoading, isError, onRetry }: Props) {
  if (isLoading) return <SkeletonChartCard height="h-48" />;

  if (isError) {
    return (
      <Card>
        <Text className="text-red-500">Kategori verisi yüklenemedi.</Text>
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
        <Title>Kategori Kırılımı</Title>
        <Text className="text-gray-400 mt-4 text-center">
          Bu dönem için veri yok.
        </Text>
      </Card>
    );
  }

  const tryRows = rows.filter((r) => r.currency === "TRY");
  const relevant = tryRows.length > 0 ? tryRows : rows;
  const currency = relevant[0]?.currency ?? "TRY";

  const barData = relevant
    .map((r) => ({
      name: r.category || "Kategorizasyon Yok",
      value: parseMoney(r.total_inflow),
    }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 8);

  return (
    <Card>
      <Title>Kategori Kırılımı (Giriş)</Title>
      <BarList
        className="mt-4"
        data={barData}
        valueFormatter={(v: number) => formatMoney(v, currency)}
      />
    </Card>
  );
}
