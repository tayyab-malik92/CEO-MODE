<div align="center">

<img src="assets/banner.svg" alt="CEO MODE: AI-powered startup and leadership simulator" width="100%">

<br>

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Storage-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-36-2EA44F?style=for-the-badge)

**Found a company. Face your board. Make the call. Live with the numbers.**

[The Experience](#the-experience) &nbsp;|&nbsp;
[Features](#features) &nbsp;|&nbsp;
[Quick Start](#quick-start) &nbsp;|&nbsp;
[Demo](#five-step-demo) &nbsp;|&nbsp;
[Architecture](#architecture) &nbsp;|&nbsp;
[Financial Model](#financial-model)

</div>

---

## Why CEO MODE?

Everyone wants to be a CEO. Few have felt what it is like when **cash runs low**, a **competitor cuts prices by 35%**, or the **CFO and CMO want opposite things**.

CEO MODE lets you experience those decisions instead of reading about them. You found a fictional company, bring proposals to a board of five AI executives who analyse them independently, make the final call, and watch a deterministic Python engine calculate the consequences.

> [!NOTE]
> All companies, figures and outcomes are fictional simulation results based on simplified assumptions. They are not predictions or advice about real businesses.

<table>
<tr>
<td width="33%" valign="top">

### A board that argues
Five executives with their own criteria. They disagree, and consensus is never forced.

</td>
<td width="33%" valign="top">

### Numbers you can trust
The engine calculates every outcome. The LLM never modifies financial state.

</td>
<td width="33%" valign="top">

### Works offline
No API key needed. Demo mode provides deterministic, role-specific executives.

</td>
</tr>
</table>

---

## The Experience

```mermaid
flowchart LR
    A([Found your company]) --> B[Command Center]
    B --> C[Bring a proposal]
    C --> D{{Board debates}}
    D --> E{CEO decides}
    E -- Approve --> F[Engine calculates]
    E -- Reject --> B
    F --> G[Board reviews the outcome]
    G --> B
    B --> H([CEO Report])
```

### Your starting position

| Cash | Team | Pilot customers | Monthly expenses | Runway |
|:---:|:---:|:---:|:---:|:---:|
| **$50,000** | **5** | **120** | **$8,000** | **6.2 months** |

During onboarding you choose your CEO name, startup, one of **6 industries** and one of **4 strategies**.

### Meet your board

| Executive | Seat | 
|---|---|
| **CFO** | Finance |
| **CTO** | Technology |
| **CMO** | Marketing |
| **COO** | Operations |
| **Investor** | Capital and evidence |

Each returns a validated position: `SUPPORT`, `OPPOSE` or `CAUTION`. The board summary reports:

- The vote split and disagreements
- The strongest financial objection and the strongest growth argument
- The top risk and the key question you need to answer

---

## Features

| Area | What you get |
|---|---|
| **Command Center** | 8 live metrics, 4 Plotly charts from stored history, next decision, board alerts, activity, missions and XP |
| **Executive Board** | Five agents running concurrently, with Pydantic-validated positions |
| **Decision Center** | The Competitor Attack and follow-up scenarios, options A to E including a custom action, CEO approval, before/after table, line-by-line explanation, post-decision review |
| **Crisis Room** | CTO resignation, funding rejection and product outage, each with 4 playable responses stored in history |
| **Investor Pitch Room** | 5-dimension score, strengths, weaknesses, hard questions, improvements and a verdict |
| **CEO Report / Reality Check** | Six trait scores from documented formulas, rule-based personality type, best and worst decisions, mistakes and lessons |
| **Progression** | Levels, missions and achievements, with XP awarded only for measurable milestones |
| **Accounts** | Landing page, login and signup with bcrypt, one-click demo with the NOVA TECH company |

---

## Quick Start

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # optional, for live AI
streamlit run app.py
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # optional, for live AI
streamlit run app.py
```

### Enable live AI with Groq (optional)

1. Add `GROQ_API_KEY=...` to `.env`.
2. Optionally set `GROQ_MODEL` (default: `llama-3.3-70b-versatile`).
3. Restart the app, then use **Settings > Test Groq connection** to verify.

The key is read only by the Python backend. If the model is unavailable or the key is rejected, the app shows the configuration error and continues in demo mode.

| Response label | Meaning |
|---|---|
| `LIVE AI` | Generated by the language model |
| `DEMO SIMULATION` | Deterministic offline analysis, never presented as LLM output |
| `FALLBACK` | One agent failed, so only that agent used its deterministic analysis |

---

## Five-Step Demo

1. On the landing page, select **EXPLORE DEMO** to open the NOVA TECH dashboard.
2. Open **Executive Board**. The default proposal is $20,000 of marketing. Select **Send proposal**.
3. Watch the debate: the CFO opposes, the CMO supports, the CTO and COO raise capacity concerns, and the Investor asks for evidence. The verdict reads **BOARD IS SPLIT**.
4. Select **Approve** and compare the results.
5. Return to the **Command Center** to see updated charts, then open the **CEO Report**.

| Metric | Before | After approval |
|---|---:|---:|
| Cash | $50,000 | **$26,425** |
| Customers | 120 | **193** |
| Warning | None shown | **Team overload** |

Growth has a price. To start over, reset the demo in **Settings** (requires a confirmation checkbox).

---

## Architecture

The UI never computes outcomes. It calls `services/game_service.py`, which re-reads the authoritative state from SQLite, applies the action with `engine/simulation.py`, and persists everything in one transaction.

```mermaid
flowchart TB
    UI["Streamlit UI<br/>views + components"] --> GS["services/game_service.py"]
    GS --> ENG["engine<br/>deterministic simulation"]
    GS --> DB[("SQLite")]
    GS --> ORC["agents/orchestrator"]
    ORC --> BOARD["CFO | CTO | CMO | COO | Investor"]
    BOARD -.-> GROQ["Groq API<br/>optional"]
```

### Inside a board meeting

```mermaid
sequenceDiagram
    autonumber
    actor CEO
    participant O as Orchestrator
    participant E as Engine
    participant B as Five Agents
    CEO->>O: Proposal and reasoning
    O->>E: Project the proposal and a do-nothing baseline
    E-->>O: Same real numbers for everyone
    par Independent analysis
        O->>B: BoardContext
    end
    B-->>O: Pydantic-validated positions
    O-->>CEO: Vote split, objections, key question
    CEO->>E: Approve
    E-->>CEO: Actual outcome
    B-->>CEO: Post-decision review
```

Each agent has its own system prompt and evaluation criteria. Output is validated for `position`, `reasoning`, `main_risk`, `recommendation` and `confidence_score` (0 to 100). Malformed JSON, timeouts, rate limits and API errors affect only the agent concerned.

### Project layout

```text
app.py          Router and application shell (custom navigation, auth guard)
views/          One module per screen
  decision_flow.py   Proposal > board > approve > engine > outcome
components/     Design system, CSS, SVG icons, sidebar, metric cards, charts, agent cards
agents/         base_agent, cfo, cto, cmo, coo, investor, orchestrator, schemas
engine/         assumptions, financial_model, simulation, scenarios, scoring, progression
database/       connection (schema, transactions), repository (scoped queries), seed
services/       auth_service, ai_service, game_service, report_service
tests/          Engine, financial model, agents, database, end-to-end UI journey
```

### Technology

| Layer | Tools |
|---|---|
| Interface | Streamlit, Plotly |
| Logic and data | Python 3.11+, Pandas, SQLite (`sqlite3`) |
| AI and validation | Groq Python SDK, Pydantic v2 |
| Configuration and security | python-dotenv, bcrypt |
| Testing | pytest, `streamlit.testing.AppTest` |

---

## Financial Model

```text
Revenue     = Customers x Average Revenue Per Customer
Net burn    = Monthly expenses - Revenue
Runway      = Cash / Net burn                  (when net burn is positive)
Cash after  = Cash - Immediate cost            (+ labelled financing)
```

The list price is **$25**, and month 1 is a free pilot. If net burn is zero or negative, runway shows as **Cash-flow positive**. Financing, such as a bridge loan with repayments, is always labelled explicitly.

### What happens each month

```mermaid
flowchart LR
    S([Customers]) --> C["Lose: churn<br/>base, market pressure, mitigation,<br/>quality, morale, overload"]
    S --> O["Gain: organic growth"]
    S --> P["Gain: paid acquisition<br/>CAC x market multiplier"]
    S --> W["Price-cut switchers"]
    C --> N([Next month])
    O --> N
    P --> N
    W --> N
```

| Rule | Effect |
|---|---|
| Paid acquisition | Diminishing returns above $10,000 |
| Product investment | Lands partly one month later |
| Cost cuts | Capped at 40% of expenses, and reduce morale and quality |
| Overspending | Spending more than available cash is rejected |
| Reaching $0 | Company is marked **INSOLVENT** and further play is blocked |

All tunable parameters live in `engine/assumptions.py`. Custom actions are mapped by Python onto approved parameter sets.

---

## Testing

```bash
python -m pytest -q
```

**36 tests** cover the formulas, decision engine, persistence across restart, idempotent decisions, user isolation, password hashing, agent failure and malformed output, demo mode without Groq, and a headless end-to-end UI journey.

---

## Screenshots

<!-- Add images to assets/screenshots/ and uncomment this block.

| Landing Page | Command Center |
|:---:|:---:|
| ![Landing page](assets/screenshots/landing.png) | ![Command Center](assets/screenshots/command-center.png) |

| Boardroom | CEO Report |
|:---:|:---:|
| ![Boardroom](assets/screenshots/boardroom.png) | ![CEO Report](assets/screenshots/report.png) |
-->

_Screenshots coming soon._

---

## Current Limitations

- Password recovery is not implemented (no email service).
- One company per account.
- The scenario sequence is short: 3 scenarios, then the open-market scenario repeats.
- The Inter font loads from Google Fonts. Offline, the system sans-serif font is used.

---

<div align="center">

**CEO MODE**

The board has spoken. The decision is yours.

</div>
