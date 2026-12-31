/* eslint-disable react/prop-types */
import { useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";
import { DesignPageHeader } from "./DesignShell.jsx";
import "./TeamScorecard.css";

const groups = [
  ["financial", "Financial", "#147567"],
  ["customer", "Customer", "#2867bc"],
  ["internal", "Internal processes", "#8055ab"],
  ["learning", "Learning and growth", "#bc651b"],
];
const suggestions = {
  cost_leadership: [40, 15, 30, 15],
  customer_supplier_intimacy: [20, 40, 20, 20],
  differentiation: [25, 25, 20, 30],
  focus_strategy: [25, 35, 25, 15],
};

function Results({ history }) {
  const latest = history.at(-1);
  const points = value => (value * 100).toFixed(2);
  const card = latest.company_scorecard;
  return <section className="cc-card" aria-label="Score comparison">
    <h2>Results through round {latest.round}</h2>
    <div className="bsc-results">
      <div>Company scorecard · Ungraded<strong>{points(card.cumulative)} / 100</strong>
        Round {latest.round} · {points(card.score)}</div>
      <div>Competitive index · Rank {latest.rank}<strong>{points(latest.cumulative_score)} / 100</strong>
        Round {latest.round} · {points(latest.firm_score)}</div>
    </div>
    <p>Both averages use the same KPIs. Each closed round counts equally.</p>
    {history.slice().reverse().map(r => {
      const company = r.company_scorecard;
      const legacy = groups.some(([k]) => r.perspective_weights[k] !== 0.25);
      return <details key={r.round} className="bsc-round" open={r === latest}>
        <summary>Round {r.round} · Company {points(company.score)} · Competitive {points(r.firm_score)}</summary>
        {legacy && <p>This round closed under the previous rules. Its competitive score keeps the original team weights.</p>}
        {groups.map(([k, label]) => <p key={k}><strong>{label}</strong> · {points(r.perspectives[k])} / 100<br />
          Company {Math.round(company.weights[k]*100)}% → {points(r.perspectives[k]*company.weights[k])} pts
          {" · "}Competitive {Math.round(r.perspective_weights[k]*100)}% → {points(r.perspectives[k]*r.perspective_weights[k])} pts</p>)}
      </details>;
    })}
  </section>;
}

export default function TeamScorecard({ data, instanceId, onSave }) {
  const { scorecard, round, strategy_fit: fit, kpi_names, kpi_perspectives, history } = data.competition;
  const [draft, setDraft] = useState(scorecard.weights);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const locked = scorecard.locked || data.locked;
  const { minimum, maximum } = scorecard;
  const suggested = suggestions[fit.strategy];
  const total = groups.reduce((sum, [key]) => sum + Number(draft[key]), 0);
  const valid = total === 100 && groups.every(([k]) => draft[k] !== "" &&
    Number.isInteger(+draft[k]) && +draft[k] >= minimum && +draft[k] <= maximum);
  const changed = groups.some(([key]) => String(draft[key]) !== String(scorecard.weights[key]));
  const preset = values => setDraft(Object.fromEntries(groups.map(([key], i) => [key, values[i]])));
  async function save(e) {
    e.preventDefault();
    if (locked || busy || !valid || !changed) return;
    setBusy(true);
    setError("");
    try {
      const weights = Object.fromEntries(groups.map(([key]) => [key, Number(draft[key])]));
      const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
        expected_revision: data.revision ?? 0,
        commands: [...data.decisions.filter(c => c.op !== "model_bsc"),
          { op: "model_bsc", key: "scorecard_current", weights }],
      });
      onSave(response.data);
    } catch (err) {
      setError(errorMessage(err, "Could not save the weights. Reload and try again."));
    } finally {
      setBusy(false);
    }
  }

  return <div className="cc-cockpit team-bsc">
    <DesignPageHeader icon="strategy" title="Balanced scorecard"
      subtitle="Set your company’s priorities. The competitive index uses 25% per perspective for every team." />
    {locked && !!history?.length && <Results history={history} />}
    <form className="cc-card" onSubmit={save}>
      <div className="bsc-actions">
        <div><p className="cc-eyebrow">Round {round} · {fit.strategy_name}</p>
          <h2>{scorecard.locked ? "Weights locked" : locked ? "Round closed for edits" : "Set your team’s priorities"}</h2></div>
        <strong aria-live="polite" className={valid ? "bsc-ok" : "bsc-invalid"}>Total {total}% / 100%</strong>
      </div>
      <p>Give each perspective {minimum}% to {maximum}%. Weights lock at the start of round {scorecard.lock_round}, even if you keep the 25% defaults.
        Changes apply to your company scorecard from this round forward. They do not affect rankings or grades.</p>
      {!locked && <div className="bsc-actions">
        {suggested && <button type="button" className="cc-button" disabled={busy} onClick={() => preset(suggested)}>Use strategy suggestion</button>}
        <button type="button" className="cc-button" disabled={busy} onClick={() => preset([25,25,25,25])}>Equal weights</button>
      </div>}
      <div className="bsc-band" aria-hidden="true">{groups.map(([key,,color]) =>
        <span key={key} style={{ background: color, width: Math.max(0, Number(draft[key])) + "%" }} />)}</div>
      {groups.map(([key, title, color]) => <div className="bsc-group" key={key} style={{borderLeftColor: color}}>
        <div><label htmlFor={"bsc-" + key}>{title}</label>
          <p>{Object.keys(kpi_names).filter(k => kpi_perspectives[k] === key).map(k => kpi_names[k]).join(" · ")}</p>
        </div>
        <div><input type="number" min={minimum} max={maximum} step="1" required id={"bsc-" + key}
          disabled={locked || busy} value={draft[key]} onChange={e => setDraft({...draft, [key]: e.target.value})} /> %</div>
      </div>)}
      {!valid && <p role="alert">Enter four whole percentages from {minimum}% to {maximum}% that add up to 100%.</p>}
      {error && <p className="cc-alert" role="alert">{error}</p>}
      {!locked && <div className="bsc-actions">
        <span role="status">{changed ? "Unsaved changes" : data.decisions.some(c => c.op === "model_bsc") ? "Weights saved for this round" : "Current weights in effect"}</span>
        {changed && <button type="button" className="cc-button" disabled={busy} onClick={() => setDraft(scorecard.weights)}>Undo edits</button>}
        <button type="submit" className="cc-button" disabled={!valid || !changed || busy}>{busy ? "Saving…" : "Save weights"}</button>
      </div>}
    </form>
    {!locked && !!history?.length && <Results history={history} />}
  </div>;
}
