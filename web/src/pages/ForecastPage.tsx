import { useForecast } from "../hooks/useForecast";
import { ForecastChart } from "../components/forecast/ForecastChart";

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function ForecastPage({ user: _user }: { user: unknown }) {
  const forecast = useForecast(13, "TRY");

  return (
    <div className="p-8 space-y-6 max-w-[1200px]">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Forecast</h1>
        <p className="text-sm text-slate-500 mt-0.5">13 haftalık nakit akışı projeksiyonu</p>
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
