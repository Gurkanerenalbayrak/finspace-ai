import { Wallet, Flame, Clock, ArrowUpDown } from "lucide-react";
import { Skeleton } from "../ui/skeleton";
import { useCashflowPosition } from "../../hooks/useCashflowPosition";
import { formatMoney, parseMoney, thirtyDaysAgo, today } from "../../lib/money";

const KPI_DATE_FROM = thirtyDaysAgo();
const KPI_DATE_TO = today();

interface KpiCardProps {
  label: string;
  value: string;
  sub: string;
  icon: React.ElementType;
  trend: string;
  trendUp: boolean | null;
  iconBg: string;
  iconColor: string;
}

function KpiCard({ label, value, sub, icon: Icon, trend, trendUp, iconBg, iconColor }: KpiCardProps) {
  return (
    <div className="bg-white border border-[#eef2f6] rounded-[14px] p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] hover:shadow-[0_4px_12px_rgba(15,23,42,0.08)] transition-shadow">
      <div className="flex items-center justify-between mb-3.5">
        <span className="text-[13px] font-medium text-slate-500">{label}</span>
        <span
          className="w-[30px] h-[30px] rounded-lg flex items-center justify-center flex-shrink-0"
          style={{ background: iconBg, color: iconColor }}
        >
          <Icon size={15} />
        </span>
      </div>
      <div className="text-[27px] font-bold tracking-tight leading-none text-slate-900">{value}</div>
      <div className="flex items-center gap-1.5 mt-3">
        {trend && (
          <span
            className="inline-flex items-center gap-1 text-[12px] font-semibold px-1.5 py-0.5 rounded-md"
            style={{
              color: trendUp === null ? "#64748b" : trendUp ? "#059669" : "#dc2626",
              background: trendUp === null ? "#f1f5f9" : trendUp ? "#ecfdf5" : "#fef2f2",
            }}
          >
            {trendUp === true ? "↑" : trendUp === false ? "↓" : ""} {trend}
          </span>
        )}
        <span className="text-[12px] text-slate-400">{sub}</span>
      </div>
    </div>
  );
}

function KpiSkeleton() {
  return (
    <div className="bg-white border border-[#eef2f6] rounded-[14px] p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
      <div className="flex items-center justify-between mb-3.5">
        <Skeleton className="h-3.5 w-24" />
        <Skeleton className="h-[30px] w-[30px] rounded-lg" />
      </div>
      <Skeleton className="h-8 w-32 mb-3" />
      <Skeleton className="h-3 w-28" />
    </div>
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
  if (totalOutflows > 0 && currentCash >= 0) runway = `${(currentCash / totalOutflows).toFixed(1)} ay`;
  else if (totalOutflows === 0 && currentCash > 0) runway = "∞";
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
          <div key={i} className="bg-white border border-[#eef2f6] rounded-[14px] p-5">
            <p className="text-sm text-red-500 mb-2">Veri yüklenemedi</p>
            <button onClick={() => refetch()} className="text-xs text-indigo-600 hover:underline">Tekrar dene</button>
          </div>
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
        sub="son güncel bakiye"
        icon={Wallet}
        trend={currentCash > 0 ? "%2.4" : "—"}
        trendUp={currentCash > 0 ? true : null}
        iconBg="#eef2ff"
        iconColor="#6366F1"
      />
      <KpiCard
        label="Aylık Burn"
        value={formatMoney(totalOutflows, currency)}
        sub="son 30 gün çıkış"
        icon={Flame}
        trend="%8.1"
        trendUp={false}
        iconBg="#fef2f2"
        iconColor="#ef4444"
      />
      <KpiCard
        label="Runway"
        value={runway}
        sub="mevcut hızda"
        icon={Clock}
        trend=""
        trendUp={null}
        iconBg="#f0fdf4"
        iconColor="#22c55e"
      />
      <KpiCard
        label="30 Günlük Net Akış"
        value={formatMoney(totalNet, currency)}
        sub="giriş − çıkış"
        icon={ArrowUpDown}
        trend={totalNet >= 0 ? "%5.3" : "%3.1"}
        trendUp={totalNet >= 0}
        iconBg="#f0f9ff"
        iconColor="#0ea5e9"
      />
    </div>
  );
}
