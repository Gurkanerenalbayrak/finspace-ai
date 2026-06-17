import { useState } from "react";
import { Card, LineChart, Tab, TabGroup, TabList, Text, Title } from "@tremor/react";
import { SkeletonChartCard } from "../ui/SkeletonCard";
import { formatMoney, parseMoney } from "../../lib/money";
import type { ForecastWeek } from "../../lib/apiTypes";

type Scenario = "base" | "optimistic" | "pessimistic";

interface Props {
  data: ForecastWeek[] | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
}

const SCENARIO_LABELS: Record<Scenario, string> = {
  base: "Baz",
  optimistic: "İyimser",
  pessimistic: "Kötümser",
};

const CLOSING_KEY: Record<Scenario, keyof ForecastWeek> = {
  base: "base_closing",
  optimistic: "optimistic_closing",
  pessimistic: "pessimistic_closing",
};

const SCENARIO_COLOR: Record<Scenario, string> = {
  base: "blue",
  optimistic: "emerald",
  pessimistic: "rose",
};

export function ForecastChart({ data, isLoading, isError, onRetry }: Props) {
  const [scenario, setScenario] = useState<Scenario>("base");
  const [threshold, setThreshold] = useState("");

  if (isLoading) return <SkeletonChartCard height="h-72" />;

  if (isError) {
    return (
      <Card>
        <Text className="text-red-500">Forecast verisi yüklenemedi.</Text>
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
        <Title>13 Haftalık Nakit Projeksiyonu</Title>
        <Text className="text-gray-400 mt-4 text-center">Veri yok.</Text>
      </Card>
    );
  }

  const currency = rows[0].currency;
  const closingKey = CLOSING_KEY[scenario];
  const thresholdNum = parseFloat(threshold) || null;

  const chartData = rows.map((r) => ({
    Hafta: r.week_start,
    "Nakit (Projeksiyon)": parseMoney(r[closingKey] as string),
    "Planlı Net": parseMoney(r.planned_net),
    ...(thresholdNum !== null ? { Eşik: thresholdNum } : {}),
  }));

  const belowThreshold =
    thresholdNum !== null &&
    rows.some((r) => parseMoney(r[closingKey] as string) < thresholdNum);

  return (
    <Card>
      <div className="flex items-center justify-between mb-4">
        <Title>13 Haftalık Nakit Projeksiyonu</Title>
        <TabGroup
          index={["base", "optimistic", "pessimistic"].indexOf(scenario)}
          onIndexChange={(i) =>
            setScenario(["base", "optimistic", "pessimistic"][i] as Scenario)
          }
        >
          <TabList variant="solid" className="text-xs">
            {(["base", "optimistic", "pessimistic"] as Scenario[]).map((s) => (
              <Tab key={s}>{SCENARIO_LABELS[s]}</Tab>
            ))}
          </TabList>
        </TabGroup>
      </div>

      <div className="flex items-center gap-2 mb-4">
        <Text className="text-sm text-gray-500 whitespace-nowrap">Uyarı eşiği:</Text>
        <input
          type="number"
          placeholder="örn. 50000"
          value={threshold}
          onChange={(e) => setThreshold(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1 text-sm w-36"
        />
        {belowThreshold && (
          <Text className="text-red-500 text-sm font-medium">
            ⚠ Nakit eşiğin altına düşüyor!
          </Text>
        )}
      </div>

      <LineChart
        className="h-64"
        data={chartData}
        index="Hafta"
        categories={[
          "Nakit (Projeksiyon)",
          "Planlı Net",
          ...(thresholdNum !== null ? ["Eşik"] : []),
        ]}
        colors={[SCENARIO_COLOR[scenario], "amber", "red"]}
        valueFormatter={(v: number) => formatMoney(v, currency)}
        showLegend
        showGridLines
      />
    </Card>
  );
}
