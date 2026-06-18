import { useState } from "react";
import type { AuthUser } from "../hooks/useAuth";
import { KpiCards } from "../components/dashboard/KpiCards";
import { CashflowChart } from "../components/dashboard/CashflowChart";
import { CategoryBreakdown } from "../components/dashboard/CategoryBreakdown";
import { EmptyDashboard } from "../components/dashboard/EmptyDashboard";
import { FXCard } from "../components/dashboard/FXCard";
import { useCashflowPosition } from "../hooks/useCashflowPosition";
import { useCashflowByCategory } from "../hooks/useCashflowByCategory";
import { thirtyDaysAgo, today } from "../lib/money";

interface Props {
  user: AuthUser;
}

const RANGE_TABS = [
  { label: "7G", days: 7 },
  { label: "30G", days: 30 },
  { label: "90G", days: 90 },
  { label: "1Y", days: 365 },
];

function daysAgo(n: number) {
  const d = new Date();
  d.setDate(d.getDate() - n);
  return d.toISOString().slice(0, 10);
}

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function DashboardPage({ user: _user }: Props) {
  const [activeRange, setActiveRange] = useState(1); // default 30G
  const [dateFrom, setDateFrom] = useState(thirtyDaysAgo);
  const [dateTo] = useState(today);

  const handleRange = (idx: number, days: number) => {
    setActiveRange(idx);
    setDateFrom(daysAgo(days));
  };

  const position = useCashflowPosition({ dateFrom, dateTo });
  const category = useCashflowByCategory("TRY");

  const hasData =
    position.isLoading ||
    position.isError ||
    (position.data && position.data.length > 0);

  return (
    <div className="px-8 py-7 space-y-5 max-w-[1400px]">
      {/* KPIs */}
      <KpiCards />

      {hasData ? (
        <>
          {/* Date range row */}
          <div className="flex items-center justify-between">
            <div className="inline-flex bg-white border border-slate-200 rounded-[10px] p-1 gap-0.5">
              {RANGE_TABS.map(({ label, days }, i) => (
                <button
                  key={label}
                  onClick={() => handleRange(i, days)}
                  className="px-3.5 py-[7px] rounded-[7px] text-[13px] font-medium transition-all duration-150"
                  style={{
                    background: activeRange === i ? "#fff" : "transparent",
                    color: activeRange === i ? "#0f172a" : "#64748b",
                    fontWeight: activeRange === i ? 600 : 500,
                    boxShadow: activeRange === i ? "0 1px 4px rgba(15,23,42,0.08)" : "none",
                  }}
                >
                  {label}
                </button>
              ))}
            </div>
            <FXCard />
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="lg:col-span-2">
              <CashflowChart
                data={position.data}
                isLoading={position.isLoading}
                isError={position.isError}
                onRetry={position.refetch}
              />
            </div>
            <div>
              <CategoryBreakdown
                data={category.data}
                isLoading={category.isLoading}
                isError={category.isError}
                onRetry={category.refetch}
              />
            </div>
          </div>
        </>
      ) : (
        <EmptyDashboard />
      )}
    </div>
  );
}
