# Finspace.ai — Claude Code proje hafızası

> Bu dosyayı KISA tut (~60 satır hedefi). Detaylı kurallar `.claude/rules/` altında path-scope'lu; domain terimleri `DOMAIN_GLOSSARY.md`'de; görev listesi `finspace-mvp-roadmap.md`'de.

## Ürün
B2B AI CFO. Türkiye KOBİ/startup için: nakit görünürlüğü, 13 haftalık forecast, anomali → alert, doğal dil AI CFO sorgu. İlk pazar TR; ana veri kaynakları banka ekstresi + e-Fatura. Ayrışma: yerel entegrasyon + "parayla bir şey yap" katmanı (bkz. roadmap §8).

## Stack (değiştirme, önce sor)
Python 3.12 · FastAPI · SQLAlchemy 2.0 (async) · Alembic · Celery + Redis ·
PostgreSQL 16 · React + Vite + TS + Tremor · Anthropic Claude API (Haiku + Sonnet) ·
pandas + River · Grafana + Prometheus + Loki · k3s · uv (python) · pnpm (web).

## Monorepo
- `api/` — FastAPI backend
- `web/` — React frontend
- `infra/` — k3s + docker + observability
Alt-dizine özel kurallar için `.claude/rules/*.md` (path-scope'lu) geçerlidir.

## Komutlar
- Backend test: `cd api && uv run pytest`
- Lint + type: `cd api && uv run ruff check . && uv run mypy app`
- Migration: `cd api && uv run alembic revision --autogenerate -m "msg" && uv run alembic upgrade head`
- Seed (dev data): `cd api && uv run python -m scripts.seed`
- Frontend: `cd web && pnpm dev | pnpm build | pnpm lint`
- Lokal stack: `docker compose up -d`

## Bozulmazlar (tüm repo)
- Parasal değer = `Decimal` / `numeric(18,2)`. Float ile para hesaplama YASAK.
- Her DB sorgusu `org_id` ile scope edilir. Org sızıntısı = kritik hata.
- AI tool'ları salt-okunur + parametrik. Modele ham SQL ürettirme.
- Her yazma / AI / anomali aksiyonu `AuditLog`'a (append-only) yazılır.
- Para hareketi / dış aksiyon insan onayı olmadan yürümez.
- Secret koda / bu dosyaya / sohbete KONULMAZ → `.env` veya k3s secret.
- Veri AB bölgesinde (Hetzner/Frankfurt). KVKK: PII minimizasyonu + log maskeleme.

## "Bitti" tanımı (DoD)
Bir görev, ilgili testler + `ruff` + `mypy` yeşil olmadan tamamlanmış sayılmaz.

## Çalışma tarzı
- Büyük görevden önce plan modu (`/plan`). Küçük, anlamlı commit'ler.
- Yeni görevde `/clear`; ilgisiz bağlamı taşıma. Roadmap'i hafta hafta besle.
- Mikro-yönetme bekleme: hata/test çıktısı verilirse kök nedeni bul ve düzelt.
- Belirsizlikte varsayımı koda gömme — sor.
- Domain terimi geçtiğinde `DOMAIN_GLOSSARY.md`'deki tanımı/ismi kullan.

## Referanslar
- Yol haritası + görevler: `finspace-mvp-roadmap.md`
- Domain sözlüğü: `DOMAIN_GLOSSARY.md`
- Detaylı kurallar: `.claude/rules/money-and-data.md`, `.claude/rules/ai-guardrails.md`, `.claude/rules/frontend.md`
