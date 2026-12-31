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
    {market.service_target && <p>Service experience from 50% to 100% maps to the full range of buyer preferences.
      Once a buyer’s service needs are met, better service earns no further preference from that buyer.</p>}
    {market.coverage > 0 && <p>Customer records and sales pipeline coverage support follow-up on {pct(market.coverage)} of accounts (estimated).
      Prior service and orders customers kept support an additional {pct(market.negotiated)} of the reference price, included in the strategy premium.</p>}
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

function IndexBreakdown({ evidence, history }) {
  const { rows, weights, round_no: n } = evidence;
  const missing = <p className="se-note">Cumulative breakdown unavailable for this history.</p>;
  if (!Array.isArray(history) || history.length !== n) return missing;
  const sums = Object.fromEntries(rows.map(row => [row.key, 0]));
  let total = 0;
  for (const [i, record] of history.entries()) {
    if (record.round !== i + 1 || !Number.isFinite(record.firm_score) ||
        !Number.isFinite(record.cumulative_score)) return missing;
    let score = 0;
    for (const row of rows) {
      const value = record.kpi_indices?.[row.key];
      if (!Number.isFinite(value) || value < 0 || value > 1) return missing;
      const earned = value * row.weight * (record.perspective_weights?.[row.perspective] ?? 0.25) * 100;
      if (i === n - 1 && Math.abs(earned - row.points) > 1e-7) return missing;
      sums[row.key] += earned;
      score += earned;
    }
    total += score;
    if (Math.abs(score - record.firm_score * 100) > 1e-7 ||
        Math.abs(total / (i + 1) - record.cumulative_score * 100) > 1e-7) return missing;
  }

  function cells(latest, average) {
    const delta = n > 1 ? (latest - average) / (n - 1) : 0;
    return <><td>{points(latest)}</td><td>{points(average)}</td>
      <td>{n === 1 ? "—" : (delta >= 0.005 ? "+" : "") + points(Math.abs(delta) < 0.005 ? 0 : delta)}</td></>;
  }
  return <details className="se-index">
    <summary>Cumulative performance index · {points(total / n)} / 100</summary>
    <p>Each round counts equally. Competitive scoring uses 25% per perspective. Earlier rounds retain their recorded weights. See the <a href="/scorecard">company scorecard</a> for your team’s priorities. Average points across rounds 1 to {n} add up to your index.
      {n > 1 && " Change shows how much this round moved each average."} Figures are rounded.</p>
    <table aria-label="Cumulative weighted points">
      <thead><tr><th>Measure</th><th>Round {n}</th><th>Average</th><th>Change</th></tr></thead>
      {Object.keys(weights).map(group => {
        const measures = rows.filter(row => row.perspective === group);
        return <tbody key={group}>
          <tr><th scope="row">{labels[group]}</th>
            {cells(measures.reduce((s, r) => s + r.points, 0), measures.reduce((s, r) => s + sums[r.key], 0) / n)}</tr>
          {measures.map(row => <tr key={row.key}><th scope="row">{row.name}</th>
            {cells(row.points, sums[row.key] / n)}</tr>)}
        </tbody>;
      })}
      <tfoot><tr><th scope="row">Total points</th>{cells(evidence.firm_score * 100, total / n)}</tr></tfoot>
    </table>
  </details>;
}

const capabilityNames = {
  customer_360: "Customer records", quality_spc: "Quality control", service_case_mgmt: "Service case management",
  sales_pipeline: "Sales pipeline", production_execution: "Production execution",
};
function JointPlanning({ plan }) {
  if (!plan) return null;
  const constraints = {
    staff: "trained staff using the system", capability: "configured capability",
    redesign: "process redesign", authority: "decision rights",
    delayed: "Data transfer delayed", failed: "Data transfer failed",
  };
  const units = value => numeric.format(value / 1000);
  return <div>
    <h3>Sales and production planning</h3>
    <p>Inventory · {plan.stock === "legacy" ? "Spreadsheet" : plan.stock}
      {plan.launch && <> · {plan.launch === "capacity" ? "Capacity-based" : plan.launch === "staged" ? "Staged" : "Full"} quality rollout</>}</p>
    {plan.capacity && <p>Launch review · Forecast and backlog {units(plan.capacity.committed)} units.
      {" "}Approved {units(plan.capacity.allowed)} of {units(plan.capacity.requested)} extra units.
      {plan.capacity.binding !== "none" && <> Limited by {plan.capacity.binding}.</>}
      {" "}Supply estimate uses last quarter’s receipts, stock and yield.</p>}
    <ul>{plan.actions.map(action => <li key={action.name}>
      <strong>{action.name}</strong>{action.source && <> · {action.source}</>}<br />
      {action.blocked ? (constraints[action.blocked] || action.blocked) :
        <>{percent.format(action.share)} coverage, limited by {constraints[action.constraint]} in {action.limiting_product}.
          {action.request != null && <> Requested {units(action.request)} extra units.</>}</>}
    </li>)}</ul>
    <p>Additional stock target · {units(plan.reserve)} units. Overlapping requests share stock and available cash limits the target.</p>
    <p>Production · {numeric.format(plan.planned)} planned · {numeric.format(plan.actual)} produced</p>
    {plan.forecast != null && <p>Next quarter forecast · {units(plan.forecast)} units
      {plan.base != null && <> · Base {units(plan.base)} · Same quarter last year {units(plan.seasonal)}</>}
      {plan.adjusted != null && <> · Seasonal change forecast {units(plan.adjusted)} · Weight {percent.format(plan.weight)} based on {plan.samples} recent quarters</>}</p>}
    {plan.segments && <>
      <h3>Segment performance</h3>
      <ul>{plan.segments.map(row => <li key={row.name}>
        <strong>{row.name}{row.target && " · Target segment"}</strong><br />
        {units(row.orders_milli)} units ordered · {row.penetration == null ? "No market" : percent.format(row.penetration) + " market share"} · {" "}
        {row.retention == null ? "No renewal offers" : percent.format(row.retention) + " of offered units renewed"}<br />
        Sales ${points(row.sales_cents / 1e8)}M · Contribution ${points(row.contribution_cents / 1e8)}M
        {row.project && <><br />Design complete {percent.format(row.project.completed)} · Released {percent.format(row.project.released)} · Innovation premium {percent.format(row.premium)} of reference price</>}
      </li>)}</ul>
      <p>Contribution deducts materials, production run costs, flexible capacity and account service from net sales. Shared overhead and IT costs remain at company level.</p>
    </>}
  </div>;
}

function Alignment({ latest }) {
  if (!latest.alignment) return null;
  const reasons = {
    transition: "Strategy or objective change in progress", file: "File transfer only",
    delayed: "Data connection delayed", failed: "Data connection failed", stale: "Previous data refresh incomplete",
  };
  return <details className="se-index se-alignment">
    <summary>Strategy and application fit · Round {latest.round}</summary>
    <p>These percentages show how much of a capability the firm can use before and after strategic alignment.
      Configuration, staff adoption and system availability limit the gain. Adoption does not change scorecard weights.</p>
    <JointPlanning plan={latest.planning}/>
    {!latest.alignment.length && <p>No deployed system is available for this comparison yet.</p>}
    {latest.alignment.map(({ product, family, priority, multiplier, objective, blocked, gains, process }) => <div key={product}>
      <h3>{product}{objective && " · " + objective}</h3>
      {priority && <p><strong>{family} · {priority}</strong> · {multiplier.toFixed(2)}× before adoption</p>}
      {priority === "Shared" ? <p>The same configuration receives the same multiplier under every strategy.</p>
        : priority === "Supporting" ? <p>The system contributes through ordinary operations.</p>
        : priority === "Mismatch" ? <p>This family falls outside the strategy’s priorities. Its contribution is reduced and it receives no strategic gain.</p>
        : process && blocked ? <p>{reasons[blocked] || blocked}. No specialist work this round.</p>
        : process && process.cases != null ? <p>Customer cases handled · {process.cases} · {process.minutes} minutes used
          {process.agreement_cases != null && <><br />Agreement reviews · {process.agreement_cases} · Other service cases · {process.cases - process.agreement_cases}</>}</p>
        : process ? <p>Changeovers avoided · {process.changeovers} · {process.minutes} minutes saved</p>
        : !objective ? <p>No matching objective. Ordinary operational benefits still apply.</p>
        : blocked ? <p>{reasons[blocked] || "Required system unavailable"}. No additional benefit this round.</p>
        : !Object.keys(gains).length ? <p>No additional capability realized this round.</p>
        : <ul>{Object.entries(gains).map(([key, gain]) => {
          const level = latest.capabilities[key];
          return <li key={key}>{capabilityNames[key] || key.replaceAll("_", " ")} · {percent.format(level - gain)} → {percent.format(level)}</li>;
        })}</ul>}
    </div>)}
  </details>;
}

function OutcomePilot({ pilot, official, target }) {
  if (!pilot) return null;
  const { cost, innovation, customers, segments } = pilot.outcomes;
  const units = v => numeric.format(v / 1000);
  const money = v => new Intl.NumberFormat("en-US", {
    style: "currency", currency: "USD", maximumFractionDigits: 0,
  }).format(v / 100);
  const pct = v => v == null ? "No observations" : percent.format(v);
  const metrics = { growth: "Revenue growth", margin: "Operating margin", profit: "Net income", unit_cost: "Unit cost" };
  return <details className="se-pilot">
    <summary>Experimental scorecard · Ungraded</summary>
    <div className="se-data">
      <p><strong>Cumulative {points(pilot.cumulative * 100)} / 100</strong> · This round {points(pilot.score * 100)} · Official round score {points(official * 100)}</p>
      <p>This experiment uses 25 points per perspective regardless of team weights. Only Financial and Customer use different measures here. Grades and rankings still use the official score.</p>
      <h4>Financial · {points(25 * pilot.perspectives.financial)} / 25</h4>
      <ul>{Object.entries(metrics).map(([k, label]) =>
        <li key={k}>{label} · {points(6.25 * pilot.financial[k])} / 6.25</li>)}</ul>
      <p>Net income was {pct(pilot.net_income / pilot.base_sales)} of handover sales. The scale runs from −5% to 20%. Revenue uses 70–200% of handover sales and operating margin uses 0–25%.</p>
      <h4>Customer · {points(25 * pilot.perspectives.customer)} / 25</h4>
      <p>Renewal volume replaces modeled churn. {customers.rate == null
        ? "Insufficient offers. Half credit applies."
        : <>{units(customers.kept)} of {units(customers.offered)} units renewed ({pct(customers.rate)}) over up to four rounds.</>} The 60–100% scale gives {points(3.75 * pilot.retention_index)} / 3.75 points.</p>
      <h4>Strategic outcomes this round</h4>
      <p>These figures explain business results and earn no extra points.</p>
      <p><strong>Cost Leadership</strong> · ${points(cost.unit_cost)} per good kWh · {pct(cost.production_yield)} yield</p>
      <p><strong>Differentiation</strong> · {units(innovation.kept)} units kept from on-time spot shipments with a product release. Innovation premium {money(innovation.premium_cents)}. Shipment margin {money(innovation.shipment_margin_cents)} after materials, run and flex costs.</p>
      <p><strong>Customer Intimacy</strong> · Renewed accounts contributed {money(customers.repeat_cents)} after materials, flex and account service.</p>
      <p><strong>Focus</strong> · Change in segment share since handover and contribution after variable costs.</p>
      <ul>{Object.entries(segments).map(([k, s]) =>
        <li key={k}>{pilot.names[k]}{target === k && " · Target"} · {s.change == null ? "No market" : points(s.change * 100) + " percentage points"} · {money(s.contribution_cents)}</li>)}</ul>
    </div>
  </details>;
}

function Breakdown({ evidence, history, latest }) {
  const { weights, perspectives, rows } = evidence;
  const keys = Object.keys(perspectives);
  const [active, select] = useState(keys[0]);
  const [jump, setJump] = useState(null);
  const controls = evidence.profile === "invoice_operations_v9";
  const records = rows.filter(row => Array.isArray(row.details));
  return <div className="se-body">
    <IndexBreakdown evidence={evidence} history={history}/>
    <OutcomePilot pilot={evidence.shadow} official={evidence.firm_score} target={evidence.shadow?.target}/>
    <Alignment latest={latest}/>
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
      <Breakdown evidence={evidence} history={competition.history} latest={competition.latest}/>
    </dialog>
  </>;
}
