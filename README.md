<div align="center">

# 📈 MCP Trading — Multi-Agent Paper Trading

### Four LLM-driven traders, each with its own strategy, research the market through MCP tools, execute simulated trades, and persist everything to SQLite — with a live Gradio dashboard watching the floor. Built on the OpenAI Agents SDK.

[![License: MIT](https://img.shields.io/badge/License-MIT-3da638?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![OpenAI Agents SDK](https://img.shields.io/badge/OpenAI_Agents_SDK-412991?style=for-the-badge&logo=openai&logoColor=white)](https://github.com/openai/openai-agents-python)
[![MCP](https://img.shields.io/badge/MCP-stdio-6E56CF?style=for-the-badge)](https://modelcontextprotocol.io)
[![Gradio](https://img.shields.io/badge/Gradio-F97316?style=for-the-badge&logo=gradio&logoColor=white)](https://www.gradio.app)

**[Screenshots](#-screenshots) · [What It Does](#-what-this-project-does) · [Architecture](#-technical-architecture) · [Setup](#-setup) · [Run](#-run)**

</div>

> ⚠️ **Not production trading.** This is a simulation and tooling demo. Prices come from Polygon or a random fallback; P&L is illustrative only.

---

## 🖼️ Screenshots

**Dashboard overview** — the full trading floor with per-agent net worth, unrealized P&L, and a portfolio time series (Plotly). The UI never calls the LLM; it reflects whatever `trading_floor.py` has already written to `accounts.db`.

![Autonomous trading floor: four agents, portfolio charts, and setup hints](docs/assets/dashboard-overview.png)

**Detail** — a per-agent **activity log** (trace/span events: MCP and function-tool calls, responses) alongside **holdings** and **recent transactions**, so you can correlate tool use with portfolio changes.

![Activity log, holdings, and recent transactions with MCP tool trace lines](docs/assets/dashboard-detail.png)

---

## 🧠 What this project does

| Layer | Role |
|--------|------|
| **Trading loop** (`trading_floor.py`) | Async scheduler: runs up to four `Trader` agents on a fixed interval, **sequentially** (reduces concurrent `uv` / `npx` / MCP handshakes). Respects `RUN_EVERY_N_MINUTES`, optional "market open" gating via Polygon, and `RUN_EVEN_WHEN_MARKET_IS_CLOSED`. |
| **Agent layer** (`traders.py`) | Each trader is an `openai-agents` `Agent` with MCP servers attached — **accounts**, **push**, and **market** — plus a nested **Researcher** agent exposed as a **tool**. The run toggles between "seek opportunities" and "rebalance" prompts. |
| **MCP stdio servers** | Python **FastMCP** servers for portfolio execution and a local or Polygon-backed market; optional Node `npx` servers for **fetch**, **Brave Search** (if `BRAVE_API_KEY` is set), and **LibSQL** memory per trader. |
| **State** (`accounts.py`, `database.py`) | `Account` is a Pydantic model with cash, holdings, transactions, strategy text, and a portfolio-value time series, serialized to **`accounts.db`**. A **`logs` table** stores user-facing activity lines. |
| **Dashboard** (`app.py`, `util.py`) | **Gradio + Plotly + pandas**: a read-only view of the same database, with timers that refresh equity/holdings/transactions and stream logs. |

The dashboard binds to **http://127.0.0.1:7860** by design (`server_name=127.0.0.1`).

---

## 🏗️ Technical architecture

```mermaid
flowchart LR
    TF[trading_floor.py<br/>async scheduler] -->|runs| AG[4 Trader Agents<br/>traders.py]
    AG -->|MCP stdio| ACC[accounts_server.py]
    AG -->|MCP stdio| PUSH[push_server.py]
    AG -->|MCP stdio| MKT[market_server.py / Polygon]
    AG -->|tool| RES[Researcher agent<br/>fetch · Brave · memory]
    ACC --> DB[(accounts.db<br/>SQLite)]
    DB --> UI[app.py<br/>Gradio dashboard]
```

**Process model** — you normally run **two** processes from the project root:

1. `uv run app.py` — HTTP UI (charts, tables, HTML logs).
2. `uv run trading_floor.py` — spawns MCP subprocesses, runs the LLM, updates `accounts.db`.

The UI never invokes OpenAI; it only displays persisted state. Until the loop has run at least once, accounts stay near the default cash balance and charts are flat.

**MCP layout** (see `mcp_params.py`):

- **Trader servers**: `uv run accounts_server.py`, `uv run push_server.py`, and market data via `uv run market_server.py` (EOD / local pricing) or **`uvx`** the Polygon MCP when `POLYGON_PLAN` is `paid` or `realtime`.
- **Researcher servers** (per run, per trader): `mcp-server-fetch` via `uvx`, `npx @modelcontextprotocol/server-brave-search` **only if** `BRAVE_API_KEY` is set, and `npx mcp-memory-libsql` for per-trader memory.

`StdioServerParameters` use a **120s** client session timeout; npm noise is reduced with `NPM_CONFIG_LOGLEVEL=silent`.

**Models** — by default all four agents use **`gpt-4o-mini`**. Set `USE_MANY_MODELS=true` to use the multi-model list in `trading_floor.py`.

**Tracing** — `LogTracer` (`tracers.py`) mirrors trace/span lifecycle into the `logs` table (`trace`, `function`, `response`), which the dashboard colors by event kind.

**Market and pricing** (`market.py`) — with `POLYGON_API_KEY`, uses the Polygon REST client (grouped daily EOD by default, optionally cached in SQLite); paid/realtime paths use snapshot or minute data. Without Polygon, `get_share_price` **falls back to a random float** so local runs still trade, and `is_market_open()` returns **true** so scheduling isn't blocked in dev.

**Account simulation** — initial cash **$10,000** per trader; buys/sells apply a **0.2% spread**; `report()` appends to the portfolio-value time series for charting.

---

## 🗂️ Repository map (core files)

| File | Purpose |
|------|---------|
| `trading_floor.py` | Scheduler, trader list (names, styles, models), `asyncio` loop. |
| `traders.py` | `Trader`, MCP `AsyncExitStack`, `Runner.run`, `MAX_TURNS`. |
| `mcp_params.py` | Stdio commands and env for all MCP processes. |
| `accounts.py` / `database.py` | Domain model + SQLite persistence. |
| `accounts_server.py` / `push_server.py` / `market_server.py` | FastMCP stdio tool servers. |
| `accounts_client.py` | Direct MCP stdio client for resource reads (strategy/account JSON). |
| `templates.py` | Researcher + trader system prompts and cycle messages. |
| `tracers.py` | Trace-ID helper + `LogTracer` → `logs` table. |
| `app.py` / `util.py` | Gradio layout, Plotly figures, shared CSS/JS. |
| `reset.py` | Reset all four named accounts to curated strategy strings. |

---

## ⚙️ Setup

1. Install [Python 3.12](https://www.python.org/) and [uv](https://docs.astral.sh/uv/).
2. Clone and sync dependencies:

```bash
git clone https://github.com/dishasawantt/mcp-trading.git
cd mcp-trading
uv sync
```

3. Copy `.env.example` to `.env` and set **`OPENAI_API_KEY`**.

### Environment variables

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | **Required** — trader and researcher models (default OpenAI stack). |
| `POLYGON_API_KEY` | Optional — real/EOD equity prices; omit for random per-symbol prices. |
| `POLYGON_PLAN` | `paid` or `realtime` for alternative Polygon + MCP wiring; empty → EOD + local market. |
| `BRAVE_API_KEY` | Optional — enables the Brave Search MCP; unset → not started. |
| `PUSHOVER_USER`, `PUSHOVER_TOKEN` | Optional — Pushover notifications from `push_server.py`. |
| `DEEPSEEK_API_KEY`, `GROK_API_KEY`, `GOOGLE_API_KEY`, `OPENROUTER_API_KEY` | Only when routing models to those providers. |

| Scheduler variable | Default |
|----------|---------|
| `RUN_EVERY_N_MINUTES` | `60` (use `3` for quick local tests) |
| `RUN_EVEN_WHEN_MARKET_IS_CLOSED` | `true` |
| `USE_MANY_MODELS` | `false` |

Researcher sidecars require **Node** for `npx`; Python pieces use `uv` / `uvx`.

---

## ▶️ Run

**Terminal 1 — dashboard (read-only)**

```bash
uv run app.py        # open http://127.0.0.1:7860/
```

**Terminal 2 — trading loop (LLM + MCP)**

```bash
uv run trading_floor.py
```

**Reset** strategies and notional accounts:

```bash
uv run reset.py
```

Local artifacts (`accounts.db`, `memory/*.db`, `.env`) are git-ignored — recreate from `.env.example` on a new machine.

---

## 📄 License

MIT — see [LICENSE](LICENSE).

---

<div align="center">

### Disha Sawant
**AI Application Engineer** · M.S. Computer Engineering @ SDSU

[![Portfolio](https://img.shields.io/badge/Portfolio-2563EB?style=for-the-badge&logo=googlechrome&logoColor=white)](https://dishasawantt.github.io/resume)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://linkedin.com/in/disha-sawant-7877b21b6)
[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/dishasawantt)
[![Email](https://img.shields.io/badge/Email-EA4335?style=for-the-badge&logo=gmail&logoColor=white)](mailto:dishasawantt@gmail.com)

</div>
