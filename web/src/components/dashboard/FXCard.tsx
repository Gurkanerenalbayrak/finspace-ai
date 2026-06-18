import { useFXExposure } from "../../hooks/useFXExposure";
import { formatMoney, parseMoney } from "../../lib/money";

export function FXCard() {
  const { data, isLoading } = useFXExposure();
  if (isLoading) return null;

  const foreignRows = (data ?? []).filter((r) => r.currency !== "TRY");
  if (foreignRows.length === 0) return null;

  return (
    <div className="flex items-center gap-3 bg-white border border-slate-200 rounded-[10px] px-4 py-2.5">
      <span className="text-[12px] font-semibold text-slate-500 uppercase tracking-wide">FX</span>
      <div className="flex items-center gap-3">
        {foreignRows.map((row) => {
          const net = parseMoney(row.net_exposure);
          return (
            <div key={row.currency} className="flex items-center gap-2">
              <span className="text-[12px] font-mono font-semibold text-slate-600 bg-slate-100 px-1.5 py-0.5 rounded">
                {row.currency}
              </span>
              <span
                className="text-[12px] font-semibold"
                style={{ color: net >= 0 ? "#059669" : "#dc2626" }}
              >
                {formatMoney(row.net_exposure, row.currency)}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
