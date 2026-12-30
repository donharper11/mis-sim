/* eslint-disable react/prop-types */
import { useState } from "react";
import {
  Search,
  ClipboardList,
  Truck,
  Receipt,
  CreditCard,
  ArrowLeft,
  ExternalLink,
  ChevronRight,
} from "lucide-react";
import { periodLabel } from "./periodLabel.js";

const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
export const cash = (cents) => usd.format(cents / 100);
export const compact = (n) => (n >= 100000000 ? "$" + (n / 100000000).toFixed(2) + "M" : cash(n));

export function Receivables({ data, initial, open, integrated, summary, period }) {
  const [filter, setFilter] = useState(initial || "Outstanding");
  const [query, setQuery] = useState("");
  const [selected, select] = useState("");
  const [inspect, setInspect] = useState(false);
  const paid = new Map(data.collections.rows.map((p) => [p.invoice_id, p]));
  const rows = data.sales_invoices.rows
    .map((row) => {
      const payment = paid.get(row.invoice_id);
      const due = row.net_cents - (payment?.amount_cents || 0);
      const status = !due ? (row.net_cents ? "Paid" : "Credited") : row.due_period <= period ? "Overdue" : "Open";
      return { ...row, payment, due, status };
    })
    .filter(
      (row) =>
        (filter === "All invoices" || (filter === "Outstanding" && row.due > 0) || row.status === filter) &&
        [row.customer, row.order_id, row.invoice_id, row.net_cents / 100]
          .join(" ")
          .toLowerCase()
          .includes(query.trim().toLowerCase()),
    )
    .sort((a, b) => a.due_period - b.due_period || b.due - a.due);
  const row = rows.find((i) => i.invoice_id === selected) || rows[0];
  const connected = integrated && data.sales_results.rows.find((x) => x.period === row?.period)?.connected;
  const files = (table, term) => open("files", table, term);
  if (connected && inspect) return <OrderFlow {...{ row, open, data }} back={() => setInspect(false)} />;
  return (
    <div className={"wd-finance" + (inspect && row ? " inspect" : "")}>
      <section className="wd-invoices">
        <div className="wd-between">
          <h2>Accounts receivable</h2>
          <small>{periodLabel(period)}</small>
        </div>
        <div className="wd-bar">
          <i
            style={{
              width: (summary.closing_cents ? (100 * summary.overdue_cents) / summary.closing_cents : 0) + "%",
            }}
          />
        </div>
        <div className="wd-between">
          <span>
            <strong>{compact(summary.closing_cents)}</strong> outstanding
          </span>
          <span>
            <strong>{compact(summary.overdue_cents)}</strong> overdue
          </span>
        </div>
        <div className="wd-filters">
          <label>
            <Search size={17} />
            <input
              type="search"
              aria-label="Search invoices"
              placeholder="Invoice, customer or order"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <select aria-label="Invoice status" value={filter} onChange={(e) => setFilter(e.target.value)}>
            {["Outstanding", "Overdue", "Open", "Paid", "Credited", "All invoices"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </div>
        <div className="wd-invoice-list">
          <div className="wd-line wd-head">
            <span>Invoice / Customer</span>
            <span>Net amount</span>
            <span>Status</span>
          </div>
          {rows.map((r) => (
            <button
              className="wd-line"
              aria-pressed={row === r}
              key={r.invoice_id}
              onClick={() => {
                select(r.invoice_id);
                setInspect(true);
              }}
            >
              <span>
                {r.invoice_id}
                <small>{r.customer}</small>
              </span>
              <span>{cash(r.net_cents)}</span>
              <span className={"wd-tag " + r.status}>{r.status}</span>
            </button>
          ))}
          {!rows.length && <p>No invoices match these filters.</p>}
        </div>
        <button className="wd-text" onClick={() => files("sales_invoices", "")}>
          Invoice register and CSV <ExternalLink size={15} />
        </button>
      </section>
      {row && (
        <aside className="wd-paper">
          <button className="wd-back wd-text" onClick={() => setInspect(false)}>
            <ArrowLeft size={16} />
            Invoices
          </button>
          <div className="wd-between">
            <strong>Customer invoice</strong>
            <span className={"wd-tag " + row.status}>{row.status}</span>
          </div>
          <p>{row.invoice_id}</p>
          <h3>{row.customer}</h3>
          <h2>{cash(row.net_cents)}</h2>
          <dl>
            {[
              ["Issued", periodLabel(row.period)],
              ["Due", periodLabel(row.due_period)],
              ["Gross", cash(row.gross_cents)],
              ["Credit", cash(row.credit_cents)],
              ["Collected", cash(row.payment?.amount_cents || 0)],
              ["Balance", cash(row.due)],
            ].map(([label, val]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{val}</dd>
              </div>
            ))}
          </dl>
          {connected ? (
            <button className="wd-text" onClick={() => setInspect(true)}>
              View order to cash <ChevronRight size={16} />
            </button>
          ) : (
            <div className="wd-note">
              <strong>Delivery record</strong>
              <p>Order {row.order_id}</p>
              <p>
                {integrated ? "No connected shipment for this period." : "Check the dispatch log in Shared files."}
              </p>
              <button onClick={() => files("customer_orders", row.order_id)}>
                Open Shared files <ChevronRight size={16} />
              </button>
            </div>
          )}
          {row.payment && (
            <button className="wd-text" onClick={() => files("collections", row.payment.collection_id)}>
              Receipt · {periodLabel(row.payment.period)} <ExternalLink size={15} />
            </button>
          )}
        </aside>
      )}
    </div>
  );
}

export function Migration({ data, invoices, open }) {
  const source = (key) => (key === "erp" ? "Sage 300" : invoices.names[key] || key);
  const register = invoices.register;
  const events = data.round_results.rows.filter((r) =>
    ["parallel", "switch", "retire", "rollback", "cancel"].includes(r.migration_action),
  );
  return (
    <div className="wd-transfer">
      <h2>Supplier register</h2>
      <p>
        Posting system · <strong>{source(register.owner)}</strong>
      </p>
      <p>
        Open payables · <strong>{cash(register.balance)}</strong>
      </p>
      {register.migration.shadow && <p>Parallel comparison · {source(register.migration.shadow.target)}</p>}
      {register.migration.reserve && <p>On standby · {source(register.migration.reserve.owner)}</p>}
      {events
        .slice()
        .reverse()
        .map((r) => (
          <div key={r.round_no} className="wd-paper">
            <div className="wd-between">
              <h3>
                {periodLabel(r.round_no)} ·{" "}
                {
                  {
                    parallel: "Parallel run",
                    switch: "Switch",
                    retire: "Retirement",
                    rollback: "Rollback",
                    cancel: "Cancelled",
                  }[r.migration_action]
                }
              </h3>
              <span>
                {source(r.migration_source)} → {source(r.migration_target)}
              </span>
            </div>
            <dl>
              {[
                ...(r.migration_action === "parallel"
                  ? [
                      ["Compared", r.compared + " invoices"],
                      ["Comparison value", cash(r.comparison_cents)],
                    ]
                  : []),
                ...(["switch", "rollback"].includes(r.migration_action)
                  ? [["Balance transferred", cash(r.transferred_cents)]]
                  : []),
                ["Project time", r.project_minutes + " min"],
                ["Migration fee", cash(r.migration_fee_cents)],
              ].map(([key, value]) => (
                <div key={key}>
                  <dt>{key}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </div>
        ))}
      <button className="wd-text" onClick={() => open("files", "round_results")}>
        View reconciliation records <ExternalLink size={16} />
      </button>
    </div>
  );
}

function OrderFlow({ row, open, back, data }) {
  const dispatch = data.customer_orders.rows.find((r) => r.shipment_id === row.shipment_id);
  const nodes = [
    [ClipboardList, "Sales order", "customer_orders", row.order_id, periodLabel(row.origin)],
    [
      Truck,
      "Shipment",
      "customer_orders",
      dispatch?.shipment_id,
      dispatch ? dispatch.shipped_milli / 1000 + " units" : "No record",
    ],
    [Receipt, "Invoice", "sales_invoices", row.invoice_id, cash(row.net_cents)],
    [
      CreditCard,
      "Payment",
      "collections",
      row.payment?.collection_id,
      row.payment ? cash(row.payment.amount_cents) : row.status,
    ],
  ];
  return (
    <div className="wd-order">
      <button className="wd-text" onClick={back}>
        <ArrowLeft size={16} /> Receivables
      </button>
      <div className="wd-between">
        <h2>{row.customer}</h2>
        <span className={"wd-tag " + row.status}>{row.status}</span>
      </div>
      <h3>Order to cash</h3>
      <div className="wd-flow">
        {nodes.map(([Icon, label, key, id, note]) => (
          <button key={key + label} disabled={!id} onClick={() => open("files", key, id)}>
            <span>
              <Icon />
            </span>
            <strong>{label}</strong>
            {note}
            <small>{id}</small>
          </button>
        ))}
      </div>
      <div className="wd-paper">
        <h3>Customer invoice</h3>
        <dl>
          {[
            ["Issued", periodLabel(row.period)],
            ["Due", periodLabel(row.due_period)],
            ["Gross", cash(row.gross_cents)],
            ["Credit", cash(row.credit_cents)],
            ["Balance due", cash(row.due)],
          ].map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
        <button className="wd-text" onClick={() => open("erp", "migration")}>
          Supplier register migration ↗
        </button>
      </div>
    </div>
  );
}
