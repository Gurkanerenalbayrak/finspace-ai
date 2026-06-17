import { Tab, TabGroup, TabList, TabPanel, TabPanels, Title } from "@tremor/react";
import { ApprovalTable } from "../components/approvals/ApprovalTable";
import { useApprovals } from "../hooks/useApprovals";

export function ApprovalsPage() {
  const pending = useApprovals("pending");
  const all = useApprovals();

  return (
    <div className="p-6 space-y-4">
      <Title>Onay Kuyruğu</Title>
      <TabGroup>
        <TabList>
          <Tab>Bekleyen</Tab>
          <Tab>Tümü</Tab>
        </TabList>
        <TabPanels>
          <TabPanel>
            {pending.isLoading && <p className="text-sm text-gray-400">Yükleniyor…</p>}
            {pending.data && <ApprovalTable rows={pending.data} />}
          </TabPanel>
          <TabPanel>
            {all.isLoading && <p className="text-sm text-gray-400">Yükleniyor…</p>}
            {all.data && <ApprovalTable rows={all.data} />}
          </TabPanel>
        </TabPanels>
      </TabGroup>
    </div>
  );
}
