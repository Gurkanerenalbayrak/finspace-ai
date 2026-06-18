import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import { Skeleton } from "../components/ui/skeleton";
import { AlertTable } from "../components/alerts/AlertTable";
import { AlertSettings } from "../components/alerts/AlertSettings";
import { useAlerts } from "../hooks/useAlerts";

const STATUS_TABS = [
  { label: "Tümü", value: undefined },
  { label: "Açık", value: "open" },
  { label: "Onaylı", value: "acknowledged" },
  { label: "Çözüldü", value: "resolved" },
] as const;

export function AlertsPage() {
  const [statusTab, setStatusTab] = useState("0");
  const selectedStatus = STATUS_TABS[Number(statusTab)]?.value;
  const { data: alerts = [], isLoading } = useAlerts(selectedStatus);

  return (
    <div className="p-8 space-y-6 max-w-[1200px]">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Uyarılar</h1>
        <p className="text-sm text-slate-500 mt-0.5">Anomali bildirimleri ve kanal ayarları</p>
      </div>

      <Tabs defaultValue="inbox">
        <TabsList>
          <TabsTrigger value="inbox">Gelen Kutusu</TabsTrigger>
          <TabsTrigger value="settings">Kanal Ayarları</TabsTrigger>
        </TabsList>

        {/* Inbox */}
        <TabsContent value="inbox">
          <Card>
            <CardContent className="pt-5">
              <Tabs value={statusTab} onValueChange={setStatusTab} className="mb-4">
                <TabsList>
                  {STATUS_TABS.map((t, i) => (
                    <TabsTrigger key={t.label} value={String(i)} className="text-xs">
                      {t.label}
                    </TabsTrigger>
                  ))}
                </TabsList>
              </Tabs>
              {isLoading ? (
                <div className="space-y-3">
                  {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-10 w-full rounded-lg" />)}
                </div>
              ) : (
                <AlertTable alerts={alerts} />
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Settings */}
        <TabsContent value="settings">
          <Card>
            <CardHeader>
              <CardTitle>Bildirim Kanalı Ayarları</CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              <AlertSettings />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
