/* eslint-disable react/prop-types */
import { periodLabel } from "./periodLabel.js";
import { useState } from "react";
import "./investigation.css";

const metrics = {
  search_minutes: "Lookup minutes on new invoices",
  handoff_minutes: "Handoff minutes on new invoices",
  worked_minutes: "Minutes worked",
  saved_minutes: "Minutes saved on new work",
  backlog_count: "Invoices still waiting",
  completions: "Invoices completed",
  arrivals: "New invoices",
};
const dimensions = ["All tasks", "Price", "Quantity", "Missing receipt", "Routine"];

function sourceTable(metric) {
  return ["search_minutes", "handoff_minutes"].includes(metric) ? "work_tasks" : "productivity";
}

function series(snapshot, kind, metric) {
  const totals = Array(snapshot.through_round + (snapshot.history_quarters || 0)).fill(0);
  for (const group of snapshot.tables.find(t => t.key === sourceTable(metric)).rows) {
    if (kind === dimensions[0] || group.kind === kind) totals[group.period - 1 + (snapshot.history_quarters || 0)] += group[metric];
  }
  return totals;
}

function matches(note, snapshot) {
  return note?.version === 1 && Number.isInteger(note.round) && note.round >= (snapshot.history_quarters ? 0 : 1) &&
    note.round <= snapshot.through_round && (note.round ? snapshot.evidence_ids[note.round - 1] : snapshot.opening_evidence_id) === note.evidence &&
    dimensions.includes(note.kind) && Object.hasOwn(metrics, note.metric) &&
    JSON.stringify(note.chart) === JSON.stringify(series(snapshot, note.kind, note.metric).slice(0, note.round + (snapshot.history_quarters || 0))) &&
    Number.isSafeInteger(note.forecast) && note.forecast >= 0 &&
    ["finding", "action"].every(k => typeof note[k] === "string" && note[k].trim() && note[k].length <= 600);
}

function download(note) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(note, null, 2)], { type: "application/json" }));
  link.download = "investigation-round-" + note.round + ".json";
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

export default function Investigation({ snapshot, disabled, finalRound }) {
  const [kind, setKind] = useState("Price");
  const [metric, setMetric] = useState("search_minutes");
  const [finding, explain] = useState("");
  const [action, propose] = useState("");
  const [forecast, predict] = useState("");
  const [note, setNote] = useState(null);
  const [error, setError] = useState("");
  const round = snapshot.through_round;
  const values = series(snapshot, kind, metric);
  const maximum = Math.max(1, ...values);
  const current = { version: 1, round, kind, metric, finding, action, forecast: Number(forecast),
    evidence: round ? snapshot.evidence_ids[round - 1] : snapshot.opening_evidence_id, snapshot: snapshot.snapshot_id,
    chart: values, query: { table: sourceTable(metric), groupBy: "period", kind, sum: metric } };
  const valid = matches(note, snapshot);
  const actual = valid ? series(snapshot, note.kind, note.metric)[note.round + (snapshot.history_quarters || 0)] : null;

  async function restore(event) {
    const file = event.target.files[0];
    if (!file) return;
    event.target.value = "";
    try {
      if (file.size > 32000) throw Error();
      const data = JSON.parse(await file.text());
      if (!matches(data, snapshot)) throw Error();
      setNote(data);
      setKind(data.kind);
      setMetric(data.metric);
      setError("");
    } catch {
      setError("Choose an investigation saved for this company through round " + round + " or earlier.");
    }
  }

  return <details className="work-inquiry">
    <summary>Investigate productivity · Compare rounds</summary>
    <p>Where did Finance spend time? Compare exception work before and after a change. The chart includes every matching task through round {round}.</p>
    <div className="co-choices">
      <label>Task type<select value={kind} onChange={e => setKind(e.target.value)}>
        {dimensions.map(k => <option key={k}>{k}</option>)}
      </select></label>
      <label>Measure<select value={metric} onChange={e => setMetric(e.target.value)}>
        {Object.entries(metrics).map(([k, text]) => <option key={k} value={k}>{text}</option>)}
      </select></label>
    </div>
    <figure aria-label={kind + " · " + metrics[metric]}>
      <figcaption>{metrics[metric]} · {kind}</figcaption>
      {values.map((value, i) => <div className="work-bar" key={i}>
        <span>{periodLabel(i + 1 - (snapshot.history_quarters || 0))}</span><span><i style={{width:(100 * value / maximum) + "%"}}/></span><b>{value.toLocaleString()}</b>
      </div>)}
    </figure>
    <p>Compare arrivals and carryover before attributing a change to software. Minutes saved estimates work avoided on new invoices. Minutes worked includes older invoices.</p>
    {finalRound ? <p>The simulation is complete. Open a saved investigation to compare its prediction with the final results.</p> : <>
    <label>What does the evidence suggest?<textarea maxLength={600} value={finding} onChange={e => explain(e.target.value)}/></label>
    <label>What would you change next round?<textarea maxLength={600} value={action} onChange={e => propose(e.target.value)}/></label>
    <label>Round {round + 1} prediction · {metrics[metric]} · {kind}
      <input type="number" min="0" step="1" value={forecast} onChange={e => predict(e.target.value)}/>
    </label>
    <div className="co-downloads"><button disabled={disabled || !forecast || !matches(current, snapshot)}
      onClick={() => { setNote(current); setError(""); download(current); }}>Save investigation</button></div>
    <p>Save the chart data, findings and prediction as a file on your device. Apply your decision separately. Open the file after the next close to compare the outcome.</p>
    </>}
    <label>Open saved investigation<input type="file" accept=".json" disabled={disabled} onChange={restore}/></label>
    {error && <p role="alert">{error}</p>}
    {valid && <div className="work-result" role="status">
      <strong>Round {note.round + 1} · {note.kind} · {metrics[note.metric]}</strong>
      <p>Prediction {note.forecast} · {actual == null ? "Awaiting next close" : "Actual " + actual + " · Difference " + (actual - note.forecast)}</p>
      <p>Finding · {note.finding}</p><p>Proposed action · {note.action}</p>
    </div>}
  </details>;
}
