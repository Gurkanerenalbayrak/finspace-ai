import { useState } from "react";
import { Card, CardContent } from "../components/ui/card";
import { Tabs, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Skeleton } from "../components/ui/skeleton";
import { AnomalyList } from "../components/anomalies/AnomalyList";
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
    <div className="p-8 space-y-6 max-w-[1200px]">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Anomali Tespiti</h1>
        <p className="text-sm text-slate-500 mt-0.5">Otomatik tespit edilen finansal anomaliler</p>
      </div>

      <Tabs value={String(tabIdx)} onValueChange={(v) => setTabIdx(Number(v))}>
        <TabsList>
          {TABS.map((t, i) => (
            <TabsTrigger key={t.label} value={String(i)}>
              {t.label}
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>

      <Card>
        <CardContent className="pt-5">
          {isLoading ? (
            <div className="space-y-3">
              {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-10 w-full rounded-lg" />)}
            </div>
          ) : isError ? (
            <p className="text-sm text-red-500 text-center py-4">Veriler yüklenemedi.</p>
          ) : (
            <AnomalyList rows={data ?? []} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
