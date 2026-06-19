# Finspace.ai — MVP Geliştirme Yol Haritası & Görev Listesi

> Bu doküman doğrudan Claude Code'a beslenmek üzere hazırlanmıştır. Her görev mümkün olduğunca atomik, doğrulanabilir (DoD'li) ve dosya/komut seviyesinde somut tutulmuştur. Türkiye KOBİ/startup segmentine yönelik "AI CFO" ürününün ilk 6 aylık (24 hafta) yol haritasını kapsar.
>
> **Yapı:** §1–7 = inşa edilebilir 24 haftalık plan (gün 1'de başlanabilir). §8 = MVP sonrası genişletilmiş ürün vizyonu (MVP → 6 ay → 18 ay) ve rakip/kurumsal analizinden damıtılmış farklılaşma fikirleri (A–H) + mermaid haritası.
>
> Sürüm: v3 · Kapsam: Finspace.ai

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

## 5. Detaylı 24 haftalık roadmap tablosu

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
| 13 | Tasarruf | Abonelik tespiti, mükerrer ödeme, fiyat artışı uyarısı, SavingsOpportunity modeli | Tasarruf zekası | Fırsatlar tespit ediliyor; "X TL tasarruf potansiyeli" UI'da |
| 14 | Mutabakat | Banka-fatura eşleştirme (fuzzy), ReconciliationMatch modeli, onay/itiraz akışı | Banka mutabakatı | Otomatik eşleştirme çalışıyor; elle onay/itiraz AuditLog'da |
| 15 | Agentic | AI dunning zinciri (nazik→resmi→ihtar), WhatsApp Business API, DunningSchedule, beat task | Otomatik tahsilat | Vadesi geçmiş fatura → AI mesaj → onay kapısı → gönder |
| 16 | Simülasyon | What-if motor, /ai/simulate endpoint, senaryo grafikleri, chat simülasyon tool | Karar simülasyonu | "2 işe alım runway'i kaç hafta kısaltır?" çalışıyor |
| 17 | Optimizasyon | Atıl nakit hesabı, FX zamanlama analizi, eşik bazlı FX alert, dashboard kartları | Nakit + FX optimize | Atıl nakit tahmini + FX uyarısı UI'da görünüyor |
| 18 | Ödeme | Fatura ödeme kaydı, PaymentRecord modeli, e-fatura outbound XML, ödeme akışı | Kapalı döngü ödeme | Fatura ödenince CashflowEntry REALIZED; e-fatura XML üretiliyor |
| 19 | Risk | Karşı taraf risk skorlama, kredi limiti önerisi, AR worklist risk entegrasyonu | Müşteri risk analizi | Risk skoru hesaplanıyor; yüksek riskli müşteri UI'da işaretli |
| 20 | Ölçek | Query optimizasyonu (index'ler), connection pool tuning, chunked import, Redis cache, load test | Üretim sağlamlığı | p95 < 500ms / 50 eş zamanlı; büyük import chunk'lı çalışıyor |
| 21 | Finans | Fatura finansmanı uygunluk motoru, FinancingApplication modeli, partner API adaptörü | Gömülü finansman | Uygunluk değerlendirme + stub partner başvuru akışı E2E |
| 22 | Benchmark | Anonim agregat (DSO/burn/DSO), opt-in KVKK akışı, benchmark endpoint, AI yorum | Sektör karşılaştırma | Opt-in org kendi DSO'sunu sektör medyanıyla görüyor |
| 23 | Vergi | KDV dönemsel hesap, TaxPeriod modeli, nakit zamanlama entegrasyonu, beyanname takvimi | KDV nakit motoru | KDV ödemesi forecast'e giriyor; 7 gün öncesi alert aktif |
| 24 | GTM | Onboarding wizard, usage metering, plan limitleri, SLA dashboard, pip-audit CI, DR playbook | Üretime & satışa hazır | Onboarding çalışıyor; plan limitleri uygulanıyor; DR belgeli |

---

---

## 4b. AY 4 — Tasarruf zekası + banka mutabakatı + agentic aksiyon + karar simülasyonu

> Hedef: "Observe"den "do"ya geçiş. Somut ROI rakamı (kaç TL tasarruf), otomatik tahsilat zinciri, what-if simülasyon. Kullanıcı artık ürüne ödeme gerekçesi bulabiliyor.

### Hafta 13 — Tasarruf zekası (abonelik tespiti + mükerrer ödeme + fiyat uyarısı)

- [ ] **T13.1** `savings/subscription_detector.py` — tekrarlayan işlemleri tespit et: `(counterparty_id, amount_range, period)` üçlüsünde kümeleme (pandas groupby + IQR tolerance); "muhtemel abonelik" olarak işaretle, aylık/yıllık toplam TL. Aynı tutardaki işlem aynı karşı taraftan 2+ ay üst üste → subscription flag.
- [ ] **T13.2** `savings/duplicate_payment_detector.py` — aynı fatura için yakın zaman aralığında (±3 gün) iki ödeme tespiti: `(org_id, counterparty_id, amount)` eşleşmesi; her mükerrer çift için `DuplicatePaymentAlert` oluştur.
- [ ] **T13.3** `savings/price_increase_detector.py` — aynı tedarikçiden gelen faturalarda birim fiyat artışı: son 3 ay ortalama fatura tutarı vs önceki 3 ay; % artış ve TL delta hesapla; `PriceIncreaseAlert` oluştur (eşik: config per org, varsayılan %10).
- [ ] **T13.4** `SavingsOpportunity` modeli (`opportunity_type: subscription/duplicate_payment/price_increase`, `potential_saving_amount Decimal`, `evidence JSONB`, `status: open/dismissed/actioned`) + Alembic migration. `org_id` + `created_at` zorunlu; Decimal/numeric(18,2).
- [ ] **T13.5** Celery beat task `scan_savings_opportunities` (haftalık Pazar 02:00); import sonrası da tetikle. Bulunan fırsatlar `SavingsOpportunity` tablosuna upsert (aynı hafta ikinci kez çalışırsa mükerrer kayıt oluşturma). Özet `AuditLog`'a yaz.
- [ ] **T13.6** `/savings/opportunities` endpoint (filtre: `opportunity_type`, `status`, tarih aralığı; org-scoped). `PATCH /savings/opportunities/{id}` — `dismiss` veya `action` güncelleme + AuditLog.
- [ ] **T13.7** Frontend `SavingsPage`: üstte özet KPI kartı ("Bu ay X TL tasarruf potansiyeli"), altında Tremor `Table` ile fırsat listesi — tip rozeti, tutar, "Görmezden Gel / İncele" butonları. `useSavingsOpportunities()` hook.
- [ ] **T13.8** Testler: `test_subscription_detector.py` (3 ay üst üste aynı tutar → flag, ayda bir → flag yok), `test_duplicate_payment.py`, `test_price_increase.py`; her biri unit + edge case.
- [ ] **DoD:** Seed verisiyle 3 tip fırsat da tetikleniyor; UI'da görünüyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 14 — Banka mutabakatı (bank reconciliation)

- [ ] **T14.1** `reconciliation/matcher.py` — banka `Transaction`'larını `Invoice`/`CashflowEntry` ile eşleştir. Eşleştirme algoritması: (1) tutar toleransı ±%1 (Decimal), (2) tarih penceresi ±3 takvim günü, (3) karşı taraf isim benzerliği (`difflib.SequenceMatcher` ≥ 0.7 veya `tax_id` tam eşleşme). Her eşleşmeye `match_score` (0–1) hesapla.
- [ ] **T14.2** `ReconciliationMatch` modeli (`transaction_id FK`, `invoice_id FK nullable`, `cashflow_entry_id FK nullable`, `match_score numeric(5,4)`, `status: auto_matched/confirmed/disputed/unmatched`, `confirmed_by UUID nullable`, `confirmed_at nullable`) + migration. Bir `transaction_id` birden fazla `ReconciliationMatch` satırında olmamalı — unique constraint `(org_id, transaction_id)`.
- [ ] **T14.3** `POST /reconciliation/run` — body: `{ date_from, date_to }` → Celery task `run_reconciliation(org_id, date_from, date_to)` tetikler; `ImportBatch` benzeri `status` izleme. Import sonrası da otomatik tetikle. AuditLog: `reconciliation.run`.
- [ ] **T14.4** `/reconciliation/matches` (org-scoped, filtre: `status`, `date_range`, `score_min`). `POST /reconciliation/matches/{id}/confirm` (OWNER/FINANCE) ve `/dispute` (sebep metni body'de) — AuditLog, `confirmed_by` güncelle.
- [ ] **T14.5** Frontend `ReconciliationPage`: üst satırda özet stat (eşleşen %, eşleşmeyen sayısı), altında filtrelenebilir tablo — her satırda transaction + fatura çifti, skor rozeti, "Onayla / İtiraz Et" butonu. `useReconciliation()` + `useConfirmMatch()` hooks.
- [ ] **T14.6** Testler: `test_matcher.py` — tam eşleşme, tutar toleransı, tarih penceresi dışı, karşı taraf isim benzerliği, eşleşme yok; org izolasyon testi.
- [ ] **DoD:** Otomatik eşleştirme çalışıyor; elle onay/itiraz AuditLog'a yazılıyor; eşleşmeyen işlemler listeleniyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 15 — Agentic aksiyon Faz 1 (AI dunning zinciri + WhatsApp)

- [ ] **T15.1** `ai/dunning_agent.py` — AR aging'e göre dunning zinciri stratejisi oluştur: her müşteri için (1) 1–7 gün gecikme: nazik hatırlatma, (2) 8–14 gün: resmi talep, (3) 15+ gün: son ihtar. Claude Sonnet ile karşı taraf adı + tutar + gecikme gün sayısı → kişiselleştirilmiş Türkçe mesaj metni üret. Guardrail: mesaj org verisi dışında kaynak içeremez; çıktı yalnızca `message_text` ve `tone`.
- [ ] **T15.2** `DunningSchedule` modeli (`invoice_id FK`, `counterparty_id FK`, `steps JSONB: [{step: 1, trigger_day: 1, tone: gentle, status: pending/sent/skipped}]`, `current_step int`, `status: active/completed/cancelled`) + migration.
- [ ] **T15.3** `core/channels/whatsapp.py` — Meta Cloud API (WhatsApp Business) entegrasyonu: `send_whatsapp_message(to_phone, template_name, params) -> bool`; fallback: e-posta (`core/alerting.py`'deki mevcut `_dispatch_email_sync`). Telefon numarası `Counterparty.phone` alanından — alan yoksa fallback.
- [ ] **T15.4** Celery beat task `process_dunning_schedules` (her gün 09:00); vadesi gelen adımlar için: AI mesaj üret → `ApprovalRequest` kuyruğuna ekle (aksiyon: `send_dunning_message`); onay sonrası `execute_dunning_step` task tetikle → WhatsApp/e-posta gönder → `DunningSchedule.steps[n].status = sent` → AuditLog.
- [ ] **T15.5** `POST /ar/{invoice_id}/dunning/start` — seçili fatura için `DunningSchedule` oluştur (OWNER/FINANCE). `GET /ar/dunning/schedules` — aktif zincirler listesi. `POST /ar/dunning/schedules/{id}/cancel` — iptal + AuditLog.
- [ ] **T15.6** Frontend `ARPage` genişletmesi: her worklist satırında "Dunning Başlat" butonu → modal (adım önizlemesi + "Başlat" onayı). `DunningStatusBadge` — active/completed/cancelled. `useDunningSchedules()` + `useStartDunning()` hooks.
- [ ] **T15.7** Testler: `test_dunning_agent.py` (Claude mock ile mesaj üretimi), `test_whatsapp.py` (Meta API mock), `test_process_dunning_schedules.py` (beat task + step tetikleme + ApprovalRequest oluşturma), `test_dunning_endpoints.py`.
- [ ] **DoD:** Vadesi geçmiş fatura için AI dunning mesajı oluşturulup onay kuyruğuna düşüyor; onay sonrası WhatsApp/e-posta gönderimi tetikleniyor; adım takibi çalışıyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 16 — Karar simülasyonu (what-if AI + forecast senaryoları)

- [ ] **T16.1** `forecast/simulation.py` — what-if motor: `SimulationInput` listesini (type: `revenue_change/cost_change/one_time`, `amount: Decimal`, `start_week: int`, `end_week: int | None`, `label: str`) mevcut `forecast/engine.py` baz çıktısına üst katar; senaryo başına haftalık delta hesapla. Decimal kesinliği korunur.
- [ ] **T16.2** `POST /ai/simulate` endpoint — body: `{ scenarios: list[SimulationInput] }` → `SimulationResult { base_forecast: list[WeeklyForecast], scenario_forecast: list[WeeklyForecast], crossover_week: int | null, runway_delta_weeks: float, scenarios_applied: int }`. OWNER/FINANCE rolü. AuditLog: `ai.simulation_run`.
- [ ] **T16.3** AI simülasyon yorumu: her `SimulationResult` için Claude Haiku ile "Senaryo X runway'i 3 hafta kısaltıyor — B senaryosunu öneririm" tarzı Türkçe özet; token bütçesi ≤ 500 token; `AuditLog`'a token sayısı + maliyet.
- [ ] **T16.4** `/ai/chat` tool entegrasyonu: `simulate_scenario` yeni tool (`tools.py`) — parametrik senaryo girişi → `POST /ai/simulate` çağrısı → sonucu yorumla; guardrail: model `amount` değerlerini kendisi üretemez, kullanıcıdan parse edilmeli.
- [ ] **T16.5** Frontend `SimulationPage`: sol panel senaryo formu (+ Gelir Değişikliği, + Maliyet, + Tek Seferlik; her satır: etiket, tutar, başlangıç haftası); sağ panel Tremor `LineChart` — baz (düz çizgi) vs senaryo (noktalı); altında "Nakit X. haftada sıfıra iniyor" uyarı banner. `useSimulation()` hook. `SimulationInput` tipi `apiTypes.ts`'e eklenir.
- [ ] **T16.6** Testler: `test_simulation_engine.py` — baz + tek senaryo + çoklu senaryo, crossover hesabı, runway delta, Decimal doğruluğu; `test_simulate_endpoint.py` — VIEWER 403, geçersiz senaryo tipi 422.
- [ ] **DoD:** "2 kişi işe alsam runway ne olur?" sorusu chat üzerinden veya UI'dan çalışıyor; sonuç Decimal-kesin ve org-scoped; `ruff` + `mypy` + `pytest` yeşil.

---

## 4c. AY 5 — Atıl nakit + ödeme akışı + karşı taraf riski + üretim ölçeği

> Hedef: İlk ödeme yapan müşterinin ihtiyaçları: tam ödeme döngüsü, risk görünürlüğü, yüksek yük altında sağlamlık.

### Hafta 17 — Atıl nakit optimizasyonu + FX zamanlama uyarısı

- [ ] **T17.1** `services/idle_cash.py` — atıl nakit tahmini: T8.2 `forecast/cashflow` çıktısından önümüzdeki 4 hafta içinde çıkış planlanmayan nakit miktarı (`expected_cash_out` = 0 haftalar). "Güvenli park edilebilecek tutar" = min(cari nakit, 4 haftalık serbest nakit) × config katsayısı (varsayılan 0.8). Decimal, org para birimi.
- [ ] **T17.2** `/cashflow/idle-cash` endpoint — `{ estimated_idle_amount: Decimal, currency: str, horizon_weeks: 4, assumption: str, suggestions: list[str] }`. Öneriler statik config'den (faiz aracı kısa açıklama, ör. "vadeli mevduat", "repo") — gerçek oran bağlantısı yok (Faz 2). OWNER/FINANCE rolü.
- [ ] **T17.3** `services/fx_timing.py` — FX işlem analizi: `Transaction.currency != Organization.base_currency` olanları tarih+tutar bazlı grupla; aynı dövizde giriş-çıkış çakışmasını tespit et (net pozisyon sıfırlanabilecek pencere). `FXTimingInsight { currency, net_exposure, closest_offset_window_days, potential_saving_estimate }` üret.
- [ ] **T17.4** FX eşik uyarısı: `Organization.fx_exposure_threshold_pct` (varsayılan %20) aşılınca `Alert` tablosuna `alert_type=fx_exposure` kaydı → mevcut alert dispatcher (Slack/e-posta) tetikle. Throttle: aynı currency için 24 saatte bir.
- [ ] **T17.5** `Organization` modeli güncellemesi: `fx_exposure_threshold_pct numeric(5,2) default 20` + `idle_cash_multiplier numeric(3,2) default 0.80` alanları + Alembic migration.
- [ ] **T17.6** Frontend: Dashboard'a "Atıl Nakit Tahmini" Tremor `Metric` kartı (tutar + "4 hafta ufku" notu) + "FX Maruziyeti" kartı (T8.6 mevcut karta "Zamanlama Penceresi" satırı ekle). `FXPage`'de yeni `TimingInsightCard` component. `useIdleCash()` + `useFXTiming()` hooks.
- [ ] **T17.7** Testler: `test_idle_cash.py` (sıfır çıkış → tam tutar, kısmi çıkış, çarpan), `test_fx_timing.py` (net pozisyon, çakışma penceresi), `test_fx_alert.py` (eşik aşımı → Alert oluştu, 24 saatte throttle).
- [ ] **DoD:** Atıl nakit tahmini UI'da görünüyor; FX eşik aşımı Slack/e-posta'ya düşüyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 18 — e-Fatura iş akışı + ödeme kapalı döngüsü

- [ ] **T18.1** `PATCH /invoices/{id}/status` endpoint — izin verilen geçişler: `OPEN→PAID`, `OPEN→CANCELLED`, `OPEN→DISPUTED`; OWNER/FINANCE rolü; AuditLog: `invoice.status_changed`. Geçersiz geçiş 422.
- [ ] **T18.2** `PaymentRecord` modeli (`invoice_id FK`, `transaction_id FK nullable`, `paid_amount numeric(18,2)`, `paid_date date`, `currency varchar(3)`, `notes text nullable`, `recorded_by UUID FK`) + Alembic migration. Kısmi ödeme desteklenir: aynı `invoice_id` için birden fazla `PaymentRecord`.
- [ ] **T18.3** `POST /invoices/{id}/payment` — ödeme kaydı akışı: (1) `PaymentRecord` oluştur, (2) `Invoice.paid_amount` (yeni alan) topla, (3) `paid_amount >= total_amount` ise `Invoice.status = PAID`, (4) ilgili `CashflowEntry.status = REALIZED` + `realized_date = paid_date`, (5) `mv_ar_aging` REFRESH tetikle. AuditLog: `invoice.payment_recorded`. Decimal kesinliği — `paid_amount` + mevcut `paid_amount` toplamı `total_amount`'u aşıyorsa 422.
- [ ] **T18.4** `services/invoice_template.py` — yeni fatura oluştur: `InvoiceCreateRequest` (counterparty_id, issue_date, due_date, lines: list[LineInput]) → UBL-TR 1.2 uyumlu XML üret (stdlib `xml.etree.ElementTree`); her kaleme KDV hesapla (rate configden); MinIO'ya kaydet; `Invoice` + `InvoiceLine` DB'ye yaz. `POST /invoices` endpoint, OWNER/FINANCE.
- [ ] **T18.5** e-Fatura outbound — `POST /invoices/{id}/send-efatura`: (1) fatura XML'ini MinIO'dan al (T18.4), (2) `ApprovalRequest` oluştur (`action=send_efatura`, `entity_id=invoice_id`), (3) AuditLog: `approval.requested`. Onay sonrası `execute_efatura_send` Celery task — gerçek entegratör API'si için stub (`EFaturaDispatcher` abstract class); log + AuditLog.
- [ ] **T18.6** Frontend `InvoicePage` (yeni detay sayfası): fatura başlığı (karşı taraf, tutar, durum), kalemler tablosu, "Ödeme Kaydet" modal (tutar, tarih, not), "e-Fatura Gönder" butonu (onay kuyruğuna düşer), durum zaman çizelgesi. `useRecordPayment()` + `useSendEFatura()` hooks.
- [ ] **T18.7** Testler: `test_payment_record.py` (kısmi, tam, aşan, CashflowEntry REALIZED, AR aging refresh), `test_invoice_template.py` (XML üretimi, KDV doğruluğu, MinIO mock), `test_invoice_status.py` (geçerli/geçersiz geçişler).
- [ ] **DoD:** Fatura ödeme kaydında CashflowEntry REALIZED oluyor; e-fatura XML üretiliyor; tüm aksiyonlar AuditLog'da; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 19 — Karşı taraf risk skorlama

- [ ] **T19.1** `risk/counterparty_scorer.py` — ödeme geçmişi bazlı risk skoru (0–100, düşük = iyi): bileşenler: ortalama gecikme gün (`avg_delay_days` ×2 puan), gecikme frekansı (`late_payment_ratio` %×0.5 puan), geciken toplam tutar oranı (`overdue_amount_ratio` %×0.3 puan), son 3 ay trendi (iyileşiyorsa −10, kötüleşiyorsa +10). `risk_band`: 0–25 = low, 26–50 = medium, 51–75 = high, 76–100 = critical.
- [ ] **T19.2** `CounterpartyRiskScore` modeli (`counterparty_id FK unique per org`, `score numeric(5,2)`, `risk_band varchar(8)`, `avg_delay_days numeric(6,1)`, `late_payment_ratio numeric(5,4)`, `overdue_amount_ratio numeric(5,4)`, `trend varchar(10)`, `factors JSONB`, `invoice_count int`, `calculated_at timestamp`) + migration. Unique constraint `(org_id, counterparty_id)`.
- [ ] **T19.3** `services/credit_limit.py` — öneri kredi limiti: `suggested_limit = 12 × avg_monthly_invoice_amount × (1 − late_payment_ratio) × (1 − overdue_amount_ratio)`. Decimal. `CounterpartyRiskScore.factors JSONB`'a kredi limiti önerisini de ekle.
- [ ] **T19.4** Celery beat task `recalculate_risk_scores` (Pazar 03:00, haftalık); import + ödeme kaydı sonrası ilgili counterparty için tetikle. `/counterparties` endpoint'i genişlet: `risk_score`, `risk_band`, `suggested_credit_limit` alanları (join ile); `/counterparties/{id}/risk` endpoint — tam `CounterpartyRiskScore` + son 6 ay ödeme geçmişi.
- [ ] **T19.5** AR worklist `/ar/worklist` güncellemesi: `sort_by=risk_band` seçeneği ekle (risk_band priority: critical>high>medium>low, aynı band içinde risk_score desc); sorgu `CounterpartyRiskScore` JOIN.
- [ ] **T19.6** Frontend: `CounterpartyListPage` — `RiskBadge` component (critical=kırmızı/high=turuncu/medium=sarı/low=yeşil); `CounterpartyDetailPage` ödeme geçmişi + risk skoru çubuk grafik + "Önerilen Kredi Limiti" kartı. AR Worklist'e risk_band filtre seçici ekle.
- [ ] **T19.7** Testler: `test_counterparty_scorer.py` — sıfır gecikme (skor=0), %100 gecikmeli (skor yüksek), trend bileşeni, band sınır değerleri; `test_credit_limit.py`; `test_risk_endpoints.py` (org izolasyon dahil).
- [ ] **DoD:** Her karşı taraf için risk skoru hesaplanıyor; AR worklist risk'e göre sıralanabiliyor; yüksek riskli müşteri UI'da kırmızı rozet gösteriyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 20 — Performans, ölçek & çok kiracılı sağlamlık

- [ ] **T20.1** Yavaş sorgu tespiti: test DB'sinde `EXPLAIN ANALYZE` ile tüm `/api/v1/` endpoint'leri gözden geçir; seq scan > 10k satır bulunanlar için Alembic migration ile composite index ekle: `(org_id, value_date)` on `transactions`, `(org_id, status)` on `invoices`, `(org_id, counterparty_id)` on `invoices`, `(org_id, created_at DESC)` on `approval_requests`, `(org_id, calculated_at)` on `counterparty_risk_scores`.
- [ ] **T20.2** Connection pool tuning: `api/app/db/session.py` — `pool_size=10, max_overflow=20, pool_pre_ping=True, pool_recycle=300`; Redis client pool `max_connections=50`; `docker-compose.yml`'de Postgres `max_connections=200` config.
- [ ] **T20.3** Chunked import: `ingestion/chunked_import.py` — 5k+ satırlı CSV'yi 1000'lik chunk'lara böl; her chunk `process_import_chunk` Celery task; `ImportBatch.chunk_count` alanı (migration); tüm chunk'lar bitince `process_import_batch` parent task `status=done`.
- [ ] **T20.4** Redis response cache: `core/cache.py` — `@cached(ttl=300, key_fn=...)` decorator; `GET /cashflow/position`, `GET /forecast/cashflow`, `GET /ar/aging` endpoint'leri cache'lenir; cache key = `f"org:{org_id}:{endpoint}:{params_hash}"`; import + ödeme kaydı sonrası cache invalidation (`cache.invalidate_org(org_id)`).
- [ ] **T20.5** Load test script `scripts/load_test.py` — `httpx.AsyncClient` ile 50 eş zamanlı kullanıcı × 10 temel endpoint; p95 latency < 500ms; sonuçları `load_test_report.json`'a yaz. CI'da çalıştırılmaz (lokal/staging), `Makefile`'a `make load-test` hedefi.
- [ ] **T20.6** Org izolasyon matrisi testi: `tests/test_org_isolation_matrix.py` — 10 org × 1000 işlem seed, her endpoint için çapraz-org sorgu → sıfır sonuç garantisi; otomatize, CI'da çalışır.
- [ ] **T20.7** `infra/guides/T20-performance-tuning.md` — DevOps rehberi: `pg_stat_statements` kurulumu, k3s resource limits (`api` 2 CPU/1 Gi, `worker` 1 CPU/512 Mi), Celery `worker_concurrency=4`, HPA config (CPU %70 eşiği), Redis `maxmemory-policy allkeys-lru`.
- [ ] **DoD:** Composite index'ler uygulanmış; Redis cache çalışıyor; 50 concurrent load test'te p95 < 500ms; org izolasyon matrisi yeşil; `ruff` + `mypy` + `pytest` yeşil.

---

## 4d. AY 6 — Gömülü finansman + peer benchmarking + KDV motoru + GTM hazırlığı

> Hedef: Gelir motoru (finansman komisyonu), ağ-etkisi başlangıcı (benchmark), TR'ye özgü en güçlü farklılaşma (KDV nakit zamanlama), ve ilk ödeme yapan müşteri için GTM hazırlığı.

### Hafta 21 — Gömülü finansman (fatura finansmanı uygunluk motoru + partner adaptörü)

- [ ] **T21.1** `financing/eligibility.py` — fatura finansmanı uygunluk değerlendirme: giriş kriterleri (org yaşı ≥ 3 ay, toplam işlem hacmi, son 3 ay gelir, gecikme oranı); uygun fatura filtresi (OPEN + SALES + vade ≤ 90 gün + karşı taraf risk_band ≠ critical). Çıktı: `EligibilityResult { eligible: bool, estimated_limit: Decimal, eligible_invoice_ids: list[UUID], ineligible_reasons: list[str] }`.
- [ ] **T21.2** `FinancingApplication` modeli (`type: invoice_financing/working_capital`, `requested_amount numeric(18,2)`, `eligible_invoices JSONB`, `status: draft/submitted/approved/rejected/disbursed`, `partner_ref varchar nullable`, `terms JSONB nullable`, `commission_rate numeric(5,4) nullable`, `disbursed_at timestamp nullable`, `repayment_due_date date nullable`) + migration. `org_id` + Decimal.
- [ ] **T21.3** `financing/partner_client.py` — abstract `FinancingPartner` base class (`check_eligibility`, `submit_application`, `get_status`, `get_webhook_payload`); `StubFinancingPartner` (test/dev) — deterministik yanıtlar config'den. Gerçek partner (Faz 2) aynı interface'i implement eder.
- [ ] **T21.4** `POST /financing/eligibility` — uygunluk özeti (OWNER rolü); AuditLog: `financing.eligibility_checked`. `POST /financing/apply` — `FinancingApplication` draft oluştur → `ApprovalRequest` kuyruğuna (`action=submit_financing_application`); onay sonrası `execute_financing_submit` Celery task → partner API → `status=submitted`.
- [ ] **T21.5** `GET /financing/applications` — org-scoped liste. `POST /financing/webhook` — partner'dan durum güncelleme (HMAC imza doğrulama); `FinancingApplication.status` güncelle + `CashflowEntry` (disbursed → REALIZED, repayment → EXPECTED) oluştur. AuditLog: `financing.status_updated`.
- [ ] **T21.6** Frontend `FinancingPage`: üstte "Uygunluk Kontrolü" butonu → sonuç kartı (limit, uygun fatura sayısı, değil ise neden); "Başvur" formu (istenen tutar, açıklama); durum zaman çizelgesi (draft/submitted/approved/disbursed). `useFinancingEligibility()` + `useFinancingApplications()` hooks.
- [ ] **T21.7** Testler: `test_eligibility.py` — kriter sınır değerleri, Decimal hassasiyeti; `test_financing_endpoints.py` (VIEWER 403, onay kapısı, stub partner); `test_financing_webhook.py` (HMAC doğrulama, durum geçişleri, CashflowEntry oluşturma).
- [ ] **DoD:** Uygunluk değerlendirme çalışıyor; stub partner ile başvuru E2E tamamlanıyor; webhook durum güncelleme ve CashflowEntry oluşturma çalışıyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 22 — Peer benchmarking (anonim agregat + sektör karşılaştırma)

- [ ] **T22.1** `benchmarking/aggregator.py` — anonim agregat hesaplama: DSO (Days Sales Outstanding = ortalama `ReconciliationMatch.confirmed_date − invoice.issue_date`), `burn_rate_ratio` (aylık çıkış / aylık giriş), `avg_invoice_value`, `payment_delay_days` (ortalama gecikme); sektör × boyut bandı gruplandırma. KVKK: `org_id` asla havuz payload'ına girmez; k-anonimity: bir hücrede < 5 org varsa hücre yayınlanmaz.
- [ ] **T22.2** `OrgBenchmarkConsent` modeli (`org_id FK unique`, `consented bool default false`, `consented_at timestamp nullable`, `consented_by UUID FK`) + migration. `BenchmarkSnapshot` modeli (`sector varchar`, `size_band varchar`, `metric_name varchar`, `p25/p50/p75/p90 numeric(18,4)`, `org_count int`, `calculated_at timestamp`). Unique constraint `(sector, size_band, metric_name, calculated_at::date)`.
- [ ] **T22.3** Celery beat task `compute_benchmarks` (Pazar 04:00, haftalık); sadece `OrgBenchmarkConsent.consented=true` org'lar dahil. `/benchmarks/my-position` endpoint — org'un anlık metriklerini ilgili sektör/boyut bandının `BenchmarkSnapshot` ile karşılaştır; `{ metric, org_value, p25, p50, p75, percentile_rank }` listesi döner.
- [ ] **T22.4** AI benchmark yorumu: `/benchmarks/my-position` yanıtına opsiyonel `?include_ai_summary=true` parametresi; Claude Haiku ile "DSO'nuz sektör medyanının 12 gün üzerinde — AR worklist'inizi gözden geçirmenizi öneririm" tarzı Türkçe özet (≤ 400 token). AuditLog: `ai.benchmark_summary`.
- [ ] **T22.5** Frontend `BenchmarkPage`: üstte opt-in toggle ("Verilerimi anonim olarak paylaş") → kaydet butonu → `OrgBenchmarkConsent` güncelle; opt-in sonrası gauge panel — DSO, burn rate, ödeme gecikmesi her biri için org değeri + sektör p25/p50/p75 bantlı yatay gauge (Tremor); altında AI yorum kartı. `useBenchmarkConsent()` + `useMyBenchmark()` hooks.
- [ ] **T22.6** Settings sayfasına "Veri Paylaşımı" bölümü ekle: opt-in/out toggle, son güncelleme tarihi, "Ne paylaşılıyor?" açıklama accordion (KVKK şeffaflığı).
- [ ] **T22.7** Testler: `test_aggregator.py` — k-anonimity eşiği (4 org → hücre yayınlanmaz, 5 org → yayınlanır), Decimal hassasiyeti; `test_benchmark_endpoints.py` (consent kontrolü, org izolasyon — başka org'un ham verisi sızmamalı); `test_benchmark_consent.py`.
- [ ] **DoD:** Opt-in org'ların anonim metrikleri havuzlanıyor; kendi DSO'sunu sektör medyanıyla görebiliyor; k-anonimity çalışıyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 23 — KDV nakit zamanlama motoru + GİB beyanname takvimi

- [ ] **T23.1** `tax/kdv_calculator.py` — dönemsel KDV hesabı: giriş KDV = satın alınan faturaların `InvoiceLine.tax_amount` toplamı (direction=PURCHASE); çıkış KDV = satılan faturaların toplamı (direction=SALES); `net_vat = output_vat − input_vat`; net > 0 → ödenecek, net < 0 → iade alınacak. Dönem: aylık (`period_month`) veya üç aylık (config per org).
- [ ] **T23.2** `TaxPeriod` modeli (`period_start date`, `period_end date`, `period_type: monthly/quarterly`, `output_vat numeric(18,2)`, `input_vat numeric(18,2)`, `net_vat numeric(18,2)`, `status: open/calculated/filed/paid`, `declaration_due_date date`, `payment_due_date date`, `filed_at timestamp nullable`, `notes text nullable`) + Alembic migration. Unique `(org_id, period_start, period_type)`.
- [ ] **T23.3** KDV beyanname takvimi config: `tax/gib_calendar.py` — TR KDV kuralları: aylık mükellef → sonraki ayın 26'sı beyan, 26'sı ödeme; üç aylık → dönem bitimini izleyen ayın 24'ü beyan, 24'ü ödeme; 26/24 iş günü değilse bir sonraki iş günü (resmi tatil listesi: `tax/tr_holidays.py`, yıllık config). `calculate_due_dates(period_start, period_end, period_type) → (declaration_due, payment_due)`.
- [ ] **T23.4** KDV → CashflowEntry entegrasyonu: `TaxPeriod` oluşturulduğunda/güncellediğinde `net_vat > 0` ise `CashflowEntry(status=EXPECTED, amount=-net_vat, expected_date=payment_due_date, category="kdv_payment", source_ref=tax_period_id)` upsert; `net_vat < 0` ise iade beklentisi `(amount=+abs(net_vat), category="kdv_iade")`. Forecast otomatik güncellenir.
- [ ] **T23.5** Celery beat task `calculate_tax_periods` (ayın 1'i 01:00) — tamamlanan dönem için `TaxPeriod` hesapla + `CashflowEntry` oluştur. Alert: `payment_due_date` − bugün ≤ 7 gün → `Alert(alert_type=tax_due, message="KDV beyanname tarihi X gün kaldı")` → mevcut dispatcher.
- [ ] **T23.6** `GET /tax/kdv-summary` — dönem listesi (filtre: year, period_type); `GET /tax/upcoming-payments` — önümüzdeki 90 gün içinde beyanname/ödeme tarihleri (KDV + ileride SGK vb. için genişletilebilir yapı); `PATCH /tax/periods/{id}` — `status` güncelle (filed/paid + not) + AuditLog.
- [ ] **T23.7** Frontend `TaxPage`: üstte "Yaklaşan Vergi Ödemeleri" alert banner (kırmızı ≤7 gün, sarı ≤14 gün); dönemler tablosu (Ocak–Aralık, durum rozeti); takvim view (Tremor `Calendar` veya özel grid — her ay beyan ve ödeme tarihlerini işaretli); seçili döneme tıklandığında detay modal (giriş/çıkış KDV, net, durum güncelle). `useTaxPeriods()` + `useUpcomingTaxPayments()` hooks. AppShell'e "Vergi" nav linki ekle.
- [ ] **T23.8** Testler: `test_kdv_calculator.py` (sıfır fatura, sadece PURCHASE, sadece SALES, karma; Decimal doğruluğu); `test_gib_calendar.py` (aylık/üç aylık, hafta sonu, resmi tatil); `test_tax_cashflow_integration.py` (ödenecek KDV → negatif CashflowEntry, iade → pozitif); `test_tax_alert.py` (7 gün uyarısı, throttle).
- [ ] **DoD:** KDV dönemsel hesap çalışıyor; vergi ödemesi forecast'e negatif CashflowEntry olarak giriyor; 7 gün uyarısı alert gönderiyor; `ruff` + `mypy` + `pytest` yeşil.

### Hafta 24 — Production hardening, onboarding wizard & GTM hazırlığı

- [ ] **T24.1** `OnboardingChecklist` modeli (`steps JSONB: list[{key, title, completed, completed_at}]`, `completed_steps_count int`, `is_complete bool`) + `POST /onboarding/complete-step` + `GET /onboarding/status` endpoint. Adımlar: `upload_bank_statement`, `upload_invoice`, `view_dashboard`, `ask_ai_cfo`, `receive_first_alert`, `set_alert_preferences`. Her adım ilgili aksiyon tamamlandığında otomatik işaretlenir (signal'lar: import başarısı, AI chat, alert ack).
- [ ] **T24.2** Frontend `OnboardingPage`: dikey adım listesi (tamamlanan = yeşil tik, aktif = mavi halka, bekleyen = gri); her adım için kısa açıklama + "Git" linki; tüm adımlar tamamlanınca konfeti animasyonu (canvas-confetti) + "Demo verisi yükle" butonu (seed endpoint çağırır). `AppShell`'e yeni org için onboarding banner ekle (tüm adımlar tamamlanana kadar göster).
- [ ] **T24.3** `UsageMetric` modeli (`metric_type: ai_queries/imports/users/api_calls`, `period_start date`, `period_end date`, `value int`, `org_id FK`) + migration. Günlük Celery beat task `aggregate_usage_metrics` — mevcut tablolardan sayıları topla. `/billing/usage` endpoint — cari ay kullanımı + plan limitine göre kalan. OWNER rolü.
- [ ] **T24.4** Plan limit zorlama: `Organization.plan: free/starter/pro` alanı (migration). `core/plan_limits.py` — `PlanLimits` config (free: AI 10 sorgu/gün, import 5 MB/ay, 2 kullanıcı; starter: 100 sorgu/gün, 50 MB, 5 kullanıcı; pro: sınırsız). FastAPI middleware: limit aşımında `HTTP 402 Payment Required` + `{"detail": "Plan limitine ulaşıldı", "upgrade_url": "/billing"}`. Limit kontrolü idempotent (önce kontrol, sonra aksiyon).
- [ ] **T24.5** `GET /admin/health` — SUPER_ADMIN rolü (yeni `UserRole.SUPER_ADMIN` + migration); tüm servis sağlık özeti: DB bağlantı süresi, Redis ping, Celery son beat zamanı, MinIO erişim, son 24h import başarı oranı, son 24h hata sayısı (5xx), aktif org sayısı, toplam işlem sayısı.
- [ ] **T24.6** Güvenlik pipeline güncellemesi: CI'ya `pip-audit` job ekle (`uv run pip-audit --format=json --output=audit.json`; kritik CVE → CI fail); `pnpm audit --audit-level=high` frontend job'a ekle. `infra/guides/T24-dependency-audit.md` — haftalık audit rutini + CVE nasıl düzeltilir.
- [ ] **T24.7** `infra/guides/T24-dr-playbook.md` — disaster recovery rehberi: Postgres pg_dump → MinIO yedekleme (Celery task, günlük 03:30), yedekten geri yükleme adımları, Redis `BGSAVE`/dump.rdb → MinIO, MinIO bucket replikasyon kontrolü; RTO hedefi ≤ 2 saat, RPO hedefi ≤ 24 saat. Adım adım test senaryosu (staging'de çalıştır, prod'da kontrol et).
- [ ] **T24.8** E2E smoke test güncellemesi `tests/test_e2e_smoke.py` — Hafta 12 senaryolarına ek: tasarruf fırsatı API, mutabakat çalıştırma, simülasyon endpoint, uygunluk kontrolü, KDV özeti, onboarding status; toplamda ≥ 15 E2E senaryo.
- [ ] **DoD:** Onboarding wizard uçtan uca çalışıyor; plan limitleri 402 dönüyor; `pip-audit` + `pnpm audit` CI'da yeşil; DR playbook belgeli; E2E smoke ≥ 15 senaryo yeşil; 24 haftalık roadmap tamamlandı.

---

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

---

## 9. AY 7-8 — Ramp + Meow Katmanı: Spend Controls · MCP Server · Agentic Ödeme · ERP

> **İlham kaynakları:** Ramp (spend kontrol + vendor intelligence + muhasebe entegrasyonu) ve Meow Technologies (MCP-native agentic banking, onay-kapısı mimarisi). Bu faz "finansal asistan"dan "finansal işletim sistemi"ne geçiştir: Finspace artık sadece analiz yapmaz, icra da eder — ama her zaman insan onay kapısı arkasında.
>
> **Önkoşul:** Hafta 18 (PaymentRecord + ödeme kaydı) ve Hafta 21 (gömülü finansman stub) tamamlanmış olmalı.

---

### Hafta 25 — MCP Server (Meow ilhamı)

**Hedef:** Finspace'i herhangi bir AI agent'ın doğrudan tüketebileceği MCP-native bir finansal altyapıya dönüştür. Meow Technologies'in yaptığı gibi: Claude, ChatGPT, Cursor, Gemini — hangisi bağlanırsa bağlansın Finspace'in tüm kapasitesine erişebilsin.

- [ ] **T25.1** `mcp/server.py` — FastMCP tabanlı MCP server. Mevcut `ai/tools.py`'deki 5 salt-okunur tool'u (get_cash_position, query_transactions, get_forecast, list_anomalies, get_ar_aging) MCP tool olarak expose et. Her tool org-scoped, parametrik, ham SQL yok.
- [ ] **T25.2** Yazma tool'ları (onay kapısı arkasında): `create_approval_request(action, payload)` — agent doğrudan ödeme/aksiyon tetikleyemez; yalnızca `ApprovalRequest` oluşturabilir. İnsan onaylamadan hiçbir şey icra edilmez. Bu, Meow'un "no agent can move money unilaterally" prensibinin TR uyarlamasıdır.
- [ ] **T25.3** `GET /mcp/manifest` — agent keşif endpoint'i: hangi tool'lar var, hangi parametreler, hangi roller gerekli. JSON-LD schema.
- [ ] **T25.4** Kimlik doğrulama: MCP bağlantısı için `api_key` (org bazlı, rotasyonlu). `OrgApiKey` modeli + migration + `/settings/api-keys` endpoint'i (OWNER only).
- [ ] **T25.5** Frontend: Settings'te "API & MCP" sekmesi — API key oluştur/iptal, MCP bağlantı kılavuzu (Claude Desktop config snippet, Cursor config snippet), canlı bağlantı testi butonu.
- [ ] **T25.6** Audit: her MCP tool çağrısı `AuditLog`'a (`actor: api_key_id`, `action: mcp.tool_call`, `payload: {tool, params, tokens}`). Token maliyet takibi.
- [ ] **T25.7** Testler + güvenlik: org izolasyon testi (başka org'un API key'i başka org verisine erişemez), rate limit (100 req/dk per key), payload injection testi.
- [ ] **DoD:** Claude Desktop'a Finspace MCP server bağlanıp "bu ayki burn rate nedir?" sorusu doğru veri döndürüyor; yazma tool'u `ApprovalRequest` oluşturuyor ama icra etmiyor; `ruff` + `mypy` + `pytest` yeşil.

---

### Hafta 26 — Spend Controls + Bütçe Motoru (Ramp ilhamı)

**Hedef:** Ramp'in en güçlü özelliği: gerçek zamanlı harcama limitleri. Kategori veya departman bazında bütçe koy, aşınca agent veya alert tetikle. Finspace'te işlemler zaten var — bütçe motoru onların üzerine oturur.

- [ ] **T26.1** `Budget` modeli (`org_id`, `name`, `category str|null`, `period: monthly|quarterly|annual`, `amount Decimal`, `alert_threshold_pct numeric(5,2)` default 80, `status: active|paused`) + `BudgetUsage` view (mevcut Transaction toplamından türetilmiş) + Alembic migration.
- [ ] **T26.2** Celery beat task `check_budget_thresholds` (günlük 08:00): her aktif Budget için son dönem harcamasını hesapla; `alert_threshold_pct` aşılınca `Alert` oluştur (`alert_type: budget_exceeded`, severity: medium→high→critical eşiğe göre); throttle: aynı budget için 24 saatte bir.
- [ ] **T26.3** `/budgets` CRUD endpoint'leri (OWNER/FINANCE). `GET /budgets/{id}/usage` — dönem bazlı gerçekleşen vs bütçe karşılaştırması.
- [ ] **T26.4** AI CFO tool entegrasyonu: `check_budget_status(category?)` yeni tool — agent "bu ay pazarlama bütçemizin kaçta kaçı doldu?" sorusunu yanıtlayabilir.
- [ ] **T26.5** Frontend `BudgetsPage`: bütçe oluştur/düzenle formu, kullanım progress bar'ları (yeşil→sarı→kırmızı eşiğe göre), alert durumu göstergesi. `useBudgets()` hook.
- [ ] **T26.6** Testler: `test_budget_thresholds.py` — eşik altında alert yok, eşik üstünde alert var, throttle 24 saat, org izolasyon.
- [ ] **DoD:** Aylık 50.000 TL kira bütçesi tanımlandığında %80 dolunca Slack alert gidiyor; AI CFO doğru yanıt veriyor; `ruff` + `mypy` + `pytest` yeşil.

---

### Hafta 27 — Vendor Intelligence (Ramp ilhamı)

**Hedef:** Ramp'in "vendor management" özelliği — tedarikçilerin merkezi yönetimi, harcama geçmişi, sözleşme tarihleri ve AI fiyat müzakere önerileri. TR'de büyük fırsat: KOBİ'ler tedarikçi bazında harcamasını hiç analiz etmiyor.

- [ ] **T27.1** `Vendor` modeli (mevcut `Counterparty` üzerine genişletme): `contract_end_date date|null`, `payment_terms_days int|null`, `category str|null`, `tags JSONB`, `notes text|null` alanları + migration. `Counterparty` → `Vendor` 1:1 ilişki (ya da extend mevcut modeli).
- [ ] **T27.2** `vendor/analyzer.py` — Celery task: her vendor için son 6 ay harcama analizi: (1) aylık ortalama + trend, (2) fiyat artışı (T13.3 ile entegre), (3) ödeme vadesi vs gerçekleşen gecikme (on-time payment rate). `VendorInsight` JSONB alanına yaz.
- [ ] **T27.3** AI müzakere önerisi: `POST /vendors/{id}/negotiation-brief` — Claude Haiku ile tedarikçi harcama geçmişini analiz et, Türkçe müzakere tavsiyesi üret ("Bu tedarikçiyle 18 aylık sözleşme imzalarsan %8 indirim talep edebilirsin"). Guardrail: yalnızca org verisi kullanılır. AuditLog: `ai.vendor_negotiation_brief`.
- [ ] **T27.4** `/vendors` endpoint'leri: list (kategori/tag filtreli), get, patch (contract_end_date, payment_terms vb.). `GET /vendors/{id}/spend-history` — aylık harcama grafiği verisi.
- [ ] **T27.5** Frontend `VendorsPage`: vendor listesi (harcamaya göre sıralı), her vendor'da spend spark line, sözleşme bitiş tarihi uyarısı (30 gün kala sarı), "AI Müzakere Brief'i" butonu → modal.
- [ ] **T27.6** Testler: `test_vendor_analyzer.py` — trend hesabı, fiyat artışı entegrasyonu, on-time rate; mock Claude ile müzakere brief.
- [ ] **DoD:** En büyük 10 tedarikçi liste + spend trend görünüyor; AI müzakere brief'i üretiyor; sözleşme bitiş uyarısı çalışıyor; `ruff` + `mypy` + `pytest` yeşil.

---

### Hafta 28 — ERP & Muhasebe Entegrasyonu (Ramp ilhamı)

**Hedef:** Ramp QuickBooks/NetSuite'e bağlanır; biz TR'nin muhasebe yazılımlarına bağlanırız. Logo Tiger, Mikro, Netsis — bu üçü TR KOBİ pazarının %80'ini kapsar. Çift taraflı değil, tek yön: Finspace işlemlerini muhasebeye gönder.

- [ ] **T28.1** `integrations/erp/` dizini + abstract `ERPConnector` base class: `push_transactions(transactions: list[Transaction]) -> PushResult`, `push_invoices(invoices: list[Invoice]) -> PushResult`. Connector pattern — her ERP ayrı modül.
- [ ] **T28.2** `integrations/erp/logo_tiger.py` — Logo Tiger REST API adaptörü (stub + gerçek implementasyon). Finspace Transaction → Logo muhasebe fişi mapping. `OrgIntegration` modeli (`erp_type: logo|mikro|netsis|excel_export`, `config JSONB`, `last_sync_at datetime|null`) + migration.
- [ ] **T28.3** `integrations/erp/excel_export.py` — ERP entegrasyonu olmayan şirketler için: seçilen tarih aralığındaki işlem + fatura verisi → standart muhasebe Excel formatı (mizan şablonu). `GET /integrations/export/excel` endpoint.
- [ ] **T28.4** Celery task `sync_to_erp` — günlük gece 02:00; yeni işlem + faturaları entegre ERP'ye push et; `OrgIntegration.last_sync_at` güncelle; hata → alert. `POST /integrations/{type}/sync` — manuel tetikleme (OWNER only).
- [ ] **T28.5** Frontend Settings'te "Entegrasyonlar" sekmesi: ERP seç (Logo/Mikro/Netsis/Excel), config alanları (API URL, key), son sync durumu, manuel sync butonu, Excel export CTA (entegrasyon yoksa).
- [ ] **T28.6** Testler: `test_logo_tiger_adapter.py` (mock HTTP), `test_excel_export.py` (output format), `test_erp_sync_task.py` (happy path + partial failure + retry).
- [ ] **DoD:** Logo Tiger'a test bağlantısı yapılıyor; Excel export 50 işlemli dosya üretiyor; sync task schedule'a bağlı; `ruff` + `mypy` + `pytest` yeşil.

---

### Hafta 29 — Agentic Ödeme İcra Katmanı (Meow ilhamı)

**Hedef:** Meow'un en kritik özelliği: agent'lar ödeme oluşturabilir, ama insan onaylamadan hiçbiri icra edilmez. Bunu Türk bankacılık altyapısıyla hayata geçir. Açık bankacılık API'si (BKM, Garanti/İş/Yapı Kredi partner) üzerinden.

- [ ] **T29.1** `payments/executor.py` — abstract `PaymentExecutor` base class: `initiate_payment(amount, currency, iban, description) -> PaymentIntent`, `confirm_payment(intent_id) -> PaymentResult`. Partner bank adaptörü (Garanti API veya BKM OpenBanking stub).
- [ ] **T29.2** `PaymentIntent` modeli (`org_id`, `amount Decimal`, `currency`, `recipient_iban`, `description`, `status: pending_approval|approved|executing|completed|failed|cancelled`, `approval_request_id FK`, `bank_ref str|null`, `executed_at datetime|null`) + migration.
- [ ] **T29.3** Akış: AI agent veya kullanıcı → `POST /payments/intent` → `PaymentIntent(status=pending_approval)` → otomatik `ApprovalRequest` oluştur → OWNER onaylar → `execute_payment` Celery task → banka API → `status=completed` → `CashflowEntry(REALIZED)` → AuditLog.
- [ ] **T29.4** MCP tool entegrasyonu (T25 üzerine): `initiate_payment(amount, iban, description)` yeni MCP tool — agent çağırabilir, ama yalnızca `PaymentIntent` oluşturur; onay otomatik ApprovalRequest'e düşer. "No agent can move money unilaterally" — bu satır Finspace'in güvenlik manifestosudur.
- [ ] **T29.5** Frontend `PaymentsPage`: bekleyen ödeme intentleri listesi, her satırda tutar + alıcı IBAN + açıklama + kaynak (AI agent / manual), "Onayla / Reddet" butonları. Onay sonrası gerçek zamanlı durum (executing → completed).
- [ ] **T29.6** Testler: `test_payment_executor.py` (mock bank API, happy path, timeout, insufficient funds), `test_payment_approval_flow.py` (intent → approval → execute akışı), org izolasyon.
- [ ] **DoD:** AI agent MCP üzerinden ödeme intent'i oluşturuyor; OWNER onaylıyor; stub banka API'sine execute gidiyor; CashflowEntry REALIZED oluyor; `ruff` + `mypy` + `pytest` yeşil.

---

### Hafta 30 — Sanal Kurumsal Kart (Ramp + Meow ilhamı)

**Hedef:** Ramp'in çekirdek ürünü sanal kart; Meow da agent'lara kart çıkarabiliyor. Finspace için partner BIN sponsoru (Mastercard/Visa program manager) üzerinden sanal kart ihraç et. Her karta spend limit + kategori kısıtı + onay politikası bağla.

- [ ] **T30.1** `VirtualCard` modeli (`org_id`, `holder_name`, `last4 str`, `expiry date`, `card_limit Decimal`, `category_restriction str|null`, `status: active|frozen|cancelled`, `partner_card_id str`, `created_by UUID FK`) + migration. BIN sponsor partner API adaptörü (stub).
- [ ] **T30.2** `cards/issuer.py` — partner API üzerinden sanal kart ihraç: `issue_card(org_id, holder, limit, category) -> VirtualCard`. Kart ihracı `ApprovalRequest` gerektirmez (OWNER doğrudan tetikler), ama kart limit artışı gerektirir.
- [ ] **T30.3** Kart harcaması → Transaction akışı: partner webhook → `Transaction(source=virtual_card, card_id)` → mevcut anomali/bütçe motoruna beslenir. Kart bazlı harcama analizi T27'deki vendor intelligence ile entegre.
- [ ] **T30.4** MCP tool: `issue_virtual_card(holder, limit, category)` — agent kart çıkarabilir (OWNER onayı gerekli); `freeze_card(card_id)` — agent kartı dondurabilir (onaysız, reversible aksiyon). Meow'un "fiziksel ve sanal kart çıkarma" capability'sinin TR uyarlaması.
- [ ] **T30.5** Frontend `CardsPage`: aktif kartlar listesi (son 4 hane, limit, kullanım progress), yeni kart oluştur modal (ad, limit, kategori kısıtı), dondur/iptal aksiyonları, kart bazlı harcama grafiği.
- [ ] **T30.6** Testler: `test_card_issuer.py` (mock partner API), `test_card_transaction_webhook.py` (webhook → Transaction), `test_card_budget_integration.py` (kart harcaması bütçeyi düşürüyor).
- [ ] **DoD:** OWNER sanal kart çıkarıyor; partner webhook ile harcama Transaction olarak geliyor; bütçe motoru kart harcamasını sayıyor; AI agent MCP üzerinden kart dondurabilir; `ruff` + `mypy` + `pytest` yeşil.

---

## 10. Güncellenen Tablo (Hafta 25-30)

| Hafta | Faz | Ana teknik görevler | Ürün çıktısı | İlham |
|---|---|---|---|---|
| 25 | MCP | FastMCP server, org API key, onay-kapısı tool, audit | Finspace'i AI agent'ların tüketebileceği finansal OS'e dönüştür | Meow ⭐ |
| 26 | Kontrol | Budget modeli, threshold alert, beat task, AI CFO tool | Gerçek zamanlı harcama limitleri + bütçe aşımı uyarısı | Ramp ⭐ |
| 27 | Vendor | Vendor modeli, harcama analizi, AI müzakere brief, ERP linking | Tedarikçi zekası + fiyat müzakere AI önerileri | Ramp |
| 28 | ERP | Logo Tiger adaptörü, Excel export, nightly sync task | TR muhasebe yazılımlarına (Logo/Mikro/Netsis) otomatik gönderim | Ramp |
| 29 | Ödeme | PaymentIntent, banka adaptörü, MCP ödeme tool, onay akışı | Agent'lar ödeme başlatır; insan onaylar; banka icra eder | Meow ⭐ |
| 30 | Kart | VirtualCard, BIN partner, webhook→Transaction, kart MCP tool | Sanal kurumsal kart ihracı; agent'lar kart dondurabilir | Ramp + Meow ⭐ |

---

## 11. Güncellenen Farklılaşma Fikirleri (§8.1'e ek)

- **I · MCP-native agentic banking** *(Meow ilhamı)* — Finspace sadece insan CFO'lara değil, AI agent'lara da hizmet verir. Her finansal aksiyon MCP tool olarak expose edilir; agent'lar icra yetkisi değil sadece "intent oluşturma" yetkisi alır. Sonuç: Meow'un ABD'de yaptığını Finspace TR'de yapar — yerel vergi/e-Fatura zekasıyla birlikte.
- **J · Spend controls + sanal kart** *(Ramp ilhamı)* — Bütçe motoru + kategori limiti + sanal kart: CFO harcamayı analiz etmekten çıkar, kontrol etmeye başlar. Ramp'in moat'u burada — Finspace bunu TR bankacılık altyapısıyla (BKM, partner BIN) hayata geçirir.

### Güncellenmiş zaman dilimi

| Faz | Kaynak | Yetenek | Karar mantığı |
|---|---|---|---|
| **24 hafta (mevcut)** | A–H | Tüm MVP + Ramp benzeri tasarruf + agentic tahsilat + gömülü finans | Mevcut plan korunuyor |
| **+Hafta 25** | I ⭐ | MCP Server — Finspace'i AI agent'ların finansal OS'i yap | Meow'un kanıtladığı: agent-native banking gerçek talep görüyor |
| **+Hafta 26** | J | Spend controls + bütçe motoru | Ramp'in en kopilanmış özelliği; CFO'nun ilk "evet" dediği şey |
| **+Hafta 27** | J | Vendor intelligence + AI müzakere brief | Ramp savings'in TR versiyonu; somut TL kazanımı |
| **+Hafta 28** | — | ERP entegrasyonu (Logo/Mikro/Netsis) | TR'de muhasebe entegrasyonu = zorunlu; Excel export = quick win |
| **+Hafta 29** | I ⭐ | Agentic ödeme icra (onay kapısı ile) | Meow'un killer feature'ı; Finspace'te approval queue altyapısı zaten var |
| **+Hafta 30** | I+J ⭐ | Sanal kurumsal kart (BIN partner) | Ramp + Meow birleşimi; uzun vadeli gelir motoru |
