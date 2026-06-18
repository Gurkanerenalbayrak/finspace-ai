import { Clock } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "../ui/card";
import { Badge } from "../ui/badge";
import { Skeleton } from "../ui/skeleton";
import { useVarianceSummary } from "../../hooks/useVarianceSummary";

interface Props {
  currency?: string;
}

export function VarianceSummaryCard({ currency = "TRY" }: Props) {
  const { data, isLoading, isError } = useVarianceSummary(currency);

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>AI Nakit Yorumu</CardTitle>
          {data?.cached && (
            <Badge variant="secondary" className="gap-1 text-[11px]">
              <Clock className="h-3 w-3" />
              Önbellekten
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        {isLoading && (
          <div className="space-y-2">
            <Skeleton className="h-3.5 w-full" />
            <Skeleton className="h-3.5 w-5/6" />
            <Skeleton className="h-3.5 w-4/5" />
            <Skeleton className="h-3.5 w-full" />
            <Skeleton className="h-3.5 w-3/4" />
          </div>
        )}
        {isError && (
          <p className="text-sm text-red-500">AI servisi şu anda kullanılamıyor.</p>
        )}
        {data && (
          <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">
            {data.summary}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
