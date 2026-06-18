import { useState } from "react";
import type { AuthUser } from "../hooks/useAuth";
import { KpiCards } from "../components/dashboard/KpiCards";
import { CashflowChart } from "../components/dashboard/CashflowChart";
import { CategoryBreakdown } from "../components/dashboard/CategoryBreakdown";
import { EmptyDashboard } from "../components/dashboard/EmptyDashboard";
import { FXCard } from "../components/dashboard/FXCard";
import { Input } from "../components/ui/input";
import { useCashflowPosition } from "../hooks/useCashflowPosition";
import { useCashflowByCategory } from "../hooks/useCashflowByCategory";
import { thirtyDaysAgo, today } from "../lib/money";

interface Props {
  user: AuthUser;
}

export function DashboardPage({ user }: Props) {
  const [dateFrom, setDateFrom] = useState(thirtyDaysAgo);
  const [dateTo, setDateTo] = useState(today);

  const position = useCashflowPosition({ dateFrom, dateTo });
  const category = useCashflowByCategory("TRY");

  const hasData =
    position.isLoading ||
    position.isError ||
    (position.data && position.data.length > 0);

  return (
    <div className="p-8 space-y-6 max-w-[1400px]">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Hoş geldiniz, {user.full_name || user.email}
          </p>
        </div>
      </div>

      {/* KPIs */}
      <KpiCards />

      {hasData ? (
        <>
          {/* Date filter */}
          <div className="flex items-center gap-3">
            <span className="text-sm font-medium text-slate-600">Dönem:</span>
            <Input
              type="date"
              value={dateFrom}
              max={dateTo}
              onChange={(e) => setDateFrom(e.target.value)}
              className="w-40"
            />
            <span className="text-slate-300 text-sm">—</span>
            <Input
              type="date"
              value={dateTo}
              min={dateFrom}
              onChange={(e) => setDateTo(e.target.value)}
              className="w-40"
            />
          </div>

          {/* FX */}
          <FXCard />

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
