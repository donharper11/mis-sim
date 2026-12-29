/* eslint-disable react/prop-types */
import { useId, useRef, useState } from "react";
import "./ScoreEvidence.css";

const labels = {
  financial: "Financial", customer: "Customer", internal: "Internal process", learning: "Learning and growth",
};
const percent = new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 2 });
const numeric = new Intl.NumberFormat("en-US", { maximumFractionDigits: 6 });
const points = value => value.toFixed(2);
const ratios = new Set(["op_margin", "fill", "on_time", "churn", "yield", "ap_match", "forecast_accuracy",
  "uptime", "supplier_fill", "inventory_accuracy", "trained", "turnover", "trust", "dq_index", "change_health"]);
function format(key, value) {
  if (ratios.has(key)) return percent.format(value);
  if (key === "share" || key === "revenue_growth") return numeric.format(value) + "×";
  return numeric.format(value);
}

function Measure({ row, weight }) {
  const relative = row.key === "share" || row.key === "revenue_growth";
  const ratio = row.numerator != null && row.denominator != null;
  const value = format(row.key, row.value);
  const quotient = ratio && row.denominator !== 0 ? row.numerator / row.denominator : null;
  return <details className="se-measure">
    <summary>
      <span>{row.name}<small>{row.owner} · {value}{relative && " opening level"}</small></span>
      <strong>{points(row.points)} pts</strong>
    </summary>
    <div className="se-data">
      <h4>Where the result came from</h4>
      <p>{row.source} · {row.kind}</p>
      <p>{row.formula}</p>
      {quotient != null && <p className="se-calc">{numeric.format(row.numerator)} ÷ {numeric.format(row.denominator)} ≈ {format(row.key, quotient)}</p>}
      {ratio && row.denominator === 0 && <p>Numerator {numeric.format(row.numerator)} · Denominator 0</p>}
      {relative && <p>Current {row.key === "share" ? "market share " + percent.format(row.raw) : "revenue $" + numeric.format(row.raw) + "M"}. The opening level is 1×.</p>}
      {row.status && <p>{row.status}</p>}
      <h4>How it contributed</h4>
      <p>Scored value <strong>{value}</strong>. {row.high < row.low ? "Lower" : "Higher"} is better. The scale runs from {format(row.key, row.low)} for zero credit to {format(row.key, row.high)} for full credit.</p>
      <div className="se-scale" aria-hidden="true"><span style={{ width: percent.format(row.index) }}/></div>
      <p>Scale position {percent.format(row.index)} · Measure weight {percent.format(row.weight)} · Perspective weight {percent.format(weight)}</p>
      <p className="se-calc">{percent.format(row.index)} × {percent.format(row.weight)} × {percent.format(weight)} × 100 ≈ <strong>{points(row.points)} points</strong></p>
    </div>
  </details>;
}

function Breakdown({ evidence }) {
  const { weights, perspectives, rows } = evidence;
  const keys = Object.keys(perspectives);
  const [active, select] = useState(keys[0]);
  return <div className="se-body">
    <p>Choose a perspective, then open a measure to see its source and calculation.</p>
    <div className="se-options" role="group" aria-label="Scorecard perspectives">
      {keys.map(key => <button key={key} type="button" aria-pressed={active === key} onClick={() => select(key)}>
        <span>{labels[key] || key}</span>
        <strong>{points(perspectives[key] * weights[key] * 100)} pts</strong>
        <small>{percent.format(perspectives[key])} × {percent.format(weights[key])} weight</small>
      </button>)}
    </div>
    <h3 aria-live="polite">{labels[active] || active} measures</h3>
    {rows.filter(row => row.perspective === active).map(row => <Measure key={row.key} row={row} weight={weights[active]}/>)}
    <p className="se-note">Scale positions range from 0% to 100%. Points add up to the firm score out of 100. Displayed values are rounded.</p>
  </div>;
}

export default function ScoreEvidence({ competition }) {
  const dialog = useRef(null);
  const title = useId();
  const evidence = competition?.score_evidence;
  const round = competition?.latest?.round;
  if (!round || !evidence) return null;
  if (evidence.unavailable || evidence.round_no !== round || !evidence.rows?.length) {
    return <p className="cc-muted cc-small">Score evidence is unavailable for round {round}.</p>;
  }
  return <>
    <button type="button" className="cc-button se-trigger" aria-haspopup="dialog" onClick={() => dialog.current.showModal()}>View score evidence</button>
    <dialog key={round} className="se-dialog" aria-labelledby={title} ref={dialog}>
      <div className="se-head">
        <div>
          <p>Balanced Scorecard · Round {round}</p>
          <h2 id={title}>Firm score · {points(evidence.firm_score * 100)} / 100</h2>
        </div>
        <button type="button" className="cc-button cc-button--ghost" onClick={() => dialog.current.close()}>Close</button>
      </div>
      <Breakdown evidence={evidence}/>
    </dialog>
  </>;
}
