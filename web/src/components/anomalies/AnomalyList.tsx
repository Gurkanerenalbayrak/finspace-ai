import {
  Badge,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
  Text,
} from "@tremor/react";
import type { AnomalyRow } from "../../lib/apiTypes";

const SEVERITY_COLOR: Record<string, "gray" | "yellow" | "red"> = {
  low: "gray",
  medium: "yellow",
  high: "red",
};

const SEVERITY_LABEL: Record<string, string> = {
  low: "Düşük",
  medium: "Orta",
  high: "Yüksek",
};

const RULE_LABEL: Record<string, string> = {
  LARGE_TRANSACTION: "Büyük İşlem",
  CATEGORY_SPEND_DEVIATION: "Kategori Sapması",
  DUPLICATE_SUSPECTED: "Şüpheli Tekrar",
  OVERDUE_COLLECTION: "Vadesi Geçmiş",
  CASH_POSITION_DROP: "Nakit Düşüşü",
};

interface Props {
  rows: AnomalyRow[];
}

export function AnomalyList({ rows }: Props) {
  if (rows.length === 0) {
    return (
      <div className="text-center py-12 text-gray-400">
        <Text>Henüz anomali tespit edilmedi.</Text>
      </div>
    );
  }

  return (
    <Table>
      <TableHead>
        <TableRow>
          <TableHeaderCell>Tarih</TableHeaderCell>
          <TableHeaderCell>Kural</TableHeaderCell>
          <TableHeaderCell>Önem</TableHeaderCell>
          <TableHeaderCell>Açıklama</TableHeaderCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {rows.map((row) => (
          <TableRow key={row.id}>
            <TableCell className="text-sm text-gray-500 whitespace-nowrap">
              {new Date(row.created_at).toLocaleDateString("tr-TR")}
            </TableCell>
            <TableCell>
              <span className="text-sm font-mono text-gray-700">
                {RULE_LABEL[row.rule_code] ?? row.rule_code}
              </span>
            </TableCell>
            <TableCell>
              <Badge color={SEVERITY_COLOR[row.severity] ?? "gray"}>
                {SEVERITY_LABEL[row.severity] ?? row.severity}
              </Badge>
            </TableCell>
            <TableCell>
              <Text className="text-sm">{row.explanation}</Text>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
