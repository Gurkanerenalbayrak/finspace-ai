import { Badge } from "../ui/badge";
import type { AnomalyRow } from "../../lib/apiTypes";

type BadgeVariant = "secondary" | "warning" | "destructive";

const SEVERITY_VARIANT: Record<string, BadgeVariant> = {
  low: "secondary",
  medium: "warning",
  high: "destructive",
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
      <div className="text-center py-12">
        <p className="text-sm text-slate-400">Henüz anomali tespit edilmedi.</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-100">
            {["Tarih", "Kural", "Önem", "Açıklama"].map((h) => (
              <th key={h} className="text-left text-xs font-medium text-slate-500 py-3 px-3 first:pl-0">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-b border-slate-50 hover:bg-slate-50/50 transition-colors">
              <td className="py-3 px-3 first:pl-0 text-xs text-slate-400 whitespace-nowrap">
                {new Date(row.created_at).toLocaleDateString("tr-TR")}
              </td>
              <td className="py-3 px-3 font-mono text-xs text-slate-600">
                {RULE_LABEL[row.rule_code] ?? row.rule_code}
              </td>
              <td className="py-3 px-3">
                <Badge variant={SEVERITY_VARIANT[row.severity] ?? "secondary"}>
                  {SEVERITY_LABEL[row.severity] ?? row.severity}
                </Badge>
              </td>
              <td className="py-3 px-3 text-slate-700 max-w-xs">
                {row.explanation}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
