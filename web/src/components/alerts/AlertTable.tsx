import { Badge, Button, Table, TableBody, TableCell, TableHead, TableHeaderCell, TableRow } from "@tremor/react";
import type { AlertRow } from "../../lib/apiTypes";
import { useAcknowledgeAlert, useResolveAlert } from "../../hooks/useAlerts";

const SEVERITY_COLOR: Record<string, "gray" | "yellow" | "red"> = {
  low: "gray",
  medium: "yellow",
  high: "red",
};

const STATUS_COLOR: Record<string, "yellow" | "blue" | "green"> = {
  open: "yellow",
  acknowledged: "blue",
  resolved: "green",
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
  acknowledged: "Onaylandı",
  resolved: "Çözüldü",
};

interface Props {
  alerts: AlertRow[];
}

export function AlertTable({ alerts }: Props) {
  const ack = useAcknowledgeAlert();
  const resolve = useResolveAlert();

  if (alerts.length === 0) {
    return (
      <p className="text-sm text-gray-400 py-8 text-center">Henüz uyarı yok.</p>
    );
  }

  return (
    <Table>
      <TableHead>
        <TableRow>
          <TableHeaderCell>Tarih</TableHeaderCell>
          <TableHeaderCell>Kanal</TableHeaderCell>
          <TableHeaderCell>Kural</TableHeaderCell>
          <TableHeaderCell>Önem</TableHeaderCell>
          <TableHeaderCell>Açıklama</TableHeaderCell>
          <TableHeaderCell>Durum</TableHeaderCell>
          <TableHeaderCell>Aksiyonlar</TableHeaderCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {alerts.map((alert) => (
          <TableRow key={alert.id}>
            <TableCell className="text-xs text-gray-500 whitespace-nowrap">
              {new Date(alert.created_at).toLocaleString("tr-TR")}
            </TableCell>
            <TableCell>
              <Badge color="gray">{alert.channel}</Badge>
            </TableCell>
            <TableCell className="text-xs font-medium">
              {RULE_LABEL[alert.anomaly.rule_code] ?? alert.anomaly.rule_code}
            </TableCell>
            <TableCell>
              <Badge color={SEVERITY_COLOR[alert.anomaly.severity] ?? "gray"}>
                {alert.anomaly.severity}
              </Badge>
            </TableCell>
            <TableCell className="text-xs max-w-xs truncate">
              {alert.anomaly.explanation}
            </TableCell>
            <TableCell>
              <Badge color={STATUS_COLOR[alert.status] ?? "gray"}>
                {STATUS_LABEL[alert.status] ?? alert.status}
              </Badge>
            </TableCell>
            <TableCell>
              <div className="flex gap-2">
                {alert.status === "open" && (
                  <Button
                    size="xs"
                    variant="secondary"
                    loading={ack.isPending}
                    onClick={() => ack.mutate(alert.id)}
                  >
                    Onayla
                  </Button>
                )}
                {(alert.status === "open" || alert.status === "acknowledged") && (
                  <Button
                    size="xs"
                    variant="secondary"
                    color="green"
                    loading={resolve.isPending}
                    onClick={() => resolve.mutate(alert.id)}
                  >
                    Çöz
                  </Button>
                )}
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
