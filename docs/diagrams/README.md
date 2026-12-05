# Architecture diagrams

Mermaid sources + rendered SVGs for the post-revamp **time to lock in** app. The root [README.md](../../README.md) embeds the same diagrams (GitHub renders Mermaid natively); SVGs are committed for viewers that do not render Mermaid.

| Source | SVG | Topic |
|--------|-----|--------|
| [system-overview.mmd](system-overview.mmd) | [system-overview.svg](system-overview.svg) | Browser ↔ Flask blueprints ↔ Postgres |
| [auth-session.mmd](auth-session.mmd) | [auth-session.svg](auth-session.svg) | `/api/me`, register, login, logout cookie loop |
| [personal-first-tasks.mmd](personal-first-tasks.mmd) | [personal-first-tasks.svg](personal-first-tasks.svg) | Implicit personal team + create defaults |
| [frontend-api-layout.mmd](frontend-api-layout.mmd) | [frontend-api-layout.svg](frontend-api-layout.svg) | Decomposed `src/` and `api/app/` modules |
| [data-model.mmd](data-model.mmd) | [data-model.svg](data-model.svg) | ERD (team-capable schema, personal-first product) |

To regenerate SVG locally:

```bash
npx --yes @mermaid-js/mermaid-cli@11.4.2 -i system-overview.mmd -o system-overview.svg -b transparent
```
