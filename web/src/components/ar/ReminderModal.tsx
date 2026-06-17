import { useState } from "react";
import { Button, Card, Text, Title } from "@tremor/react";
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
    }
  };

  const handleSend = () => {
    sendReminder.mutate(invoiceId, {
      onSuccess: () => setSent(true),
    });
  };

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
      <Card className="w-full max-w-lg mx-4">
        <div className="flex items-center justify-between mb-4">
          <Title>Hatırlatma Taslağı</Title>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl">
            ✕
          </button>
        </div>

        {isLoading && <Text className="text-gray-400">Yükleniyor...</Text>}
        {isError && <Text className="text-red-500">Taslak oluşturulamadı.</Text>}

        {sent && (
          <Text className="text-green-600 font-medium">
            Hatırlatma onay kuyruğuna gönderildi.
          </Text>
        )}

        {data && !sent && (
          <>
            <pre className="bg-gray-50 rounded p-4 text-sm text-gray-700 whitespace-pre-wrap font-sans border border-gray-200">
              {data.reminder_text}
            </pre>
            <div className="flex gap-2 mt-4 justify-end">
              <Button variant="secondary" onClick={onClose}>
                Kapat
              </Button>
              <Button variant="secondary" onClick={handleCopy}>
                Panoya Kopyala
              </Button>
              <Button loading={sendReminder.isPending} onClick={handleSend}>
                Hatırlatma Gönder
              </Button>
            </div>
          </>
        )}

        {sent && (
          <div className="flex justify-end mt-4">
            <Button onClick={onClose}>Kapat</Button>
          </div>
        )}
      </Card>
    </div>
  );
}
