/* eslint-disable react/prop-types */
import { useId, useRef, useState, useEffect } from "react";
import "./ScoreEvidence.css";
import ScoreRecords from "./ScoreRecords.jsx";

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

const topics = {
  ap_match: "Invoice matching and AI control risk",
  forecast_accuracy: "Forecast and actual demand",
  inventory_accuracy: "Inventory discrepancies",
  on_time: "Delivery performance",
  trained: "Employee training",
  change_health: "Change health",
};

function MarketEvidence({ market }) {
  const pct = (v) => v == null ? "No activity" : percent.format(v);
  const factors = [
    ["Strategy premium", market.premium],
    ["Additional discount", market.discount],
    ["Minimum price", market.floor],
    ["Average quoted price", market.price],
  ];
  return <div className="se-records se-market">
    <h4>Pricing and customer preference</h4>
    <p><strong>{market.strategy}</strong> · Prices start at 100% of the market reference.
      The firm adds its premium and subtracts any additional discount.
      Segment terms and price limits determine the final quotes.</p>
    <dl>{factors.map(([label, value]) =>
      <div key={label}><dt>{label}</dt><dd>{pct(value)}</dd></div>)}</dl>
    <p>Existing segment discounts averaged {pct(market.concessions)} of the reference price.
      These count toward the savings passed to customers. The minimum uses four quarters of operating costs.</p>
    <h4>Evidence from the prior two quarters</h4>
    <p>Returns {pct(market.damage)} · Estimated service including recovery {pct(market.service)} ·
      Innovation index {pct(market.innovation)}</p>
    <p>Each row shows the share of new units shipped and kept in the order quarter, then the adjustment to customer preference.
      A factor of 1.00× is neutral.</p>
    <dl>{Object.entries(market.segments).map(([key, name]) =>
      <div key={key}><dt>{name}</dt>
        <dd>{pct(market.delivery[key])} · {market.affinity[key].toFixed(3)}×</dd>
      </div>)}</dl>
    <p>Volume buyers value fulfillment. Premium, industrial and EV buyers also consider damage, service and innovation respectively.</p>
  </div>;
}

function Measure({ row, weight, round, jump, controls }) {
  const panel = useRef(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (jump?.key !== row.key) return;
    panel.current.open = true;
    const summary = panel.current.querySelector("summary");
    summary.focus({ preventScroll: true });
    summary.scrollIntoView({ block: "start" });
  }, [jump, row.key]);
  const relative = row.key === "share" || row.key === "revenue_growth";
  const ratio = row.numerator != null && row.denominator != null;
  const value = format(row.key, row.value);
  const quotient = ratio && row.denominator !== 0 ? row.numerator / row.denominator : null;
  return <details ref={panel} className="se-measure" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>
      <span>{row.name}<small>{row.owner} · {value}{relative && " opening level"}</small></span>
      <strong>{points(row.points)} pts</strong>
    </summary>
    <div className="se-data">
      <h4>Where the result came from</h4>
      <p><strong>Source</strong> · {row.source} · {row.kind}</p>
      <p>{row.formula}</p>
      {quotient != null && <p className="se-calc">{controls && "Weighted total ÷ available weight · "}{numeric.format(row.numerator)} ÷ {numeric.format(row.denominator)} ≈ {format(row.key, quotient)}</p>}
      {ratio && row.denominator === 0 && <p>Numerator {numeric.format(row.numerator)} · Denominator 0</p>}
      {relative && <p>Current {row.key === "share" ? "market share " + percent.format(row.raw) : "revenue $" + numeric.format(row.raw) + "M"}. The opening level is 1×.</p>}
      {row.status && <p><strong>Status</strong> · {row.status}</p>}
      {row.market && <MarketEvidence market={row.market} />}
      <h4>How it contributed</h4>
      <p>Scored value <strong>{value}</strong>. {row.high < row.low ? "Lower" : "Higher"} is better. The scale runs from {format(row.key, row.low)} for zero credit to {format(row.key, row.high)} for full credit.</p>
      <div className="se-scale" aria-hidden="true"><span style={{ width: percent.format(row.index) }}/></div>
      <p>Scale position {percent.format(row.index)} · Measure weight {percent.format(row.weight)} · Perspective weight {percent.format(weight)}</p>
      <p className="se-calc">{percent.format(row.index)} × {percent.format(row.weight)} × {percent.format(weight)} × 100 ≈ <strong>{points(row.points)} points</strong></p>
      {open && Array.isArray(row.details) && <ScoreRecords row={row} round={round} controls={controls} />}
    </div>
  </details>;
}

function Breakdown({ evidence }) {
  const { weights, perspectives, rows } = evidence;
  const keys = Object.keys(perspectives);
  const [active, select] = useState(keys[0]);
  const [jump, setJump] = useState(null);
  const controls = evidence.profile === "invoice_operations_v9";
  const records = rows.filter(row => Array.isArray(row.details));
  return <div className="se-body">
    {(controls || evidence.profile === "invoice_operations_v8") && records.length > 0 && <div className="se-topics">
      <h3>Explore company records</h3>
      <div>{records.map(row =>
        <button key={row.key} type="button" onClick={() => {
          select(row.perspective);
          setJump({ key: row.key });
        }}>{controls && row.key === "ap_match" ? row.name : topics[row.key] || row.name}</button>
      )}</div>
    </div>}
    <p>Choose a perspective, then open a measure to see its source and calculation.</p>
    <div className="se-options" role="group" aria-label="Scorecard perspectives">
      {keys.map(key => <button key={key} type="button" aria-pressed={active === key} onClick={() => { setJump(null); select(key); }}>
        <span>{labels[key] || key}</span>
        <strong>{points(perspectives[key] * weights[key] * 100)} pts</strong>
        <small>{percent.format(perspectives[key])} × {percent.format(weights[key])} weight</small>
      </button>)}
    </div>
    <h3 aria-live="polite">{labels[active] || active} measures</h3>
    {rows.filter(row => row.perspective === active).map(row => <Measure key={row.key} row={row} weight={weights[active]} round={evidence.round_no} jump={jump} controls={controls && row.key === "ap_match"}/>)}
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
          <p>Balanced Scorecard · Round {round}{evidence.profile === "invoice_operations_v8" && " · v8"}{evidence.profile === "invoice_operations_v9" && " · v9"}</p>
          <h2 id={title}>Firm score · {points(evidence.firm_score * 100)} / 100</h2>
        </div>
        <button type="button" className="cc-button cc-button--ghost" onClick={() => dialog.current.close()}>Close</button>
      </div>
      <Breakdown evidence={evidence}/>
    </dialog>
  </>;
}
