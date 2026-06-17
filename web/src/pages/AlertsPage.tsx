import { useState } from "react";
import { Card, Tab, TabGroup, TabList, TabPanel, TabPanels, Title } from "@tremor/react";
import { AlertTable } from "../components/alerts/AlertTable";
import { AlertSettings } from "../components/alerts/AlertSettings";
import { useAlerts } from "../hooks/useAlerts";

const STATUS_TABS = [
  { label: "Tümü", value: undefined },
  { label: "Açık", value: "open" },
  { label: "Onaylı", value: "acknowledged" },
  { label: "Çözüldü", value: "resolved" },
];

export function AlertsPage() {
  const [inboxTab, setInboxTab] = useState(0);
  const selectedStatus = STATUS_TABS[inboxTab]?.value;
  const { data: alerts = [], isLoading } = useAlerts(selectedStatus);

  return (
    <div className="p-6 space-y-6">
      <Title>Uyarılar</Title>

      <TabGroup>
        <TabList>
          <Tab>Gelen Kutusu</Tab>
          <Tab>Kanal Ayarları</Tab>
        </TabList>

        <TabPanels>
          {/* Inbox */}
          <TabPanel>
            <Card className="mt-4">
              <TabGroup index={inboxTab} onIndexChange={setInboxTab}>
                <TabList variant="solid" className="mb-4">
                  {STATUS_TABS.map((t) => (
                    <Tab key={t.label}>{t.label}</Tab>
                  ))}
                </TabList>
              </TabGroup>

              {isLoading ? (
                <p className="text-sm text-gray-400">Yükleniyor…</p>
              ) : (
                <AlertTable alerts={alerts} />
              )}
            </Card>
          </TabPanel>

          {/* Settings */}
          <TabPanel>
            <Card className="mt-4">
              <Title className="mb-4">Bildirim Kanalı Ayarları</Title>
              <AlertSettings />
            </Card>
          </TabPanel>
        </TabPanels>
      </TabGroup>
    </div>
  );
}
