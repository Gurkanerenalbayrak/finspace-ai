import { Card, Text, Title, Badge } from "@tremor/react";
import { SkeletonCard } from "../ui/SkeletonCard";
import { formatMoney, parseMoney } from "../../lib/money";
import { useFXExposure } from "../../hooks/useFXExposure";

export function FXCard() {
  const { data, isLoading } = useFXExposure();

  if (isLoading) return <SkeletonCard />;

  const foreignRows = (data ?? []).filter((r) => r.currency !== "TRY");
  if (foreignRows.length === 0) return null;

  return (
    <Card>
      <Title>Döviz Maruziyeti</Title>
      <div className="mt-3 space-y-2">
        {foreignRows.map((row) => {
          const net = parseMoney(row.net_exposure);
          return (
            <div key={row.currency} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Badge color="blue">{row.currency}</Badge>
                <Text className="text-sm text-gray-500">
                  Alacak {formatMoney(row.receivable, row.currency)} · Borç{" "}
                  {formatMoney(row.payable, row.currency)}
                </Text>
              </div>
              <Text
                className={`text-sm font-medium ${net >= 0 ? "text-emerald-600" : "text-red-600"}`}
              >
                Net: {formatMoney(row.net_exposure, row.currency)}
              </Text>
            </div>
          );
        })}
      </div>
    </Card>
  );
}
