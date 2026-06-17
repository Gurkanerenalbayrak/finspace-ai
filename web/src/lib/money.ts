export function formatMoney(value: string | number, currency = "TRY"): string {
  return new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
  }).format(Number(value));
}

export function parseMoney(s: string | null | undefined): number {
  if (!s) return 0;
  return parseFloat(s) || 0;
}

export function toISO(date: Date): string {
  return date.toISOString().split("T")[0];
}

export function thirtyDaysAgo(): string {
  const d = new Date();
  d.setDate(d.getDate() - 30);
  return toISO(d);
}

export function today(): string {
  return toISO(new Date());
}
