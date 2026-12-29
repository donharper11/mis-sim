/* eslint-disable react/prop-types */
import { useEffect, useMemo, useRef, useState } from "react";
import "./companyHistory.css";

const PAGE = 12;
const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const rate = new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 2 });
const labels = {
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
const salesTables = ["sales_results", "customer_orders", "sales_invoices", "collections"];
const links = {
  invoices: { invoice_id: "events" },
  payments: { invoice_id: "events" },
  customer_orders: { shipment_id: "sales_invoices" },
  sales_invoices: { order_id: "customer_orders", invoice_id: "collections" },
  collections: { invoice_id: "sales_invoices" },
};
function columnLabel(table, col) {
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

function formatCell(key, value, invoices) {
  if (value == null || value === "") return "—";
  if (key.endsWith("_cents") || key === "count_cost") return money(value);
  if (key.endsWith("_milli")) return (value / 1000).toLocaleString("en-US");
  if (["ap_match", "ap_index", "internal_score", "firm_score"].includes(key)) return rate.format(value);
  if (typeof value === "boolean" || key === "first_pass") return value ? "Yes" : "No";
  if (key === "supplier") return invoices.suppliers?.[value] || value;
  if (["system", "record_system", "paying_system", "host", "destination", "migration_source", "migration_target"].includes(key)) {
    return value === "erp" ? "Sage 300" : invoices.names?.[value] || displayName(value);
  }
  if (key === "customer" || key.endsWith("_id") || key === "journal" || key === "due_date") return value;
  return typeof value === "string" ? displayName(value) : value;
}

function CompanyRecords({ apiClient, instanceId, teamId, invoices }) {
  const url = `/instances/${instanceId}/transformation/company-history`;
  const [through, setThrough] = useState("");
  const [lastRound, setLastRound] = useState(0);
  const [snapshot, setSnapshot] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const [failed, setFailed] = useState(false);
  const [key, setKey] = useState("events");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const [downloading, setDownloading] = useState(false);
  const [message, setMessage] = useState("");
  const download = useRef(null);
  const results = useRef(null);

  useEffect(() => {
    const request = new AbortController();
    setSnapshot(null);
    setFailed(false);
    setMessage("");
    apiClient.get(url, {
      signal: request.signal, params: { team_id: teamId, through_round: through || undefined },
    }).then(({ data }) => {
      if (request.signal.aborted) return;
      if (![1, 2, 3, 4].includes(data?.schema_version) || !Array.isArray(data.tables)) throw new Error("Unsupported company data");
      if (!through) setLastRound(data.through_round);
      setSnapshot(data);
    }).catch(() => {
      if (!request.signal.aborted) setFailed(true);
    });
    return () => {
      request.abort();
      download.current?.abort();
    };
  }, [apiClient, url, teamId, through, attempt]);

  const table = snapshot?.tables.find(item => item.key === key) || snapshot?.tables[0];
  // Keep the document and action together in a narrow phone viewport.
  const columns = table?.key === "events"
    ? [...table.columns.filter(col => col !== "event_id"), "event_id"] : table?.columns;
  const rows = useMemo(() => {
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
      normalize(row[col]).includes(value) || normalize(formatCell(col, row[col], invoices)).includes(value)
    ));
  }, [snapshot, table, query, invoices]);
  const start = page * PAGE;
  const sales = salesTables.includes(table?.key);
  const totals = sales && snapshot.tables.find(t => t.key === "sales_results")?.rows.at(-1);

  function cell(row, col) {
    const destination = links[table.key]?.[col];
    if (!destination || !row[col]) return formatCell(col, row[col], invoices);
    const target = snapshot.tables.find(t => t.key === destination);
    if (!target || !target.rows.some(item => item[col] === row[col])) return row[col];
    return <button className="co-jump" disabled={downloading} title={"Show related " + target.label.toLowerCase()} onClick={() => {
      setKey(destination); setQuery(row[col]); move(0); results.current.scrollLeft = 0;
    }}>{row[col]}</button>;
  }

  function move(next) {
    setPage(next);
    if (results.current) results.current.scrollTop = 0;
  }

  async function save(all) {
    const request = new AbortController();
    download.current = request;
    setDownloading(true);
    setMessage("");
    try {
      const { data } = await apiClient.get(url + "/export", {
        params: { team_id: teamId, through_round: snapshot.through_round,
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
    } catch {
      if (!request.signal.aborted) setMessage("Download unavailable. Reload company data to check the snapshot.");
    } finally {
      if (!request.signal.aborted) setDownloading(false);
    }
  }

  const retry = <button onClick={() => { move(0); setAttempt(n => n + 1); }}>Reload company data</button>;
  return <section aria-label="Company data records">
    <div className="co-choices">
      <label>Snapshot
        <select value={through} disabled={downloading || !lastRound}
          onChange={e => { move(0); setThrough(e.target.value); }}>
          <option value="">Latest close{lastRound ? ` · Round ${lastRound}` : ""}</option>
          {Array.from({ length: Math.max(0, lastRound - 1) }, (_, i) => lastRound - i - 1).map(n =>
            <option key={n} value={n}>Through round {n}</option>)}
        </select>
      </label>
      {table && snapshot.through_round > 0 && <label>Table
        <select value={table.key} disabled={downloading} onChange={e => { setKey(e.target.value); setQuery(""); move(0); }}>
          {snapshot.tables.map(t => <option key={t.key} value={t.key}>{t.label} ({t.row_count})</option>)}
        </select>
      </label>}
    </div>
    {failed ? <p role="alert">Company data is unavailable. {retry}</p> :
      !snapshot ? <p role="status">Loading company data…</p> :
      !snapshot.through_round ? <p>Company data will be available after the first round closes.</p> :
      table && <>
        <div className="co-summary">
          {sales ? totals && <>
            <span>Round {totals.period} sales <strong>{money(totals.revenue_cents)}</strong></span>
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
        </div>
        <label className="co-search">Search {table.label.toLowerCase()}
          <input type="search" value={query} placeholder="Document ID or keyword"
            onChange={e => { setQuery(e.target.value); move(0); }} />
        </label>
        {sales && <p>Quantities are in units. Follow a shipment to its invoice and any collection through the selected round. Carried orders retain their original order ID.</p>}
        {table.key === "stock" && <p>Quantities are warehouse records in units. A dash in Count correction means no physical count. Compare warehouse receipts with signed receipts in Transaction history.</p>}
        {table.key === "events" && <p>Search by invoice, order, receipt or payment ID to trace its history. A transfer moves an existing balance. Add amounts only within one event type.</p>}
        {rows.length ? <>
          <div className="co-grid" role="region" tabIndex={0} aria-label={table.label} ref={results}>
            <table aria-label={table.label + " through round " + snapshot.through_round}>
              <thead><tr>{columns.map(col => <th key={col} scope="col">{columnLabel(table.key, col)}</th>)}</tr></thead>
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
          <button disabled={downloading || !table.row_count} onClick={() => save(false)}>Download table (CSV)</button>
          <button disabled={downloading} onClick={() => save(true)}>All tables (ZIP)</button>
        </div>
        <p>Downloads include all rows through round {snapshot.through_round}, regardless of search. Files use USD cents and thousandths of a unit.</p>
        {downloading && <p role="status">Preparing download…</p>}
        {message && <p role="alert">{message} {retry}</p>}
      </>}
  </section>;
}

export default function CompanyHistory(props) {
  const [open, setOpen] = useState(false);
  return <details className="co-history" onToggle={e => setOpen(e.currentTarget.open)}>
    <summary>Company data · Transactions and downloads</summary>
    {open && <CompanyRecords {...props} key={`${props.instanceId}-${props.teamId}`} />}
  </details>;
}
