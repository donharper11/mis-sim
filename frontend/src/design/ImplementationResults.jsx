/* eslint-disable react/prop-types */
import { useState } from "react";
import { cash as exactCash } from "./WorkspaceFinance.jsx";

const large = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  notation: "compact",
  maximumFractionDigits: 2,
});
const cash = (cents) => (Math.abs(cents) >= 1000000 ? large.format(cents / 100) : exactCash(cents));
const pct = (n) => (100 * n).toFixed(1) + "%";
const points = (n) => (100 * n).toFixed(2);
const decimal = (n) => n.toFixed(1);
const groups = {
  "Implementation and support": [
    ["IT project minutes", "project_minutes"],
    ["Project fees", "project_cents", cash],
    ["Mapping errors", "mapping_errors"],
    ["Finance project minutes", "finance_minutes"],
    ["AP migration and standby", "migration_cents", cash],
    ["Additional training", "training_cents", cash],
    ["System operating costs", "it_opex_cents", cash],
    ["IT hours needed", "required_hours", decimal],
    ["IT hours available", "support_hours", decimal],
    ["Support coverage", "support_coverage", pct],

    ["Deployed licences with training", "seat_coverage", pct],
    ["Modeled adoption", "adoption", pct],
  ],
  "Supplier invoices": [
    ["New invoices", "invoices"],
    ["Correct first passes", "matched"],
    ["Invoice controls score (out of 100)", "ap_score", points],
    ["Incorrect approvals", "wrong"],
    ["Reversals", "reversed"],
    ["Interrupted receipts", "interrupted"],
    ["Recovery minutes", "retry_minutes"],
    ["Completed", "completed"],
    ["Processing minutes per completion", "minutes_per_completion", decimal],
    ["Backlog", "backlog"],
    ["Overtime", "overtime_cents", cash],
    ["Share of amount due paid", "paid_share", pct],
    ["Past due", "overdue_cents", cash],
    ["Estimated minutes saved on exceptions", "saved_minutes"],
  ],
  "Sales, stock and profit": [
    ["Dispatch method", "dispatch_connected", (n) => (n ? "Integrated" : "Manual")],
    ["Order fill rate", "fill", pct],
    ["Customer balances", "outstanding_cents", cash],
    ["Material shortage (units)", "shortage_milli", (n) => (n / 1000).toFixed(3)],
    ["Operating profit", "operating_profit_cents", cash],
    ["Net income", "net_income_cents", cash],
  ],
  "Balanced scorecard · out of 100": [
    ["Financial", "financial", points],
    ["Customer", "customer", points],
    ["Internal processes", "internal", points],
    ["Learning and growth", "learning", points],
    ["Round index", "score", points],
    ["Cumulative index", "cumulative_score", points],
  ],
};

const economics = {
  "Investment and operating results": [
    ["Target unit price", "target_price_cents", cash],
    ["Average quoted price", "actual_quote_cents", cash],
    ["Gross profit", "gross_profit_cents", cash],
    ["Change expenses", "change_cents", cash],
    ["Depreciation", "depreciation_cents", cash],
    ["Outside services saved", "retired_savings_cents", cash],
    ["Capital payments", "equipment_cents", cash],
    ["Cash before financing", "free_cash_cents", cash],
  ],
};
const operatingMeasures = {
  "Customer experience · estimates": [
    ["Prior service reliability", "reliable", pct],
    ["Share recovered through service", "recovered_share", pct],
    ["Customer experience", "customer_experience", pct],
    ["Customer satisfaction (NPS)", "nps", decimal],
    ["Customer churn", "churn", pct],
  ],
  "Delivery and collections": [
    ["On-time delivery", "on_time", pct],
    ["Damaged returns (units)", "returned_milli", (n) => (n / 1000).toFixed(3)],
    ["Receipt discrepancies corrected", "verified_receipts"],
    ["Invoices paid after automatic reminders", "early_count"],
    ["Cash received a round sooner", "early_cents", cash],
    ["Overdue customer balances", "ar_overdue_cents", cash],
  ],
  "Staffing and plant operations": [
    ["Departures", "exits"],
    ["Recruitment expense", "recruitment_cents", cash],
    ["Estimated screening savings", "recruiting_saved_cents", cash],
    ["Estimated uptime", "uptime", pct],
    ["Downtime cost", "downtime_cents", cash],
  ],
};
export default function ImplementationResults({ rows, history, names, actions }) {
  const [selected, set] = useState("");
  const [pool, setPool] = useState("");
  const current = rows.at(-1);
  if (!current) return null;
  const prior = rows.slice(0, -1);
  const base = prior.find((r) => r.round === Number(selected)) || prior.at(-1);
  const comparison = base ? [base, current] : [current];
  const calibrated = current.customer_experience != null;
  const departments = Object.keys(current.department_work || {});
  const workload = departments.length ? {
    ["Workload · " + (pool || "All departments")]: [
      ["Opening backlog", "opening_minutes"],
      ["Manual estimate", "manual_minutes"],
      ["Exceptions", "exceptions", String],
      ["Time saved", "saved_minutes"],
      ["Process savings", "process_saved_minutes"],
      ["Lookup savings", "lookup_saved_minutes"],
      ["Handoff savings", "handoff_saved_minutes"],
      ["New work", "new_minutes"],
      ["Regular capacity", "capacity_minutes"],
      ["Temporary assignments", "temporary_staff", String],
      ["Temporary capacity", "temporary_minutes"],
      ["Overtime hours", "overtime_minutes"],
      ["Work completed", "completed_minutes"],
      ["Closing backlog", "closing_minutes"],
      ["Overtime cost", "overtime_cents", cash],
      ["Agency fees", "temporary_cents", cash],
    ].map(([label, key, format]) => [
      label, key, format || ((n) => decimal(n / 60) + " h"),
      (r) => (pool ? [pool] : departments).reduce((sum, name) => sum + r.department_work[name][key], 0),
    ]),
  } : {};
  const trainedUse = current.deployed_apps != null;
  const training = trainedUse ? {
    "Training and use": [
      ["Basic training reach", "basic_reach", pct],
      ["Trained licences on inactive applications", "inactive_readiness", pct],
      ["Deployed applications and services", "deployed_apps"],
      ["Trained use · scored", "trained", pct],
    ],
  } : { "Training": [["Department training reach", "trained", pct]] };
  const measures = { ...training, ...workload, ...(current.margin_target != null ? economics : {}), ...(calibrated ? operatingMeasures : {}), ...groups };
  const gap = current.required_hours - current.support_hours;
  return (
    <details className="ap-reference im-results">
      <summary>Implementation results · Round {current.round}</summary>
      {base && (
        <label>
          Compare with{" "}
          <select value={base.round} onChange={(e) => set(e.target.value)}>
            {prior.map((r) => (
              <option key={r.round} value={r.round}>
                Round {r.round}
              </option>
            ))}
          </select>
        </label>
      )}
      <p>These are company results. Demand, competitors and other decisions can change them too.</p>
      {comparison.map((r) => (
        <p key={r.round}>
          <strong>Round {r.round} · </strong>
          {history
            .filter((e) => e.round === r.round)
            .map((e) => actions[e.action] + " " + (names[e.target] || "inherited system"))
            .join(", ") || "No new actions in System implementation"}
        </p>
      ))}
      {gap > 0 && (
        <p className="im-check">
          IT was short by {decimal(gap)} hours. Limited support can slow adoption. Consider staggering deployments
          or adding support staff.
        </p>
      )}
      {current.interrupted > 0 && (
        <p className="im-check">
          Receipt delivery was interrupted for {current.interrupted} invoices. Check the Finance queue and recovery
          work.
        </p>
      )}
      {current.mapping_errors > 0 && (
        <p className="im-check">Mapping failed. Correct the fields in the register above and run another test.</p>
      )}
      {calibrated && (
        <p>
          Customer experience uses the previous quarter’s shipments, returns and on-time delivery. Service tools
          can help recover dissatisfied customers. Automatic reminders can bring cash in sooner without increasing
          revenue.
        </p>
      )}
      {current.margin_target != null && (
        <p>
          The target price uses four quarters of operating costs per unit kept by customers and a {pct(current.margin_target)} margin.
          Market limits can prevent reaching it. Depreciation reduces profit. Capital payments reduce cash.
          Change expenses include training and project fees. Time saved frees capacity unless paid hours also fall.
        </p>
      )}
      {departments.length > 0 && (
        <section>
          <label>
            Department workload{" "}
            <select value={pool} onChange={(e) => setPool(e.target.value)}>
              <option value="">All departments</option>
              {departments.map((name) => <option key={name}>{name}</option>)}
            </select>
          </label>
          <p>
            {pool ? {
              Sales: "Sales staff process orders and follow up outstanding or cancelled orders.",
              Purchasing: "Buyers review supplier deliveries and follow up invoice discrepancies.",
              Warehouse: "Warehouse staff handle shipments and check receipt differences.",
              Finance: "Finance reconciles customer invoices and collections. Supplier invoices have a separate queue.",
              HR: "HR processes employee records and replacement hires.",
              Management: "Managers review sales, receipts, collections and exceptions.",
            }[pool] : "These six work queues exclude supplier invoice processing."}
            {" "}The manual estimate covers new work. Process, lookup and handoff savings reduce those hours.
            Every 40 hours carried forward books a week of temporary help next quarter, up to two weeks per department.
          </p>
          {current.release_delay > 0 && (
            <p className="im-check">
              Sales or warehouse backlogs will add {current.release_delay} {current.release_delay === 1 ? "day" : "days"} to dispatch next quarter.
            </p>
          )}
        </section>
      )}
      <table aria-label="Implementation results">
        <thead>
          <tr>
            <th>Measure</th>
            {comparison.map((r) => (
              <th key={r.round}>R{r.round}</th>
            ))}
          </tr>
        </thead>
        {Object.entries(measures).map(([title, fields]) => (
          <tbody key={title}>
            <tr>
              <th colSpan={comparison.length + 1}>{title}</th>
            </tr>
            {fields.map(([label, k, format = String, read = (r) => r[k]]) => (
              <tr key={k}>
                <th scope="row">{label}</th>
                {comparison.map((r) => (
                  <td key={r.round} title={format === cash && read(r) != null ? exactCash(read(r)) : undefined}>
                    {read(r) == null ? "N/A" : format(read(r))}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        ))}
      </table>
      <p>
        {trainedUse ? "Only trained use earns training points. For each deployed application, the estimate uses department adoption up to the licence limit, multiplied by the share trained. Each department counts once. Basic training, inactive applications and hosts earn no direct points."
          : "Department reach counts the largest trained group in each department."} Licence coverage counts each deployed product separately. Adoption estimates the share of work using deployed systems. Processing time includes partial work on open
        invoices. N/A means there was no activity to divide by.
      </p>
      <p>
        Invoice controls combine correct automation (40%), safe handling to date (40%) and time savings (20%).
        Project fees reduce cash, the IT budget and income after change expenses. Operating profit excludes these
        fees. Deployment earns no direct points. Each perspective contributes 25% to the round index. The cumulative index averages every completed round from Round 1.
      </p>
    </details>
  );
}
