import { useState } from "react";
import {
  Card,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
  Text,
  Title,
  Badge,
  Button,
} from "@tremor/react";
import { SkeletonChartCard } from "../ui/SkeletonCard";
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
  if (days === 0) return <Badge color="gray">Güncel</Badge>;
  if (days <= 30) return <Badge color="yellow">{days} gün</Badge>;
  if (days <= 60) return <Badge color="orange">{days} gün</Badge>;
  return <Badge color="red">{days} gün</Badge>;
}

export function ARWorklistTable({ data, isLoading, isError, onRetry }: Props) {
  const [selectedInvoiceId, setSelectedInvoiceId] = useState<string | null>(null);

  if (isLoading) return <SkeletonChartCard height="h-48" />;

  if (isError) {
    return (
      <Card>
        <Text className="text-red-500">Tahsilat listesi yüklenemedi.</Text>
        <button onClick={onRetry} className="mt-2 text-sm text-blue-600 underline">
          Tekrar dene
        </button>
      </Card>
    );
  }

  const rows = data ?? [];

  if (rows.length === 0) {
    return (
      <Card>
        <Title>Tahsilat Listesi</Title>
        <Text className="text-gray-400 mt-4 text-center">
          Açık alacak faturası yok.
        </Text>
      </Card>
    );
  }

  return (
    <>
      <Card>
        <Title>Tahsilat Listesi</Title>
        <Text className="text-gray-500 text-sm mb-4">
          Riske göre sıralı · {rows.length} açık fatura
        </Text>
        <Table>
          <TableHead>
            <TableRow>
              <TableHeaderCell>Firma</TableHeaderCell>
              <TableHeaderCell>Fatura No</TableHeaderCell>
              <TableHeaderCell>Tutar</TableHeaderCell>
              <TableHeaderCell>Vade</TableHeaderCell>
              <TableHeaderCell>Gecikme</TableHeaderCell>
              <TableHeaderCell></TableHeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((item) => (
              <TableRow key={item.invoice_id}>
                <TableCell>{item.counterparty_name}</TableCell>
                <TableCell>{item.invoice_number}</TableCell>
                <TableCell>{formatMoney(item.total_amount, item.currency)}</TableCell>
                <TableCell>{item.due_date ?? "—"}</TableCell>
                <TableCell>{overdueBadge(item.overdue_days)}</TableCell>
                <TableCell>
                  <Button
                    size="xs"
                    variant="secondary"
                    onClick={() => setSelectedInvoiceId(item.invoice_id)}
                  >
                    Hatırlatma
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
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
