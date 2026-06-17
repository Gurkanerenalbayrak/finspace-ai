import { Card, Text, Title } from "@tremor/react";
import { useVarianceSummary } from "../../hooks/useVarianceSummary";

interface Props {
  currency?: string;
}

export function VarianceSummaryCard({ currency = "TRY" }: Props) {
  const { data, isLoading, isError } = useVarianceSummary(currency);

  return (
    <Card>
      <Title>AI Nakit Akışı Yorumu</Title>
      {isLoading && (
        <Text className="text-gray-400 animate-pulse mt-2">Analiz hazırlanıyor…</Text>
      )}
      {isError && (
        <Text className="text-red-500 mt-2">
          AI servisi şu anda kullanılamıyor.
        </Text>
      )}
      {data && (
        <>
          <Text className="mt-3 text-gray-700 leading-relaxed whitespace-pre-wrap">
            {data.summary}
          </Text>
          {data.cached && (
            <Text className="text-xs text-gray-400 mt-2">Önbellekten — son 1 saat içinde oluşturuldu.</Text>
          )}
        </>
      )}
    </Card>
  );
}
