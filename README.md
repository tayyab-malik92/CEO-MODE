# CEO MODE

**YOUR AMBITION. YOUR COMPANY. YOUR DECISIONS.**

CEO MODE is an AI-powered startup and leadership simulator. You found a fictional company, bring proposals to a
board of five AI executives who analyse them independently (and disagree), make the final call, and watch a
deterministic Python engine calculate the consequences.

> All companies, figures and outcomes are fictional simulation results based on simplified assumptions.
> They are not predictions or advice about real businesses.

## The problem

Everyone wants to be a CEO; few have felt what it's like when cash runs low, a competitor cuts prices by 35%, or the
CFO and CMO want opposite things. CEO MODE lets people experience those decisions instead of reading about them.

## Key features

- **Landing page, login/signup (bcrypt), one-click demo** with the NOVA TECH company.
- **Onboarding**: CEO name, startup, industry (6), strategy (4). Starts with $50,000, 5 employees, 120 pilot customers, $8,000/month expenses. Runway is calculated: 6.2 months.
- **Command Center**: 8 live metrics, 4 Plotly charts from stored history, next decision, board alerts, activity, missions, XP.
- **Executive Board**: CFO, CTO, CMO, COO and Investor run concurrently and return Pydantic-validated positions (SUPPORT / OPPOSE / CAUTION). The board summary reports the vote split, disagreements, strongest financial objection, strongest growth argument, top risk, and the key question.
- **Decision Center**: The Competitor Attack (plus follow-up scenarios), options A–E including a custom action, CEO approval, before/after table, line-by-line explanation, post-decision review.
- **Crisis Room**: CTO resignation, funding rejection, product outage, each with 4 responses. All are playable and stored in history.
- **Investor Pitch Room**: 5-dimension score, strengths, weaknesses, hard questions, improvements, verdict.
- **CEO Report / Reality Check**: six trait scores from documented formulas, a rule-based personality type, best and worst decisions, mistakes, lessons.
- **Levels, missions, achievements**: XP is awarded only for measurable milestones.

## Technology

Python 3.11+ · Streamlit · Plotly · Pandas · SQLite (sqlite3) · Pydantic v2 · Groq Python SDK · python-dotenv · bcrypt · pytest.

## Architecture

```
app.py                 router + application shell (custom navigation, auth guard)
views/                 one module per screen (not pages/, to avoid Streamlit auto-navigation)
  decision_flow.py     shared proposal -> board -> approve -> engine -> outcome flow
components/            styles (design system + CSS + SVG icons), sidebar, metric cards, charts, agent cards
agents/                base_agent, cfo, cto, cmo, coo, investor, orchestrator, schemas
engine/                assumptions (all tunable numbers), financial_model, simulation, scenarios, scoring, progression
database/              connection (schema, transactions), repository (scoped queries), seed (demo)
services/              auth_service, ai_service (Groq), game_service (use cases), report_service
tests/                 engine, financial model, agents, database, and a headless end-to-end UI journey
```

The UI never computes outcomes. It calls `services/game_service.py`, which re-reads the authoritative state from
SQLite, applies the action with `engine/simulation.py`, and persists everything in one transaction.

## Multi-agent workflow

1. **Proposal**: the CEO picks an option (or describes a custom action) and gives reasoning.
2. **Context**: the orchestrator builds a `BoardContext` with company state, scenario, proposal, and a **deterministic engine projection** (plus a do-nothing baseline), so every agent argues about the same real numbers.
3. **Independent analysis**: five agents run concurrently in a thread pool, each with its own system prompt and evaluation criteria.
4. **Validation**: output is validated by Pydantic (`position`, `reasoning`, `main_risk`, `recommendation`, `confidence_score` 0–100). Malformed JSON, timeouts, rate limits or API errors make **only that agent** fall back to its deterministic analysis, labelled `FALLBACK`.
5. **Synthesis**: counts, disagreements, objections and the key question. Consensus is never forced.
6. **CEO authority**: the CEO approves or rejects.
7. **Post-decision review**: each executive comments on the engine's actual outcome.

Responses are labelled **LIVE AI**, **DEMO SIMULATION** or **FALLBACK**. Demo responses are never presented as LLM output.

## Financial model

- Revenue = Customers × Average Revenue Per Customer (list price $25; month 1 is a free pilot)
- Net burn = Monthly expenses − Revenue
- Runway = Cash ÷ positive net burn. If burn ≤ 0, runway is shown as "Cash-flow positive" (no division by zero).
- Cash after decision = Cash − immediate cost (+ explicitly labelled financing, such as a bridge loan with repayments)
- Each month: churn (base + market pressure × (1 − mitigation) + quality, morale and overload penalties), organic growth, paid acquisition (CAC × market multiplier, diminishing returns above $10k), and price-cut switchers.
- Product investments land partly one month later. Cost cuts are capped at 40% of expenses and reduce morale and quality.
- Spending more than available cash is rejected. Reaching $0 marks the company **INSOLVENT** and blocks further play.

All parameters are in `engine/assumptions.py`. The LLM never modifies financial state. Custom actions are mapped by
Python onto approved parameter sets.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # optional, for live AI
streamlit run app.py
```

## Groq setup

Put `GROQ_API_KEY=...` in `.env` (optionally `GROQ_MODEL`, default `llama-3.3-70b-versatile`) and restart.
The key is read only by the Python backend. **Settings → Test Groq connection** verifies it. If the model is unavailable
or the key is rejected, the app shows the configuration error and continues in demo mode.

## Demo mode

With no key, everything works offline with deterministic, role-specific executives. Demo script:

1. Landing → **EXPLORE DEMO** → NOVA TECH dashboard ($50,000 cash, $8,000/month expenses, 6.2 months runway, 120 customers).
2. **Executive Board** → the default proposal is $20,000 of marketing → **Send proposal**.
3. The CFO opposes, the CMO supports, the CTO and COO raise capacity concerns, and the Investor challenges the CEO for evidence. The board summary reads **BOARD IS SPLIT**.
4. **Approve** → before/after: cash $50,000 → $26,425, customers 120 → 193, team overload warning.
5. **Back to Command Center** → updated metrics and charts → **CEO Report**.

Reset the demo in **Settings** (requires a confirmation checkbox).

## Tests

```powershell
python -m pytest -q
```

36 tests cover the formulas, the decision engine, persistence across restart, idempotent decisions, user isolation,
auth hashing, agent failure and malformed output handling, demo mode without Groq, and a headless end-to-end UI journey
(`streamlit.testing.AppTest`).

## Screenshots

_Add screenshots of the landing page, Command Center, Boardroom, before/after and CEO Report here._

## Limitations

- Password recovery is not implemented (no email service).
- One company per account.
- The scenario sequence is short (3 scenarios, then the open-market scenario repeats).
- The Inter font loads from Google Fonts. Offline, the system sans-serif font is used.
