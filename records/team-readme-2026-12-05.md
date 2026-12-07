# Fenêtre on Occitanie — Predictive Maintenance Window Scheduler

Built during the **Mistral × ClickHouse "Ahead of Time"** Hackathon (Paris, Sat 5 Dec 2026 — Track 3, *The plant room*).

> **The Story:** In **Occitanie (`FR-76`)**, high midday solar makes midday feel calm, so planners schedule short (`≤ 24 h`) maintenance jobs at midday by habit. **Fenêtre** tests that habit against a 7-day `Timestral-209M` probabilistic residual-load forecast (`q10 / q50 / q90`), places maintenance where worst-case headroom stays highest, audits every cited number and runbook rule (`R1–R8`) via a Mistral Critic, and waits for a **named human engineer** to approve before emitting dry-run `[SANDBOX]` `.ics` + mock work order actions. **Nothing real is executed.**

---

## Architecture

```mermaid
flowchart LR
    CH[("ClickHouse Cloud<br/>43,189 live Occitanie hrs<br/>2022 → Dec 5, 2026")] -->|"SQL"| TS["Timestral-209M<br/>4-series q10/q50/q90"]
    TS --> OPT["Deterministic Optimizer<br/>max-min margin_q10 + R8 day shift"]
    JB[("25 Occitanie Jobs<br/>4 corridors · R1–R8")] --> OPT
    OPT -->|"Top 3 plans vs Midday"| ML["Mistral Large 4<br/>Orchestrator (fenetre/llm.py)"]
    ML -->|"JSON + citations"| CR{"Critic Agent<br/>Code grounding + R1–R8 rule_facts"}
    CR -->|"Mismatch: re-plan (max 2)"| ML
    CR -->|"PASS"| HG["Named Human Approval Gate"]
    HG -->|"Approve"| SB["[SANDBOX] .ics + Mock Work Order<br/>dry_run = 1"]
    ML -.-> LF["Langfuse Cloud<br/>Traces · USD Cost · expert_approval"]
```

---

## Live Data & System Verification (`fenetre_occitanie` in ClickHouse Cloud)

- **Real Occitanie (`FR-76`) Grid Telemetry (`2022–2026` through today):**
  - **43,189 continuous UTC hourly rows** (`2022-01-01 00:00` → `2026-12-05 12:00 UTC`), stitched from **90,955 raw ODRÉ rows**:
    - `eco2mix-regional-cons-def` (`2022-01-01 → 2026-08-31`, `81,779` rows, combined `sha256 = fdca321810d7b930...`)
    - `eco2mix-regional-tr` (`2026-08-31 → 2026-12-05 12:45 UTC`, `9,176` rows, `sha256 = 8532356c25f7bc0b...`)
  - **§6.2 Quality Verified:** `0` duplicate hours, `5` autumn DST hours interpolated & flagged (`is_filled = 1`), seamless Aug 31 join (`seam_aug31_ok = True`), 12-month residual load range **`−592.5 MW` to `7,705.0 MW`**.
- **Official Synthetic Job Book & Decidable Runbook (`R1–R8`):**
  - **25 Occitanie maintenance jobs** ([fenetre_occitanie/jobs/job_book.csv](fenetre_occitanie/jobs/job_book.csv)) across 4 corridors (`littoral`, `massif-central`, `pyrenees`, `toulouse`) and 4 crews, including the Nov 24 habit cluster (`J19–J21`).
  - **8 Decidable Coordinator Rules** ([fenetre_occitanie/jobs/runbook.md](fenetre_occitanie/jobs/runbook.md)) audited via code-computed `rule_facts` (Europe/Paris day-shift `R8`, tightest `q90` window `R4`, 48 h notice `R5`, concurrency `R7`).
- **Single Mistral SDK Wrapper + Full Langfuse Observability:**
  - **100% of Mistral calls route strictly through [`fenetre_occitanie/fenetre/llm.py`](fenetre_occitanie/fenetre/llm.py)** (`0` direct `Mistral(` SDK calls anywhere else), logging every generation to **Langfuse Cloud** (tokens, latency, USD estimate) and `experiments/llm_calls.jsonl`.
  - **Critic Catch & Re-Plan Loop:** `--inject-mismatch` / UI **Test Critic Catch** triggers a labelled Loop-1 rejection and Loop-2 Mistral Large 4 re-plan (`$0.0099–$0.0201` per run).
- **Interactive Obsidian Mistral × ClickHouse Web UI ([fenetre_occitanie/web/](fenetre_occitanie/web/)):**
  - Split Forecast & Mistral Orchestrator workspace with **72h Actual History → `NOW` → 7-Day Timestral `q10–q90`**, visual **Habitual Midday vs. Proposed P1** comparison, **Compare P2**, live **6-point Open-Meteo Occitanie weather**, **Stop** button, 4-pillar **Under the Hood** X-Ray drawer, and animated Mistral Pixel Cat + Human Approval Barrier Gate.

---

## Verified Post–Oct 15 Held-Out Backtest (Strictly Unseen Occitanie Data)

Evaluated strictly after Timestral's `2026-10-15` release date (`12` rolling origins across `2026-10-15 → 2026-11-28`, `168 h` horizon, `6 h` / `150 MW` job, real ODRÉ `eco2mix-regional-tr` actuals):
```bash
PYTHONPATH=fenetre_occitanie .venv/bin/python -m fenetre.backtest.backtest_runner
```

### Forecast Skill *(No MAPE — Occitanie Residual Load Crosses Zero at `−592.5 MW`)*
| Forecaster | Mean Pinball (MW) | Pinball q10 | Pinball q50 | Pinball q90 | MAE (MW) | q10–q90 Coverage (80% target) |
|---|---:|---:|---:|---:|---:|---:|
| **Timestral-209M (Ours)** | **176.5** *(+45.3% vs Cal-8w)* | **122.4** | **286.7** | **120.5** | **573.4** | **79.1%** |
| Calendar 8-Week *(Baseline to Beat)* | 322.7 | 147.6 | 459.8 | 360.7 | 919.5 | 40.1% |
| Calendar 52-Week | 232.7 | 159.7 | 383.4 | 154.9 | 766.8 | 84.4% |
| Seasonal-Naive (`t − 168 h`) | 245.9 | 167.7 | 374.7 | 195.2 | 749.5 | 71.8% |

### 6-Policy Decision Replay *(Same Deterministic Max-Min Margin Optimizer)*
| Scheduling Policy | Mean Realized Peak (MW) | Regret vs. Oracle (MW) | Tightest-Decile MWh |
|---|---:|---:|---:|
| **Timestral-209M q90 (Ours)** | **2,771.7** | **530.0** *(−204.2 MW vs Cal-8w)* | **0.0** |
| Timestral-209M q50 (Median only) | 2,744.9 | 503.2 | 0.0 |
| Calendar 8-Week *(Baseline to Beat)* | 2,975.9 | 734.2 | 0.0 |
| Seasonal-Naive (`t − 168 h`) | 3,316.0 | 1,074.3 | 0.0 |
| Calendar 52-Week | 3,447.1 | 1,205.4 | 0.0 |
| Oracle *(Perfect Hindsight Ceiling)* | 2,241.7 | 0.0 | 0.0 |

### Verified Live Langfuse Traces
- **Standard Day-Shift Run (`OCC-LN-225-02`, 250 MW, 6h):** `PROP-140036-081F` · `2026-12-06 09:00–15:00 UTC` (`+3,348.9 MW` worst-case `margin_q10`, `+378.0 MW` vs. habitual midday, Critic PASS Loop 1, `$0.00991`, `4,077` tokens) — https://cloud.langfuse.com/project/cmx7pnlin025vad0et50umbky/traces/b0df0ea0cc11c28f144ee1ed5c474d66
- **Critic Catch & Loop-2 Re-Plan (`--inject-mismatch`):** `PROP-140444-D486` · Loop 1 rejected `[INJECTED TEST]` → Loop 2 re-planned & passed (`$0.02009`, approved with `expert_approval = 1.0`) — https://cloud.langfuse.com/project/cmx7pnlin025vad0et50umbky/traces/89407a63326126daacb1bba8d457114c

---

## Quick Start

```bash
# 1. Configure keys (.env is never committed)
cp fenetre_occitanie/.env.example .env

# 2. Launch the Web UI (Port 8001)
PYTHONPATH=fenetre_occitanie .venv/bin/uvicorn web.server:app --host 127.0.0.1 --port 8001
# Open http://127.0.0.1:8001
```

CLI targets inside `fenetre_occitanie/Makefile`: `make load`, `make jobs`, `make run`, `make run-catch`, `make approve-list`, `make backtest`, `make check-llm-rule`.

---

## Explicit Assumptions, Limits & Docs
- **`supply_assumed = 8,505 MW`** (`7,705 MW` 12-month peak + `800 MW` buffer) is a constant operator assumption (labelled on screen; cancels when ranking windows within a week).
- **Jobs (`J01–J25`) are synthetic**; **ODRÉ real-time data is provisional** (SHA-256 hashed); **hourly quantiles** are per-hour marginals; **zero live SCADA actions** (`dry_run = 1`).
- **Project Docs:** [fenetre-task-split.md](fenetre-task-split.md) · [fenetre-ercot-architecture.md](fenetre-ercot-architecture.md) · [fenetre_occitanie/BACKTEST.md](fenetre_occitanie/BACKTEST.md) · [fenetre_occitanie/README.md](fenetre_occitanie/README.md)

## Credits
**Mistral AI** (`Timestral-209M`, `Mistral Large 4`, `Mistral Small`) · **ClickHouse Cloud** · **Langfuse Cloud** · **RTE / ODRÉ `éCO2mix`** (Licence Ouverte / Etalab) · **Open-Meteo** (CC BY 4.0).
