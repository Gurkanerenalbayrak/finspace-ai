import { Button, Card, Text, Title } from "@tremor/react";
import { useARReminder } from "../../hooks/useARWorklist";

interface Props {
  invoiceId: string;
  onClose: () => void;
}

export function ReminderModal({ invoiceId, onClose }: Props) {
  const { data, isLoading, isError } = useARReminder(invoiceId);

  const handleCopy = () => {
    if (data?.reminder_text) {
      navigator.clipboard.writeText(data.reminder_text);
    }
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

        {data && (
          <>
            <pre className="bg-gray-50 rounded p-4 text-sm text-gray-700 whitespace-pre-wrap font-sans border border-gray-200">
              {data.reminder_text}
            </pre>
            <div className="flex gap-2 mt-4 justify-end">
              <Button variant="secondary" onClick={onClose}>
                Kapat
              </Button>
              <Button onClick={handleCopy}>
                Panoya Kopyala
              </Button>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
