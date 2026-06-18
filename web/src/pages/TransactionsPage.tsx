import { useState } from "react";
import { Link } from "react-router-dom";
import { Upload, ArrowUpRight, ArrowDownRight } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Skeleton } from "../components/ui/skeleton";
import { useTransactions } from "../hooks/useTransactions";
import { formatMoney, thirtyDaysAgo, today } from "../lib/money";
import { parseMoney } from "../lib/money";

export function TransactionsPage() {
  const [dateFrom, setDateFrom] = useState(thirtyDaysAgo);
  const [dateTo, setDateTo] = useState(today);
  const [cursor, setCursor] = useState<string | undefined>(undefined);

  const { data, isLoading, isError } = useTransactions({
    dateFrom,
    dateTo,
    cursor,
    limit: 50,
  });

  const rows = data?.items ?? [];

  return (
    <div className="px-8 py-7 max-w-[1200px] space-y-5">
      {/* Filters */}
      <div className="flex items-center gap-3 flex-wrap">
        <div className="flex items-center gap-2">
          <span className="text-sm text-slate-500 font-medium">Dönem:</span>
          <Input
            type="date"
            value={dateFrom}
            max={dateTo}
            onChange={(e) => { setDateFrom(e.target.value); setCursor(undefined); }}
            className="w-40"
          />
          <span className="text-slate-300">—</span>
          <Input
            type="date"
            value={dateTo}
            min={dateFrom}
            onChange={(e) => { setDateTo(e.target.value); setCursor(undefined); }}
            className="w-40"
          />
        </div>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>İşlem Geçmişi</CardTitle>
              {!isLoading && (
                <CardDescription>
                  {rows.length} işlem{data?.has_next ? " (devamı var)" : ""}
                </CardDescription>
              )}
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          {isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 8 }).map((_, i) => (
                <Skeleton key={i} className="h-12 w-full rounded-lg" />
              ))}
            </div>
          ) : isError ? (
            <p className="text-sm text-red-500 text-center py-8">Veriler yüklenemedi.</p>
          ) : rows.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <Upload className="h-10 w-10 text-indigo-300 mb-4" />
              <p className="text-sm font-medium text-slate-700 mb-1">Henüz işlem yok</p>
              <p className="text-xs text-slate-400 mb-4">Banka ekstresi yükleyerek işlem geçmişini görüntüleyin</p>
              <Link
                to="/import"
                className="inline-flex items-center gap-2 h-8 px-3 text-xs border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 rounded-lg transition-colors shadow-sm font-medium"
              >
                Veri Yükle
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-100">
                    {["Tarih", "Açıklama", "Kategori", "Tutar"].map((h) => (
                      <th key={h} className="text-left text-xs font-medium text-slate-500 py-3 px-3 first:pl-0 last:pr-0 last:text-right">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => {
                    const amount = parseMoney(row.amount);
                    const isPositive = amount >= 0;
                    return (
                      <tr key={row.id} className="border-b border-slate-50 hover:bg-slate-50/50 transition-colors">
                        <td className="py-3 px-3 first:pl-0 text-xs text-slate-400 whitespace-nowrap">
                          {new Date(row.value_date).toLocaleDateString("tr-TR")}
                        </td>
                        <td className="py-3 px-3 text-slate-700 max-w-xs truncate">
                          {row.description || "—"}
                        </td>
                        <td className="py-3 px-3">
                          {row.category ? (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-slate-100 text-slate-600">
                              {row.category}
                            </span>
                          ) : (
                            <span className="text-slate-300 text-xs">—</span>
                          )}
                        </td>
                        <td className="py-3 px-3 last:pr-0 text-right font-semibold font-mono">
                          <div className="flex items-center justify-end gap-1">
                            {isPositive ? (
                              <ArrowUpRight className="h-3.5 w-3.5 text-emerald-500" />
                            ) : (
                              <ArrowDownRight className="h-3.5 w-3.5 text-red-500" />
                            )}
                            <span style={{ color: isPositive ? "#059669" : "#dc2626" }}>
                              {formatMoney(Math.abs(amount), row.currency)}
                            </span>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>

              {data?.has_next && data.next_cursor && (
                <div className="flex justify-center pt-4">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => setCursor(data.next_cursor ?? undefined)}
                  >
                    Daha fazla yükle
                  </Button>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
