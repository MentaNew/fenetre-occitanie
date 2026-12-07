"""The pages of the site. Text and layout only: every number is formatted from the data website.build read."""
# ruff: noqa: E501  (page text: the lines are sentences)
from __future__ import annotations

import html
from typing import Any, Dict, List, Tuple

REPO = "https://github.com/MentaNew/fenetre-occitanie"
TEAM_REPO = "https://github.com/JarmouniA/quantile-window"
NAV = (("index.html", "Home"), ("demo.html", "Demo"), ("results.html", "Results"), ("role.html", "What I did"),
       ("limits.html", "Limits"))
esc = html.escape

SHELL = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Fenêtre on Occitanie</title>
<meta name="description" content="Maintenance windows chosen on the worst case: a probabilistic forecast, an optimizer, a Mistral agent checked by a critic, and a human gate. Hackathon project, replayed from recorded runs.">
<link rel="stylesheet" href="static/site.css">
</head>
<body>
<header class="top"><a class="brand" href="index.html"><b>Fenêtre</b><small>maintenance windows chosen on the worst case</small></a>
<nav>{nav}<a href="{repo}">GitHub</a></nav></header>
<p class="notice"><b>Recorded, not live.</b> Everything here replays runs of 5 Dec 2026 from files in the repository. No model is called, the jobs are synthetic, and no grid asset was ever operated.</p>
<main>
{body}
</main>
<footer>Built at the Mistral × ClickHouse "Ahead of Time" hackathon, Paris, 5 Dec 2026, by a team of four. This site is generated from the <a href="{repo}">repository</a>'s records by <code>python -m website.build</code>.</footer>
<script id="data" type="application/json">{data}</script>
<script src="static/site.js"></script>
</body>
</html>
"""


def shell(page: str, title: str, body: str, data_json: str) -> str:
    current = ' aria-current="page"'
    nav = "".join(f'<a href="{p}"{current if p == page else ""}>{esc(t)}</a>' for p, t in NAV)
    return SHELL.format(title=esc(title), nav=nav, repo=REPO, body=body, data=data_json)


def num(v: float, dec: int = 1) -> str:
    return f"{v:,.{dec}f}"


def source(path: str) -> str:
    return f'<p class="source">Source: <a href="{REPO}/blob/main/{path}"><code>{esc(path)}</code></a></p>'


def stats(d: Dict[str, Any]) -> str:
    h, p = d["headline"], d["protocol"]
    cards = (
        (f"+{num(h['pinball_gain_pct'])}%", "forecast skill over the 8-week calendar rule", "mean pinball loss, lower is better"),
        (f"{num(h['coverage_pct'])}%", "of real hours fell inside the q10–q90 band", f"target 80%; the calendar rule: {num(h['cal8_coverage_pct'])}%"),
        (f"{num(h['regret_saved_mw'])} MW", "less regret than the calendar rule", "mean realized peak against perfect hindsight"),
        (f"{p['origins']}", "held-out forecast origins", f"from {p['first_origin']} to {p['last_origin']}, after the model's release"),
    )
    return '<div class="stats">' + "".join(
        f'<div class="card stat"><b>{esc(a)}</b><span>{esc(b)}</span><small>{esc(c)}</small></div>' for a, b, c in cards) + "</div>"


def home(d: Dict[str, Any]) -> str:
    return f"""
<section class="hero">
  <h1>Pick the maintenance window that still works <em>if the forecast is wrong</em>.</h1>
  <p class="lead">Grid crews take equipment out of service for a few hours, usually in a habitual slot. Fenêtre forecasts the next 7 days of residual load for the French region of Occitanie as a range, and proposes the window with the most headroom at the pessimistic end of that range. A Mistral agent chooses among the optimizer's plans, a critic checks every number it cites, and nothing happens until a named person approves.</p>
  <p><a class="btn" href="demo.html">Walk through a recorded run</a> <a class="btn ghost" href="results.html">See the results</a></p>
</section>
{stats(d)}
{source(d["sources"]["backtest"])}
<section class="card section">
  <h2>How a run flows</h2>
  <ol class="flow">
    <li><b>Data.</b> Hourly consumption, wind and solar for Occitanie (RTE éCO2mix, open data) in ClickHouse.</li>
    <li><b>Forecast.</b> Timestral-209M gives q10, q50 and q90 for the next 168 hours.</li>
    <li><b>Plan.</b> A deterministic optimizer ranks windows by worst-case margin and returns the top 3 plans plus the habit.</li>
    <li><b>Choose and check.</b> A Mistral agent picks one plan and cites its numbers; the critic compares each cited number with the tool outputs and applies the runbook rules in code. A rejection sends the agent back, at most twice.</li>
    <li><b>Human gate.</b> A named person approves or rejects. Approval writes a row and emits dry-run artefacts only.</li>
  </ol>
  <p>The forecast and the optimizer decide the numbers. The agent decides among plans and explains; it never computes a number itself.</p>
</section>
<section class="card section">
  <h2>What it looked like on the day</h2>
  <img class="shot" src="screenshots/plan-and-agent-decision.png" alt="The web UI: the 7-day forecast band, the proposed window, and the agent's critic-checked choice">
  <p class="source">Screenshot of the running app, 5 Dec 2026.</p>
</section>
"""


def demo(d: Dict[str, Any]) -> str:
    return f"""
<h1>Walk through a recorded run</h1>
<p class="lead">One maintenance job, from forecast to human approval, as it ran on 5 Dec 2026. Use the steps; at the gate, you decide.</p>
<div class="steps" id="steps" role="tablist"></div>
<section class="card section demo" id="stage" aria-live="polite"></section>
<p class="stepnav"><button class="btn ghost" id="prev">Back</button> <button class="btn" id="next">Next</button></p>
{source(d["sources"]["runs"])}
<p class="source">The run values were transcribed by hand from the screenshots shown; the hourly curves exist only as those images.</p>
"""


def _table(head: Tuple[str, ...], rows: List[List[str]], ours: int = 0) -> str:
    th = "".join(f"<th>{esc(h)}</th>" for h in head)
    body = "".join("<tr" + (' class="ours"' if i == ours else "") + ">" + "".join(
        f"<td>{esc(c)}</td>" for c in r) + "</tr>" for i, r in enumerate(rows))
    return f'<div class="tablewrap"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def results(d: Dict[str, Any]) -> str:
    p = d["protocol"]
    fc = _table(("Forecaster", "Mean pinball (MW)", "Pinball q10", "Pinball q50", "Pinball q90", "MAE (MW)", "q10–q90 coverage"),
                [[r["name"], num(r["mean_pinball"]), num(r["pinball_q10"]), num(r["pinball_q50"]), num(r["pinball_q90"]),
                  num(r["mae_mw"]), f"{num(r['coverage_pct'])}%"] for r in d["forecast"]])
    dc = _table(("Scheduling policy", "Mean realized peak (MW)", "Regret vs. oracle (MW)", "MWh in tightest decile"),
                [[r["name"], num(r["mean_realized_peak_mw"]), num(r["regret_vs_oracle_mw"]), num(r["tightest_decile_mwh"])]
                 for r in d["decision"]])
    return f"""
<h1>Results on held-out data</h1>
<p class="lead">{p['origins']} forecast origins from {p['first_origin']} to {p['last_origin']}, all after Timestral's release on 15 Oct 2026, so the model cannot have seen them. Horizon {p['horizon_h']} h; the decision replay places one {p['job_h']} h, {p['job_mw']} MW job at each origin.</p>
{stats(d)}
<section class="card section">
  <h2>Did the forecast beat the habit?</h2>
  <p>Each forecaster predicts a week blind, then is scored against what happened. Pick a measure.</p>
  <div class="toggle" id="fc-toggle"></div>
  <div class="bars" id="fc-bars"></div>
  {fc}
</section>
<section class="card section">
  <h2>Did the decision get better?</h2>
  <p>Every policy passes its forecast through the same optimizer; the job is then placed against the real load. Lower peak means a safer window. The oracle knows the future and is the floor.</p>
  <div class="bars" id="dc-bars"></div>
  {dc}
</section>
<section class="card section">
  <h2>The latest held-out week</h2>
  <img class="shot" src="screenshots/held-out-backtest.png" alt="Backtest screen: actual load against the Timestral band and the 8-week calendar baseline for the week of 28 Nov 2026">
  <p class="source">Screenshot of the running app, 5 Dec 2026.</p>
</section>
{source(d["sources"]["backtest"])}
<p class="source">These are the numbers the team reported on the day. The run's output was not saved as a file; see <a href="limits.html">Limits</a>.</p>
"""


def role(d: Dict[str, Any]) -> str:
    return f"""
<h1>What I did</h1>
<p class="lead">Fenêtre was built in one day by four people. My part was the agent layer: the code between the optimizer's plans and the human gate.</p>
<section class="card section">
  <h2>During the hackathon</h2>
  <ul>
    <li><b>The orchestrator.</b> A Mistral agent (Agents API, temperature 0, strict JSON output) with four tools: <code>forecast</code>, <code>read_jobs</code>, <code>plan</code>, <code>read_runbook</code>. It picks one of the optimizer's plans and cites each number with the tool path it came from. It stops at a step limit and after two re-plans.</li>
    <li><b>The critic.</b> Code resolves every cited number against that run's tool outputs and rejects a mismatch; numbers written in the reasons must be cited too. Runbook rules are decided in code from computed facts; only rules written in prose go to a model, and an error there fails closed.</li>
    <li><b>Contracts.</b> Every object crossing a boundary (requests, plans, choices, verdicts, proposals) is validated in code before use.</li>
    <li><b>One door to the model.</b> All Mistral calls go through one wrapper that retries only on rate limits, server errors and timeouts, traces each attempt in Langfuse and logs it locally. A CI check fails if any other file calls the SDK.</li>
    <li><b>Tests.</b> The agent layer's tests run with the model, the database and the forecaster faked, so they need no network.</li>
  </ul>
  <p class="source">Commit <a href="{REPO}/commit/6be5767"><code>6be5767</code></a>: <code>fenetre/agents/</code>, <code>fenetre/llm.py</code>, <code>fenetre/config.py</code>, <code>jobs/runbook.md</code> and their tests.</p>
</section>
<section class="card section">
  <h2>Since the hackathon</h2>
  <ul>
    <li>Continuous integration that runs the tests on every push.</li>
    <li><code>run.sh</code> works on a laptop, not only in the team's container.</li>
    <li>This site and its replay demo, generated from the repository's records.</li>
  </ul>
</section>
<section class="card section">
  <h2>The team</h2>
  <ul>
    <li><b>Udhayakumar Velou</b>: the Occitanie pipeline (data load, forecast adapter, optimizer, backtest, approval) and the web UI.</li>
    <li><b>Yaswanthkumar Gothireddy</b>: the standalone Timestral forecast and evaluation script.</li>
    <li><b>Abderrahmane Jarmouni</b>: architecture, the dataset, integrating the agents onto the real pipeline, <code>run.sh</code>.</li>
  </ul>
  <p>The team's submission is <a href="{TEAM_REPO}">JarmouniA/quantile-window</a>. The git history shows who wrote what.</p>
</section>
"""


def limits(d: Dict[str, Any]) -> str:
    ours = next(r for r in d["decision"] if r["name"].startswith("Timestral-209M q90"))
    q50 = next(r for r in d["decision"] if r["name"].startswith("Timestral-209M q50"))
    p = d["protocol"]
    return f"""
<h1>Limits</h1>
<p class="lead">What this project and this site do not show.</p>
<section class="card section">
  <h2>About the results</h2>
  <ul>
    <li><b>Small sample.</b> {p['origins']} forecast origins over about six weeks of one autumn, one region, one job size. No confidence intervals were computed.</li>
    <li><b>The pessimistic policy did not beat the median policy.</b> Placing jobs on q90 gave a regret of {num(ours['regret_vs_oracle_mw'])} MW; placing them on q50 gave {num(q50['regret_vs_oracle_mw'])} MW. Both beat the calendar rule, but this backtest does not show that planning on the worst case is better than planning on the median.</li>
    <li><b>Not re-derivable here.</b> The backtest output was not saved as a file. The tables are the team's report of 5 Dec 2026; reproducing them needs the database, the model weights and a re-run.</li>
    <li><b>Provisional data.</b> The most recent load data is RTE's real-time feed, which is revised later.</li>
  </ul>
</section>
<section class="card section">
  <h2>About the system</h2>
  <ul>
    <li><b>Synthetic jobs and rules.</b> The job book and the runbook are invented for the project. They are not RTE's or any operator's procedures.</li>
    <li><b>Supply is an assumption.</b> Margin is measured against a fixed assumed supply (a 12-month peak plus a buffer), not a real capacity figure. It cancels when windows are ranked within a week.</li>
    <li><b>Dry run only.</b> Approval writes a row and produces a calendar file and a mock work order. Nothing is sent to any real system.</li>
    <li><b>The critic checks that numbers exist, not what is claimed about them.</b> A correct value attached to the wrong plan in a sentence would pass. Numbers written in words, or glued to a unit, are not detected.</li>
  </ul>
</section>
<section class="card section">
  <h2>About this site</h2>
  <ul>
    <li><b>A replay.</b> The demo shows two recorded runs; you cannot submit a new job. The run values were transcribed by hand from screenshots, and the curves are images.</li>
    <li><b>The gate here is simulated.</b> Approving in the demo happens in your browser only; nothing is stored or sent.</li>
  </ul>
</section>
"""


def all_pages(d: Dict[str, Any]) -> List[Tuple[str, str, str]]:
    return [("index.html", "Home", home(d)), ("demo.html", "Demo", demo(d)), ("results.html", "Results", results(d)),
            ("role.html", "What I did", role(d)), ("limits.html", "Limits", limits(d))]
