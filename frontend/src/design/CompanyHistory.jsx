/* eslint-disable react/prop-types */
import { periodLabel } from "./periodLabel.js";
import { useEffect, useMemo, useRef, useState } from "react";
import Investigation from "./Investigation.jsx";
import "./companyHistory.css";

const PAGE = 12;
const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const rate = new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 2 });
const labels = {
  clv_cents: "Expected contribution · next 4 rounds", service_cost_cents: "Account costs",
  realized_cents: "Contribution to date", contribution_cents: "Round contribution",
  fulfillment_cents: "Flex costs", materials_cents: "Materials", prior_order: "Prior order",
  committed_milli: "Units offered", next_review: "Earliest review", tenure: "Orders to date",
  employee_id: "Employee ID", payslip_id: "Payslip ID", exit_period: "Left", entry_period: "Joined",
  employer_tax_cents: "Employer tax", net_pay_cents: "Net pay", turnover_rate: "Expected turnover",
  knowledge_bp: "Knowledge adoption", collab_bp: "Collaboration adoption", source_period: "Arrival round",
  per_hour: "Verified per hour", labor_cents: "Extra labor", labor_per_invoice_cents: "Extra labor per verification",
  shipment_id: "Shipment ID", collection_id: "Collection ID", origin: "Order round", due_period: "Due round",
  price_cents: "Unit price", net_cents: "Net invoice", credit_cents: "Damage credit",
  fee_cents: "Collections fee", overdue_cents: "Overdue", open_milli: "Open units",
  period: "Round", opening_milli: "Opening raw stock", received_milli: "Warehouse receipts",
  issued_milli: "Issued to production", finished_open_milli: "Opening finished goods",
  warehouse_milli: "Warehouse receipt (units)", raw_cents: "Raw material value", finished_cents: "Finished goods value",
  recorded_milli: "Recorded raw stock", variance_milli: "Count correction", finished_milli: "Finished goods",
  short_milli: "Shortfall", flex_milli: "Flex purchases", cogs_cents: "Material cost of goods sold",
  round_no: "Round", source_round: "Original round", quantity_milli: "Quantity (units)",
  amount_cents: "Amount", ap_match: "AP match rate", ap_index: "AP index",
  invoice_id: "Invoice ID", order_id: "Order ID", receipt_id: "Receipt ID",
  payment_id: "Payment ID", document_id: "Document ID", event_id: "Event ID",
  first_pass: "First-pass match", retry_minutes: "Recovery minutes", recognized_cents: "Recognized",
  record_system: "System of record", total_minutes: "Total minutes", paid_cents: "Payments",
};
const displayName = key => labels[key] || key.replace(/_(cents|milli)$/, "").replaceAll("_", " ").replace(/^./, c => c.toUpperCase());
const unavailable = error => [401, 403, 404].includes(error.response?.status ?? error.status);
const salesTables = ["sales_results", "customer_orders", "sales_invoices", "collections"];
const links = {
  employees: { employee_id: "payroll" },
  staff_events: { employee_id: "employees" },
  payroll: { employee_id: "staff_events" },
  invoices: { invoice_id: "events" },
  work_tasks: { invoice_id: "events" },
  payments: { invoice_id: "events" },
  customer_value: { order_id: "customer_orders", prior_order: "customer_orders", customer: "sales_invoices" },
  customer_orders: { shipment_id: "sales_invoices" },
  sales_invoices: { order_id: "customer_orders", invoice_id: "collections" },
  collections: { invoice_id: "sales_invoices" },
};
const controlLabels = {
  automated: "Correct automated decisions", automation_rate: "Correct automation rate",
  safe: "Safely handled to date", volume: "Invoices to date", safety_rate: "Safe handling to date",
  pending_incorrect: "Incorrect approvals awaiting verification", reversed: "Reversals completed",
  late_detected: "Earlier discrepancies detected this round",
  clean: "Clean invoices", straight: "Clean ERP or AI approvals", exceptions: "Discrepancies",
  detected: "Detected", approvals: "ERP or AI approvals", incorrect: "Incorrect approvals",
  manual_minutes: "Manual minutes", required_minutes: "Required minutes",
  straight_rate: "Clean automation rate", detection_rate: "Detection rate",
  error_rate: "Approval error rate", efficiency: "Time savings vs target", score: "K15 combined score",
  first_pass: "Raw first-pass rate",
};
const controlRates = ["automation_rate", "safety_rate", "straight_rate", "detection_rate", "error_rate", "efficiency", "score", "first_pass"];

function columnLabel(table, col, controls) {
  if (table.startsWith("local_")) return col;
  if (table === "ap_controls" && controlLabels[col]) return controlLabels[col];
  if (controls && table === "round_results") {
    if (col === "ap_match") return "Raw first-pass rate";
    if (col === "ap_index") return "K15 scorecard index";
  }
  if (table === "sales_results") {
    if (col === "opening_milli") return "Opening orders";
    if (col === "ordered_milli") return "New orders";
    if (col === "opening_cents") return "Opening receivables";
    if (col === "closing_cents") return "Closing receivables";
  }
  return displayName(col);
}
const normalize = value => String(value ?? "").toLowerCase().replaceAll("-", "_").trim();
const money = cents => usd.format(cents / 100);

function formatCell(key, value, invoices, table) {
  if (table.startsWith("local_")) return value;
  if (key === "entry_period" && value == null) return "Opening staff";
  if (value == null || value === "") return "—";
  if (["next_review", "period", "round_no", "source_period", "origin", "due_period", "verified_round", "source_round", "entry_period", "exit_period"].includes(key)) return periodLabel(value);
  if (table === "ap_controls" && controlRates.includes(key)) return rate.format(value);
  if (key === "knowledge_bp" || key === "collab_bp") return rate.format(value / 10000);
  if (["market_share", "index", "rate", "uptime", "turnover_rate"].includes(key)) return rate.format(value);
  if (key === "per_hour") return value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });
  if (key.endsWith("_cents") || key === "count_cost") return money(value);
  if (key.endsWith("_milli")) return (value / 1000).toLocaleString("en-US");
  if (["ap_match", "ap_index", "internal_score", "firm_score"].includes(key)) return rate.format(value);
  if (typeof value === "boolean" || key === "first_pass" || key === "completed") return value ? "Yes" : "No";
  if (key === "access") return ({ shared: "Both guides", limited: "Quantity guide only", offline: "No guides" })[value] || value;
  if (key === "supplier") return invoices.suppliers?.[value] || value;
  if (["system", "record_system", "paying_system", "host", "destination", "migration_source", "migration_target"].includes(key)) {
    return value === "erp" ? "Sage 300" : invoices.names?.[value] || displayName(value);
  }
  if (["systems", "vendors", "departments", "materials", "markets", "quality"].includes(table)) return value;
  if (key === "customer" || key.endsWith("_id") || key === "journal" || key === "due_date" || key === "paid_on") return value;
  return typeof value === "string" ? displayName(value) : value;
}

export function CompanyRecords({ apiClient, instanceId, teamId, invoices, totalRounds, initialTable, initialQuery = "", initialSnapshot, frozenRound, focus = false, spreadsheet = false }) {
  const url = `/instances/${instanceId}/transformation/company-history`;
  const [through, setThrough] = useState(frozenRound == null ? "" : String(frozenRound));
  const [lastRound, setLastRound] = useState(0);
  const [snapshot, setSnapshot] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState("loading");
  const stale = state !== "ready" || (through !== "" && Number(through) !== snapshot?.through_round);
  const [key, setKey] = useState(initialTable || (invoices.periods.length ? "events" : "systems"));
  const [query, setQuery] = useState(initialQuery);
  const [page, setPage] = useState(0);
  const [downloading, setDownloading] = useState(false);
  const [message, setMessage] = useState("");
  const download = useRef(null);
  const results = useRef(null);

  useEffect(() => {
    if (through === "" && initialSnapshot && !attempt) {
      setLastRound(initialSnapshot.through_round);
      setSnapshot(initialSnapshot);
      setState("ready");
      return () => download.current?.abort();
    }
    const request = new AbortController();
    setState("loading");
    setMessage("");
    apiClient.get(url, {
      signal: request.signal, params: { team_id: teamId, scope: initialSnapshot?.scope, through_round: initialSnapshot?.requested_round ?? (through || undefined) },
    }).then(({ data }) => {
      if (request.signal.aborted) return;
      if ((initialSnapshot?.scope && data?.scope !== initialSnapshot.scope) || ![1, 2, 3, 4, 5, 6].includes(data?.schema_version) || !Number.isInteger(data.through_round) ||
          (through && data.through_round !== Number(through)) || !Array.isArray(data.tables)) throw new Error("Unsupported company data");
      setLastRound(last => through ? Math.max(last, data.through_round) : data.through_round);
      setSnapshot(data);
      setState("ready");
    }).catch(error => {
      if (request.signal.aborted) return;
      if (unavailable(error)) {
        setSnapshot(null);
        setLastRound(0);
        setQuery("");
      }
      setState("failed");
    });
    return () => {
      request.abort();
      download.current?.abort();
    };
  }, [apiClient, url, teamId, through, attempt, initialSnapshot]);

  const table = snapshot?.tables.find(item => item.key === key) || snapshot?.tables[0];
  // Keep the document and action together in a narrow phone viewport.
  const columns = table?.key === "events"
    ? [...table.columns.filter(col => col !== "event_id"), "event_id"] : table?.columns;
  const [sort, sortBy] = useState(null);
  const filtered = useMemo(() => {
    if (!table) return [];
    const value = normalize(query);
    if (!value) return table.rows;
    // Include related documents when a user searches by a PO, receipt or payment reference.
    const related = new Set();
    if (table.key === "events") {
      for (const item of snapshot.tables) {
        for (const row of item.rows) {
          if (row.invoice_id && item.columns.some(col => col.endsWith("_id") && normalize(row[col]).includes(value))) {
            related.add(row.invoice_id);
          }
        }
      }
    }
    return table.rows.filter(row => related.has(row.invoice_id) || table.columns.some(col =>
      normalize(row[col]).includes(value) || normalize(formatCell(col, row[col], invoices, table.key)).includes(value)
    ));
  }, [snapshot, table, query, invoices]);
  const rows = useMemo(() => {
    if (!sort) return filtered;
    return [...filtered].sort((a,b) => {
      const left = a[sort.key], right = b[sort.key];
      const order = typeof left === "number" && typeof right === "number"
        ? left-right : String(left ?? "").localeCompare(String(right ?? ""), undefined, { numeric:true });
      return sort.desc ? -order : order;
    });
  }, [filtered,sort]);
  const values = sort && rows.map(row=>row[sort.key]).filter(Number.isFinite);
  const start = page * PAGE;
  const sales = salesTables.includes(table?.key);
  const work = ["work_tasks", "productivity", "work_summary"].includes(table?.key);
  const personnel = ["employees", "staff_events", "staffing", "payroll"].includes(table?.key);
  const staffing = personnel && snapshot.tables.find(t => t.key === "staffing")?.rows.at(-1);
  const expense = ["overhead", "facilities", "taxes"].includes(table?.key);
  const latest = snapshot?.through_round;
  const quarterTotal = (name, field) => snapshot.tables.find(t => t.key === name)?.rows
    .reduce((total, row) => total + (row.period === latest ? row[field] : 0), 0);
  const labor = work && snapshot.tables.find(t => t.key === "work_summary")?.rows.at(-1);
  const totals = sales && snapshot.tables.find(t => t.key === "sales_results")?.rows.at(-1);

  function cell(row, col) {
    const destination = links[table.key]?.[col];
    if (focus || !destination || !row[col]) return formatCell(col, row[col], invoices, table.key);
    const target = snapshot.tables.find(t => t.key === destination);
    const targetColumn = col === "prior_order" ? "order_id" : col;
    if (!target || !target.rows.some(item => item[targetColumn] === row[col])) return row[col];
    return <button className="co-jump" disabled={downloading} title={"Show related " + target.label.toLowerCase()} onClick={() => {
      setKey(destination); setQuery(row[col]); move(0); results.current.scrollLeft = 0;
    }}>{row[col]}</button>;
  }

  function move(next) {
    setPage(next);
    if (results.current) results.current.scrollTop = 0;
  }

  async function save(all) {
    if (stale || downloading) return;
    const request = new AbortController();
    download.current = request;
    setDownloading(true);
    setMessage("");
    try {
      const { data } = await apiClient.get(url + "/export", {
        params: { team_id: teamId, scope:snapshot.scope, through_round: snapshot.requested_round ?? snapshot.through_round,
          snapshot_id: snapshot.snapshot_id, table: all ? undefined : table.key },
        signal: request.signal, responseType: "blob",
      });
      if (request.signal.aborted) return;
      const link = document.createElement("a");
      link.download = all ? `company-round-${snapshot.through_round}-${snapshot.snapshot_id.slice(0, 10)}.zip` : table.key + ".csv";
      link.href = URL.createObjectURL(data);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch (error) {
      if (request.signal.aborted) return;
      if (unavailable(error)) {
        setSnapshot(null);
        setLastRound(0);
        setQuery("");
        setState("failed");
      } else setMessage("Download unavailable. Reload company data to check the snapshot.");
    } finally {
      if (!request.signal.aborted) setDownloading(false);
    }
  }

  const retry = <button onClick={() => {
    move(0);
    if (!snapshot && frozenRound == null) setThrough("");
    setAttempt(n => n + 1);
  }}>Reload company data</button>;
  return <section aria-label="Company data records">
    {!focus && <div className="co-choices">
      {frozenRound != null ? <p>Archived at {periodLabel(frozenRound)}</p> : <label>Snapshot
        <select aria-label="Snapshot" value={through} disabled={downloading || !lastRound}
          onChange={e => { move(0); setQuery(""); setKey(e.target.value === "0" ? "systems" : "events"); setState("loading"); setThrough(e.target.value); }}>
          <option value="">{lastRound ? `Latest close · Round ${lastRound}` : "Round 0 · Handover"}</option>
          {lastRound > 0 && <option value="0">Round 0 · Handover</option>}
          {Array.from({ length: Math.max(0, lastRound - 1) }, (_, i) => lastRound - i - 1).map(n =>
            <option key={n} value={n}>Through round {n}</option>)}
        </select>
      </label>}
      {table && <label>Table
        <select value={table.key} disabled={downloading} onChange={e => { setKey(e.target.value); setQuery(""); move(0); }}>
          {snapshot.tables.map(t => <option key={t.key} value={t.key}>{t.label} ({t.row_count})</option>)}
        </select>
      </label>}
    </div>}
    {state === "failed" && <p role="alert">Company data could not be refreshed. {snapshot && <>Showing the last available data through round {snapshot.through_round}. Downloads are paused. </>}{retry}</p>}
    {state === "loading" && <p role="status">Loading company data… {snapshot && <>Still showing data through round {snapshot.through_round}.</>}</p>}
    {!snapshot ? null :
      table && <>
        {!focus && (!snapshot.opening || snapshot.history_quarters > 0) && snapshot.schema_version >= 5 && <Investigation snapshot={snapshot} disabled={stale} finalRound={snapshot.through_round === totalRounds}/>}
        {!focus && snapshot.history_quarters > 0 && <p>2025 Q1–Q4 show the previous management team’s results. Grading begins in Round 1. In downloads, periods −3 to 0 correspond to the four quarters of 2025.</p>}
        {snapshot.opening && !snapshot.history_quarters ? <p>{table.key.startsWith("benchmark_")
          ? "The dashboard benchmark shows how this company would perform for a quarter with no new decisions. These figures do not create opening balances."
          : table.key === "quality"
            ? "These are reported problems. Audit the records under Decisions → Data quality & governance to measure the errors."
          : table.key === "opening_accounts"
            ? "The simulation starts a fresh ledger at handover. It carries no earlier invoices, stock or outstanding payments. The first IT grant posts at the Round 1 close."
            : "These records describe the company at handover. Use the Table menu to explore your starting position."}</p> :
        !focus && <div className="co-summary">
          {table.key === "customer_value" ? <>
            <span>{periodLabel(latest)} net sales · all accounts <strong>{money(quarterTotal(table.key, "sales_cents"))}</strong></span>
            <span>Account costs <strong>{money(quarterTotal(table.key, "service_cost_cents"))}</strong></span>
            <span>Contribution <strong>{money(quarterTotal(table.key, "contribution_cents"))}</strong></span>
          </> : staffing ? <>
            <span>{periodLabel(latest)} opening staff <strong>{staffing.opening}</strong></span>
            <span>Hired <strong>{staffing.additions}</strong></span>
            <span>Departed <strong>{staffing.departures}</strong></span>
            <span>Closing staff <strong>{staffing.closing}</strong></span>
            <span>Gross pay <strong>{money(quarterTotal("payroll", "gross_cents"))}</strong></span>
          </> : expense ? <>
            <span>{periodLabel(latest)} · {table.label} <strong>{money(quarterTotal(table.key, table.key === "taxes" ? "paid_cents" : "amount_cents"))}</strong></span>
          </> : labor ? <>
            <span>{periodLabel(labor.period)} verified <strong>{labor.completed_count}</strong></span>
            <span>Waiting <strong>{labor.backlog_count}</strong></span>
            <span>Verified per hour <strong>{formatCell("per_hour", labor.per_hour, invoices)}</strong></span>
            <span>Extra labor <strong>{money(labor.labor_cents)}</strong></span>
          </> : sales ? totals && <>
            <span>{periodLabel(totals.period)} sales <strong>{money(totals.revenue_cents)}</strong></span>
            <span>Collected <strong>{money(totals.collected_cents)}</strong></span>
            <span>Receivables <strong>{money(totals.closing_cents)}</strong></span>
            <span>Overdue <strong>{money(totals.overdue_cents)}</strong></span>
          </> : <>
          <span>Invoices <strong>{snapshot.controls.invoice_count}</strong></span>
          <span>Payments <strong>{money(snapshot.controls.paid_cents)}</strong></span>
          <span>Closing payable <strong>{money(snapshot.controls.closing_cents)}</strong></span>
          {snapshot.schema_version >= 2 && <>
            <span>Awaiting verification ({snapshot.controls.backlog_count}) <strong>{money(snapshot.controls.accrual_closing_cents)}</strong></span>
            <span>Overdue ({snapshot.controls.late_count}) <strong>{money(snapshot.controls.late_cents)}</strong></span>
          </>}
          </>}
        </div>}
        <label className="co-search">Search {table.label.toLowerCase()}
          <input type="search" value={query} placeholder="Document ID or keyword"
            onChange={e => { setQuery(e.target.value); move(0); }} />
        </label>
        {snapshot.schema_version === 6 && ["round_results", "ap_controls"].includes(table.key) &&
          <p>The raw first-pass rate shows how many new invoices matched correctly on the first attempt. K15 combines correct automation on new invoices (40%), safe handling to date (40%) and time saved (20%). Round results show K15 as the AP index.</p>}
        {["employees", "staff_events", "staffing"].includes(table.key) && <p>Opening staff were already employed at the start of 2025. Departures take effect at quarter end. Vacancies are filled at the next quarter’s start. Turnover is the model’s expected rate.</p>}
        {["payroll", "taxes", "overhead"].includes(table.key) && <p>Gross pay includes employee withholding. Employer tax adds to salary costs. Taxes are settled quarterly under simulated rates. Payroll, overhead and tax tables overlap. Use the income statement for total expenses.</p>}
        {table.key === "department_work" && <p>Work is measured in minutes. Opening backlog plus new work equals completed work plus closing backlog. Costs also appear in overhead. Supplier invoice processing is separate.</p>}
        {table.key === "facilities" && <p>Power costs vary with output. Downtime costs rise when uptime falls. These charges are included in plant conversion costs.</p>}
        {work && <p>Base time and savings apply to new tasks. Carried tasks start with their remaining minutes. Follow the invoice ID to trace payment and verification.</p>}
        {sales && <p>Quantities are in units. Follow a shipment to its invoice and any collection through the selected round. Carried orders retain their original order ID.</p>}
        {table.key === "stock" && <p>Quantities are warehouse records in units. A dash in Count correction means no physical count. Compare warehouse receipts with signed receipts in Transaction history.</p>}
        {table.key === "events" && <p>Search by invoice, order, receipt or payment ID to trace its history. A transfer moves an existing balance. Add amounts only within one event type.</p>}
        {spreadsheet && <p className="wd-formula">{sort && values.length ?
          <>Count {values.length} · Min {formatCell(sort.key, Math.min(...values), invoices, table.key)} · Max {formatCell(sort.key, Math.max(...values), invoices, table.key)}</>
          : "Read-only worksheet · Select a column to sort. Download CSV to edit a copy."}</p>}
        {rows.length ? <>
          <div className={snapshot.opening && !snapshot.history_quarters ? "co-grid co-opening" : "co-grid"} role="region" tabIndex={0} aria-label={table.label} ref={results}>
            <table aria-label={table.label + " through round " + snapshot.through_round}>
              <thead><tr>{columns.map(col => <th key={col} scope="col" aria-sort={sort?.key===col ? (sort.desc?"descending":"ascending") : undefined}>
                {spreadsheet ? <button onClick={()=>{sortBy({key:col,desc:sort?.key===col && !sort.desc});move(0);}}>
                  {columnLabel(table.key,col,snapshot.schema_version===6)} {sort?.key===col ? (sort.desc?"↓":"↑") : "↕"}</button>
                : columnLabel(table.key, col, snapshot.schema_version === 6)}</th>)}</tr></thead>
              <tbody>{rows.slice(start, start + PAGE).map((row, i) =>
                <tr key={start + i}>{columns.map(col =>
                  <td key={col}>{cell(row, col)}</td>)}</tr>)}</tbody>
            </table>
          </div>
          <div className="co-pages">
            <button disabled={!page} onClick={() => move(page - 1)}>Previous</button>
            <span aria-live="polite">{start + 1}–{Math.min(start + PAGE, rows.length)} of {rows.length}</span>
            <button disabled={start + PAGE >= rows.length} onClick={() => move(page + 1)}>Next</button>
          </div>
        </> : <p role="status">{query ? "No matching records." : "No records in this table yet."}</p>}
        <div className="co-downloads">
          <button disabled={stale || downloading || !table.row_count} onClick={() => save(false)}>Download table (CSV)</button>
          <button disabled={stale || downloading} onClick={() => save(true)}>All tables (ZIP)</button>
        </div>
        <p>Downloads include all rows through round {snapshot.through_round}, regardless of search. {table.key.startsWith("local_") ? "Column headings show the units used by this register." : "Files use USD cents and thousandths of a unit."}</p>
        {downloading && <p role="status">Preparing download…</p>}
        {message && <p role="alert">{message} {retry}</p>}
      </>}
  </section>;
}

export default function CompanyHistory(props) {
  const [open, setOpen] = useState(!props.invoices.periods.some(p => p.period > 0));
  return <details className="co-history" open={open} onToggle={e => setOpen(e.currentTarget.open)}>
    <summary>Company data · Records and downloads</summary>
    {open && <CompanyRecords {...props} key={JSON.stringify([props.instanceId, props.teamId])} />}
  </details>;
}
