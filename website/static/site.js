// Site behaviour. Every number comes from the JSON block the build embedded (read from records/); nothing is computed
// here except bar widths and, at the demo gate, a row built from what the visitor types (labelled simulated).
(function () {
  "use strict";
  const D = JSON.parse(document.getElementById("data").textContent);
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (v, dec = 1) => Number(v).toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  const cls = (name) => (name.startsWith("Timestral-209M") && !name.includes("q50") ? "ours" : name.startsWith("Calendar 8-Week") ? "habit" : name.startsWith("Oracle") ? "oracle" : "");

  function bars(el, rows, value, label, max, note) {
    el.innerHTML = rows.map((r) => `
      <div><div class="bar-head"><span>${esc(r.name)}</span><b>${esc(label(r))}</b></div>
      <div class="bar-track"><div class="bar-fill ${cls(r.name)}" style="width:${Math.max(2, Math.min(100, (value(r) / max) * 100))}%"></div></div></div>`).join("") +
      (note ? `<div class="bar-note">${esc(note)}</div>` : "");
  }

  // ---------------------------------------------------------------- results page
  const MEASURES = [
    { key: "mean_pinball", name: "Range accuracy (mean pinball)", unit: " MW", note: "Lower is better. Scores the whole q10–q50–q90 range, not only the middle." },
    { key: "mae_mw", name: "Average error (MAE)", unit: " MW", note: "Lower is better. The median forecast against the real load." },
    { key: "coverage_pct", name: "Band hit rate (q10–q90)", unit: "%", note: "Closest to 80% is best: the band should hold 8 real hours in 10. Bars are on a 0–100% scale." },
  ];
  function forecastBars(i) {
    const m = MEASURES[i];
    const max = m.unit === "%" ? 100 : Math.max(...D.forecast.map((r) => r[m.key]));
    bars($("fc-bars"), D.forecast, (r) => r[m.key], (r) => fmt(r[m.key]) + m.unit, max, m.note);
    [...$("fc-toggle").children].forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
  }
  if ($("fc-bars")) {
    $("fc-toggle").innerHTML = MEASURES.map((m, i) => `<button data-i="${i}">${esc(m.name)}</button>`).join("");
    $("fc-toggle").addEventListener("click", (e) => { if (e.target.dataset.i) forecastBars(Number(e.target.dataset.i)); });
    forecastBars(0);
    const max = Math.max(...D.decision.map((r) => r.mean_realized_peak_mw));
    bars($("dc-bars"), D.decision, (r) => r.mean_realized_peak_mw,
      (r) => `${fmt(r.mean_realized_peak_mw)} MW peak · +${fmt(r.regret_vs_oracle_mw)} MW regret`, max, "Mean realized peak load during the job, lower is better.");
  }

  // ---------------------------------------------------------------- demo page
  if (!$("stage")) return;
  const A = D.runs[0], B = D.runs[1];
  const shot = (file, alt) => `<a href="screenshots/${file}" target="_blank" rel="noopener"><img class="shot" src="screenshots/${file}" alt="${esc(alt)}"></a><p class="source">Screenshot of the running app, 5 Dec 2026. Click to enlarge.</p>`;
  const facts = (pairs) => `<dl class="facts">${pairs.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl>`;
  const state = { step: 0, replanned: false, decision: null };

  const STEPS = [
    { tab: "1. The job", render: () => `
      <div class="cols"><div>
        <h2>A job needs a window</h2>
        <p>A crew must take an asset out of service for a few hours. By habit it would go in the usual midday slot. The question: is there a safer slot this week?</p>
        ${facts([["Asset", `${A.job.asset} (${A.job.job_id})`], ["Capacity offline", `${A.job.mw_offline} MW`], ["Duration", `${A.job.duration_h} h`],
                 ["Decision time", `${A.forecast.origin_utc} UTC`], ["Assumed supply", `${fmt(A.supply_assumed_mw, 0)} MW (an assumption, labelled as one)`]])}
        <p class="source">Run <code>${esc(A.run_id)}</code>. The job book is synthetic.</p>
      </div><div>${shot("plan-and-agent-decision.png", "The app with the job selected and the forecast band")}</div></div>` },
    { tab: "2. Forecast", render: () => `
      <div class="cols"><div>
        <h2>A range, not a line</h2>
        <p>${esc(A.forecast.model)} forecasts the next ${A.forecast.horizon_h} hours of residual load (consumption minus wind and solar) as three curves: an optimistic one (q10), a median (q50) and a pessimistic one (q90). The band in the picture is q10 to q90.</p>
        ${facts([["Series forecast", `${A.forecast.series} × ${A.forecast.horizon_h} h`], ["Forecast time", `${A.forecast.latency_ms} ms`],
                 ["Load in the chosen window", `${A.window_peak_gw.q50} GW median, ${A.window_peak_gw.q90} GW pessimistic`]])}
        <p>The optimizer then ranks every feasible window by the headroom left <b>if the pessimistic curve comes true</b>, and returns its top 3 plans plus the habit.</p>
      </div><div>${shot("plan-and-agent-decision.png", "The 7-day forecast band with the proposed window marked")}</div></div>` },
    { tab: "3. The agent chooses", render: () => `
      <div class="cols"><div>
        <h2>The agent picks a plan and cites its numbers</h2>
        <p>A Mistral agent (${esc(A.model)}) reads the plans and chooses one. It may only use numbers a tool returned, and must say where each came from.</p>
        ${facts([["Chosen window", `${A.window_utc.date}, ${A.window_utc.start}–${A.window_utc.end} UTC`], ["Worst-case margin", `+${fmt(A.margin_q10_mw, 0)} MW`],
                 ["Against the habitual midday slot", `+${fmt(A.margin_vs_habitual_midday_mw, 0)} MW`]])}
        <h3>Its reasons, as written</h3>
        <ul>${A.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
      </div><div>${shot("plan-and-agent-decision.png", "The agent's recommendation with its three reasons")}</div></div>` },
    { tab: "4. The critic checks", render: () => `
      <div class="cols"><div>
        <h2>Every cited number is checked in code</h2>
        <p>In this run one cited number was altered on purpose before the check, to show the critic working. The app labels it <b>injected test</b> everywhere.</p>
        <div class="verdict"><b>Loop 1: ${esc(A.critic.loop_1.verdict)}</b><span class="tag">${esc(A.critic.loop_1.label)}</span>
          <ul>${A.critic.loop_1.mismatches.map((m) => `<li><code>${esc(m)}</code></li>`).join("")}</ul></div>
        ${state.replanned ? `
          <div class="verdict pass"><b>${esc(A.critic.final)}</b><br>The agent was sent the rejection, chose again, and every number matched.</div>
          ${facts([["Whole run", `${fmt(A.cost.tokens, 0)} tokens, about $${A.cost.usd_estimate} (estimate)`], ["Grounding score", String(A.cost.grounding_score)],
                   ...A.llm_steps.filter((s) => s.usd_estimate).map((s) => [s.name, `${fmt(s.tokens, 0)} tokens, $${s.usd_estimate}, ${fmt(s.latency_ms, 0)} ms`])])}`
          : `<p><button class="btn" id="replan">Send the rejection back to the agent</button></p>`}
      </div><div>${shot("under-the-hood.png", "The Under the Hood panel: SQL, forecast call, the critic's rejection and the cost per run")}</div></div>` },
    { tab: "5. You decide", render: () => `
      <div class="cols"><div>
        <h2>Nothing happens without a named yes</h2>
        <p>A critic-approved proposal waits for a person. This one is the same job from an earlier run that day.</p>
        ${facts([["Proposal", B.proposal_id], ["Job", `${B.job.asset} · ${B.job.mw_offline} MW · ${B.job.duration_h} h · ${B.job.corridor}, ${B.job.crew}`],
                 ["Move", `${B.shift.hours} h later: ${B.shift.from} → ${B.shift.to_start}`], ["Critic", B.critic.final]])}
        <h3>Worst-case margin of each plan</h3>
        <div class="bars" id="plan-bars"></div>
        ${state.decision ? `
          <div class="verdict ${state.decision.status === "approved" ? "pass" : ""}"><b>${esc(state.decision.status.toUpperCase())}</b> by ${esc(state.decision.approver)}<span class="tag">simulated in your browser</span></div>
          <p>In the real app this writes an append-only row like the one below and, on approval, emits a calendar file and a mock work order marked SANDBOX. Here nothing is stored or sent.</p>
          <pre>${esc(JSON.stringify(state.decision, null, 2))}</pre>
          <p class="row">${state.decision.status === "approved" ? `<button class="btn ghost" id="ics">Download the [SANDBOX DEMO] .ics</button> ` : ""}<button class="btn ghost" id="undo">Decide again</button></p>`
          : `<div class="gate"><input id="who" placeholder="Your name" maxlength="80" autocomplete="name"><input id="why" placeholder="Reason (required to reject)" maxlength="200">
             <div class="row"><button class="btn" id="approve">Approve (dry run)</button><button class="btn danger" id="reject">Reject</button></div><span class="source" id="gate-msg"></span></div>`}
      </div><div>${shot("human-approval-gate.png", "The Human Approvals screen with proposals waiting for a named decision")}</div></div>` },
  ];

  function decide(status) {
    const who = $("who").value.trim(), why = $("why").value.trim();
    if (!who) return ($("gate-msg").textContent = "A decision needs a name.");
    if (status === "rejected" && !why) return ($("gate-msg").textContent = "A rejection needs a reason.");
    state.decision = { proposal_id: B.proposal_id, status, approver: who, reason: why || `approved by ${who}`,
                       decided_at: new Date().toISOString(), dry_run: 1, simulated_in_browser: true };
    render();
  }

  function ics() {
    const day = B.window_utc.date.replace(/-/g, ""), t = (s) => s.replace(":", "") + "00";
    const text = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Fenetre//Site demo//EN", "BEGIN:VEVENT", `UID:${B.proposal_id}@site-demo`,
      `DTSTAMP:${state.decision.decided_at.replace(/[-:]/g, "").slice(0, 15)}Z`, `DTSTART:${day}T${t(B.window_utc.start)}Z`, `DTEND:${day}T${t(B.window_utc.end)}Z`,
      `SUMMARY:[SANDBOX DEMO] ${B.job.asset} maintenance (${B.job.mw_offline} MW)`,
      `DESCRIPTION:Simulated in the browser on the project site. Not a real work order. Approver typed: ${state.decision.approver.replace(/[\\;,\n]/g, " ")}`,
      "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/calendar" }));
    a.download = "SANDBOX-DEMO-fenetre.ics";
    a.click();
    URL.revokeObjectURL(a.href);
  }

  function render() {
    $("steps").innerHTML = STEPS.map((s, i) => `<button role="tab" data-i="${i}" aria-selected="${i === state.step}">${esc(s.tab)}</button>`).join("");
    $("stage").innerHTML = STEPS[state.step].render();
    $("prev").disabled = state.step === 0;
    $("next").textContent = state.step === STEPS.length - 1 ? "See the results" : "Next";
    if ($("plan-bars")) {
      const rows = [...Object.entries(B.plans_min_margin_q10_mw).map(([k, v]) => ({ name: k === "P1" ? "P1 (chosen)" : k, v })), { name: "The habit", v: B.habit_margin_q10_mw }];
      $("plan-bars").innerHTML = rows.map((r) => `<div><div class="bar-head"><span>${esc(r.name)}</span><b>${fmt(r.v)} MW</b></div>
        <div class="bar-track"><div class="bar-fill ${r.name.startsWith("P1") ? "ours" : r.name === "The habit" ? "habit" : ""}" style="width:${(r.v / B.plans_min_margin_q10_mw.P1) * 100}%"></div></div></div>`).join("");
    }
  }

  $("steps").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { state.step = Number(b.dataset.i); render(); } });
  $("prev").addEventListener("click", () => { state.step = Math.max(0, state.step - 1); render(); });
  $("next").addEventListener("click", () => { if (state.step === STEPS.length - 1) location.href = "results.html"; else { state.step += 1; render(); } });
  $("stage").addEventListener("click", (e) => {
    const id = e.target.id;
    if (id === "replan") { state.replanned = true; render(); }
    else if (id === "approve") decide("approved");
    else if (id === "reject") decide("rejected");
    else if (id === "undo") { state.decision = null; render(); }
    else if (id === "ics") ics();
  });
  render();
})();
