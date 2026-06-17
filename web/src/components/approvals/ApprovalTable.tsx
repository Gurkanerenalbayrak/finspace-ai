import { useState } from "react";
import {
  Badge,
  Button,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
  Text,
  TextInput,
} from "@tremor/react";
import type { ApprovalRequestRow } from "../../lib/apiTypes";
import { useApproveRequest, useRejectRequest } from "../../hooks/useApprovals";

const STATUS_COLOR: Record<string, "yellow" | "green" | "red"> = {
  pending: "yellow",
  approved: "green",
  rejected: "red",
};

interface Props {
  rows: ApprovalRequestRow[];
}

export function ApprovalTable({ rows }: Props) {
  const approve = useApproveRequest();
  const reject = useRejectRequest();
  const [rejectingId, setRejectingId] = useState<string | null>(null);
  const [reason, setReason] = useState("");

  function handleApprove(id: string) {
    approve.mutate(id);
  }

  function handleReject(id: string) {
    reject.mutate({ approvalId: id, reason });
    setRejectingId(null);
    setReason("");
  }

  if (rows.length === 0) {
    return <Text className="text-gray-500 py-4">Onay bekleyen talep yok.</Text>;
  }

  return (
    <Table>
      <TableHead>
        <TableRow>
          <TableHeaderCell>Aksiyon</TableHeaderCell>
          <TableHeaderCell>Varlık</TableHeaderCell>
          <TableHeaderCell>Talep Eden</TableHeaderCell>
          <TableHeaderCell>Tarih</TableHeaderCell>
          <TableHeaderCell>Durum</TableHeaderCell>
          <TableHeaderCell>İşlem</TableHeaderCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {rows.map((row) => (
          <TableRow key={row.id}>
            <TableCell>{row.action}</TableCell>
            <TableCell className="text-xs text-gray-500">
              {row.payload?.invoice_number as string ?? row.entity_id ?? "-"}
            </TableCell>
            <TableCell className="text-xs">{row.requested_by.slice(0, 8)}…</TableCell>
            <TableCell className="text-xs">
              {new Date(row.created_at).toLocaleDateString("tr-TR")}
            </TableCell>
            <TableCell>
              <Badge color={STATUS_COLOR[row.status] ?? "gray"}>{row.status}</Badge>
            </TableCell>
            <TableCell>
              {row.status === "pending" && (
                <div className="flex gap-2 items-center">
                  <Button
                    size="xs"
                    color="green"
                    loading={approve.isPending}
                    onClick={() => handleApprove(row.id)}
                  >
                    Onayla
                  </Button>
                  {rejectingId === row.id ? (
                    <div className="flex gap-1">
                      <TextInput
                        className="w-32 text-xs"
                        placeholder="Neden?"
                        value={reason}
                        onChange={(e) => setReason(e.target.value)}
                      />
                      <Button
                        size="xs"
                        color="red"
                        loading={reject.isPending}
                        onClick={() => handleReject(row.id)}
                      >
                        Reddet
                      </Button>
                    </div>
                  ) : (
                    <Button
                      size="xs"
                      variant="secondary"
                      color="red"
                      onClick={() => setRejectingId(row.id)}
                    >
                      Reddet
                    </Button>
                  )}
                </div>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
