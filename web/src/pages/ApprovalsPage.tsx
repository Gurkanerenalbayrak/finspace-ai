import { Card, CardContent } from "../components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import { Skeleton } from "../components/ui/skeleton";
import { ApprovalTable } from "../components/approvals/ApprovalTable";
import { useApprovals } from "../hooks/useApprovals";

export function ApprovalsPage() {
  const pending = useApprovals("pending");
  const all = useApprovals();

  return (
    <div className="p-8 space-y-6 max-w-[1200px]">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Onay Kuyruğu</h1>
        <p className="text-sm text-slate-500 mt-0.5">İnsan onayı gerektiren işlemler</p>
      </div>

      <Tabs defaultValue="pending">
        <TabsList>
          <TabsTrigger value="pending">Bekleyen</TabsTrigger>
          <TabsTrigger value="all">Tümü</TabsTrigger>
        </TabsList>

        <TabsContent value="pending">
          <Card>
            <CardContent className="pt-5">
              {pending.isLoading ? (
                <div className="space-y-3">
                  {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-10 w-full rounded-lg" />)}
                </div>
              ) : (
                <ApprovalTable rows={pending.data ?? []} />
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="all">
          <Card>
            <CardContent className="pt-5">
              {all.isLoading ? (
                <div className="space-y-3">
                  {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-10 w-full rounded-lg" />)}
                </div>
              ) : (
                <ApprovalTable rows={all.data ?? []} />
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
