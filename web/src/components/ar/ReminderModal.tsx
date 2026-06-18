import { useState } from "react";
import { Copy, Send, Loader2, CheckCircle } from "lucide-react";
import { toast } from "sonner";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "../ui/dialog";
import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";
import { useARReminder, useSendReminder } from "../../hooks/useARWorklist";

interface Props {
  invoiceId: string;
  onClose: () => void;
}

export function ReminderModal({ invoiceId, onClose }: Props) {
  const { data, isLoading, isError } = useARReminder(invoiceId);
  const sendReminder = useSendReminder();
  const [sent, setSent] = useState(false);

  const handleCopy = () => {
    if (data?.reminder_text) {
      navigator.clipboard.writeText(data.reminder_text);
      toast.success("Panoya kopyalandı");
    }
  };

  const handleSend = () => {
    sendReminder.mutate(invoiceId, {
      onSuccess: () => {
        setSent(true);
        toast.success("Hatırlatma gönderildi");
      },
      onError: () => toast.error("Gönderim başarısız"),
    });
  };

  return (
    <Dialog open onOpenChange={(open) => { if (!open) onClose(); }}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Hatırlatma Taslağı</DialogTitle>
          <DialogDescription>AI tarafından oluşturulan hatırlatma metni</DialogDescription>
        </DialogHeader>

        {isLoading && (
          <div className="space-y-2">
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-4 w-5/6" />
          </div>
        )}

        {isError && (
          <p className="text-sm text-red-500">Taslak oluşturulamadı.</p>
        )}

        {sent && (
          <div className="flex items-center gap-2 text-emerald-600 bg-emerald-50 rounded-lg p-3">
            <CheckCircle className="h-4 w-4" />
            <span className="text-sm font-medium">Hatırlatma onay kuyruğuna gönderildi.</span>
          </div>
        )}

        {data && !sent && (
          <pre className="bg-slate-50 border border-slate-200 rounded-lg p-4 text-sm text-slate-700 whitespace-pre-wrap font-sans leading-relaxed">
            {data.reminder_text}
          </pre>
        )}

        <div className="flex gap-2 justify-end mt-2">
          <Button variant="secondary" size="sm" onClick={onClose}>
            Kapat
          </Button>
          {data && !sent && (
            <>
              <Button variant="outline" size="sm" onClick={handleCopy} className="gap-1.5">
                <Copy className="h-3.5 w-3.5" />
                Kopyala
              </Button>
              <Button size="sm" onClick={handleSend} disabled={sendReminder.isPending} className="gap-1.5">
                {sendReminder.isPending ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Send className="h-3.5 w-3.5" />
                )}
                Gönder
              </Button>
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
