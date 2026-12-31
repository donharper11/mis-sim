/* eslint-disable react/prop-types */
import { compact } from "./WorkspaceFinance.jsx";

export default function CustomerReview({ table, period, show }) {
  if (!table) return null;
  const rows = table.rows.filter((r) => r.period === period);
  const due = rows.filter((r) => r.prior_order).sort((a, b) => b.clv_cents - a.clv_cents);
  const renewed = due.filter((r) => r.outcome === "Renewed");
  const sum = (items, key) => items.reduce((n, r) => n + r[key], 0);
  return (
    <section className="wd-customer-review">
      <h3>Customer value</h3>
      <dl>
        <div><dt>Renewed</dt><dd>{renewed.length} / {due.length}</dd></div>
        <div><dt>Renewed units</dt><dd>{(sum(renewed, "ordered_milli") / 1000).toFixed(1)}</dd></div>
        <div><dt>Net sales · all accounts</dt><dd>{compact(sum(rows, "sales_cents"))}</dd></div>
        <div><dt>Contribution · all accounts</dt><dd>{compact(sum(rows, "contribution_cents"))}</dd></div>
      </dl>
      <p>Contribution deducts materials, flex costs and account expenses from invoiced sales. Fixed overhead is excluded.</p>
      <p>Lifetime value estimates the next four rounds of contribution from past orders and renewal risk. It excludes sales already booked.</p>
      {due.map((r) => (
        <details key={r.customer}>
          <summary>{r.customer} · {r.outcome} · {compact(r.clv_cents)} estimated value</summary>
          <p>{r.prior_order} → {r.order_id || "No repeat order"}</p>
          <p>{r.committed_milli / 1000} units offered · {r.shipped_milli / 1000} shipped this round</p>
          {r.order_id && <p>{compact(r.unit_price_cents)} per unit, including {compact(r.service_per_unit_cents)} priority service and {compact(r.concession_per_unit_cents)} concession.</p>}
          <p>Net sales {compact(r.sales_cents)} · Collected {compact(r.collected_cents)} · Account costs {compact(r.service_cost_cents)}</p>
          <p>Contribution this round {compact(r.contribution_cents)} · To date {compact(r.realized_cents)}</p>
          <button onClick={() => show("customer_value", r.customer)}>Account history ↗</button>
        </details>
      ))}
      <button onClick={() => show("customer_value")}>All customer contributions ↗</button>
    </section>
  );
}
