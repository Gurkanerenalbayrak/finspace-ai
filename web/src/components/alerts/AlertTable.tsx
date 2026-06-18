import { Loader2 } from "lucide-react";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import type { AlertRow } from "../../lib/apiTypes";
import { useAcknowledgeAlert, useResolveAlert } from "../../hooks/useAlerts";
import { toast } from "sonner";

type BadgeVariant = "default" | "secondary" | "warning" | "success" | "destructive";

const SEVERITY_VARIANT: Record<string, BadgeVariant> = {
  low: "secondary",
  medium: "warning",
  high: "destructive",
};

const STATUS_VARIANT: Record<string, BadgeVariant> = {
  open: "default",
  acknowledged: "warning",
  resolved: "success",
};

const RULE_LABEL: Record<string, string> = {
  LARGE_TRANSACTION: "Büyük İşlem",
  CATEGORY_SPEND_DEVIATION: "Kategori Sapması",
  DUPLICATE_SUSPECTED: "Şüpheli Tekrar",
  OVERDUE_COLLECTION: "Gecikmiş Tahsilat",
  CASH_POSITION_DROP: "Nakit Düşüşü",
};

const STATUS_LABEL: Record<string, string> = {
  open: "Açık",
  acknowledged: "Okundu",
  resolved: "Çözüldü",
};

const SEVERITY_LABEL: Record<string, string> = {
  low: "Düşük",
  medium: "Orta",
  high: "Yüksek",
};

interface Props {
  alerts: AlertRow[];
}

export function AlertTable({ alerts }: Props) {
  const ack = useAcknowledgeAlert();
  const resolve = useResolveAlert();

  if (alerts.length === 0) {
    return (
      <p className="text-sm text-slate-400 py-8 text-center">Henüz uyarı yok.</p>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-100">
            {["Tarih", "Kanal", "Kural", "Önem", "Açıklama", "Durum", ""].map((h, i) => (
              <th key={i} className="text-left text-xs font-medium text-slate-500 py-3 px-3 first:pl-0">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {alerts.map((alert) => (
            <tr key={alert.id} className="border-b border-slate-50 hover:bg-slate-50/50 transition-colors">
              <td className="py-3 px-3 first:pl-0 text-xs text-slate-400 whitespace-nowrap">
                {new Date(alert.created_at).toLocaleString("tr-TR")}
              </td>
              <td className="py-3 px-3">
                <Badge variant="secondary" className="font-mono text-[11px]">{alert.channel}</Badge>
              </td>
              <td className="py-3 px-3 text-xs font-medium text-slate-600">
                {RULE_LABEL[alert.anomaly.rule_code] ?? alert.anomaly.rule_code}
              </td>
              <td className="py-3 px-3">
                <Badge variant={SEVERITY_VARIANT[alert.anomaly.severity] ?? "secondary"}>
                  {SEVERITY_LABEL[alert.anomaly.severity] ?? alert.anomaly.severity}
                </Badge>
              </td>
              <td className="py-3 px-3 text-xs text-slate-600 max-w-xs truncate">
                {alert.anomaly.explanation}
              </td>
              <td className="py-3 px-3">
                <Badge variant={STATUS_VARIANT[alert.status] ?? "secondary"}>
                  {STATUS_LABEL[alert.status] ?? alert.status}
                </Badge>
              </td>
              <td className="py-3 px-3 last:pr-0">
                <div className="flex gap-1.5">
                  {alert.status === "open" && (
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 text-xs"
                      disabled={ack.isPending}
                      onClick={() => ack.mutate(alert.id, {
                        onSuccess: () => toast.success("Uyarı okundu olarak işaretlendi"),
                      })}
                    >
                      {ack.isPending && <Loader2 className="h-3 w-3 animate-spin mr-1" />}
                      Onayla
                    </Button>
                  )}
                  {(alert.status === "open" || alert.status === "acknowledged") && (
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 text-xs text-emerald-600 hover:text-emerald-700 hover:bg-emerald-50"
                      disabled={resolve.isPending}
                      onClick={() => resolve.mutate(alert.id, {
                        onSuccess: () => toast.success("Uyarı çözüldü"),
                      })}
                    >
                      {resolve.isPending && <Loader2 className="h-3 w-3 animate-spin mr-1" />}
                      Çöz
                    </Button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
