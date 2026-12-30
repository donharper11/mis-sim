/* eslint-disable react/prop-types */
import { periodLabel } from "./periodLabel.js";
import { useState } from "react";
import "./invoiceOperations.css";
import Implementation from "./Implementation.jsx";
import CompanyHistory from "./CompanyHistory.jsx";

const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const money = cents => usd.format(cents / 100);
const units = milli => (milli / 1000).toLocaleString("en-US");
const hours = mins => (mins / 60).toFixed(1) + " h";
const policies = invoices => ({
  review: "Human sign-off",
  strict: "Approve at 95 or above",
  delegated: invoices.dictionary?.version === "invoice_operations_v9" ? "Approve at 80 or above" : "Approve at 85 or above",
});
const invoiceSearch = value => value.trim().toLowerCase().replaceAll("_", "-");
const filters = {
  All: () => true,
  Discrepancies: r => r.issue,
  Reviews: r => !r.cleared,
  AI: r => r.actor === "AI",
  "Wrong approvals": r => r.cleared && r.issue,
};
function perInvoice(r) {
  if (!r?.rows.length) return null;
  const minutes = r.workforce ? r.rows.reduce((total, row) => total + row.minutes, 0) : r.minutes;
  return minutes / r.rows.length;
}

const system = (invoices, key) => key === "erp" ? "Sage 300 and Excel" : invoices.names[key] || key;

const faults = {
  server_room: "Server room unavailable", cloud: "Amazon EC2 unavailable",
  onprem: "Lenovo server unavailable", custom_erp: "Custom ERP unavailable",
  sap: "SAP service unavailable", netsuite: "NetSuite service unavailable", hybrid_plat: "Hybrid host unavailable",
  kingdee: "Kingdee service unavailable", ai_invoice: "Basware unavailable",
  stock_database: "Stock database unavailable", delayed: "Receipt feed late", failed: "Connection failed",
};
const paths = { native: "Shared ERP records", file: "Manual file", integration: "MuleSoft", paper: "Original documents" };

function ReceiptSettings({ invoices, locked, saving, submit }) {
  const data = invoices.register.delivery;
  const [choice, setChoice] = useState(data.route);
  return <details className="ap-reference">
    <summary>Receipt delivery · {data.route === "manual" ? "Manual file" : "Automatic when available"}</summary>
    <p>Purchasing sends stock receipts to {system(invoices, invoices.register.owner)}.
      {data.host && <> The ERP runs on {system(invoices, data.host)}.</>} {data.pending} copies await delivery.</p>
    {data.dispatch && <p>Order dispatch · {paths[data.dispatch]}. Changing receipt delivery affects Finance only.</p>}
    {data.shared_stock ? (
      <p>Inventory and supplier invoices share one ERP. Automatic delivery reads receipts directly. A manual file is still available.</p>
    ) : <p>Automatic delivery uses MuleSoft with a live ERP. Otherwise Finance imports a file.
      {data.connector ? " If the connection fails, a manual file can bypass it while the ERP and stock database are working." : " MuleSoft is not live."}</p>}
    <div className="ap-controls">
      <select aria-label="Receipt delivery method" value={choice} disabled={locked || saving} onChange={e => setChoice(e.target.value)}>
        <option value="auto">Automatic when available</option>
        <option value="manual">Manual file</option>
      </select>
      <button disabled={locked || saving || choice === data.route} onClick={() => submit(choice, "ap_route")}>Save delivery method</button>
    </div>
  </details>;
}

function ServiceReport({ report, invoices }) {
  const d = report.delivery;
  const affected = report.rows.filter(r => r.interruption);
  const host = d.host === "server_room" ? "Inherited server room" : d.host === "kingdee" ? "Kingdee managed hosting" : system(invoices,d.host);
  return <>
    <h3>Receipt delivery · {periodLabel(report.period)}</h3>
    <p>Stock database → {paths[d.route]} → {system(invoices, report.credit.owner)}<br/>Hosted on {host}</p>
    <div className="ap-stats">
      <div>Manual fallback<b>{affected.length}</b>invoices</div>
      <div>Still waiting<b>{d.pending.length}</b>receipt copies</div>
      <div>Recovered<b>{d.recovered.length}</b>earlier copies</div>
      <div>{report.workforce ? "Delivery work required" : "Delivery work"}<b>{d.extra_minutes} min</b>includes {d.retry_minutes} min of recovery</div>
    </div>
    {Object.entries(faults).map(([key,label]) => {
      const rows = affected.filter(r => r.interruption === key);
      return rows.length > 0 && <p key={key}><strong>{label}</strong> · {rows.length} invoices referred to Finance.</p>;
    })}
    {affected.length > 0 && <p>Finance must check source documents before posting. These invoices missed first-pass approval. Use the Interruptions filter below to inspect them.</p>}
    <details className="ap-reference">
      <summary>Receipt history · {d.last_complete != null ? "Last complete in " + periodLabel(d.last_complete) : "No complete round yet"}</summary>
      <p>{d.last_feed != null ? "Last complete automatic delivery in " + periodLabel(d.last_feed) + "." : "No complete automatic delivery recorded."} Manual imports can bring ERP records up to date while the feed is offline.</p>
      <p>Opening queue {d.opening} · New {report.rows.filter(r => r.receipt_path === "paper").length} · Recovered {d.recovered.length} · Closing queue {d.pending.length}</p>
      <p>Finance imports files at four minutes per ERP receipt. Recovery takes two minutes per copy with automatic delivery or six minutes by file. {report.workforce ? "See Finance workload for minutes completed and carried forward." : "Delivery work is included in Finance time above."}</p>
      <p>Each retry updates the receipt copy only. The original invoice and payment schedule stay in place.</p>
      {d.pending.map(m => <p key={m.ref}><b>GR-{m.ref}</b> · {faults[m.reason]} · Waiting since {periodLabel(m.period)} · {units(m.quantity)} units received</p>)}
      {d.recovered.map(m => <p key={m.ref}><b>GR-{m.ref}</b> · Received in {periodLabel(m.period)} · Recovered via {paths[m.via]} · {units(m.quantity)} units received</p>)}
    </details>
  </>;
}

const staffing = { lean: "No overtime", standard: "Standard", support: "Extra support" };
const actions = { parallel: "Run in parallel", switch: "Switch systems", rollback: "Return to previous system", retire: "Retire previous system", cancel: "End parallel run" };

const collectionPolicies = { standard: "Standard", followup: "Follow-up" };

function CollectionsPlan({ data, locked, saving, submit }) {
  const [choice, setChoice] = useState(data.policy);
  return <details className="ap-reference">
    <summary>Order to cash · {collectionPolicies[data.policy]} collections</summary>
    <p>Open orders {units(data.open_milli)} units · Customers owe {money(data.closing_cents)}, including {money(data.overdue_cents)} overdue.</p>
    <p>Customer invoices fall due the round after shipment. Under standard collections some customers pay a round late. Follow-up collects all amounts due this round.</p>
    <div className="ap-controls">
      <select aria-label="Customer collections policy" disabled={locked || saving} value={choice} onChange={e => setChoice(e.target.value)}>
        {Object.entries(collectionPolicies).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select>
      <button disabled={locked || saving || choice === data.policy} onClick={() => submit(choice, "collections")}>Save collections policy</button>
    </div>
    <p>{data.policy === "followup" ? <>Follow-up fee this round · {money(data.fee_cents)}.</> :
      <>Standard collections have no fee. Follow-up would cost {money(data.fee_cents)} this round.</>} Follow-up charges a fee each round that starts with unpaid invoices. Revenue is recorded when goods ship, less credits for damage.</p>
  </details>;
}

function SalesReport({ report, periods }) {
  const { sales: s, period } = report;
  const [filter, setFilter] = useState("Orders");
  const [query, setQuery] = useState("");
  const closed = periods.filter(p => p.sales && p.period <= period);
  const payments = new Map(closed.flatMap(p => p.sales.collections.map(c => [c.invoice_id, c])));
  const invoices = new Map(closed.flatMap(p => p.sales.invoices.map(i => [i.shipment_id, i])));
  const shipments = new Map(closed.flatMap(p => p.sales.rows.filter(o => o.shipment_id).map(o => [o.shipment_id, o])));
  const invoicesById = new Map([...invoices.values()].map(i => [i.invoice_id, i]));
  const outstanding = [...invoices.values()].filter(i => i.net_cents > 0 && !payments.has(i.invoice_id));
  const views = {
    Orders: s.rows,
    "Unfilled or cancelled": s.rows.filter(o => o.open_milli || o.cancelled_milli),
    "Damage returns": s.rows.filter(o => o.returned_milli),
    Receivables: outstanding,
    Overdue: outstanding.filter(i => i.due_period <= period),
    Collections: s.collections.map(c => invoicesById.get(c.invoice_id)),
  };
  const search = query.toLowerCase().trim();
  const documents = views[filter].map(row => {
    const invoice = row.invoice_id ? row : invoices.get(row.shipment_id);
    const payment = payments.get(invoice?.invoice_id);
    return { row, invoice, payment, order: row.invoice_id ? shipments.get(row.shipment_id) : row };
  }).filter(({ row, invoice, payment }) =>
    [row.customer, row.segment, row.order_id, row.shipment_id, invoice?.invoice_id, payment?.collection_id].join(" ").toLowerCase().includes(search));
  return <details className="ap-reference ap-sales">
    <summary>Order to cash · {periodLabel(period)} · {money(s.revenue_cents)} net sales</summary>
    <div className="ap-stats">
      <div>Shipped<b>{units(s.shipped_milli)} units</b>{units(s.returned_milli)} returned</div>
      <div>Collected<b>{money(s.collected_cents)}</b>{collectionPolicies[s.policy]} · {money(s.fee_cents)} fee</div>
      <div>Receivables<b>{money(s.closing_cents)}</b>{money(s.closing_cents - s.overdue_cents)} not yet due</div>
      <div>Overdue<b>{money(s.overdue_cents)}</b>{views.Overdue.length} invoices</div>
    </div>
    <p>{s.interruption && <strong>ERP feed interrupted · {faults[s.interruption]}. </strong>}{s.connected
      ? "Connected ERP feed · Pick capacity 520 units. Damage rate 0.2%."
      : "Manual picking · Up to 94% of the workload, capped at 380 units. Damage rate 1%."}</p>
    <p>Opening orders {units(s.opening_milli)} units · New {units(s.ordered_milli)} · Carried forward {units(s.open_milli)} · Cancelled {units(s.cancelled_milli)}. Unfilled quantities carry forward once.</p>
    <details>
      <summary>How sales become cash</summary>
      <p>A working ERP connection raises picking capacity from 94% of work capped at 380 units to 520 units. Delivery damage falls from 1% to 0.2%. Returned goods cannot be resold.</p>
      <p>Sales invoices {money(s.gross_cents)} − damage credits {money(s.credit_cents)} = net sales {money(s.revenue_cents)}.</p>
      <p>Opening receivables {money(s.opening_cents)} + net sales {money(s.revenue_cents)} − customer payments {money(s.collected_cents)} = closing receivables {money(s.closing_cents)}.</p>
      <p>Invoices fall due one round after shipment. Receivables include both current and overdue amounts. Collections come from earlier shipments.</p>
    </details>
    <div className="ap-controls">
      <select aria-label="Customer records" value={filter} onChange={e => setFilter(e.target.value)}>
        {Object.entries(views).map(([key, rows]) => <option key={key} value={key}>{key} ({rows.length})</option>)}
      </select>
      <input type="search" aria-label="Search customer records" value={query} onChange={e => setQuery(e.target.value)} placeholder="Customer or document ID"/>
    </div>
    {!documents.length && <p>No matching customer records.</p>}
    {documents.map(({ row, invoice: i, payment, order }) => <details className="ap-doc" key={row.invoice_id || row.order_id}>
      <summary>
        <span>{row.customer} · {row.invoice_id || row.order_id}</span>
        <span>{row.invoice_id ? money(i.net_cents) : units(row.shipped_milli) + " units shipped"}
          {row.returned_milli > 0 && " · Damage return"}{row.cancelled_milli > 0 && " · Cancelled balance"}</span>
      </summary>
      <p>{row.order_id} · {row.segment} · Ordered in {periodLabel(row.origin)}</p>
      <p>{periodLabel(i?.period ?? period)} · {order.origin === (i?.period ?? period) ? "Ordered" : "Carried in"} {units(order.ordered_milli)} units at {money(order.price_cents)} each · Reserved {units(order.reserved_milli)} · Picked {units(order.picked_milli)} · Shipped {units(order.shipped_milli)} · Open {units(order.open_milli)} · Cancelled {units(order.cancelled_milli)}.</p>
      {order.ordered_milli > order.reserved_milli && <p>Stock unavailable for {units(order.ordered_milli - order.reserved_milli)} units.</p>}
      {order.reserved_milli > order.picked_milli && <p>Picking capacity ran out with {units(order.reserved_milli - order.picked_milli)} reserved units waiting.</p>}
      {order.returned_milli > 0 && <p>{units(order.returned_milli)} units returned for delivery damage.</p>}
      {i ? <>
        <p>Shipment {i.shipment_id} · {periodLabel(i.period)}<br/>Invoice {i.invoice_id} · {money(i.gross_cents)} less {money(i.credit_cents)} credit = {money(i.net_cents)}.</p>
        {i.net_cents === 0 ? <p>Fully credited. No payment due.</p> : <p>Due {periodLabel(i.due_period)} · {payment ? <>Collected {money(payment.amount_cents)} in {periodLabel(payment.period)} · {payment.collection_id}</> :
          i.due_period <= period ? "Overdue at close" : "Not yet due at close"}</p>}
      </> : <p>No shipment or invoice this round.</p>}
    </details>)}
  </details>;
}

function StockPlan({ data, locked, saving, submit }) {
  return <details className="ap-reference">
    <summary>Warehouse stock · {data.planned ? "Count scheduled" : "No count scheduled"}</summary>
    <p>Recorded raw materials <strong>{units(data.recorded_milli)} units</strong> · Finished goods <strong>{units(data.finished_milli)} units</strong>.
      {data.last_count == null ? " No previous count." : " Last count in round " + data.last_count + "."}</p>
    <p>Purchasing targets a 5% material reserve and subtracts the warehouse balance when planning orders. If a supplier delivers less than it dispatched, the warehouse may overstate available stock. Purchasing can then order too little for production.</p>
    <p>A physical count costs <strong>{money(data.count_cost)}</strong>. At round close the warehouse corrects its raw material record for the next purchase plan. Finance keeps the original signed receipts.</p>
    <div className="ap-controls">
      <button disabled={locked || saving} onClick={() => submit(data.planned ? null : "count", "stock_count")}>
        {data.planned ? "Cancel stock count" : "Schedule stock count"}
      </button>
    </div>
  </details>;
}

function StockReport({ data: s, sales }) {
  const correction = s.counted ? (s.variance_milli > 0 ? "+" : "") + units(s.variance_milli) : "No count";
  return <details className="ap-reference ap-stock">
    <summary>Warehouse · {periodLabel(s.period)} · {s.counted ? "Count correction " + correction + " units" : "No physical count"}</summary>
    <p>{s.route === "connected" ? "Connected" : "Manual"} warehouse records. Finance keeps signed receipts separately. Connected deliveries use the signed quantity. Manual entries and interrupted deliveries use the quantity dispatched. Use the Warehouse differences filter below to check individual invoices.</p>
    <table>
      <thead><tr><th>Movement</th><th>Raw materials</th><th>Finished goods</th></tr></thead>
      <tbody>
        <tr><th>Opening</th><td>{units(s.opening_milli)}</td><td>{units(s.finished_open_milli)}</td></tr>
        <tr><th>Added</th><td>{units(s.received_milli)} received</td><td>{units(s.produced_milli)} produced</td></tr>
        <tr><th>Removed</th><td>{units(s.issued_milli)} issued</td><td>{units(s.sold_milli)} {sales ? "shipped" : "sold"}</td></tr>
        <tr><th>Count correction</th><td>{correction}</td><td>—</td></tr>
        <tr><th>Closing record</th><td>{units(s.recorded_milli)}</td><td>{units(s.finished_milli)}</td></tr>
        <tr><th>Closing value</th><td>{money(s.raw_cents)}</td><td>{money(s.finished_cents)}</td></tr>
      </tbody>
    </table>
    <p>{s.counted ? <>The count cost {money(s.count_cost)}. {s.variance_milli === 0 ? "The record matched the count." :
      <>The warehouse {s.variance_milli > 0 ? "added" : "removed"} {units(Math.abs(s.variance_milli))} units in its records for the next purchase plan. The adjustment did not move goods.</>}</> :
      "The next purchase plan uses the recorded balance. The physical balance remains unknown until a count."}</p>
    <p>Raw material shortfall against planned production {units(s.short_milli)} units · Spot purchases for flexible production {units(s.flex_milli)} units.</p>
    <p>Signed receipts {money(s.received_cents)} · Materials issued to production {money(s.issued_cents)} · Material cost of goods sold {money(s.cogs_cents)}.</p>
  </details>;
}

const guideAccess = { shared: "Both guides", limited: "Quantity guide only", offline: "No guides" };
const adoption = bp => (bp / 100).toLocaleString("en-US") + "%";

function FinanceAccess({ invoices, locked, saving, submit }) {
  const data = invoices.register.people;
  const [access, setAccess] = useState(data.access);
  return <details className="ap-reference">
    <summary>Finance guide access · {guideAccess[data.access]}</summary>
    <p>Finance uses the quantity guide for quantity differences and missing receipts. The price guide helps check supplier prices. Choose which guides Finance can read.</p>
    <div className="ap-controls">
      <select aria-label="Finance guide access" disabled={locked || saving} value={access} onChange={e => setAccess(e.target.value)}>
        {Object.entries(guideAccess).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select>
      <button disabled={locked || saving || access === data.access} onClick={() => submit(access, "guide_access")}>Save guide access</button>
    </div>
    <p><strong>{invoices.names.knowledge}</strong> · {data.knowledge_live ? "Live" : "Not live"} · Reduces search time for accessible guides.<br/>
      <strong>{invoices.names.collab}</strong> · {data.collab_live ? "Live" : "Not live"} · Speeds up handoffs to Purchasing and the Warehouse, even without guides.</p>
    <p>Find both systems in the IT Infrastructure catalogue. Savings depend on adoption and apply to new tasks. Previously queued work keeps its remaining time.</p>
  </details>;
}

function change(value, prior, format) {
  if (value == null || prior == null) return "No comparison";
  const delta = Number((value - prior).toFixed(3));
  if (!delta) return "Unchanged";
  return format(Math.abs(delta)) + (delta > 0 ? " higher" : " lower");
}

function Productivity({ data, previous, period }) {
  const [kind, setKind] = useState("");
  const [query, setQuery] = useState("");
  const kinds = [...new Set(data.tasks.map(t => t.kind))];
  const visible = data.tasks.filter(t => (!kind || t.kind === kind) &&
    ["INV-" + t.ref, t.department, t.source, t.channel].join(" ").toLowerCase().includes(invoiceSearch(query)));
  const decimal = n => n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });
  return <details className="ap-reference ap-people">
    <summary>Finance productivity · {periodLabel(period)} · {data.saved_minutes} min saved</summary>
    <p>{guideAccess[data.access]} · Effective adoption for guides {adoption(data.knowledge_bp)} and collaboration {adoption(data.collab_bp)}.</p>
    <table>
      <thead><tr><th>Measure</th><th>This round</th><th>Change from prior round</th></tr></thead>
      <tbody>
        <tr><th>Verified per hour</th><td>{data.per_hour == null ? "—" : decimal(data.per_hour)}</td><td>{change(data.per_hour, previous?.per_hour, decimal)}</td></tr>
        <tr><th>Minutes saved</th><td>{data.saved_minutes}</td><td>{change(data.saved_minutes, previous?.saved_minutes, String)}</td></tr>
        <tr><th>Extra labor cost</th><td>{money(data.labor_cents)}</td><td>{change(data.labor_cents, previous?.labor_cents, money)}</td></tr>
        <tr><th>Extra cost per verification</th><td>{data.labor_per_invoice_cents == null ? "—" : money(data.labor_per_invoice_cents)}</td><td>{change(data.labor_per_invoice_cents, previous?.labor_per_invoice_cents, money)}</td></tr>
      </tbody>
    </table>
    <p>Verified per hour counts completions, including older invoices, per hour spent verifying. Extra labor includes overtime and support. Regular labor is in unit costs.</p>
    <h3>New tasks · {data.tasks.length}</h3>
    <p>Search and handoff times are part of the required work. Savings reduce the minutes needed, even when work carries into a later round.</p>
    <div className="ap-controls">
      <select aria-label="Finance task type" value={kind} onChange={e => setKind(e.target.value)}>
        <option value="">All task types</option>
        {kinds.map(k => <option key={k}>{k}</option>)}
      </select>
      <input type="search" aria-label="Search Finance tasks" placeholder="Invoice, team, guide or channel" value={query} onChange={e => setQuery(e.target.value)}/>
    </div>
    {!visible.length && <p>No matching tasks.</p>}
    {visible.map(t => <details className="ap-doc" key={t.ref}>
      <summary><span>INV-{t.ref} · {t.kind}</span><span>{t.department} · {t.saved_minutes} min saved</span></summary>
      <p>Search · {t.source} · {t.search_minutes} min<br/>Handoff · {t.channel} · {t.handoff_minutes} min</p>
      <p>Base work {t.base_minutes} min − {t.saved_minutes} min saved = {t.minutes} min required.</p>
    </details>)}
  </details>;
}

function Staffing({ data, locked, saving, submit }) {
  const [choice, setChoice] = useState(data.policy);
  const plan = data.settings[choice];
  return <details className="ap-reference">
    <summary>Finance staffing · {staffing[data.policy]} · {data.backlog_count} awaiting verification</summary>
    <p>Carried forward · {money(data.unverified_cents)} in unverified receipts, {data.backlog_minutes} min of invoice work and {data.retry_remaining} min of recovery work.</p>
    <p>Finance works on migration first, then receipt recovery, then invoices in order of arrival. Unfinished work carries forward and can delay payment.</p>
    <div className="ap-controls">
      <select aria-label="Finance staffing" disabled={locked || saving} value={choice} onChange={e => setChoice(e.target.value)}>
        {Object.keys(data.settings).map(k => <option key={k} value={k}>{staffing[k]}</option>)}
      </select>
      <button disabled={locked || saving || data.policy === choice} onClick={() => submit(choice, "ap_staff")}>Save staffing</button>
    </div>
    <p>{hours(plan.regular)} regular time · Up to {hours(plan.limit)} overtime at $45/hour · {money(plan.staff_cost)} additional staffing cost this round.</p>
  </details>;
}

function ConnectionCheck({ probe, invoices }) {
  if (!probe) return <p>Live connectivity was not tested.</p>;
  return <p role="status">{periodLabel(probe.period)} test receipt · {system(invoices, probe.host)} · {paths[probe.route]} · <strong>{probe.issue ? faults[probe.issue] : "Received"}</strong>. {probe.issue
    ? "Switching risks missing receipts. Keep both systems running to repeat the test next round."
    : "This checks one delivery window. Conditions can change before the switch."}</p>;
}

function MigrationPlan({ invoices, target, host, valid, locked, saving, submit }) {
  const m = invoices.register.migration;
  const { shadow, reserve, planned } = m;
  function option(key) {
    const transfer = key === "parallel" || key === "switch";
    const op = transfer ? (key === "parallel" ? "ap_parallel" : "ap_transfer") : "ap_lifecycle";
    const blocked = m.blockers[key];
    const samePlan = planned === key && (key !== "parallel" ||
      (target === invoices.register.planned && host === (invoices.register.delivery.planned_host || null)));
    return <div key={key}>
      <div className="ap-controls">
        <button disabled={locked || saving || !!blocked || samePlan || (transfer && !valid)}
          onClick={() => submit(transfer ? target : key, op, transfer ? host : null)}>{actions[key]}</button>
        <span>{money(m.costs[key])} · {m.effort[key]} min of Finance time</span>
      </div>
      {blocked && <p>{blocked}</p>}
    </div>;
  }
  return <>
    {reserve ? <>
      <p>{system(invoices, reserve.owner)} has been on standby since {periodLabel(reserve.period)}. Keeping a system on standby costs {money(m.retention_cost)} per round, including the round you switch or return. Retirement permanently removes this register from the transfer options.</p>
      {option("rollback")}
      {option("retire")}
    </> : shadow ? <>
      <p>Parallel run · {system(invoices, shadow.target)} in {periodLabel(shadow.period)}. Switch to make it responsible for the register or end the parallel run to keep the current system.</p>
      <ConnectionCheck probe={shadow.probe} invoices={invoices}/>
      <p>The previous system will remain on standby at {money(m.retention_cost)} per round. Retire it once inherited invoices and receipt copies clear or return to it if needed.</p>
      {option("switch")}
      {option("cancel")}
    </> : target && <>
      <p>Compare open invoices and balances offline for one round. {invoices.support_base ? "A separate test receipt checks the target connection." : "Check host availability separately before switching."}</p>
      {option("parallel")}
    </>}
    {planned && <div className="ap-controls">
      <strong>At round close · {actions[planned]}{invoices.register.planned && " · " + system(invoices, invoices.register.planned)}</strong>
      <button disabled={locked || saving} onClick={() => submit(null, "ap_lifecycle")}>Clear plan</button>
    </div>}
    {m.retired.length > 0 && <p>Retired · {m.retired.map(k => system(invoices, k)).join(", ")}</p>}
  </>;
}

function WorkReport({ report, invoices }) {
  const w = report.workforce;
  const m = report.migration;
  const comparing = m && (m.action === "parallel" || (!m.action && !m.retention_cost));
  return <details className="ap-reference">
    <summary>Finance workload · {w.completed_count} verified · {w.backlog_count} still waiting{m?.action && " · " + actions[m.action]}</summary>
    {report.it_support && <p>IT support across all systems · {report.it_support.required.toFixed(1)} hours needed · {report.it_support.available.toFixed(1)} available · {(100 * report.it_support.coverage).toFixed(1)}% covered. {report.it_support.coverage < 1 && "Shortfalls limit adoption. Stagger new projects or hire IT support."}</p>}
    <p>{staffing[w.policy]} · {hours(w.regular)} regular time available plus up to {hours(w.limit)} overtime. Extra staffing cost {money(w.staff_cost)}.</p>
    <p>{w.used} minutes worked, including {w.overtime_minutes} minutes of overtime.</p>
    <table><thead><tr><th>Task</th><th>Minutes worked</th><th>Minutes left</th></tr></thead>
      <tbody>
        <tr><td>Migration</td><td>{w.project_minutes}</td><td>0</td></tr>
        <tr><td>Receipt recovery</td><td>{w.retry_minutes}</td><td>{w.retry_remaining}</td></tr>
        <tr><td>Invoice verification</td><td>{w.processing_minutes}</td><td>{w.backlog_minutes}</td></tr>
      </tbody></table>
    {m && <>
      {m.action && <p>{actions[m.action]} · {system(invoices, m.source)} → {system(invoices, m.target)} · {money(m.fee)} · {m.minutes} min</p>}
      {comparing && <p>Parallel comparison with {system(invoices, m.target)} · {m.compared} open invoices totaling {money(m.comparison_cents)}. Balances agree in the offline comparison.</p>}
      {comparing && <ConnectionCheck probe={m.probe} invoices={invoices}/>}
      {m.retention_cost > 0 && <p>Standby cost {money(m.retention_cost)}</p>}
    </>}
  </details>;
}

function Transfer({ invoices, locked, saving, submit }) {
  const book = invoices.register;
  const migration = book.workforce && book.migration;
  const shadow = migration?.shadow;
  const [destination, setTarget] = useState(book.planned || book.targets[0]?.key);
  const target = shadow?.target || destination;
  const [verified, verify] = useState(!!book.planned || !!shadow);
  const [query, search] = useState("");
  const open = book.items.filter(r => (r.ref + " " + (invoices.suppliers[r.supplier] || r.supplier)).toLowerCase().includes(invoiceSearch(query).replace(/^inv-/, "")));
  const choice = book.targets.find(row => row.key === target);
  const trial = choice?.trials[Number(verified)];
  const pending = book.planned;
  const hosts = book.delivery?.hosts || [];
  const [server, setHost] = useState(book.delivery?.planned_host || (hosts.length === 1 ? hosts[0] : ""));
  const host = shadow ? shadow.host : server;
  const needsHost = book.delivery && target === "custom_erp";
  return <details className="ap-reference">
    <summary>Invoice transfer · {migration?.planned ? actions[migration.planned] : pending ? "Switch planned to " + system(invoices, pending) : system(invoices, book.owner)}</summary>
    <p>{system(invoices,book.owner)} maintains the register. Outstanding today <strong>{money(book.balance)}</strong>.</p>
    <details><summary>Open register · {book.items.length} invoices</summary>
      <input type="search" aria-label="Search open invoices" placeholder="Supplier or invoice" value={query} onChange={e => search(e.target.value)}/>
      {open.map(r => <details key={r.ref} className="ap-doc">
        <summary>INV-{r.ref} · {invoices.suppliers[r.supplier] || r.supplier} · {money(r.balance)} outstanding</summary>
        <p>Recognized {money(r.amount)} · Paid {money(r.amount-r.balance)} · Final due date {r.due}</p>
        <table><tbody>{Object.entries(r.local).map(([k,v]) => <tr key={k}><th>{k}</th><td>{v}</td></tr>)}</tbody></table>
      </details>)}
      {!open.length && <p>No matching open invoices.</p>}
    </details>
    <p>Transfers include suppliers, materials and open invoices with orders, receipts and payment history. Closed records stay in past rounds. Finance makes scheduled payments before switching.</p>
    {migration?.reserve ? null : !choice ? <p>Order another ERP to try a transfer. Buying a system leaves the register where it is.</p> : <>
      <label>Destination <select disabled={!!shadow} value={target} onChange={e => { setTarget(e.target.value); verify(false); }}>
        {book.targets.map(o => <option key={o.key} value={o.key}>{system(invoices, o.key)} · Round {o.live}</option>)}
      </select></label>
      {needsHost && <p><label>ERP host <select aria-label="ERP host" disabled={!!shadow} value={host} onChange={e => setHost(e.target.value)}>
        <option value="">Select a live host</option>
        {hosts.map(k => <option key={k} value={k}>{system(invoices,k)}</option>)}
      </select></label> This server must be available for automated matching.</p>}
      <h3>Trial transfer · no charge or changes</h3>
      {book.owner === "erp" && <label><input type="checkbox" checked={verified} disabled={!!shadow} onChange={e => verify(e.target.checked)} /> Link supplier codes, convert dollars to cents and quantities to thousandths</label>}
      {trial.blocked ? <p role="alert">{trial.blocked}</p> : <>
        <p>{trial.count} invoices · {money(trial.balance)} outstanding · balances agree by supplier.</p>
        <table><thead><tr><th>Current field</th><th>Destination field</th></tr></thead>
          <tbody>{trial.fields.map(([a,b]) => <tr key={a}><td>{a}<br/>{trial.sample?.[0][a]}</td><td>{b}<br/>{trial.sample?.[1][b]}</td></tr>)}</tbody></table>
      </>}
      {migration ? !choice.ready && <p>Available from round {choice.live}.</p> : <>
      <p>One-time IT cost {money(book.cost)}. {choice.ready ? "The switch takes effect at round close." : "Available from round " + choice.live + "."}</p>
      <div className="ap-controls">
        <button disabled={locked || saving || !choice.ready || !!trial.blocked || (needsHost && !host) || pending === target} onClick={() => submit(target, "ap_transfer", needsHost ? host : null)}>Plan transfer</button>
        {pending && <button disabled={locked || saving} onClick={() => submit(null, "ap_transfer")}>Cancel transfer</button>}
      </div>
      </>}
    </>}
    {migration && <MigrationPlan invoices={invoices} target={target} host={needsHost ? host : null}
      valid={choice?.ready && !trial.blocked && (!needsHost || host)} locked={locked} saving={saving} submit={submit}/>}
  </details>;
}

function Credit({ report, invoices }) {
  const c = report.credit;
  const move = c.transfer;
  return <>
    <h3>Supplier accounts · {system(invoices, c.owner)}</h3>
    <div className="ap-stats">
      <div>Opening payable<b>{money(c.opening)}</b></div>
      <div>Invoices recognized<b>+{money(c.recognized)}</b></div>
      <div>Payments<b>−{money(report.settled)}</b></div>
      <div>Closing payable<b>{money(c.closing)}</b>{c.open_count} open invoices</div>
    </div>
    {report.workforce ? <>
      <p>Goods received {money(c.received_cents)} · Still awaiting verification at close {money(c.accrual_closing)}.</p>
      <p>Half is due one round after receipt and the rest the following round. Verification moves the invoice into payables without changing the due dates. Overdue at close · {c.late_count} invoices totaling {money(c.late_cents)}.</p>
      <details><summary>Invoices recognized this round · {c.recognized_refs.length}</summary>
        {c.recognized_refs.map(ref => <div key={ref}>INV-{ref}</div>)}
      </details>
    </> : <p>Half is due next round and the balance the round after. Amounts exclude disputed charges.</p>}
    {move && <details className="ap-reference"><summary>Transferred {money(move.imported)} from {system(invoices, move.source)} to {system(invoices, c.owner)}</summary>
      <p>Trial balance {money(move.balance)} less {money(report.settled)} paid before transfer. {move.references.length} invoices moved. Closed invoices stayed in the archive. Transfer cost {money(move.fee)}.</p>
      {move.references.map(ref => <div key={ref}>INV-{ref}</div>)}
    </details>}
    <details className="ap-reference"><summary>Balances by supplier and payment history</summary>
      {Object.entries(c.suppliers).map(([k,v]) => <p key={k}>{invoices.suppliers[k] || k} · {v.count} open · {money(v.balance)}</p>)}
      <h3>Payments this round</h3>
      {c.payments.map(p => <p key={p.id}>INV-{p.invoice} · {money(p.amount)} · {system(invoices,p.owner)} · {p.posting}</p>)}
      {!c.payments.length && <p>No payments recorded.</p>}
    </details>
  </>;
}


function Evidence({ row: r, supplier, invoices }) {
  const payments = invoices.periods.flatMap(p => p.credit?.payments.filter(x => x.invoice === r.ref) || []);
  const recognized = invoices.periods.find(p => p.credit?.recognized_refs?.includes(r.ref));
  const quantity = n => r.warehouse_milli == null ? n : units(n);
  const left = r.accepted - payments.reduce((sum,p) => sum + p.amount,0);
  return <details className="ap-doc">
    <summary><span><strong>INV-{r.ref}</strong> · {supplier}</span>
      <span>{r.verified === false && "Queued at close · "}{r.actor} · {r.cleared ? "Approved" : "Review"}{r.issue ? " · " + r.issue + " error" : ""}</span>
    </summary>
    <table><thead><tr><th>Document</th><th>{r.warehouse_milli == null ? "Quantity" : "Units"}</th><th>Amount</th></tr></thead>
      <tbody>
        <tr><td>PO-{r.ref}</td><td>{quantity(r.ordered)}</td><td>{money(Math.round(r.accepted * r.ordered / r.received))}</td></tr>
        <tr><td>GR-{r.ref}</td><td>{quantity(r.received)}</td><td>{money(r.accepted)}</td></tr>
        <tr><td>INV-{r.ref}</td><td>{quantity(r.billed)}</td><td>{money(r.amount)}</td></tr>
      </tbody></table>
    {r.warehouse_milli != null && <p>Warehouse record {units(r.warehouse_milli)} units · Signed receipt {units(r.received)} units.
      {r.warehouse_milli !== r.received && <strong> The quantities differ. Compare the warehouse movements with the signed receipts.</strong>}</p>}
    <p>{r.ordered !== r.received && "Partial delivery. Only delivered units are payable. "}
      {r.receipt_path && <>{paths[r.receipt_path]} · Batch {r.window} · {r.extra} min of delivery work required. {r.interruption && <strong>{faults[r.interruption]}. </strong>}</>}
      {r.online || r.receipt_path ? "" : "Platform unavailable. Finance used manual processing. "}
      {r.verified === false && r.interruption ? "Original documents required" : r.reason}{r.actor === "AI" && " · match score " + r.confidence + "/100"}.
      {r.reason !== "Receipt unavailable" && r.observed !== r.accepted && " The agent used an outdated price giving a receipt value of " + money(r.observed) + "."}</p>
    {r.actor === "AI" && <p>Agent access · {r.reason === "Receipt unavailable" ? "No receipt at decision time" : "Receipt valued at " + money(r.observed)}. Payment requires verification.</p>}
    {r.verified === false ? <p>Awaiting verification at this close · {r.minutes} minutes of work required.</p> :
    <p><strong>Reconciliation · </strong>{r.issue
      ? (r.cleared ? "Incorrect approval reversed. " : "Discrepancy confirmed. ") + money(r.amount - r.accepted) + " removed before payment."
      : r.cleared ? "Correct first-pass match." : "Finance verified the original amount."}
      {" "}{r.due ? "Recognized " : "Paid "}{money(r.accepted)} · {r.minutes} min of staff time.</p>}
    {recognized && r.verified === false && <p>Recognized in {periodLabel(recognized.period)} · {money(r.accepted)}</p>}
    {r.due && <p>Final due date {r.due}. {r.verified === false && !recognized ? "Still awaiting verification." : <>Outstanding after the latest close <strong>{money(left)}</strong>.</>}
      {payments.map(p => <span key={p.id}><br/>{p.paid} · {money(p.amount)} paid through {system(invoices,p.owner)} · {p.id}</span>)}</p>}
  </details>;
}

function InvoiceControls({ data }) {
  const rate = n => n == null ? "—" : (100 * n).toFixed(1) + "%";
  return <section aria-label="Invoice controls">
    <h3>K15 · Invoice processing and controls</h3>
    <div className="ap-stats">
      <div>Combined score<b>{rate(data.score)}</b>{(3 * data.score).toFixed(2)} of 3 firm points</div>
      <div>Correct automation · 40%<b>{rate(data.automation_rate)}</b>{data.automated} of {data.clean + data.exceptions} new invoices</div>
      <div>Safe handling · 40%<b>{rate(data.safety_rate)}</b>{data.safe} of {data.volume} invoices to date</div>
      <div>Clean invoices approved by ERP or AI<b>{rate(data.straight_rate)}</b>{data.straight} of {data.clean} clean invoices</div>
      <div>New discrepancies detected<b>{rate(data.detection_rate)}</b>{data.detected} of {data.exceptions} caught</div>
      <div>Time savings vs target · 20%<b>{rate(data.efficiency)}</b>{data.required_minutes} min required vs {data.manual_minutes} min manually</div>
    </div>
    <p>{data.clean + data.exceptions === 0 && "No new invoices. Automation and time scores carry forward. "}Of {data.approvals} new automated approvals, {data.incorrect} were incorrect and {data.pending_incorrect} of those still await verification. Finance completed {data.reversed} reversals this round and detected {data.late_detected} discrepancies on earlier invoices. A dash means no eligible records.</p>
    <details><summary>What earns credit?</summary>
      <p>Correct automation includes clean invoices approved by ERP or AI and real discrepancies flagged using available evidence. Safe handling includes those decisions and completed manual checks. Incorrect approvals stay outside the safe count even after reversal. A missing receipt alone cannot establish a discrepancy.</p>
      <p>Required time includes retries after failed deliveries. Saving 14 minutes per new invoice earns full credit for efficiency. Extra time earns zero credit.</p>
    </details>
  </section>;
}

function Report({ report: r, previous, invoices, initialFilter }) {
  const [filter, setFilter] = useState(initialFilter || "All");
  const [query, setQuery] = useState("");
  const name = row => invoices.suppliers[row.supplier] || (row.supplier === "flex" ? "Flex purchase" : row.supplier);
  const options = { ...filters };
  if (r.delivery) options.Interruptions = row => !!row.interruption;
  if (r.stock) options["Warehouse differences"] = row => row.warehouse_milli != null && row.warehouse_milli !== row.received;
  if (r.workforce) options["Queued at close"] = row => row.verified === false;
  const visible = r.rows.filter(options[filter]).filter(row =>
    ("INV-" + row.ref + " PO-" + row.ref + " GR-" + row.ref + " " + name(row)).toLowerCase().includes(invoiceSearch(query)));
  const speed = perInvoice(r);
  const prior = perInvoice(previous);
  const diff = speed != null && prior != null ? +(speed - prior).toFixed(2) : null;
  const agents = r.rows.filter(filters.AI);
  const apps = [...new Set(Object.values(r.sources).map(key => invoices.names[key]).filter(Boolean))];
  const saved = r.manual - r.minutes;
  return <>
    {r.sales && <>
      <SalesReport report={r} periods={invoices.periods}/>
      <h3>Supplier invoices · {periodLabel(r.period)}</h3>
    </>}
    <p>{apps.length ? "Contributing systems · " + apps.join(", ") : "Finance · Manual processing"}</p>
    <div className="ap-stats">
      <div>{r.controls ? "First-pass match (raw)" : "First-pass match"} <b>{r.rate == null ? "—" : (100 * r.rate).toFixed(1) + "%"}</b>
        {r.rows.length ? r.matched + " of " + r.rows.length + (r.controls ? " invoices" : " invoices · K15") : r.controls ? "No new invoices." : "No invoices. K15 carried forward."}</div>
      <div>{r.workforce ? "Work per new invoice" : "Staff time per invoice"} <b>{speed == null ? "—" : speed.toFixed(2) + " min"}</b>
        {diff == null ? "No prior comparison" : diff === 0 ? "Unchanged" : Math.abs(diff) + " min " + (diff < 0 ? "faster" : "slower") + " than last round"}</div>
      {r.workforce ? <div>Finance time<b>{hours(r.workforce.used)}</b>{hours(r.workforce.overtime_minutes)} overtime</div>
        : <div>Finance time <b>{hours(r.minutes)}</b>{hours(Math.abs(saved))} {saved >= 0 ? "less" : "more"} than manual</div>}
      <div>Overtime cost <b>{money(r.overtime)}</b>Included in unit running cost</div>
    </div>
    {r.controls && <InvoiceControls data={r.controls} />}
    {r.stock && <StockReport data={r.stock} sales={r.sales}/>}
    {r.people && <Productivity data={r.people} previous={previous?.people} period={r.period}/>}
    {r.workforce && <WorkReport report={r} invoices={invoices}/>}
    {r.delivery && <ServiceReport report={r} invoices={invoices}/>}
    {r.credit && <Credit report={r} invoices={invoices}/>}
    {!r.workforce && <p>Finance paid <strong>{money(r.settled)}</strong> for materials after reconciliation.
      {" "}{r.rows.filter(filters.Discrepancies).length} invoices needed corrections.
      {" "}{r.rows.filter(row => !row.online).length} required manual fallback.</p>}
    <details><summary>How to read the results</summary>
      <p>{r.controls ? "The raw first-pass rate counts correct approvals on the first attempt, including manual matches. The combined K15 score appears separately." : "K15 counts correct first-pass approvals, including manual matches."} Each document covers a lot of material in {r.stock ? "model units" : "thousandths of a model unit"}. PO values use the receipt price rounded to cents. Unfilled orders have no invoice.</p>
      {r.workforce ? <p>Work per invoice estimates demand from this round’s invoices. Finance time measures actual work, including older invoices, recovery and migration. The manual estimate for new invoices is {hours(r.manual)}.</p> :
      <p>Manual processing of the same invoices would take {hours(r.manual)}. The estimate uses 15 minutes per invoice plus 32 minutes per discrepancy. Only overtime beyond {hours(r.allowance)} changes staffing costs, at $45 per hour.</p>}
      <p>AI scores combine quantity and price checks. Quantities earn 50 points for a full match, 30 for a correctly billed partial delivery and 10 for a mismatch. Prices earn 50 within 0.1%, 35 within 2% and 10 otherwise. A missing receipt forces review.</p>
      {r.unfilled.map(s => <p key={s.ref}>PO-{s.ref} · {name(s)} · {r.stock ? units(s.ordered) : s.ordered} unfilled</p>)}
    </details>
    <h3>Simulated AI decisions</h3>
    <p>{periodLabel(r.period)} · {policies(invoices)[r.policy]}. {agents.length
      ? <>Examined {agents.length} · Approved {agents.filter(x => x.cleared).length} · Incorrect approvals {agents.filter(filters["Wrong approvals"]).length} · Valid invoices referred for review {agents.filter(x => !x.cleared && !x.issue).length}</>
      : "No invoices routed to AI. Routing depends on live invoice automation, adoption and uptime."}</p>
    <h3>Documents and exceptions</h3>
    <div className="ap-controls"><select aria-label="Filter invoices" value={filter} onChange={e => setFilter(e.target.value)}>
      {Object.entries(options).map(([f, fn]) => <option key={f} value={f}>{f} ({r.rows.filter(fn).length})</option>)}
    </select><input type="search" placeholder="Supplier or document ID" aria-label="Search invoices" value={query} onChange={e => setQuery(e.target.value)} /></div>
    {!visible.length && <p>No matching invoices.</p>}
    {visible.map(row => <Evidence key={row.ref} row={row} invoices={invoices} supplier={name(row)} />)}
  </>;
}

function Requirements({ system }) {
  const groups = system.requirements ?? (system.requires.length ? [system.requires] : []);
  return groups.map(group => <span key={group.join()}><br/>Requires {group.join(" or ")} live.</span>);
}

function DataDictionary({ data }) {
  const [selected, setSelected] = useState("invoice");
  const current = data.records.find(r => r.key === selected);
  return <details className="ap-reference">
    <summary>Data dictionary · Systems and records</summary>
    <p>Explore the records used in the invoice exercise. The list includes systems you can purchase. These field definitions describe the simulation.</p>
    <label>Business record{" "}<select value={selected} onChange={e => setSelected(e.target.value)}>
      {data.records.map(r => <option key={r.key} value={r.key}>{r.name}</option>)}
    </select></label>
    <p>{current.purpose}</p>
    <table><thead><tr><th>Field</th><th>Format or link</th></tr></thead>
      <tbody>{current.fields.map(row => <tr key={row.key}><td>{row.label}</td><td>{row.format}</td></tr>)}</tbody></table>
    <h3>Systems that use this record</h3>
    {data.systems.filter(s => s.records.includes(current.name)).map(s => <p key={s.key}>
      <strong>{s.name}</strong> · {s.inherited ? "Inherited" : "Catalogue"}<br/>{s.role}
      <Requirements system={s} />
    </p>)}
    {current.key === "copy" && <p>Each system can have its own copy. The owner maintains the authoritative version.</p>}
    <details><summary>Hosting and system requirements</summary>
      {data.systems.map(s => <p key={s.key}><strong>{s.name}</strong> · {s.role}
        <Requirements system={s} /></p>)}
    </details>
  </details>;
}

export default function InvoiceOperations({ live, save, workspace, apiClient, instanceId, teamId, initialFilter }) {
  const { invoices, locked } = live;
  const [index, setIndex] = useState(invoices.periods.length - 1);
  const [choice, setChoice] = useState(invoices.policy);
  const [status, setStatus] = useState("");
  const [saving, setSaving] = useState(false);
  async function submit(value, key, host) {
    setSaving(true);
    try {
      await save(value, key, host);
      const labels = { guide_access: "Guide access saved.", collections: "Collections policy saved.", stock_count: value ? "Stock count scheduled." : "Stock count cancelled.", ap_route: "Delivery method saved.", ap_staff: "Finance staffing saved.", ap_policy: "Policy saved for the open round." };
      setStatus(key === "implementation" ? (value.choice ? "Implementation plan saved for round close." : "Implementation plan cleared.") : labels[key] || (value ? "Migration plan saved for round close." : "Migration plan cleared."));
    } catch (error) {
      const detail = error.response?.data?.detail;
      setStatus(typeof detail === "string" ? detail : "Could not save. Reload Operations to check the latest plan.");
    } finally { setSaving(false); }
  }
  return <div className="ap-ops company-panel">
    <div className="ap-body">
      {workspace ? <>
        {invoices.register?.delivery && apiClient && instanceId && <CompanyHistory apiClient={apiClient} instanceId={instanceId} teamId={teamId} invoices={invoices} totalRounds={live.totalRounds}/>}
        {invoices.dictionary && <DataDictionary data={invoices.dictionary}/>}
        {index >= 0 && <>
          <label>Reporting period <select aria-label="Closed round" value={index} onChange={e => setIndex(Number(e.target.value))}>
            {invoices.periods.map((p, i) => <option key={p.period} value={i}>{periodLabel(p.period)}</option>)}
          </select></label>
          <Report key={index} initialFilter={index === invoices.periods.length - 1 ? initialFilter : undefined} report={invoices.periods[index]} previous={invoices.periods[index - 1]} invoices={invoices}/>
        </>}
      </> : <>
      {invoices.implementations && <Implementation {...{live,submit,saving,status}}/>}
      {invoices.register?.sales && <CollectionsPlan data={invoices.register.sales} locked={locked} saving={saving} submit={submit}/>}
      {invoices.register?.stock && <StockPlan data={invoices.register.stock} locked={locked} saving={saving} submit={submit}/>}
      {invoices.register?.people && <FinanceAccess invoices={invoices} locked={locked} saving={saving} submit={submit}/>}
      {invoices.support_base && <p>IT support · {invoices.support_base.toLocaleString()} base hours per quarter. New systems require more help during their first two quarters. Review demand in Workspace under Finance workload after each close.</p>}
      {invoices.register?.workforce && <Staffing data={invoices.register.workforce} locked={locked} saving={saving} submit={submit}/>}
      {invoices.register && <Transfer invoices={invoices} locked={locked} saving={saving} submit={submit}/>}
      {invoices.register?.delivery && <ReceiptSettings invoices={invoices} locked={locked} saving={saving} submit={submit}/>}
      <span role="status">{status}</span>
      <details className="ap-policy"><summary>AI policy · {policies(invoices)[invoices.policy]}</summary>
        <p>Applies to future invoices routed to AI. The match score compares quantities and prices. It is not a probability. A lower threshold permits more approvals. Finance reconciles all payments.</p>
        <div className="ap-controls"><select aria-label="AI approval policy" disabled={locked || saving} value={choice} onChange={e => { setChoice(e.target.value); setStatus(""); }}>
          {Object.entries(policies(invoices)).map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select><button disabled={locked || saving || invoices.policy === choice} onClick={() => submit(choice, "ap_policy")}>{locked ? "Locked" : saving ? "Saving…" : "Save policy"}</button></div>

      </details>
      </>}
    </div>
  </div>;
}
