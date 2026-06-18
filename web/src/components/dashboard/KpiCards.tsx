import { Wallet, Flame, Clock, ArrowUpDown, TrendingUp, TrendingDown } from "lucide-react";
import { Card, CardContent } from "../ui/card";
import { Skeleton } from "../ui/skeleton";
import { useCashflowPosition } from "../../hooks/useCashflowPosition";
import { formatMoney, parseMoney, thirtyDaysAgo, today } from "../../lib/money";

const KPI_DATE_FROM = thirtyDaysAgo();
const KPI_DATE_TO = today();

interface KpiCardProps {
  label: string;
  value: string;
  subtitle: string;
  icon: React.ElementType;
  trend?: "up" | "down" | "neutral";
}

function KpiCard({ label, value, subtitle, icon: Icon, trend }: KpiCardProps) {
  return (
    <Card className="hover:shadow-card-hover transition-shadow duration-200">
      <CardContent className="pt-5">
        <div className="flex items-start justify-between mb-3">
          <div className="w-9 h-9 rounded-lg bg-indigo-50 flex items-center justify-center">
            <Icon className="h-4.5 w-4.5 text-indigo-500" size={18} />
          </div>
          {trend === "up" && <TrendingUp className="h-4 w-4 text-emerald-500" />}
          {trend === "down" && <TrendingDown className="h-4 w-4 text-red-500" />}
        </div>
        <p className="text-xs font-medium text-slate-500 mb-1">{label}</p>
        <p className="text-xl font-bold text-slate-900 leading-none mb-1.5">{value}</p>
        <p className="text-xs text-slate-400">{subtitle}</p>
      </CardContent>
    </Card>
  );
}

function KpiSkeleton() {
  return (
    <Card>
      <CardContent className="pt-5 space-y-3">
        <Skeleton className="h-9 w-9 rounded-lg" />
        <Skeleton className="h-3 w-20" />
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-3 w-28" />
      </CardContent>
    </Card>
  );
}

function computeKpis(rows: { currency: string; inflows: string; outflows: string; net: string; closing_balance: string }[]) {
  const tryRows = rows.filter((r) => r.currency === "TRY");
  const relevant = tryRows.length > 0 ? tryRows : rows;
  const lastRow = relevant[relevant.length - 1];
  const currency = lastRow?.currency ?? "TRY";
  const currentCash = parseMoney(lastRow?.closing_balance);
  const totalNet = relevant.reduce((acc, r) => acc + parseMoney(r.net), 0);
  const totalOutflows = relevant.reduce((acc, r) => acc + Math.abs(parseMoney(r.outflows)), 0);

  let runway = "—";
  if (totalOutflows > 0 && currentCash >= 0) {
    runway = `${(currentCash / totalOutflows).toFixed(1)} ay`;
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
        {Array.from({ length: 4 }).map((_, i) => <KpiSkeleton key={i} />)}
      </div>
    );
  }

  if (isError) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Card key={i}>
            <CardContent className="pt-5">
              <p className="text-sm text-red-500 mb-2">Veri yüklenemedi</p>
              <button onClick={() => refetch()} className="text-xs text-indigo-600 hover:underline">
                Tekrar dene
              </button>
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  const { currentCash, totalNet, totalOutflows, runway, currency } = computeKpis(data ?? []);

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      <KpiCard
        label="Eldeki Nakit"
        value={formatMoney(currentCash, currency)}
        subtitle="Son güncel bakiye"
        icon={Wallet}
        trend={currentCash > 0 ? "up" : "down"}
      />
      <KpiCard
        label="Aylık Burn"
        value={formatMoney(totalOutflows, currency)}
        subtitle="Son 30 günlük toplam çıkış"
        icon={Flame}
      />
      <KpiCard
        label="Runway"
        value={runway}
        subtitle="Mevcut hızda nakit ömrü"
        icon={Clock}
      />
      <KpiCard
        label="30 Günlük Net Akış"
        value={formatMoney(totalNet, currency)}
        subtitle="Giriş − çıkış (30 gün)"
        icon={ArrowUpDown}
        trend={totalNet >= 0 ? "up" : "down"}
      />
    </div>
  );
}
