import { Card, Text, Metric } from "@tremor/react";
import { useCashflowPosition } from "../../hooks/useCashflowPosition";
import { SkeletonCard } from "../ui/SkeletonCard";
import { formatMoney, parseMoney, thirtyDaysAgo, today } from "../../lib/money";

const KPI_DATE_FROM = thirtyDaysAgo();
const KPI_DATE_TO = today();

interface KpiCardProps {
  label: string;
  value: string;
  subtitle?: string;
}

function KpiCard({ label, value, subtitle }: KpiCardProps) {
  return (
    <Card>
      <Text className="text-gray-500">{label}</Text>
      <Metric className="mt-1">{value}</Metric>
      {subtitle && <Text className="text-xs text-gray-400 mt-1">{subtitle}</Text>}
    </Card>
  );
}

function ErrorCard({ onRetry }: { onRetry: () => void }) {
  return (
    <Card>
      <Text className="text-red-500">Veri yüklenemedi</Text>
      <button
        onClick={onRetry}
        className="mt-2 text-sm text-blue-600 underline"
      >
        Tekrar dene
      </button>
    </Card>
  );
}

function computeKpis(rows: { currency: string; inflows: string; outflows: string; net: string; closing_balance: string }[]) {
  const tryRows = rows.filter((r) => r.currency === "TRY");
  const relevantRows = tryRows.length > 0 ? tryRows : rows;

  const lastRow = relevantRows[relevantRows.length - 1];
  const currency = lastRow?.currency ?? "TRY";

  const currentCash = parseMoney(lastRow?.closing_balance);
  const totalNet = relevantRows.reduce((acc, r) => acc + parseMoney(r.net), 0);
  const totalOutflows = relevantRows.reduce(
    (acc, r) => acc + Math.abs(parseMoney(r.outflows)),
    0,
  );

  let runway = "—";
  if (totalOutflows > 0 && currentCash >= 0) {
    const months = currentCash / totalOutflows;
    runway = `${months.toFixed(1)} ay`;
  } else if (totalOutflows === 0 && currentCash > 0) {
    runway = "∞";
  }

  return { currentCash, totalNet, totalOutflows, runway, currency };
}

export function KpiCards() {
  const { data, isLoading, isError, refetch } = useCashflowPosition({
    dateFrom: KPI_DATE_FROM,
    dateTo: KPI_DATE_TO,
  });

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <SkeletonCard key={i} />
        ))}
      </div>
    );
  }

  if (isError) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <ErrorCard key={i} onRetry={refetch} />
        ))}
      </div>
    );
  }

  const rows = data ?? [];
  const { currentCash, totalNet, totalOutflows, runway, currency } =
    computeKpis(rows);

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      <KpiCard
        label="Eldeki Nakit"
        value={formatMoney(currentCash, currency)}
        subtitle="Son güncel bakiye"
      />
      <KpiCard
        label="Aylık Burn"
        value={formatMoney(totalOutflows, currency)}
        subtitle="Son 30 günlük toplam çıkış"
      />
      <KpiCard
        label="Runway"
        value={runway}
        subtitle="Mevcut hızda nakit ömrü"
      />
      <KpiCard
        label="30 Günlük Net Akış"
        value={formatMoney(totalNet, currency)}
        subtitle="Giriş − çıkış (30 gün)"
      />
    </div>
  );
}
