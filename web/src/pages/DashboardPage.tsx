import { useState } from "react";
import { Text, Title } from "@tremor/react";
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
    <div className="p-8 space-y-6">
      <div>
        <Title>Dashboard</Title>
        <Text className="text-gray-500">
          {user.full_name} · {user.email}
        </Text>
      </div>

      <KpiCards />

      {hasData ? (
        <>
          <div className="flex items-center gap-3">
            <label className="text-sm text-gray-600 font-medium">
              Dönem:
            </label>
            <input
              type="date"
              value={dateFrom}
              max={dateTo}
              onChange={(e) => setDateFrom(e.target.value)}
              className="border border-gray-300 rounded px-2 py-1 text-sm"
            />
            <span className="text-gray-400 text-sm">—</span>
            <input
              type="date"
              value={dateTo}
              min={dateFrom}
              onChange={(e) => setDateTo(e.target.value)}
              className="border border-gray-300 rounded px-2 py-1 text-sm"
            />
          </div>

          <FXCard />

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
