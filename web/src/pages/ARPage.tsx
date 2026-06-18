import { useARWorklist } from "../hooks/useARWorklist";
import { ARWorklistTable } from "../components/ar/ARWorklistTable";
import { formatMoney, parseMoney } from "../lib/money";

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function ARPage({ user: _user }: { user: unknown }) {
  const worklist = useARWorklist();

  const rows = worklist.data ?? [];

  // Compute summary stats
  const _totalOpen = rows.length; void _totalOpen;
  const totalAmount = rows.reduce((s, r) => s + parseMoney(r.total_amount), 0);
  const overdue = rows.filter((r) => r.overdue_days > 0);
  const overdueAmount = overdue.reduce((s, r) => s + parseMoney(r.total_amount), 0);
  const highRisk = rows.filter((r) => parseFloat(r.risk_score) >= 0.6).length;

  const currency = rows[0]?.currency ?? "TRY";

  const stats = [
    { label: "Toplam Açık Alacak", value: formatMoney(totalAmount, currency), color: "#0f172a" },
    { label: "Vadesi Geçmiş Tutar", value: formatMoney(overdueAmount, currency), color: "#dc2626" },
    { label: "Yüksek Riskli Fatura", value: `${highRisk} adet`, color: "#b45309" },
  ];

  return (
    <div className="px-8 py-7 space-y-5 max-w-[1200px]">
      {/* Stat cards */}
      {!worklist.isLoading && rows.length > 0 && (
        <div className="grid grid-cols-3 gap-4">
          {stats.map(({ label, value, color }) => (
            <div
              key={label}
              className="bg-white border border-[#eef2f6] rounded-[14px] px-5 py-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
            >
              <p className="text-[13px] text-slate-500 mb-2">{label}</p>
              <p className="text-2xl font-bold" style={{ color }}>{value}</p>
            </div>
          ))}
        </div>
      )}

      <ARWorklistTable
        data={worklist.data}
        isLoading={worklist.isLoading}
        isError={worklist.isError}
        onRetry={worklist.refetch}
      />
    </div>
  );
}
