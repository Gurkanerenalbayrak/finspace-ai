---
description: Finspace backend para, org-izolasyonu, şema ve audit kuralları
paths:
  - "api/**"
---

# Para & veri kuralları (backend)

## Para
- Tüm parasal alanlar `numeric(18,2)`; Python tarafında `Decimal`. Float kullanma.
- API serileştirmede `Decimal` → string (float yuvarlama artefaktı yok).
- Para birimi her zaman explicit (`currency` alanı). Çoklu para birimi destekli kal; TL varsayma.
- Backend biçimlendirme yapmaz; ham değer + `currency` döner (biçimlendirme frontend'in işi).

## Org izolasyonu (multi-tenancy)
- Her tablo `org_id` (FK + index) taşır.
- Her sorgu / endpoint / materialized view `org_id` ile filtrelenir; org context **token'dan** gelir, kullanıcı girdisinden değil.
- Repository katmanında org-scope'u zorunlu kılan ortak bir yardımcı kullan; serbest/raw sorgu dağıtma.
- Test zorunlu: her endpoint için "başka org'un verisi sızmıyor" testi.
- İleride PostgreSQL RLS'e geçişe uygun tasarla (org_id her yerde tutarlı).

## Şema disiplini
- Şemanın tek kaynağı SQLAlchemy modelleri; her değişiklik Alembic migration ile.
- Migration'ı autogenerate sonrası elle gözden geçir (index, FK, default, nullable).
- Yeni tablo standardı: `org_id`, `created_at`, `updated_at`.
- Canonical entity isimleri için `DOMAIN_GLOSSARY.md`'ye sadık kal:
  `Organization, User, BankAccount, Counterparty, Transaction, Invoice, InvoiceLine, CashflowEntry, Anomaly, Alert, AuditLog, ImportBatch`.

## İçe alım (ingestion)
- Mükerrer kontrolü `dedup_hash` ile idempotent; aynı dosya iki kez yüklenince satır çoğaltma.
- Ham dosya MinIO/obje deposunda saklanır; parse hataları `ImportBatch.errors`'a yazılır, batch fail etmez.

## Audit
- Her yazma/aksiyon `AuditLog`'a: `actor, action, entity, entity_id, source_ref, timestamp, payload`.
- `AuditLog` append-only — güncelleme/silme yok.
