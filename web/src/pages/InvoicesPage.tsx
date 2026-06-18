import { useState } from "react";
import { Link } from "react-router-dom";
import { Upload } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Skeleton } from "../components/ui/skeleton";
import { useInvoices } from "../hooks/useInvoices";
import { formatMoney } from "../lib/money";
import type { InvoiceDirection, InvoiceStatus } from "../lib/apiTypes";

const STATUS_VARIANT: Record<InvoiceStatus, "warning" | "success" | "secondary" | "destructive"> = {
  OPEN: "warning",
  PAID: "success",
  CANCELLED: "secondary",
  DISPUTED: "destructive",
};

const STATUS_LABEL: Record<InvoiceStatus, string> = {
  OPEN: "Açık",
  PAID: "Ödendi",
  CANCELLED: "İptal",
  DISPUTED: "İtiraz",
};

export function InvoicesPage() {
  const [direction, setDirection] = useState<InvoiceDirection | undefined>(undefined);
  const [cursor, setCursor] = useState<string | undefined>(undefined);

  const { data, isLoading, isError } = useInvoices({ direction, cursor, limit: 50 });

  const rows = data?.items ?? [];

  const handleTab = (v: string) => {
    setDirection(v === "all" ? undefined : (v as InvoiceDirection));
    setCursor(undefined);
  };

  return (
    <div className="px-8 py-7 max-w-[1200px] space-y-5">
      <Tabs defaultValue="all" onValueChange={handleTab}>
        <TabsList>
          <TabsTrigger value="all">Tümü</TabsTrigger>
          <TabsTrigger value="SALES">Satış</TabsTrigger>
          <TabsTrigger value="PURCHASE">Alış</TabsTrigger>
        </TabsList>
      </Tabs>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Faturalar</CardTitle>
              {!isLoading && (
                <CardDescription>
                  {rows.length} fatura{data?.has_next ? " (devamı var)" : ""}
                </CardDescription>
              )}
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          {isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-12 w-full rounded-lg" />
              ))}
            </div>
          ) : isError ? (
            <p className="text-sm text-red-500 text-center py-8">Veriler yüklenemedi.</p>
          ) : rows.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <Upload className="h-10 w-10 text-indigo-300 mb-4" />
              <p className="text-sm font-medium text-slate-700 mb-1">Henüz fatura yok</p>
              <p className="text-xs text-slate-400 mb-4">e-Fatura XML/ZIP yükleyerek faturalarınızı görüntüleyin</p>
              <Link
                to="/import"
                className="inline-flex items-center gap-2 h-8 px-3 text-xs border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 rounded-lg transition-colors shadow-sm font-medium"
              >
                e-Fatura Yükle
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-100">
                    {["Fatura No", "Karşı Taraf", "Yön", "Tutar", "KDV", "Durum", "Vade"].map((h, i) => (
                      <th
                        key={h}
                        className={`text-xs font-medium text-slate-500 py-3 px-3 first:pl-0 last:pr-0 ${i >= 3 ? "text-right" : "text-left"}`}
                      >
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((inv) => (
                    <tr key={inv.id} className="border-b border-slate-50 hover:bg-slate-50/50 transition-colors">
                      <td className="py-3 px-3 first:pl-0 font-mono text-xs text-slate-600">
                        {inv.invoice_number}
                      </td>
                      <td className="py-3 px-3 font-medium text-slate-800 max-w-[160px] truncate">
                        —
                      </td>
                      <td className="py-3 px-3">
                        <Badge variant={inv.direction === "SALES" ? "default" : "secondary"} className="text-[11px]">
                          {inv.direction === "SALES" ? "Satış" : "Alış"}
                        </Badge>
                      </td>
                      <td className="py-3 px-3 text-right font-semibold font-mono text-slate-900">
                        {formatMoney(inv.total_amount, inv.currency)}
                      </td>
                      <td className="py-3 px-3 text-right text-slate-500 font-mono text-xs">
                        {formatMoney(inv.tax_amount, inv.currency)}
                      </td>
                      <td className="py-3 px-3 text-right">
                        <Badge variant={STATUS_VARIANT[inv.status]} className="text-[11px]">
                          {STATUS_LABEL[inv.status]}
                        </Badge>
                      </td>
                      <td className="py-3 px-3 last:pr-0 text-right text-xs text-slate-400">
                        {inv.due_date
                          ? new Date(inv.due_date).toLocaleDateString("tr-TR")
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {data?.has_next && data.next_cursor && (
                <div className="flex justify-center pt-4">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => setCursor(data.next_cursor ?? undefined)}
                  >
                    Daha fazla yükle
                  </Button>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
