# Finspace.ai

B2B AI CFO. 

## Stack

Python 3.12 · FastAPI · SQLAlchemy 2.0 (async) · Alembic · Celery + Redis ·
PostgreSQL 16 · React + Vite + TS + Tremor · Anthropic Claude API (Haiku + Sonnet) ·
pandas + River · Grafana + Prometheus + Loki · k3s · uv (python) · pnpm (web).

## Structure

```
finspace/
├── api/    # FastAPI backend
├── web/    # React + Vite + TS frontend
└── infra/  # k3s + docker + observability
```

## Development

- Backend test: `cd api && uv run pytest`
- Lint + type: `cd api && uv run ruff check . && uv run mypy app`
- Migration: `cd api && uv run alembic revision --autogenerate -m "msg" && uv run alembic upgrade head`
- Frontend: `cd web && pnpm dev | pnpm build | pnpm lint`
- Lokal stack: `docker compose up -d`
- Pre-commit hook'ları kur: `uv tool install pre-commit && pre-commit install`

## Documentation

- Claude Code çalışma kuralları: [`CLAUDE.md`](./CLAUDE.md)
- Yol haritası + görev listesi: [`finspace_roadmap.md`](./finspace_roadmap.md)
- Domain sözlüğü: [`DOMAIN_GLOSSARY.md`](./DOMAIN_GLOSSARY.md)
- Detaylı kurallar: [`.claude/rules/`](./.claude/rules/)

## Lisance

Proprietary — bkz. [`LICENSE`](./LICENSE).
