import { useState, useMemo } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  type ColumnDef,
  type SortingState,
  flexRender,
} from "@tanstack/react-table";
import { ArrowUpDown, ArrowUp, ArrowDown } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../ui/card";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";
import { formatMoney } from "../../lib/money";
import type { ARWorklistItem } from "../../lib/apiTypes";
import { ReminderModal } from "./ReminderModal";

interface Props {
  data: ARWorklistItem[] | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
}

function overdueBadge(days: number) {
  if (days <= 0) return <Badge variant="secondary">Güncel</Badge>;
  if (days <= 30) return <Badge variant="warning">{days} gün</Badge>;
  return <Badge variant="destructive">{days} gün</Badge>;
}

function riskBadge(score: string) {
  const val = parseFloat(score);
  if (val < 0.3) return <Badge variant="success">{score}</Badge>;
  if (val < 0.6) return <Badge variant="warning">{score}</Badge>;
  return <Badge variant="destructive">{score}</Badge>;
}

export function ARWorklistTable({ data, isLoading, isError, onRetry }: Props) {
  const [selectedInvoiceId, setSelectedInvoiceId] = useState<string | null>(null);
  const [sorting, setSorting] = useState<SortingState>([]);

  const columns = useMemo<ColumnDef<ARWorklistItem>[]>(() => [
    {
      accessorKey: "counterparty_name",
      header: "Firma",
      cell: ({ getValue }) => (
        <span className="font-medium text-slate-900">{getValue() as string}</span>
      ),
    },
    {
      accessorKey: "invoice_number",
      header: "Fatura No",
      cell: ({ getValue }) => (
        <span className="text-slate-500 font-mono text-xs">{getValue() as string}</span>
      ),
    },
    {
      accessorKey: "total_amount",
      header: "Tutar",
      cell: ({ row }) => formatMoney(row.original.total_amount, row.original.currency),
    },
    {
      accessorKey: "due_date",
      header: "Vade",
      cell: ({ getValue }) => (getValue() as string | null) ?? "—",
    },
    {
      accessorKey: "overdue_days",
      header: ({ column }) => (
        <button
          className="flex items-center gap-1 hover:text-slate-700 transition-colors"
          onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
        >
          Gecikme
          {column.getIsSorted() === "asc" ? (
            <ArrowUp className="h-3 w-3" />
          ) : column.getIsSorted() === "desc" ? (
            <ArrowDown className="h-3 w-3" />
          ) : (
            <ArrowUpDown className="h-3 w-3 opacity-40" />
          )}
        </button>
      ),
      cell: ({ getValue }) => overdueBadge(getValue() as number),
    },
    {
      accessorKey: "risk_score",
      header: ({ column }) => (
        <button
          className="flex items-center gap-1 hover:text-slate-700 transition-colors"
          onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
        >
          Risk
          {column.getIsSorted() === "asc" ? (
            <ArrowUp className="h-3 w-3" />
          ) : column.getIsSorted() === "desc" ? (
            <ArrowDown className="h-3 w-3" />
          ) : (
            <ArrowUpDown className="h-3 w-3 opacity-40" />
          )}
        </button>
      ),
      cell: ({ getValue }) => riskBadge(getValue() as string),
    },
    {
      id: "actions",
      header: "",
      cell: ({ row }) => (
        <Button
          size="sm"
          variant="ghost"
          className="text-xs h-7"
          onClick={() => setSelectedInvoiceId(row.original.invoice_id)}
        >
          Hatırlatma
        </Button>
      ),
    },
  ], []);

  const table = useReactTable({
    data: data ?? [],
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-4 w-36" />
          <Skeleton className="h-3 w-48 mt-1" />
        </CardHeader>
        <CardContent>
          {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-10 w-full mb-2 rounded-lg" />)}
        </CardContent>
      </Card>
    );
  }

  if (isError) {
    return (
      <Card>
        <CardContent className="pt-5">
          <p className="text-sm text-red-500 mb-2">Tahsilat listesi yüklenemedi.</p>
          <button onClick={onRetry} className="text-xs text-indigo-600 hover:underline">Tekrar dene</button>
        </CardContent>
      </Card>
    );
  }

  const rows = data ?? [];

  if (rows.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Tahsilat Listesi</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-slate-400 text-center py-8">Açık alacak faturası yok.</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle>Tahsilat Listesi</CardTitle>
          <CardDescription>Riske göre sıralı · {rows.length} açık fatura</CardDescription>
        </CardHeader>
        <CardContent className="pt-0 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              {table.getHeaderGroups().map((hg) => (
                <tr key={hg.id} className="border-b border-slate-100">
                  {hg.headers.map((header) => (
                    <th
                      key={header.id}
                      className="text-left text-xs font-medium text-slate-500 py-3 px-3 first:pl-0 last:pr-0"
                    >
                      {flexRender(header.column.columnDef.header, header.getContext())}
                    </th>
                  ))}
                </tr>
              ))}
            </thead>
            <tbody>
              {table.getRowModel().rows.map((row) => (
                <tr key={row.id} className="border-b border-slate-50 hover:bg-slate-50/50 transition-colors">
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} className="py-3 px-3 text-sm text-slate-700 first:pl-0 last:pr-0">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      {selectedInvoiceId && (
        <ReminderModal
          invoiceId={selectedInvoiceId}
          onClose={() => setSelectedInvoiceId(null)}
        />
      )}
    </>
  );
}
