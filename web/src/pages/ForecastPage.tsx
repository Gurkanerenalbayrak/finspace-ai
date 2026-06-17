import { Title, Text } from "@tremor/react";
import type { AuthUser } from "../hooks/useAuth";
import { useForecast } from "../hooks/useForecast";
import { ForecastChart } from "../components/forecast/ForecastChart";

interface Props {
  user: AuthUser;
}

export function ForecastPage({ user }: Props) {
  const forecast = useForecast(13, "TRY");

  return (
    <div className="p-8 space-y-6">
      <div>
        <Title>13 Haftalık Forecast</Title>
        <Text className="text-gray-500">{user.full_name} · {user.email}</Text>
      </div>

      <ForecastChart
        data={forecast.data}
        isLoading={forecast.isLoading}
        isError={forecast.isError}
        onRetry={forecast.refetch}
      />
    </div>
  );
}
