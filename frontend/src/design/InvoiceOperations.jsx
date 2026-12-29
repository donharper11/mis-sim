/* eslint-disable react/prop-types */
import { useEffect, useRef, useState } from "react";
import "./invoiceOperations.css";

const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const money = cents => usd.format(cents / 100);
const hours = mins => (mins / 60).toFixed(1) + " h";
const policies = { review: "Human sign-off", strict: "Approve at 95 or above", delegated: "Approve at 85 or above" };
const filters = {
  All: () => true,
  Discrepancies: r => r.issue,
  Reviews: r => !r.cleared,
  AI: r => r.actor === "AI",
  "Wrong approvals": r => r.cleared && r.issue,
};
const perInvoice = r => r?.rows.length ? r.minutes / r.rows.length : null;

function Evidence({ row: r, supplier }) {
  return <details className="ap-doc">
    <summary><span><strong>INV-{r.ref}</strong> · {supplier}</span>
      <span>{r.actor} · {r.cleared ? "Approved" : "Review"}{r.issue ? " · " + r.issue + " error" : ""}</span>
    </summary>
    <table><thead><tr><th>Document</th><th>Quantity</th><th>Amount</th></tr></thead>
      <tbody>
        <tr><td>PO-{r.ref}</td><td>{r.ordered}</td><td>{money(Math.round(r.accepted * r.ordered / r.received))}</td></tr>
        <tr><td>GR-{r.ref}</td><td>{r.received}</td><td>{money(r.accepted)}</td></tr>
        <tr><td>INV-{r.ref}</td><td>{r.billed}</td><td>{money(r.amount)}</td></tr>
      </tbody></table>
    <p>{r.ordered !== r.received && "Partial delivery. Only delivered units are payable. "}
      {r.online ? "" : "Platform unavailable. Finance used manual processing. "}
      {r.reason}{r.actor === "AI" && " · match score " + r.confidence + "/100"}.
      {r.reason !== "Receipt unavailable" && r.observed !== r.accepted && " The agent used an outdated price giving a receipt value of " + money(r.observed) + "."}</p>
    {r.actor === "AI" && <p>Agent access · {r.reason === "Receipt unavailable" ? "No receipt at decision time" : "Receipt valued at " + money(r.observed)}. Finance checked the original records before payment.</p>}
    <p><strong>Reconciliation · </strong>{r.issue
      ? (r.cleared ? "Incorrect approval reversed. " : "Discrepancy confirmed. ") + money(r.amount - r.accepted) + " removed before payment."
      : r.cleared ? "Correct first-pass match." : "Finance verified the original amount."}
      {" "}Paid {money(r.accepted)} · {r.minutes} min of staff time.</p>
  </details>;
}

function Report({ report: r, previous, invoices }) {
  const [filter, setFilter] = useState("All");
  const [query, setQuery] = useState("");
  const name = row => invoices.suppliers[row.supplier] || (row.supplier === "flex" ? "Flex purchase" : row.supplier);
  const visible = r.rows.filter(filters[filter]).filter(row =>
    ("INV-" + row.ref + " PO-" + row.ref + " GR-" + row.ref + " " + name(row)).toLowerCase().includes(query.trim().toLowerCase()));
  const speed = perInvoice(r);
  const prior = perInvoice(previous);
  const diff = speed != null && prior != null ? +(speed - prior).toFixed(2) : null;
  const agents = r.rows.filter(filters.AI);
  const apps = [...new Set(Object.values(r.sources).map(key => invoices.names[key]).filter(Boolean))];
  const saved = r.manual - r.minutes;
  return <>
    <p>{apps.length ? "Contributing systems · " + apps.join(", ") : "Finance · Manual processing"}</p>
    <div className="ap-stats">
      <div>First-pass match <b>{r.rate == null ? "—" : (100 * r.rate).toFixed(1) + "%"}</b>
        {r.rows.length ? r.matched + " of " + r.rows.length + " invoices · K15" : "No invoices. K15 carried forward."}</div>
      <div>Staff time per invoice <b>{speed == null ? "—" : speed.toFixed(2) + " min"}</b>
        {diff == null ? "No prior comparison" : diff === 0 ? "Unchanged" : Math.abs(diff) + " min " + (diff < 0 ? "faster" : "slower") + " than last round"}</div>
      <div>Finance time <b>{hours(r.minutes)}</b>{hours(Math.abs(saved))} {saved >= 0 ? "less" : "more"} than manual</div>
      <div>Overtime cost <b>{money(r.overtime)}</b>Included in unit running cost</div>
    </div>
    <p>Finance paid <strong>{money(r.settled)}</strong> for materials after reconciliation.
      {" "}{r.rows.filter(filters.Discrepancies).length} invoices needed corrections.
      {" "}{r.rows.filter(row => !row.online).length} required manual fallback.</p>
    <details><summary>How to read the results</summary>
      <p>K15 counts correct first-pass approvals, including manual matches. Each document covers a lot of material in thousandths of a model unit. PO values use the receipt price rounded to cents. Unfilled orders have no invoice.</p>
      <p>Manual processing of the same invoices would take {hours(r.manual)}. The estimate uses 15 minutes per invoice plus 32 minutes per discrepancy. Only overtime beyond {hours(r.allowance)} changes staffing costs, at $45 per hour.</p>
      <p>AI scores combine quantity and price checks. Quantities earn 50 points for a full match, 30 for a correctly billed partial delivery and 10 for a mismatch. Prices earn 50 within 0.1%, 35 within 2% and 10 otherwise. A missing receipt forces review.</p>
      {r.unfilled.map(s => <p key={s.ref}>PO-{s.ref} · {name(s)} · {s.ordered} unfilled</p>)}
    </details>
    <h3>Simulated AI decisions</h3>
    <p>Round {r.period} · {policies[r.policy]}. {agents.length
      ? <>Examined {agents.length} · Approved {agents.filter(x => x.cleared).length} · Incorrect approvals {agents.filter(filters["Wrong approvals"]).length} · Valid invoices referred for review {agents.filter(x => !x.cleared && !x.issue).length}</>
      : "No invoices routed to AI. Routing depends on live invoice automation, adoption and uptime."}</p>
    <h3>Documents and exceptions</h3>
    <div className="ap-controls"><select aria-label="Filter invoices" value={filter} onChange={e => setFilter(e.target.value)}>
      {Object.entries(filters).map(([f, fn]) => <option key={f} value={f}>{f} ({r.rows.filter(fn).length})</option>)}
    </select><input type="search" placeholder="Supplier or document ID" aria-label="Search invoices" value={query} onChange={e => setQuery(e.target.value)} /></div>
    {!visible.length && <p>No matching invoices.</p>}
    {visible.map(row => <Evidence key={row.ref} row={row} supplier={name(row)} />)}
  </>;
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
      {s.requires.length > 0 && <><br/>Requires {s.requires.join(" or ")} live.</>}
    </p>)}
    {current.key === "copy" && <p>Each system can have its own copy. The owner maintains the authoritative version.</p>}
    <details><summary>Hosting and system requirements</summary>
      {data.systems.map(s => <p key={s.key}><strong>{s.name}</strong> · {s.role}
        {s.requires.length > 0 && <><br/>Requires {s.requires.join(" or ")} live.</>}</p>)}
    </details>
  </details>;
}

export default function InvoiceOperations({ live, save, close }) {
  const dialog = useRef(null);
  const { invoices, locked } = live;
  const [index, setIndex] = useState(invoices.periods.length - 1);
  const [choice, setChoice] = useState(invoices.policy);
  const [status, setStatus] = useState("");
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    const node = dialog.current;
    node.showModal();
    return () => node.close();
  }, []);
  async function submit() {
    setSaving(true);
    try {
      await save(choice);
      setStatus("Policy saved for the open round.");
    } catch {
      setStatus("Could not save. Reload Applications to check the latest plan.");
    } finally { setSaving(false); }
  }
  return <dialog ref={dialog} className="ap-ops" aria-labelledby="ap-title" onCancel={e => { e.preventDefault(); if (!saving) close(); }}>
    <header><h2 id="ap-title">Invoice operations</h2><button disabled={saving} onClick={close}>Close</button></header>
    <div className="ap-body">
      {invoices.dictionary && <DataDictionary data={invoices.dictionary}/>}
      <details className="ap-policy"><summary>AI policy · {policies[invoices.policy]}</summary>
        <p>Applies to future invoices routed to AI. The match score compares quantities and prices. It is not a probability. A lower threshold permits more approvals. Finance reconciles all payments.</p>
        <div className="ap-controls"><select aria-label="AI approval policy" disabled={locked || saving} value={choice} onChange={e => { setChoice(e.target.value); setStatus(""); }}>
          {Object.entries(policies).map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select><button disabled={locked || saving || invoices.policy === choice} onClick={submit}>{locked ? "Locked" : saving ? "Saving…" : "Save policy"}</button></div>
        <span role="status">{status}</span>
      </details>
      {index < 0 ? <p>Close the first round to see supplier invoices, matching performance and Finance workload.</p> : <>
        <select aria-label="Closed round" value={index} onChange={e => setIndex(Number(e.target.value))}>
          {invoices.periods.map((p, i) => <option key={p.period} value={i}>Round {p.period}</option>)}
        </select>
        <Report key={index} report={invoices.periods[index]} previous={invoices.periods[index - 1]} invoices={invoices}/>
      </>}
    </div>
  </dialog>;
}
