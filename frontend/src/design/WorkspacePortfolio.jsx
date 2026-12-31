/* eslint-disable react/prop-types */
import CustomerReview from "./CustomerReview.jsx";
import HostAssignments from "./HostAssignments.jsx";
import { useState } from "react";
import { ArrowUpRight } from "lucide-react";
import { compact } from "./WorkspaceFinance.jsx";
import { periodLabel } from "./periodLabel.js";

const names = {
  service_case_mgmt: "Customer service cases",
  customer_360: "Customer records",
  customer_portal: "Customer portal",
  hr_core: "Employee records",
  learning_mgmt: "Staff learning",
  quality_spc: "Quality control",
  it_monitoring: "IT monitoring",
  platform_redundancy: "Backup capacity",
  enterprise_collaboration: "Collaboration",
  ai_vision_quality: "AI quality inspection",
  ai_invoice_matching: "AI invoice matching",
  reporting_olap: "Reporting and analysis",
  data_store: "Data storage",
  nosql_store: "Document storage",
  dss_decision_support: "Decision support",
  knowledge_mgmt: "Knowledge management",
  master_data_mgmt: "Master data management",
};
const units = (n) => (n / 1000).toLocaleString("en-US", { maximumFractionDigits: 3 });
const distinct = (rows, key) => new Set(rows.map((row) => row[key])).size;

function measures(product, data, period, invoicesByHost) {
  const rows = (key) => (data[key]?.rows || []).filter((r) => (r.period ?? r.round_no) === period);
  const sales = rows("sales_results")[0];
  const stock = rows("stock")[0];
  const staffing = rows("staffing")[0];
  const ap = rows("round_results")[0];
  const work = rows("work_summary")[0];
  const invoices = rows("invoices");
  const orders = rows("customer_orders");
  const bills = rows("sales_invoices");
  const events = rows("events");
  const tasks = rows("work_tasks");
  const ids = new Set(orders.map((r) => r.order_id));
  const salesIDs = new Set(data.sales_invoices?.rows.map((r) => r.invoice_id));
  const paid = rows("collections");
  const flow = sales && [
    ["Units ordered", units(sales.ordered_milli), "customer_orders"],
    ["Units shipped", units(sales.shipped_milli), "sales_results"],
  ];
  switch (product.measure) {
    case "payables":
      return [
        ["Units ordered", units(sales.ordered_milli), "sales_results"],
        ["Finished inventory", units(stock.finished_milli), "stock"],
      ];
    case "customers":
      return [
        [
          "Customers ordering",
          distinct(
            orders.filter((o) => o.origin === period),
            "customer",
          ),
          "customer_orders",
        ],
        ["Sales", compact(sales.revenue_cents), "sales_invoices"],
        ["Collected", compact(sales.collected_cents), "collections"],
      ];
    case "links":
      return [
        [
          "Invoices linked to orders",
          bills.filter((b) => ids.has(b.order_id)).length + " / " + bills.length,
          "sales_invoices",
        ],
        [
          "Collections linked to invoices",
          paid.filter((p) => salesIDs.has(p.invoice_id)).length + " / " + paid.length,
          "collections",
        ],
      ];
    case "production":
      return [
        ["Units produced", units(stock.produced_milli), "stock"],
        ["Finished inventory", units(stock.finished_milli), "stock"],
        [
          "Plant uptime",
          Math.round(rows("facilities").find((r) => r.uptime != null).uptime * 1000) / 10 + "%",
          "facilities",
        ],
      ];
    case "staff":
      return [
        ["Employees", staffing.closing, "employees"],
        ["Vacancies", staffing.vacancies, "staffing"],
        ["Departures", staffing.departures, "staff_events"],
      ];
    case "shortage":
      return [
        ["Material received", units(stock.received_milli), "stock"],
        ["Material shortfall", units(stock.short_milli), "stock"],
        ["Units on backorder", units(sales.open_milli), "customer_orders"],
      ];
    case "demand":
      return [...flow, ["Units cancelled", units(sales.cancelled_milli), "customer_orders"]];
    case "sales":
      return [
        ["Revenue", compact(sales.revenue_cents), "income_statement"],
        ["Overdue", compact(sales.overdue_cents), "sales_results"],
        ["Units sold", units(stock.sold_milli), "stock"],
      ];
    case "returns":
      return [
        ["Units shipped", units(sales.shipped_milli), "customer_orders"],
        [
          "Production yield",
          stock.issued_milli ? ((100 * stock.produced_milli) / stock.issued_milli).toFixed(1) + "%" : "—",
          "stock",
        ],
        ["Customer credits", compact(sales.credit_cents), "sales_results"],
      ];
    case "agent":
      return [
        ["AI reviews", invoices.filter((r) => r.actor === "AI").length, "invoices", "AI"],
        ["Finance reviews", invoices.filter((r) => r.actor === "Finance").length, "invoices", "Finance"],
        ["Discrepancies detected", rows("ap_controls")[0].detected, "ap_controls"],
      ];
    case "tasks":
      return [
        ["Tasks", tasks.length, "work_tasks"],
        ["Unfinished", tasks.filter((r) => !r.completed).length, "work_tasks"],
        ["Backlog", work.backlog_count, "work_summary"],
      ];
    case "suppliers":
      return [
        ["Suppliers invoicing", distinct(invoices, "supplier"), "invoices"],
        ["Invoices", invoices.length, "invoices"],
        ["Paid", compact(ap.paid_cents), "payments"],
      ];
    case "minutes":
      return [
        product.key === "knowledge"
          ? [
              "Guide lookups",
              tasks.filter((t) => ["Price guide", "Quantity guide"].includes(t.source)).length,
              "work_tasks",
            ]
          : ["Shared referrals", tasks.filter((t) => t.channel === "Shared workspace").length, "work_tasks"],
        ["Time saved across tools", work.saved_minutes + " min", "work_summary"],
      ];
    case "events":
      return [
        ["Events", events.length, "events"],
        ["Document references", distinct(events, "document_id"), "events"],
      ];
    case "periods":
      return [
        ["Quarters available", data.sales_results.rows.length, "sales_results"],
        ["Revenue", compact(sales.revenue_cents), "sales_results"],
        ["Payables", compact(ap.closing_cents), "round_results"],
      ];
    case "interruptions":
      return [
        ["Invoice host", invoicesByHost(ap.host), "round_results"],
        ["Receipt route", ap.receipt_route === "native" ? "Shared ERP records" : ap.receipt_route, "round_results"],
        ["Copies waiting", ap.waiting, "receipt_history"],
      ];
    default:
      return [];
  }
}

export default function Portfolio({ plan, product, data, period, open, choose, systemNames }) {
  const [query, search] = useState("");
  const capabilities = Object.entries(product.effective);
  const contacts = new Map();
  if (product.measure === "customers") {
    for (const order of data.customer_orders.rows) {
      if (order.period !== period) continue;
      const account = contacts.get(order.customer) || { units: 0, open: 0, orders: 0 };
      account.orders++;
      account.units += order.shipped_milli;
      account.open += order.open_milli;
      contacts.set(order.customer, account);
    }
  }
  const show = (key, filter) => (filter ? open("files", key, filter) : choose(key));
  const history = data.sales_results?.rows.slice(-5) || [];
  const peak = Math.max(1, ...history.map((row) => row.revenue_cents));
  return (
    <section className="wd-portfolio">
      <h2>{product.area}</h2>
      <p>
        Company records · {periodLabel(period)} · {product.deployed ? "Deployed" : "Available since"}{" "}
        {periodLabel(product.deployed ?? product.go_live)}
      </p>
      {product.kind === "register" && (
        <p>
          Planning reports · Open assigned registers from the navigation. Supplier invoices remain with the active
          accounting system.
        </p>
      )}
      {product.measure === "returns" && (
        <p>
          Production yield compares output with material issued. Customer credits can also reflect shipping damage.
        </p>
      )}
      {product.area === "Hosting" && plan?.hosting && (
        <HostAssignments plan={plan} names={systemNames} period={period} only={product.key} />
      )}
      {product.area === "Hosting" && !plan?.hosting && (
        <p>
          {data.round_results.rows.at(-1).host === product.key
            ? "Hosting the supplier invoice register."
            : "Available capacity. The supplier invoice register runs elsewhere."}
        </p>
      )}
      {product.area === "Hosting" && plan?.hosting && <h3>Company invoice processing</h3>}
      <div className="wd-metrics">
        {measures(product, data, period, (key) =>
          key === "server_room" ? "Dell PowerEdge" : systemNames?.[key] || key,
        ).map(([label, value, key, filter]) => (
          <button key={label} onClick={() => show(key, filter)}>
            <span>
              {label} <ArrowUpRight size={14} />
            </span>
            <b>{value}</b>
          </button>
        ))}
      </div>
      {product.plan && (
        <div className="wd-paper">
          <h3>Demand plan · units</h3>
          <dl>
            <div>
              <dt>Forecast at opening</dt>
              <dd>{units(product.plan.prior_milli)}</dd>
            </div>
            <div>
              <dt>New orders</dt>
              <dd>{units(data.sales_results.rows.at(-1).ordered_milli)}</dd>
            </div>
            <div>
              <dt>Next quarter forecast</dt>
              <dd>{units(product.plan.forecast_milli)}</dd>
            </div>
            <div>
              <dt>Weight on new orders</dt>
              <dd>{(100 * product.plan.recent_weight).toFixed(1)}%</dd>
            </div>
          </dl>
        </div>
      )}
      {product.measure === "customers" && (
        <>
          <CustomerReview table={data.customer_value} period={period} show={show} />
          <input
            type="search"
            aria-label="Find customer"
            placeholder="Find customer"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
          <div className="wd-accounts">
            {[...contacts]
              .filter(([key]) => key.toLowerCase().includes(query.trim().toLowerCase()))
              .map(([key, row]) => (
                <button key={key} onClick={() => show("customer_orders", key)}>
                  <strong>{key}</strong>
                  <span>
                    {row.orders} {row.orders === 1 ? "order" : "orders"} · {units(row.units)} shipped ·{" "}
                    {units(row.open)} open
                  </span>
                </button>
              ))}
          </div>
        </>
      )}
      {["sales", "periods"].includes(product.measure) && (
        <div className="wd-revenue">
          <h3>Revenue by quarter</h3>
          {history.map((r) => (
            <div key={r.period}>
              <span>{periodLabel(r.period)}</span>
              <i style={{ width: (100 * r.revenue_cents) / peak + "%" }} />
              {compact(r.revenue_cents)}
            </div>
          ))}
        </div>
      )}
      {product.measure === "links" && (
        <>
          <h3>Order and invoice links</h3>
          {data.sales_invoices.rows
            .filter((r) => r.period === period)
            .slice(0, 5)
            .map((r) => (
              <button className="wd-linkrow" key={r.invoice_id} onClick={() => show("sales_invoices", r.order_id)}>
                {r.order_id} → {r.invoice_id}
              </button>
            ))}
        </>
      )}
      <h3>System use</h3>
      {capabilities.length ? (
        <>
          {capabilities.map(([name, value]) => (
            <div className="wd-usage" key={name}>
              <span>{names[name] || name.replaceAll("_", " ")}</span>
              <meter min="0" max="1" value={value} />
              <b>{Math.round(value * 100)}%</b>
            </div>
          ))}
          <small>
            Modeled capability after configuration and adoption. Company results above include all systems.
          </small>
        </>
      ) : (
        <p>
          No capability attributed to this system at the last close. Check the active register and overlapping
          systems.
        </p>
      )}
    </section>
  );
}
