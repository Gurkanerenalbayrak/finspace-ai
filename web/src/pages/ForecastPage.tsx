import { useForecast } from "../hooks/useForecast";
import { ForecastChart } from "../components/forecast/ForecastChart";

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function ForecastPage({ user: _user }: { user: unknown }) {
  const forecast = useForecast(13, "TRY");

  return (
    <div className="px-8 py-7 space-y-5 max-w-[1200px]">
      <ForecastChart
        data={forecast.data}
        isLoading={forecast.isLoading}
        isError={forecast.isError}
        onRetry={forecast.refetch}
      />
    </div>
  );
}
