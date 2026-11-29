# Skill & MCP audit — what this project uses and why

Audit date: 2026-11-29. Source inventory: the ZCode session's available skills and MCP servers.

## MCP servers (available in-session)

| MCP | Used for | Phase |
| --- | --- | --- |
| `web_reader` | Fetching/reading documentation pages that are hard for plain WebFetch (PyPI, docs sites) | 0, 2 |
| `pdf` / `documents` / `presentations` viewers | Reviewing generated paper artifacts later (JOSS `paper.pdf`, slide decks) | post-8 |
| Browser Use (`control-browser`, `web-gui-tester`) | Black-box GUI testing of the FastAPI upload → race → Gantt flow | 5 |

No additional MCP server is required: GitHub operations (repo creation, pushes) run through the
`gh` CLI (authenticated), which is the same capability a GitHub MCP would provide.

## Skills

| Skill | Used for | Phase |
| --- | --- | --- |
| `dynamic-workflows` | Topology/typing guidance for the fan-out workflow (mechanism here: parallel subagents + judge loop) | all |
| `skill-creator` | Packaging the finished workflow as a reusable project skill | 8 |
| `ui-styling` / `ui-ux-pro-max` | Frontend polish for the workbench UI | 5 |
| `browser-use:web-gui-tester` | GUI test pass on the web app | 5 |
| `pdf` (academic LaTeX workflow) | JOSS `paper.md`/LaTeX scaffolding later | post-8 |
| `spreadsheets:xlsx` | Leaderboard exports (`.xlsx` deliverables) if requested | 6+ |

## Environment capabilities installed for this project

| Capability | Detail | Verified |
| --- | --- | --- |
| Python 3.12 venv | `.venv/` at repo root | ✅ local |
| `job-shop-lib==1.7.2` | instance model, dispatch rules, Gantt + animation, bundled benchmarks | ✅ import + `load_benchmark_instance("ft06")` |
| `ortools==9.12.4544` | CP-SAT exact solver | ✅ import |
| `fastapi==0.165.0`, `uvicorn==0.55.0` | web app | ✅ install |
| `pytest==9.2.0`, `httpx==0.29.0`, `ruff==0.17.6` | tests + lint | ✅ install |
| `gh` CLI 2.101.0 | repo creation, pushes (auth: `kiarashpeiro`) | ✅ `gh auth status` |
| Docker | **not installed locally** — Docker reproducibility is validated in CI (GitHub Actions builds the image on every push) | ❌ local / → CI |

## Explicitly rejected / not needed

- GitHub MCP server — redundant with `gh` CLI already authenticated with `repo` + `workflow` scopes.
- Extra visualization extras for `job_shop_lib` — Gantt/animation ships in core (matplotlib + imageio deps).
- Trading/marketing skills present in the inventory — out of scope for this project.
