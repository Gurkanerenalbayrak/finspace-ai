import { useState } from "react";
import { Card, Tab, TabGroup, TabList, Title } from "@tremor/react";
import { AnomalyList } from "../components/anomalies/AnomalyList";
import { SkeletonCard } from "../components/ui/SkeletonCard";
import { useAnomalies } from "../hooks/useAnomalies";

const TABS = [
  { label: "Tümü", value: undefined },
  { label: "Yüksek", value: "high" },
  { label: "Orta", value: "medium" },
  { label: "Düşük", value: "low" },
] as const;

export function AnomaliesPage() {
  const [tabIdx, setTabIdx] = useState(0);
  const severity = TABS[tabIdx].value;
  const { data, isLoading, isError } = useAnomalies(severity);

  return (
    <div className="p-8 space-y-6">
      <Title>Anomali Tespiti</Title>

      <TabGroup index={tabIdx} onIndexChange={setTabIdx}>
        <TabList>
          {TABS.map((t) => (
            <Tab key={t.label}>{t.label}</Tab>
          ))}
        </TabList>
      </TabGroup>

      <Card>
        {isLoading ? (
          <SkeletonCard />
        ) : isError ? (
          <p className="text-red-500 text-sm">Veriler yüklenemedi.</p>
        ) : (
          <AnomalyList rows={data ?? []} />
        )}
      </Card>
    </div>
  );
}
