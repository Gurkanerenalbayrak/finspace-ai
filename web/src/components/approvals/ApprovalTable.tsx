import { useState } from "react";
import { CheckCircle, XCircle, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import { Textarea } from "../ui/textarea";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "../ui/dialog";
import type { ApprovalRequestRow } from "../../lib/apiTypes";
import { useApproveRequest, useRejectRequest } from "../../hooks/useApprovals";

type BadgeVariant = "warning" | "success" | "destructive" | "secondary";

const STATUS_VARIANT: Record<string, BadgeVariant> = {
  pending: "warning",
  approved: "success",
  rejected: "destructive",
};

const STATUS_LABEL: Record<string, string> = {
  pending: "Bekliyor",
  approved: "Onaylandı",
  rejected: "Reddedildi",
};

interface Props {
  rows: ApprovalRequestRow[];
}

export function ApprovalTable({ rows }: Props) {
  const approve = useApproveRequest();
  const reject = useRejectRequest();
  const [rejectingId, setRejectingId] = useState<string | null>(null);
  const [reason, setReason] = useState("");

  const handleApprove = (id: string) => {
    approve.mutate(id, {
      onSuccess: () => toast.success("Talep onaylandı"),
      onError: () => toast.error("İşlem başarısız"),
    });
  };

  const handleReject = () => {
    if (!rejectingId) return;
    reject.mutate({ approvalId: rejectingId, reason }, {
      onSuccess: () => {
        toast.success("Talep reddedildi");
        setRejectingId(null);
        setReason("");
      },
      onError: () => toast.error("İşlem başarısız"),
    });
  };

  if (rows.length === 0) {
    return <p className="text-sm text-slate-400 py-8 text-center">Onay bekleyen talep yok.</p>;
  }

  return (
    <>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-100">
              {["Aksiyon", "Varlık", "Talep Eden", "Tarih", "Durum", ""].map((h, i) => (
                <th key={i} className="text-left text-xs font-medium text-slate-500 py-3 px-3 first:pl-0">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-b border-slate-50 hover:bg-slate-50/50 transition-colors">
                <td className="py-3 px-3 first:pl-0 font-medium text-slate-700">{row.action}</td>
                <td className="py-3 px-3 text-xs text-slate-400 font-mono">
                  {(row.payload?.invoice_number as string) ?? row.entity_id ?? "—"}
                </td>
                <td className="py-3 px-3 text-xs text-slate-500">
                  {row.requested_by.slice(0, 8)}…
                </td>
                <td className="py-3 px-3 text-xs text-slate-400 whitespace-nowrap">
                  {new Date(row.created_at).toLocaleDateString("tr-TR")}
                </td>
                <td className="py-3 px-3">
                  <Badge variant={STATUS_VARIANT[row.status] ?? "secondary"}>
                    {STATUS_LABEL[row.status] ?? row.status}
                  </Badge>
                </td>
                <td className="py-3 px-3 last:pr-0">
                  {row.status === "pending" && (
                    <div className="flex items-center gap-1.5">
                      <Button
                        size="sm"
                        variant="ghost"
                        className="h-7 text-xs text-emerald-600 hover:text-emerald-700 hover:bg-emerald-50 gap-1"
                        disabled={approve.isPending}
                        onClick={() => handleApprove(row.id)}
                      >
                        {approve.isPending ? <Loader2 className="h-3 w-3 animate-spin" /> : <CheckCircle className="h-3.5 w-3.5" />}
                        Onayla
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        className="h-7 text-xs text-red-500 hover:text-red-600 hover:bg-red-50 gap-1"
                        onClick={() => { setRejectingId(row.id); setReason(""); }}
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Reddet
                      </Button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Reject Dialog */}
      <Dialog open={!!rejectingId} onOpenChange={(open) => { if (!open) setRejectingId(null); }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Talebi Reddet</DialogTitle>
            <DialogDescription>Red sebebini belirtin (opsiyonel)</DialogDescription>
          </DialogHeader>
          <Textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Red sebebi..."
            className="min-h-[100px] mt-2"
          />
          <div className="flex gap-2 justify-end mt-2">
            <Button variant="secondary" size="sm" onClick={() => setRejectingId(null)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              size="sm"
              disabled={reject.isPending}
              onClick={handleReject}
              className="gap-1.5"
            >
              {reject.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Reddet
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}
