import { Title, Text, Card } from "@tremor/react";
import type { AuthUser } from "../hooks/useAuth";

interface Props {
  user: AuthUser;
}

export function DashboardPage({ user }: Props) {
  return (
    <div className="p-8">
      <Title>Hoş geldiniz</Title>
      <Text className="text-gray-500 mb-6">{user.full_name} · {user.email}</Text>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <Text>Nakit Pozisyonu</Text>
          <Title className="text-2xl">—</Title>
          <Text className="text-gray-400 text-xs">Veri yüklendiğinde görünür</Text>
        </Card>
        <Card>
          <Text>Aylık Net Akış</Text>
          <Title className="text-2xl">—</Title>
          <Text className="text-gray-400 text-xs">Veri yüklendiğinde görünür</Text>
        </Card>
        <Card>
          <Text>Açık Faturalar</Text>
          <Title className="text-2xl">—</Title>
          <Text className="text-gray-400 text-xs">Veri yüklendiğinde görünür</Text>
        </Card>
      </div>

      <Card className="mt-8 text-center">
        <Text className="text-gray-500 mb-2">Henüz veri yok</Text>
        <Text className="text-sm text-gray-400">
          Banka ekstresi veya e-Fatura yükleyerek başlayın.
        </Text>
      </Card>
    </div>
  );
}
