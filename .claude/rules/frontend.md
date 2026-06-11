---
description: Finspace frontend (React + Vite + Tremor) kuralları
paths:
  - "web/**"
---

# Frontend kuralları

## UI & stil
- Yalnızca **Tremor + Tailwind** çekirdek utility'leri. Rastgele CSS framework/komponent kütüphanesi ekleme.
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
