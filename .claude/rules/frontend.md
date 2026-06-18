---
description: Finspace frontend (React + Vite + shadcn/ui) kuralları
paths:
  - "web/**"
---

# Frontend kuralları

## UI & stil
- **shadcn/ui** (Radix UI tabanlı, CVA + tailwind-merge) komponentleri kullan. Tremor KULLANMA — kaldırıldı.
- Komponent dosyaları `src/components/ui/` altında. Yeni komponent eklerken CVA pattern'ini takip et.
- Animasyonlar: **framer-motion** (`motion.div`, `AnimatePresence`). Saf CSS animasyon yeterince basit olmadıkça tercih et.
- Chartlar: **recharts** ile doğrudan `<AreaChart>`, `<LineChart>` vb. Tremor'un chart wrapper'larını kullanma.
- Tablolar: **@tanstack/react-table** (sorting, column tanımları). Düz `<table>` HTML + Tailwind ile render.
- Formlar: **react-hook-form** + **zod** schema. Tremor `TextInput`/`Select` yerine `src/components/ui/input.tsx` ve `src/components/ui/select.tsx`.
- Toast: **sonner** (`import { toast } from "sonner"`). Direkt `alert()` / `window.confirm()` kullanma.
- İkonlar: **lucide-react** (`import { IconName } from "lucide-react"`).
- Erişilebilirlik: form alanlarında `label`, anlamlı `aria-*`; klavye ile gezilebilir.

## Para & sayı
- Biçimlendirme: `Intl.NumberFormat('tr-TR', { style: 'currency', currency })`.
- `currency`'yi backend'den gelen değerden al; hardcode etme. Para birimi karışımına hazır ol.

## Veri & state
- `localStorage` / `sessionStorage` KULLANMA. State React state / react-query'de tutulur.
- API erişimi: react-query + tipli client (FastAPI şemasından `openapi-typescript` ile üretilmiş). Elle `fetch` dağıtma.
- Auth: token + 401 refresh interceptor üzerinden; org context görünür kılınır.

## Dashboard davranışı
- KPI'lar zaman aralığından bağımsız (sabit pencere ile hesaplanır); date-picker yalnızca grafikleri etkiler.
- "Boş veri" ≠ "sıfır": yeni org'da anlamlı boş ekran + "veri içe aktar" CTA. Gerçek 0 değeri 0 gösterilir; false-zero üretme.
- Her veri çeken bileşende loading skeleton + hata/retry durumu.
