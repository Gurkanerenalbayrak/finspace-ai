# Finspace.ai — MVP Geliştirme Yol Haritası & Görev Listesi

> Bu doküman doğrudan Claude Code'a beslenmek üzere hazırlanmıştır. Her görev mümkün olduğunca atomik, doğrulanabilir (DoD'li) ve dosya/komut seviyesinde somut tutulmuştur. Türkiye KOBİ/startup segmentine yönelik "AI CFO" ürününün ilk 3 aylık (12 hafta) MVP'sini kapsar.
>
> **Yapı:** §1–7 = inşa edilebilir MVP planı (gün 1'de başlanabilir). §8 = MVP sonrası genişletilmiş ürün vizyonu (MVP → 6 ay → 18 ay) ve rakip/kurumsal analizinden damıtılmış farklılaşma fikirleri (A–H) + mermaid haritası.
>
> Sürüm: v2 · Kapsam: Finspace.ai

---

## 0. Teknik kararlar (kilitli stack)

| Katman | Seçim | Hedef (PMF sonrası) | Not |
|---|---|---|---|
| Compute | k3s (tek node) | EKS | Aynı manifest'ler, cluster değişir |
| Veritabanı | PostgreSQL 16 | Aurora + RDS Proxy | Sadece connection string değişir |
| Kuyruk | Redis + Celery | SQS + KEDA | Worker kodu aynı kalır |
| AI | Anthropic Claude API | Bedrock | Haiku (sınıflandırma) + Sonnet (akıl yürütme) |
| Dashboard | React + Vite + Tremor | — | Tailwind tabanlı |
| Anomali | pandas + River | — | River = online/streaming tespit |
| Observability | Grafana + Prometheus + Loki | — | Mevcut stack yeniden kullanılır |
| Frontend host | Vercel / Cloudflare Pages (free) | — | |
| CI | GitHub Actions (free) | — | |
| Altyapı maliyeti | ~€10-30/ay (Hetzner) + Claude token | — | |

**Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, pydantic-settings, Celery, uv (paket yöneticisi), ruff + mypy + pytest.
**Çok kiracılık (multi-tenancy):** `org_id` ile shared-schema + her sorguda zorunlu org filtresi (ileride RLS'e geçiş için tasarlanmış).
**Bölge/uyum:** AB (Frankfurt/Hetzner), KVKK uyumlu veri yönetimi gün 1'den planlanır.

---

## 1. Monorepo yapısı

```
finspace/
├── CLAUDE.md                  # Claude Code çalışma kuralları (bkz. §6)
├── README.md
├── docker-compose.yml         # postgres + redis + api + worker + minio + grafana stack
├── .env.example
├── .github/workflows/ci.yml   # lint + type + test + build
├── api/                       # FastAPI backend
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py          # pydantic-settings
│   │   ├── db/                # async session, Base, deps
│   │   ├── models/            # SQLAlchemy ORM
│   │   ├── schemas/           # Pydantic v2
│   │   ├── api/v1/            # router'lar
│   │   ├── services/          # iş mantığı
│   │   ├── ingestion/         # CSV + e-Fatura parser/normalize
│   │   ├── forecast/          # 13 haftalık nakit modeli
│   │   ├── anomaly/           # pandas + River
│   │   ├── ai/                # Claude API + tool-use
│   │   ├── workers/           # Celery task'ları + beat
│   │   ├── core/              # auth, audit, security, logging
│   │   └── observability/     # prometheus metrics, structlog
│   └── tests/
├── web/                       # React + Vite + TS + Tremor
│   ├── package.json
│   └── src/{api,components,pages,hooks,lib}
└── infra/
    ├── k3s/                   # manifest / helm values
    ├── docker/                # Dockerfile'lar
    └── observability/         # prometheus.yml, loki, promtail, grafana provisioning
```

---

## 2. AY 1 — Temel + veri katmanı

> Hedef: Banka ekstresi ve e-Fatura'yı yutup tek ortak şemaya normalize eden, gözlemlenebilir, CI'lı bir backend iskeleti. Ay sonunda "görünmez ama sağlam" temel.

### Hafta 1 — Proje iskeleti & DevEx

- [x] **T1.1** Monorepo'yu başlat: `git init`, `.gitignore` (Python + Node + IDE), `README.md`, MIT/proprietary lisans kararı.
- [x] **T1.2** `CLAUDE.md` oluştur ve git'e commit'le (içerik için §6). Kısa tut; mimari kararlar + komutlar + "asla yapma" listesi.
- [x] **T1.3** `api/` altında `uv` ile proje kur; `pyproject.toml`'a FastAPI, uvicorn, SQLAlchemy[asyncio], asyncpg, alembic, pydantic-settings, celery[redis], structlog, prometheus-client ekle. Dev grubu: ruff, mypy, pytest, pytest-asyncio, httpx.
- [x] **T1.4** FastAPI iskeleti: `app/main.py` + `/healthz` (liveness) ve `/readyz` (DB+Redis kontrolü) endpoint'leri.
- [x] **T1.5** `app/config.py` — pydantic-settings ile `Settings` (DATABASE_URL, REDIS_URL, ANTHROPIC_API_KEY, JWT_SECRET, ENV). `.env.example` üret.
- [x] **T1.6** `docker-compose.yml`: `postgres:16`, `redis:7`, `api`, `worker` (celery), `minio` (raw dosya deposu), opsiyonel `adminer`. Healthcheck'ler ekli.
- [x] **T1.7** Pre-commit hook'ları: ruff (lint+format), mypy, end-of-file/trailing-whitespace.
- [x] **T1.8** `.github/workflows/ci.yml`: matrix yok, tek job — `uv sync` → ruff → mypy → pytest. PR'da zorunlu. _(Not: required status check / branch protection GitHub Free'de private repoda açılamıyor (`403 Upgrade to Pro`) — CI her push/PR'da çalışıp sonucu gösteriyor ama merge'i bloklamıyor. Pro'ya geçilirse `gh api .../branches/main/protection` ile tek adımda kurulur.)_
- [x] **DoD:** `docker compose up` ile API ayağa kalkıyor, `/readyz` 200 dönüyor, CI yeşil, pre-commit çalışıyor.

### Hafta 2 — Veri modeli & migration

- [x] **T2.1** ORM modelleri (`app/models/`): `Organization`, `User`, `BankAccount`, `Counterparty` (vergi no/unvan), `Transaction`, `Invoice`, `InvoiceLine`, `CashflowEntry`, `Anomaly`, `Alert`, `AuditLog`, `ImportBatch`.
- [x] **T2.2** Her tabloya `org_id` (FK, index), `created_at`, `updated_at` (AuditLog hariç — append-only, sadece `created_at`). `Transaction`'a `dedup_hash` (unique per org), `source` (bank_csv | efatura | manual), `amount` (numeric(18,2), signed), `currency`, `value_date`, `category`.
- [x] **T2.3** Alembic kur (`alembic init -t async`), async env.py ayarı (`Base.metadata`, `settings.database_url`), ilk migration'ı autogenerate edildi + gözden geçirildi (paylaşılan enum tipleri için downgrade'e `DROP TYPE` eklendi), `alembic upgrade head`/`downgrade base` döngüsü doğrulandı.
- [x] **T2.4** `app/db/session.py` — async engine + session factory + FastAPI dependency. Her repository/sorgu `org_id` filtresini zorunlu alacak şekilde bir `scoped query` yardımcı fonksiyonu yaz. _(`org_scoped(model, org_id)`, `OrgScopedMixin` bound.)_
- [x] **T2.5** Seed/factory script'i (`scripts/seed.py`): 1 org, 2 kullanıcı, örnek hesap + işlem. Test fixture'ları (pytest). _(idempotent seed; `tests/conftest.py` `db_session`/`org` fixture'ları; CI'a postgres servisi + migration adımı eklendi.)_
- [x] **T2.6** `AuditLog` yardımcı servisi (`core/audit.py`): `record(actor, action, entity, entity_id, source_ref, payload)`. Bu servis tüm yazma işlemlerinde çağrılacak (sonraki haftalarda).
- [x] **DoD:** `alembic upgrade head` temiz çalışıyor, seed çalışıyor, modeller mypy-temiz, repository sorguları org-scoped.

### Hafta 3 — İçe alım: banka ekstresi / CSV

- [x] **T3.1** `POST /api/v1/imports` — multipart dosya yükleme; ham dosyayı MinIO'ya yaz, `ImportBatch` kaydı oluştur (status=received). _(`core/storage.py` boto3 client + `ensure_bucket`/`upload_bytes`; `core/deps.get_current_org_id` stub (auth gelene kadar); `AuditLog` kaydı; CI'a MinIO container adımı eklendi.)_
- [x] **T3.2** `ingestion/csv_parser.py` — pandas ile yaygın TR banka CSV/XLSX formatlarını oku (en az 3 banka şablonu: tarih, açıklama, borç/alacak, bakiye). Şablon tespiti + kolon mapping config'i (`ingestion/templates/*.yaml`). _(3 temsili şablon: isbank_csv (borç/alacak), garanti_csv (işaretli Tutar), yapikredi_xlsx (header offset'li XLSX) — gerçek ekstre örneği geldiğinde sadece yeni `templates/*.yaml` eklenir. `parse_bank_statement()` → `ParseResult(rows, errors)`; bozuk satırlar `errors`'a, batch fail olmaz.)_
- [x] **T3.3** `ingestion/normalizer.py` — parse edilen satırları canonical `Transaction` şemasına çevir; `dedup_hash = sha256(org_id|account|value_date|amount|normalized_desc)`. _(`normalize_rows(ParseResult, org_id, bank_account_id, import_batch_id, currency) -> NormalizeResult(transactions, errors)`; debit/credit veya işaretli `amount` → `Transaction.amount` (Decimal, 0.01'e ROUND_HALF_UP); amount/debit/credit'i olmayan satır `errors`'a düşer.)_
- [x] **T3.4** Idempotent import: aynı batch tekrar yüklenirse mükerrer satır oluşturmaz (hash çakışması = skip + sayaç). _(`ingestion/dedup.py` → `filter_duplicates(session, org_id, transactions) -> DedupResult(new_transactions, skipped_count)`; mevcut `dedup_hash`'leri `org_scoped(Transaction, org_id)` ile sorgular, ayrıca aynı batch içindeki tekrarları `seen_hashes` ile eler.)_
- [x] **T3.5** Celery task'ı `process_import_batch` — yükleme sonrası async normalize; `ImportBatch.status` (received→processing→done/failed) güncelle, hata satırlarını `errors` json'a yaz. _(`workers/tasks.py`: `run_import_batch(session, import_batch_id)` MinIO'dan indirir → `parse_bank_statement` → `normalize_rows` (currency = `Organization.base_currency`) → `filter_duplicates` → `session.add_all`; `ImportBatch.row_count/error_count/errors` güncellenir, özet `AuditLog`'a yazılır. `UnknownTemplateError` → `status=failed`. `process_import_batch` Celery task'ı `asyncio.run` ile sarar; `POST /api/v1/imports` sonunda `.delay(...)` çağırır.)_
- [x] **T3.6** Testler: örnek CSV'lerle parse + normalize + dedup; bozuk satır toleransı. _(Ayrı bir görev gerekmedi — T3.2-T3.5'in test paketleri (`test_csv_parser.py`, `test_normalizer.py`, `test_dedup.py`, `test_tasks.py`) bu kapsamı zaten karşılıyor: 3 şablonla parse, normalize/dedup_hash, cross-batch+within-batch dedup, ve `test_tasks.py`'de uçtan uca bozuk satır toleransı + idempotent re-import. 29/29 yeşil.)_
- [x] **DoD:** Bir CSV yüklenip normalize edilmiş `Transaction` satırları oluşuyor; ikinci yüklemede mükerrer oluşmuyor. _(`GET /api/v1/transactions` henüz yok — T5.3 kapsamında eklenecek; bu DoD şimdilik `tests/workers/test_tasks.py` ile (gerçek Postgres+MinIO, `run_import_batch` uçtan uca) doğrulandı: 2 satırlık ekstre → 2 `Transaction`; aynı dosya 2. `ImportBatch`'te tekrar işlendiğinde 0 yeni satır.)_

### Hafta 4 — e-Fatura (GİB) + gözlemlenebilirlik

- [x] **T4.1** `ingestion/efatura_parser.py` — UBL-TR 1.2 XML faturalarını parse et (satıcı/alıcı vergi no, fatura no, tarih, KDV, kalemler). Başta manuel XML/zip yükleme (entegratör API'si Faz 2). _(Saf parser, DB/Celery yok — T3.2 ile aynı rol. Stdlib `xml.etree.ElementTree`+`zipfile`, yeni bağımlılık yok. `parse_efatura_batch(content, filename) -> EFaturaParseResult(invoices, errors)`; tek `.xml` bozuksa `InvalidEFaturaError` (T3.2'deki `UnknownTemplateError` ile aynı rol — batch fail), `.zip` içindeki bozuk üyeler `errors`'a (dosya-seviyesi tolerans), diğerleri işlenir. UBL-TR standart `cac:`/`cbc:` element yolları (kullanıcı onayladı); satır `tax_rate` eksikse `Decimal("0")` (KDV istisnası). 5 yeni test, 34/34 yeşil.)_
- [x] **T4.2** Fatura → `Invoice` + `InvoiceLine`; karşı taraf çözümleme (`Counterparty` upsert, vergi no anahtar). _(`ingestion/efatura_persister.py`: `persist_invoices(session, org_id, parsed_invoices, import_batch_id=None) -> PersistResult(created_invoices, skipped_count, errors)`. Direction (`InvoiceDirection`), `Organization.tax_id` ile `ParsedInvoice.supplier_tax_id`/`customer_tax_id` karşılaştırılarak çözülür — eşleşme yoksa fatura işlenmez, `InvoiceError` ile `errors`'a düşer (batch fail olmaz). Karşı taraf `Counterparty` `(org_id, tax_id)` ile upsert edilir (isim değiştiyse güncellenir, batch-içi cache). Aynı `(org_id, counterparty_id, direction, invoice_number)` zaten varsa skip + sayaç (T3.4 ile aynı idempotency deseni). Commit/AuditLog yok — T4.4'e ait. 5 yeni test, 39/39 yeşil.)_
- [x] **T4.3** Faturaları nakit akışı projeksiyonu için `CashflowEntry` (beklenen giriş/çıkış, vade tarihi) olarak da işaretle. _(`ingestion/cashflow_marker.py`: `mark_invoices_as_cashflow_entries(session, invoices) -> list[CashflowEntry]`, `invoices` = T4.2'nin `PersistResult.created_invoices`. Her fatura → tek `CashflowEntry`: `status=EXPECTED`, `amount` işaretli (`Transaction.amount` ile aynı konvansiyon — `SALES` → `+total_amount` giriş, `PURCHASE` → `-total_amount` çıkış), `expected_date = due_date or issue_date` (vade yoksa fatura tarihi), `source_invoice_id = invoice.id`. `category`/`description` boş bırakıldı (T5.x/T8.x kategorizasyon). `invoice.id`'yi doldurmak için tek `session.flush()`. Idempotency zaten T4.2'den geliyor (sadece `created_invoices` işlenir) — ayrı kontrol yok. Commit/AuditLog yok — T4.4'e ait. 4 yeni test, 43/43 yeşil.)_
- [x] **T4.4** Celery task `process_efatura_batch`; CSV ile aynı batch/idempotency deseni. _(`workers/tasks.py`: `run_efatura_batch(session, import_batch_id)` — T3.5'in `run_import_batch` ile aynı iskelet. MinIO'dan indirir → `parse_efatura_batch` → `persist_invoices` (`import_batch_id` ile) → `mark_invoices_as_cashflow_entries`. `InvalidEFaturaError` (tek bozuk XML) → `status=failed` + `FileError` (T3.5'teki `UnknownTemplateError` ile aynı rol). Aksi halde `status=done`; `errors` = `FileError` (T4.1, bozuk zip üyesi) + `InvoiceError` (T4.2, yön belirsiz fatura) listesinin birleşimi, her biri `.model_dump()` ile JSONB'ye yazılır. `row_count = len(parsed.invoices)`. Özet `AuditLog`'a yazılır (`created_count`, `skipped_count`, `cashflow_entries_count`). `process_efatura_batch` Celery task'ı `asyncio.run` ile sarar. `POST /api/v1/imports`: `source == efatura` ise `process_efatura_batch.delay`, değilse `process_import_batch.delay`. 6 yeni test (`tests/workers/test_efatura_tasks.py` 5 + `tests/test_imports.py` 1 routing testi), 49/49 yeşil.)_
- [x] **T4.5** Yapısal loglama: `structlog` JSON output; her request'e `request_id` + `org_id` context. Loki'ye uygun format. _(`app/observability/logging.py`: `configure_logging()` — structlog + stdlib `logging`'i (uvicorn dahil) tek JSON formatına (dev'de `ConsoleRenderer`, diğer ortamlarda `JSONRenderer`) yönlendirir. `app/observability/middleware.py`: `RequestContextMiddleware` — her request'e `request_id` üretir/propagate eder (`X-Request-ID` header), structlog contextvars'a bağlar, `request_finished` özet logu (method/path/status/duration_ms) atar. `core/deps.get_current_org_id` artık `org_id`'yi de aynı context'e bağlıyor. `main.py` ikisini bağlıyor. Kullanıcı tarafından `infra/guides/T4.5-structured-logging.md` rehberiyle adım adım uygulandı (DevOps/SRE hands-on). 3 yeni test, 52/52 yeşil.)_
- [x] **T4.6** Prometheus metrics: `/metrics` endpoint (prometheus-client) — request latency, import sayacı, celery task süresi/başarısızlığı. _(`app/observability/metrics.py`: 4 metrik tanımı — `http_request_duration_seconds` (Histogram, method/path/status_code), `import_batches_total` (Counter, source/status), `celery_task_duration_seconds` (Histogram, task_name), `celery_task_failures_total` (Counter, task_name). `middleware.py`: request süresi histogram'a `.observe()` edildi. `main.py`: `GET /metrics` endpoint'i (`generate_latest`/`CONTENT_TYPE_LATEST`). `workers/tasks.py`: `run_import_batch`/`run_efatura_batch` her done/failed dalında `IMPORT_BATCHES_TOTAL.inc()` çağırıyor. `workers/celery_app.py`: `task_prerun`/`task_postrun`/`task_failure` Celery sinyalleriyle görev süresi/başarısızlığı otomatik ölçülüyor; `worker_init` ile `start_http_server(9808)` — pool türünden bağımsız, ana process'te bir kere çalışır. API `:8000/metrics` (request latency) ve worker `:9808/metrics` (import/celery metrikleri) ayrı process'ler, ayrı registry'ler. Kullanıcı tarafından `infra/guides/T4.6-prometheus-metrics.md` rehberiyle uygulandı (DevOps/SRE hands-on). 6 yeni test, 58/58 yeşil.)_
- [x] **T4.7** `infra/observability/` — Prometheus scrape config, Loki + Promtail, Grafana provisioning; docker-compose'a ekle. 1 temel Grafana dashboard (API latency, import hacmi, hata oranı). _(Adım adım rehber: `infra/guides/T4.7-observability-stack.md`. Loki 2.9.8 Docker plugin (`grafana/loki-docker-driver`) — macOS'ta Promtail yerine plugin kullanıldı (Docker VM log dosya erişim kısıtı). 3 sıralı hata bulunup çözüldü: Loki WAL `/loki/wal` yetki düzeltmesi, `loki-external-labels` Go template desteği yok → statik `service=api/worker`, api/worker servislerinde `MINIO_ENDPOINT_URL: http://minio:9000` eksikliği (container içinde `localhost:9000` MinIO'ya ulaşamıyor) + `ENV: staging` (DEBUG log patlaması loki driver buffer'ını aşıyordu). Doğrulama: Prometheus api+worker hedefleri `up`, Loki `ready`, Grafana `ok 11.3.0`, 4 panelli dashboard provisioned.)_
- [x] **DoD:** Örnek e-Fatura yüklenip faturalar + cashflow girişleri sorgulanabiliyor; Grafana'da canlı metrikler + Loki'de yapısal loglar görünüyor.

---

## 3. AY 2 — Nakit görünürlüğü + dashboard + forecast

> Hedef: Demo edilebilir ürün. Canlı cash flow dashboard, 13 haftalık forecast, AR/tahsilat takibi.

### Hafta 5 — Agregasyon & API katmanı

- [x] **T5.1** Materialized view'lar: `mv_daily_cash_position`, `mv_cashflow_by_category`, `mv_ar_aging` (0-30/31-60/61-90/90+). Migration ile oluştur. _(Alembic migration `974502a2aeba`; 3 MV `op.execute()` ile oluşturuldu, her biri sona `REFRESH` ile dolduruldu. Gotcha: raw SQL'de PostgreSQL enum'ları DB'deki büyük-harf değerlerle eşleşmeli — `WHERE i.status = 'OPEN'::invoice_status`; asyncpg binary protocol ORM sorgularında bu sorunu maskeliyor.)_
- [x] **T5.2** Celery beat task'ı: MV'leri periyodik `REFRESH MATERIALIZED VIEW`. Import sonrası da tetikle. _(`workers.refresh_materialized_views` Celery task'ı; `run_import_batch`/`run_efatura_batch` sonunda `.delay()` tetikleme; `celery_app.conf.beat_schedule` 15 dakikalık crontab; beat Docker servisi için `infra/guides/T5.2-celery-beat-setup.md` rehberi. CONCURRENTLY yerine standart REFRESH — unique index gerektirmez, MVP ölçeğinde yeterli.)_
- [x] **T5.3** REST v1 endpoint'leri: `/cashflow/position`, `/cashflow/by-category`, `/accounts`, `/transactions` (filtre: tarih, kategori, hesap; cursor pagination), `/invoices`, `/ar/aging`. _(`app/api/v1/accounts.py`, `transactions.py`, `invoices.py`, `cashflow.py`; cursor = son öğenin `created_at` ISO string'i; `selectinload(Invoice.lines)` ile N+1 önlemi; MV endpoint'lerinde `text()` ile koşullu WHERE (asyncpg'de `::cast` + `:param` birlikte kullanılamaz — Python'da dinamik SQL oluşturma); MV enum değerleri büyük-harf → `.lower()` ile Pydantic'e geçirme.)_
- [x] **T5.4** Tüm parasal toplamlarda numeric kesinlik; API response'ta `Decimal`→string serialize (float artefaktı yok). _(`app/schemas/common.py`: `MoneyStr = Annotated[Decimal, PlainSerializer(str, when_used="json")]`; tüm yeni şemalarda parasal alanlarda kullanıldı.)_
- [x] **T5.5** Endpoint testleri (httpx + test DB), org izolasyon testi (başka org'un verisi sızmıyor). _(`tests/api/v1/`: 17 test — accounts 2, transactions 5, invoices 5, cashflow 5; org izolasyon testleri `dependency_overrides[get_current_org_id]` ile; MV testlerinde veri sonrası `REFRESH MATERIALIZED VIEW` çağrısı; 75/75 yeşil.)_
- [x] **DoD:** Tüm okuma endpoint'leri org-scoped, sayfalı ve test kapsamında; MV'ler otomatik tazeleniyor.

### Hafta 6 — Auth & frontend iskelet

- [x] **T6.1** Auth: Custom JWT (pyjwt + bcrypt) — kayıt/giriş/refresh; kullanıcı ↔ org ilişkisi (tek endpoint'te atomik Org + User oluşturma); her korumalı endpoint org context'i token'dan alır. _(fastapi-users yerine custom JWT: mevcut User modeli hashed_password/email/role ile direkt uyumlu. `core/security.py`: hash_password/verify_password/create_access_token/create_refresh_token/decode_token. `app/core/deps.py` güncellendi: `get_current_user` JWT doğrular, `get_current_org_id` artık token'dan user.org_id döndürür.)_
- [x] **T6.2** RBAC iskeleti: roller `owner | finance | viewer` (şimdilik kaba kontrol). _(`core/rbac.py`: `require_role(*roles)` dependency factory. `POST /api/v1/imports`: OWNER + FINANCE zorunlu; VIEWER 403 alır.)_
- [x] **T6.3** `web/` — Vite + React + TS + Tailwind v3 + Tremor kurulumu; Prettier; `.env.example` ile API base URL. _(Tailwind v3 (Tremor 3.x uyumlu); `@tailwindcss/vite` v4 ile uyumsuz — postcss/autoprefixer tercih edildi. `tailwind.config.ts` Tremor content path'li.)_
- [x] **T6.4** API client: `@tanstack/react-query` + axios interceptor (token, 401 refresh). _(`web/src/lib/api.ts`: axios instance + request/response interceptor. Token in-memory (`tokenStore.ts`) — localStorage yasak per proje kuralları. 401 → refresh token ile yeni access token al, orijinal isteği tekrar dene; refresh de fail → `auth:logout` event. `web/src/lib/queryClient.ts`: QueryClient default options.)_
- [x] **T6.5** Layout + routing (`react-router`): login, app shell (sidebar/topbar), korumalı route guard. _(`LoginPage.tsx`: Tremor form — login/kayıt modu; `AppShell.tsx`: sidebar + topbar; `DashboardPage.tsx`: boş KPI shell; `App.tsx`: BrowserRouter + protected routes. CF Pages rehberi: `infra/guides/T6.5-cloudflare-pages.md`. CI güncellendi: frontend job eklendi.)_
- [x] **DoD:** 82/82 test yeşil; ruff + mypy temiz; `pnpm build` başarılı; kullanıcı giriş yapıp boş app shell görüyor; token akışı + 401 refresh çalışıyor; CF Pages deploy rehberi hazır.

### Hafta 7 — Cash flow dashboard

- [x] **T7.1** Dashboard sayfası — KPI kartları (Tremor): eldeki nakit, aylık burn, runway (ay), 30 günlük net akış. Tüm değerler `Intl.NumberFormat('tr-TR')` ile formatlı.
- [x] **T7.2** Giriş/çıkış trend grafiği (Tremor AreaChart) + kategori bazlı kırılım (BarList/DonutChart).
- [x] **T7.3** Zaman aralığından bağımsız metrik disiplini: KPI'lar sabit pencerelerle hesaplanır (son 30 gün hardcoded), dashboard date-picker'ı yalnızca grafikleri etkiler — `0` fallback (false-zero yok).
- [x] **T7.4** Boş/yeni-org durumu: veri yokken anlamlı boş ekran + "veri içe aktar" CTA.
- [x] **T7.5** Loading/skeleton state'leri; hata durumunda retry.
- [x] **DoD:** KPI kartları render ediyor; date-picker grafikleri etkiliyor, KPI'ları etkilemiyor; boş org'da 0 fallback gösteriyor.

### Hafta 8 — 13 haftalık forecast + AR/tahsilat

- [x] **T8.1** `forecast/engine.py` — 13 haftalık nakit projeksiyonu: (a) tekrar eden kalem tespiti (geçmiş işlemlerden periyodik pattern), (b) planlı kalemler (vadesi gelecek faturalar = CashflowEntry), (c) istatistiksel trend (hareketli ortalama). Senaryo: baz / iyimser / kötümser.
- [x] **T8.2** `/forecast/cashflow?weeks=13` endpoint'i + haftalık projeksiyon + güven aralığı.
- [x] **T8.3** Frontend: forecast sayfası — 13 haftalık çizgi grafiği (gerçek vs projeksiyon), senaryo seçici, "nakit ne zaman X'in altına düşer" uyarı bandı.
- [x] **T8.4** AR/tahsilat: aging tablosu + riske göre öncelikli tahsilat worklist'i (tutar × gecikme gün). `/ar/worklist` endpoint'i.
- [x] **T8.5** Tahsilat hatırlatma taslağı: seçili faturaya manuel "hatırlatma metni üret" (basit şablon; AI entegrasyonu Ay 3).
- [x] **T8.6** FX/kur maruziyeti (TR quick-win, mevcut veriyle): işlemleri/faturaları para birimine göre grupla, TL karşılığını ve toplam döviz maruziyetini göster. `/fx/exposure` endpoint'i + dashboard kartı. (Zamanlama uyarısı + hedge önerisi Faz 2'de — bkz. §8 fikir G.)
- [x] **DoD:** Forecast sayfası 13 haftalık projeksiyonu gösteriyor; AR worklist öncelik sırasıyla geliyor; FX maruziyet kartı para birimi kırılımını + TL karşılığını gösteriyor; demo akışı baştan sona çalışıyor.

---

## 4. AY 3 — Anomali motoru + AI CFO

> Hedef: Proaktif uyarı + doğal dil AI CFO + insan onayı + audit. Ürünün "yeni nesil" hikayesi tamamlanır.

### Hafta 9 — Anomali motoru (kural + istatistik + streaming)

- [x] **T9.1** `anomaly/rules.py` — kural seti: anormal büyük işlem (z-score > eşik), kategori harcama sapması (IQR dışı), beklenmeyen tekrar/çift kayıt, geç tahsilat (vade aşımı), nakit pozisyonunda ani düşüş.
- [x] **T9.2** `anomaly/stats.py` — pandas ile org/kategori bazlı dağılım, z-score & IQR hesapları; eşikler config'lenebilir (`anomaly/config.py`). _(stats logic rules.py içine dahil edildi)_
- [x] **T9.3** `anomaly/streaming.py` — River ile online tespit (yeni işlem geldikçe drift/uç değer); model durumu org bazında persist (Redis pickle).
- [x] **T9.4** Celery beat `scan_anomalies` (saatlik) + import sonrası tetik; bulguları `Anomaly` tablosuna severity (low/med/high) + insan-okunur `explanation` ile yaz.
- [x] **T9.5** `/anomalies` endpoint (filtre: severity, rule_code). Frontend anomali listesi.
- [x] **DoD:** Enjekte edilen anormal işlemler doğru severity ile yakalanıyor, her birinde açıklama var; false-positive oranı seed verisinde makul.

### Hafta 10 — Alerting

- [ ] **T10.1** `core/alerting.py` — dispatcher: Slack webhook, e-posta (SMTP veya Resend), generic webhook. Kanal config'i org bazında.
- [ ] **T10.2** Alert yaşam döngüsü: `open → acknowledged → resolved`; `Alert` tablosu + anomaliye bağ.
- [ ] **T10.3** Dedup/throttle: aynı anomali tipi için pencere içinde tek alert; gürültü kontrolü.
- [ ] **T10.4** Frontend: alert inbox (ack/resolve aksiyonları), org alert ayarları sayfası.
- [ ] **T10.5** Her alert aksiyonu `AuditLog`'a yazılır.
- [ ] **DoD:** Yüksek-severity anomali → Slack/e-posta'ya düşüyor; tekrar bastırılıyor; UI'dan ack/resolve çalışıyor.

### Hafta 11 — AI CFO (Claude API + tool-use)

- [ ] **T11.1** `ai/client.py` — Anthropic Claude API wrapper; model routing (Haiku: sınıflandırma/etiketleme; Sonnet: akıl yürütme/yorum). Token bütçesi + retry/backoff.
- [ ] **T11.2** `ai/tools.py` — salt-okunur, org-scoped, parametrik tool'lar: `get_cash_position`, `query_transactions(filters)`, `get_forecast`, `list_anomalies`, `get_ar_aging`. **Model asla ham SQL üretmez**; tool'lar whitelisted parametre alır.
- [ ] **T11.3** `/ai/chat` endpoint — tool-use döngüsü (model → tool çağrısı → sonuç → cevap), streaming (SSE) yanıt. Konuşma geçmişi org+user'a bağlı.
- [ ] **T11.4** Otomatik varyans yorumu: forecast/actuals farkını AI'a sade Türkçe yorumlatma; dashboard'a "AI özeti" kartı.
- [ ] **T11.5** Guardrail'ler: çıktı yalnızca org verisine dayanır (prompt'a kaynak enjekte edilir), tool sonuçları doğrulanır, PII minimizasyonu, prompt-injection koruması (kullanıcı verisi sistem talimatından ayrık).
- [ ] **T11.6** Maliyet/gözlem: her AI çağrısının token + maliyet + latency metriği Prometheus'a; AuditLog'a soru+kullanılan tool'lar.
- [ ] **DoD:** "Bu ay nakit pozisyonum nasıl, neden burn arttı?" gibi sorular doğru tool'ları çağırıp veriye dayalı, drill-down'lı cevap veriyor; ham SQL üretilmiyor.

### Hafta 12 — Human-in-the-loop, audit, KVKK & deploy

- [ ] **T12.1** Onay kapısı: para hareketi/dışa aksiyon tetikleyen her şey (örn. otomatik hatırlatma gönderimi) `ApprovalRequest` kuyruğuna düşer; yetkili onaylamadan yürümez.
- [ ] **T12.2** Audit kapsamı tamamlanır: her AI/anomali/kullanıcı yazma aksiyonu zaman damgalı + actor + kaynak referanslı (`AuditLog`). Değiştirilemez (append-only) tasarım.
- [ ] **T12.3** KVKK: veri saklama politikası (retention), kişisel veri export/silme endpoint'i, org veri izolasyon testi, gizli alanların loglardan maskelenmesi.
- [ ] **T12.4** Güvenlik geçişi: secret yönetimi (k3s sealed-secrets/.env ayrımı), rate limiting, CORS, RBAC zorlaması, bağımlılık taraması (pip-audit/npm audit).
- [ ] **T12.5** k3s deploy: `infra/k3s/` manifest'leri (api, worker, beat, redis, postgres veya managed PG, ingress + TLS via cert-manager/Traefik), Hetzner node provizyon, KEDA opsiyonel kurulum.
- [ ] **T12.6** Observability prod: Grafana dashboard'ları (nakit pipeline sağlığı, anomali hacmi, AI maliyeti, alert SLA), Loki log retention, uyarı kuralları. Kısa runbook.
- [ ] **T12.7** E2E smoke test: org oluştur → veri yükle → dashboard → forecast → anomali → alert → AI sorgu → onay akışı.
- [ ] **DoD:** Prod-benzeri k3s ortamında uçtan uca akış çalışıyor; audit & onay kapıları aktif; KVKK temel gereksinimleri karşılanıyor; gözlem panoları canlı.

---

## 5. Detaylı 12 haftalık roadmap tablosu

| Hafta | Faz | Ana teknik görevler | Ürün çıktısı | Tamamlanma kriteri (DoD) |
|---|---|---|---|---|
| 1 | Temel | Monorepo, CLAUDE.md, FastAPI iskelet, docker-compose, pre-commit, GitHub Actions CI | — (altyapı) | `compose up` çalışıyor, `/readyz` 200, CI yeşil |
| 2 | Temel | ORM modelleri, Alembic migration, async session, org-scoped sorgu, audit servisi, seed | — (veri modeli) | `upgrade head` temiz, seed + mypy temiz |
| 3 | Veri | CSV/ekstre upload + parser (pandas) + normalizer + dedup + Celery task | İşlem içe alımı | CSV → normalize işlemler; mükerrer yok |
| 4 | Veri | e-Fatura UBL parser, Invoice/Line, cashflow entry, structlog, Prometheus, Grafana/Loki | Fatura içe alımı | e-Fatura → faturalar + canlı metrik/log |
| 5 | Nakit | Materialized view'lar, beat refresh, REST okuma API'leri, numeric kesinlik | Veri API'leri | Org-scoped, sayfalı, MV otomatik tazeleniyor |
| 6 | Nakit | fastapi-users JWT, RBAC iskelet, Vite+React+Tremor, react-query client, routing | Giriş + app shell | Login + 401 refresh; Pages preview deploy |
| 7 | Nakit | KPI kartları, trend/kategori grafikleri, zaman-bağımsız metrik, boş/loading state | Cash flow dashboard | Canlı dashboard, doğru KPI, date-picker grafik-only |
| 8 | Nakit | 13 haftalık forecast engine (recurring+scheduled+trend), senaryolar, AR aging+worklist, FX maruziyet kartı | Forecast + tahsilat + FX | Forecast + AR worklist + FX kırılımı; uçtan uca demo |
| 9 | AI | Anomali kural+istatistik (z-score/IQR), River streaming, beat scan, severity+açıklama | Anomali tespiti | Anormaller doğru severity+açıklama ile yakalanıyor |
| 10 | AI | Alert dispatcher (Slack/e-posta/webhook), yaşam döngüsü, throttle, alert inbox | Anomali → alert | Yüksek-severity alert düşüyor; ack/resolve çalışıyor |
| 11 | AI | Claude API client (Haiku+Sonnet), salt-okunur tool'lar, /ai/chat SSE, varyans yorumu, guardrail | AI CFO Q&A | Veriye dayalı, drill-down cevap; ham SQL yok |
| 12 | AI | Onay kapısı, append-only audit, KVKK (retention/export/silme), güvenlik, k3s deploy, prod gözlem | Üretime hazır MVP | E2E akış k3s'te; audit+onay+KVKK aktif |

---

## 6. Önerilen `CLAUDE.md` içeriği (Claude Code için)

```markdown
# Finspace.ai — Claude Code çalışma kuralları

## Proje
B2B AI CFO. KOBİ/startup için nakit görünürlüğü, forecast, anomali alert, AI CFO sorgu.

## Stack (değiştirme, sorma)
Python 3.12 / FastAPI / SQLAlchemy 2.0 async / Alembic / Celery+Redis /
PostgreSQL 16 / React+Vite+TS+Tremor / Anthropic Claude API / pandas+River /
Grafana+Prometheus+Loki / k3s.

## Komutlar
- Backend test: `cd api && uv run pytest`
- Lint/type: `uv run ruff check . && uv run mypy app`
- Migration: `uv run alembic revision --autogenerate -m "msg" && uv run alembic upgrade head`
- Frontend: `cd web && pnpm dev | pnpm build | pnpm lint`
- Stack: `docker compose up -d`

## Mutlak kurallar
- Her DB sorgusu org_id ile scope edilir. Org sızıntısı = kritik hata.
- Parasal değerler Decimal/numeric; float ile para hesaplama YASAK.
- AI tool'ları salt-okunur ve parametrik; modele ham SQL ürettirme.
- Her yazma/AI/anomali aksiyonu AuditLog'a yazılır (append-only).
- Para hareketi/dış aksiyon insan onayı olmadan yürümez.
- Sır (secret) koda gömülmez; .env / k3s secret.
- Görev bitince test + lint + mypy yeşil olmadan "tamam" deme.

## Çalışma tarzı
- Büyük görevden önce plan modu; küçük commit'ler.
- Yeni görevde /clear; ilgisiz bağlamı taşıma.
- Belirsizlikte varsayımı koda gömme, sor.
```

---

## 7. Çapraz kesen ilkeler (tüm fazlar boyunca)

- **Org izolasyonu:** Her endpoint/sorgu/MV org bazında. İleride PostgreSQL RLS'e geçiş için tasarım hazır olsun.
- **Para kesinliği:** numeric(18,2) + Decimal; frontend'de `Intl.NumberFormat('tr-TR')`.
- **Audit & onay:** Gün 1'den AuditLog; aksiyon kapıları Ay 3'te tamamlanır ama tablo Ay 1'de var.
- **AI güvenliği:** Salt-okunur tool'lar, kaynak-bazlı cevap, prompt-injection ayrımı, token/maliyet gözlemi.
- **KVKK:** Veri minimizasyonu, retention, export/silme, log maskeleme — AB bölgesinde barındırma.
- **Gözlem:** Mevcut Grafana/Prometheus/Loki disiplinini ürüne taşı; "false zero" yerine `0` fallback, sabit-pencere KPI'lar.
- **Yükseltme yolu:** k3s→EKS, PG→Aurora+RDS Proxy, Celery→SQS+KEDA, Claude API→Bedrock — kod aynı, config değişir.
- **DevOps/SRE elle pratik:** CI/CD, docker-compose/Dockerfile, k3s manifest/deploy, observability stack (structlog/Prometheus/Grafana/Loki), infra secret/provisioning gibi DevOps-SRE kapsamına giren tüm görevler Claude tarafından doğrudan yazılmaz — Claude adım adım talimat verir, kullanıcı kendi eliyle uygular (T4.5'ten itibaren, tüm haftalar için geçerli). Uygulama kodu (FastAPI/SQLAlchemy/ingestion/iş mantığı vb.) bu kuraldan etkilenmez. Her DevOps/SRE görevi için Claude `infra/guides/T<no>-<konu>.md` adında kopyala-yapıştır komutlarıyla adım adım bir rehber dosyası oluşturur (örn. `infra/guides/T4.5-structured-logging.md`); kullanıcı bu dosyayı takip eder, sonuçları Claude'a raporlar.

---

## 8. Genişletilmiş ürün vizyonu (MVP → 6 ay → 18 ay)

> §1–7 inşa edilebilir MVP planıdır. Bu bölüm ürünün MVP sonrası yönünü ve rakip + kurumsal finans çözümü (ChatFin, HighRadius, Ramp/Brex, Fuelfinance, embedded-finance oyuncuları) analizinden damıtılmış farklılaşma fikirlerini zaman dilimine oturtur. Temel tez: 3/5/8 "**paranı gör**" özellikleri masaya giriş biletidir; ayrışma "**parayla bir şey yap**" katmanındadır.

### 8.1 Farklılaşma fikirleri (A–H)

- **A · Agentic aksiyon** — Uyarı atmaktan icra etmeye geç: AI tahsilat mesajını taslaklar, ödemeyi zamanlar, mutabakatı yapar — insan onay kapısı arkasında. (HighRadius 186 agent; Ramp/Brex otonom agent'lar.)
- **B · Tasarruf zekası** — Mükerrer/atıl abonelik tespiti, tedarikçi fiyat artışı uyarısı, "şu kadar TL kazandırdım" raporu. (Ramp'in çekirdek moat'u.) Somut ROI = KOBİ'de en ikna edici metrik.
- **C · Gömülü finansman ⭐** — Elindeki nakit/fatura verisiyle: fatura finansmanı, işletme sermayesi, gelir-bazlı finansman; riski banka/fon partneri taşır, sen aracılık komisyonu alırsın. (Float'ın yazılımdan kredi sağlayıcıya evrimi.) Uzun vadeli asıl gelir motoru.
- **D · Karşı taraf risk skorlama** — Müşterinin geç ödeme riski + kredi limiti önerisi. TR çek/senet/vade kültüründe yüksek değer.
- **E · Peer benchmarking** — "Burn'ün/DSO'n benzer aşamadaki TR şirketlerine göre nerede." Anonim agregat veriden ağ-etkisi moat'u.
- **F · Karar simülasyonu** — "İşe alabilir miyim / büyük müşteri kaçarsa ne olur" what-if'lerini gerçek veriyle çalıştıran AI; forecast'ten danışmanlığa.
- **G · TR-native açılar** — FX/kur maruziyeti + zamanlama uyarısı; KDV nakit-zamanlaması; atıl nakit optimizasyonu (yüksek faiz ortamı); WhatsApp tahsilat. ABD'li oyuncularda karşılığı yok.
- **H · Outcome-based pricing** — "Kazandırdığım/iyileştirdiğim kadar öde" (DSO düşüşü gibi KPI'a bağlı). Bir özellik değil, satışı kolaylaştıran GTM modeli. (HighRadius.)

### 8.2 Zaman dilimi haritası

| Faz | Kaynak | Yetenek | Karar mantığı |
|---|---|---|---|
| **MVP · 0–3 ay** | 03 | Tahsilat takibi + AR aging | Nakit girişi = 1 numaralı KOBİ derdi |
| MVP | 05 | Nakit pozisyonu, runway/burn, 13 haftalık forecast + senaryo | Ürünün kalbi |
| MVP | 08 | Dashboard + doğal dil AI sorgu + anomali işaretleme | Ürünün yüzü |
| MVP | A (light) | Anomali → alert (Slack/e-posta) | Mevcut veriyle, ekstra maliyet yok |
| MVP | — | Audit trail + insan onay kapısı altyapısı | Güven + KVKK, baştan kurulmalı |
| MVP | G | FX/kur maruziyet görünürlüğü | TR quick-win; mevcut veriyle (T8.6) |
| **6 ay** | B | Tasarruf zekası: mükerrer/atıl abonelik, fiyat artışı | Somut kazanılan TL gösterir |
| 6 ay | A (full) | Agentic aksiyon: tahsilat mesajı, WhatsApp dunning, ödeme zamanlama | "Observe"den "do"ya geçiş |
| 6 ay | G | Atıl nakit optimizasyonu + FX zamanlama uyarısı + WhatsApp tahsilat | Yüksek faiz/oynak kur = doğrudan para |
| 6 ay | 01 | Sadeleştirilmiş banka mutabakatı | KOBİ'ye değerli; tam orkestrasyon değil |
| 6 ay | 02 | e-Fatura mükerrer tespit + ödeme akışı | Veri zaten içeride; workflow'u aç |
| 6 ay | F | Karar simülasyonu: what-if AI | Forecast'ten gerçek danışmanlığa |
| **18 ay** | C ⭐ | Gömülü finansman: fatura finansmanı + işletme sermayesi (partner) | Asıl moat + gelir motoru; veri biriktikten sonra |
| 18 ay | E | Peer benchmarking (sektör/aşama) | Ağ-etkisi moat'u; veri ölçeği gerektirir |
| 18 ay | 07 ⭐ | KDV/GİB uyum + nakit-zamanlama motoru | TR'ye özel en güçlü farklılaşma; ağır/riskli |
| 18 ay | D | Karşı taraf kredi/ödeme riski skorlama | TR çek/senet/vade kültüründe değerli |
| 18 ay | 06 | Masraf & audit ürünleştirme | Altyapısı MVP'de var; ürünleştirme geç |
| 18 ay | — | Gömülü ödeme: tek tık fatura öde | Ödeme ekonomisini yakala |
| 18 ay | H | Outcome-based pricing (GTM evrimi) | "Kazandırdığım kadar öde" |
| **Kapsam dışı** | 04 | Envanter & Lojistik (SIT, navlun, transfer) | Üretim/dağıtım kurumsalı; scope creep tuzağı |


### 8.4 Faz 2'nin teknik ön-koşulları (not)

Gömülü finansman ve KDV/GİB motoru için baştan hazır tutulması gerekenler: e-Fatura entegratör API'si (otomatik çekim), banka açık bankacılık API entegrasyonu, çoklu para birimi veri modeli (MVP'de `currency` alanı zaten var), gerçek MCP server'a evrilecek AI tool katmanı, ve append-only audit (MVP'de kurulu). ERP connector'ları (Logo/Mikro/Netsis) ve mobil de bu fazda.
