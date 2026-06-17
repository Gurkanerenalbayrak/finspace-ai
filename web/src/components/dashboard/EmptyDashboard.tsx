import { Card, Title, Text, Button } from "@tremor/react";

export function EmptyDashboard() {
  return (
    <Card className="mt-8">
      <div className="flex flex-col items-center justify-center py-16 gap-4 text-center">
        <div className="text-4xl">📊</div>
        <Title>Henüz veri yok</Title>
        <Text className="text-gray-500 max-w-sm">
          Nakit akışı analizini görmek için banka ekstresi veya e-Fatura
          yükleyin.
        </Text>
        <Button
          size="lg"
          className="mt-2"
          disabled
          tooltip="Veri yükleme ekranı yakında"
        >
          Veri İçe Aktar
        </Button>
      </div>
    </Card>
  );
}
