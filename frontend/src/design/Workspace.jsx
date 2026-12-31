/* eslint-disable react/prop-types */
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  ArrowUpRight,
  Bell,
  BookMarked,
  Box,
  ChevronRight,
  ClipboardCheck,
  Settings,
  FolderOpen,
  Grid3X3,
  Mail,
  Minus,
  Search,
  Square,
  Users,
  X,
  Zap,
  PanelsTopLeft,
  ChartColumn,
  Copy,
  Sheet,
  Database,
  FileText,
} from "lucide-react";
import { apiClient } from "../api/client.js";
import { CompanyRecords } from "./CompanyHistory.jsx";
import InvoiceOperations from "./InvoiceOperations.jsx";
import HostAssignments from "./HostAssignments.jsx";
import { periodLabel } from "./periodLabel.js";
import { Migration, Receivables, compact, cash } from "./WorkspaceFinance.jsx";
import Portfolio from "./WorkspacePortfolio.jsx";
import CustomerReview from "./CustomerReview.jsx";
import { Registers, ScopedProduct } from "./WorkspaceRegisters.jsx";
import "./workspace.css";

const apps = {
  registers: ["Registers", BookMarked, "#226d76"],
  systems: ["IT services", Database, "#335488"],
  finance: [
    "Sage 300",
    BookMarked,
    "#007656",
    [
      "receivables",
      "invoices",
      "payments",
      "collections",
      "income_statement",
      "balance_sheet",
      "cash_flow",
      "taxes",
      "overhead",
      "payroll",
    ],
  ],
  excel: [
    "Excel",
    Sheet,
    "#16833a",
    ["sales_results", "round_results", "work_summary", "productivity", "ap_controls", "markets"],
  ],
  stock: ["Inventory", Box, "#d77a19", ["stock", "materials", "customer_orders", "receipt_history"]],
  purchasing: [
    "Purchasing",
    ClipboardCheck,
    "#1572ce",
    ["invoices", "payments", "vendors", "receipt_history", "ap_controls", "work_tasks"],
  ],
  hr: [
    "HR",
    Users,
    "#8445cb",
    [
      "employees",
      "staff_events",
      "staffing",
      "department_work",
      "payroll",
      "work_summary",
      "productivity",
      "work_tasks",
      "departments",
    ],
  ],
  mail: ["Mail", Mail, "#028fc9"],
  files: ["Shared files", FolderOpen, "#2179d9"],
  plant: ["Plant log", Settings, "#c78812", ["facilities", "stock", "overhead", "customer_orders"]],
  processes: ["Operating review", ChartColumn, "#066b68"],
  reports: ["Reports", ChartColumn, "#505bbe"],
  archive: ["Sage archive", BookMarked, "#647572"],
  erp: [
    "ERP",
    PanelsTopLeft,
    "#154fda",
    [
      "receivables",
      "migration",
      "sales_results",
      "customer_orders",
      "invoices",
      "payments",
      "round_results",
      "ap_controls",
      "stock",
      "facilities",
      "payroll",
      "employees",
      "income_statement",
      "balance_sheet",
      "cash_flow",
    ],
  ],
};
const productIcons = {
  salesforce: [Users, "#137ec1"],
  hubspot: [Users, "#d65332"],
  workday: [Users, "#2268bb"],
  tableau: [ChartColumn, "#2255ad"],
  power_bi: [ChartColumn, "#b17c03"],
  bi_olap: [ChartColumn, "#3450ae"],
  scm_suite: [Box, "#bd4927"],
  siemens_mes: [Settings, "#007976"],
  ai_invoice: [ClipboardCheck, "#6551ac"],
  knowledge: [BookMarked, "#2356a6"],
  collab: [Mail, "#993c89"],
};
function appearance(id) {
  if (apps[id]) return apps[id];
  const [icon, color] =
    productIcons[id] || (id.startsWith("service-") ? [Database, "#375984"] : [PanelsTopLeft, "#23669a"]);
  return [id, icon, color];
}
const shortcuts = ["excel", "stock", "purchasing", "hr", "mail", "files", "plant"];
const labels = {
  overview: "Overview",
  migration: "Migration",
  receivables: "Receivables",
  invoices: "Payables",
  sales_results: "Sales",
  customer_orders: "Dispatch log",
  round_results: "Invoice results",
};
function Tile({ id }) {
  const [, Icon, color] = appearance(id);
  return (
    <span aria-hidden="true" className={"wd-tile " + id} style={{ "--tile": color }}>
      <Icon strokeWidth={1.8} />
    </span>
  );
}

function Window({ id, title, active, hidden, focus, close, minimize, children }) {
  const [full, maximize] = useState(false);
  const [pos, move] = useState([0, 0]);
  const drag = useRef(null);
  useEffect(() => {
    const reset = () => move([0, 0]);
    window.addEventListener("resize", reset);
    return () => window.removeEventListener("resize", reset);
  }, []);
  return (
    <section
      aria-label={title}
      hidden={hidden}
      className={"wd-window" + (full ? " full" : "") + (active ? " active" : "")}
      style={{ "--accent": appearance(id)[2], "--wx": pos[0] + "px", "--wy": pos[1] + "px" }}
      onPointerDown={focus}
      onFocus={focus}
    >
      <div className="wd-title">
        <div
          onDoubleClick={() => maximize(!full)}
          onPointerDown={(e) => {
            if (full || window.innerWidth < 761) return;
            e.currentTarget.setPointerCapture(e.pointerId);
            drag.current = [e.clientX - pos[0], e.clientY - pos[1]];
          }}
          onPointerMove={(e) => {
            if (!drag.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return;
            const rect = e.currentTarget.closest(".wd-window").getBoundingClientRect();
            const clamp = (v, max) => Math.max(-max, Math.min(max, v));
            move([
              clamp(e.clientX - drag.current[0], (window.innerWidth - rect.width) / 2),
              clamp(e.clientY - drag.current[1], Math.max(0, (window.innerHeight - rect.height) / 2 - 52)),
            ]);
          }}
          onLostPointerCapture={() => {
            drag.current = null;
          }}
        >
          <Tile id={id} />
          {title}
        </div>
        <button aria-label="Minimize" onClick={minimize}>
          <Minus />
        </button>
        <button aria-label={full ? "Restore" : "Maximize"} onClick={() => maximize(!full)}>
          {full ? <Copy /> : <Square />}
        </button>
        <button aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      <div className="wd-content">{children}</div>
    </section>
  );
}

function OperatingReview({ report, period, open, data }) {
  const { renewals, schedule, measures } = report;
  const pct = (x) => (100 * x).toFixed(1) + "%";
  const cases = renewals.queue.filter((r) => r.resolved > 0);
  const status = (r) => r.blocked
    ? "Inactive · " + r.blocked
    : pct(r.active) + " trained and active · " + pct(r.redesign) + " redesign · " + pct(r.rights) + " decision rights";
  return (
    <div className="wd-scroll wd-review">
      <small>{periodLabel(period)} · Closed results</small>
      <h2>Operating review</h2>
      <p>Based on orders and delivery promises assessed in {periodLabel(period - 1)}. Customer responses are estimates.</p>
      <CustomerReview table={data.customer_value} period={period} show={(key, query) => open("files", key, query)} />
      <section>
        <h3>Customer retention</h3>
        <p>{status(renewals)}</p>
        <dl>
          <div><dt>Cases worked</dt><dd>{cases.length}</dd></div>
          <div><dt>Minutes used</dt><dd>{renewals.used} / {renewals.minutes}</dd></div>
          <div><dt>Churn</dt><dd>{pct(measures.churn)}</dd></div>
          <div><dt>Estimated NPS</dt><dd>{measures.nps.toFixed(1)}</dd></div>
        </dl>
        <p>Trained staff prioritize late or damaged shipments by {data.customer_value ? "expected customer contribution at risk" : "sales value at risk"}. They cannot resolve missing deliveries through follow-up.</p>
        <details>
          <summary>Review {renewals.queue.length} orders by priority</summary>
          {renewals.queue.map((r) => (
            <div key={r.order} className="wd-case">
              <span>{r.customer} · {r.status}<br />{r.order}</span>
              <span>{(r.exposed / 1000).toFixed(2)} units at risk<br />{(r.resolved / 1000).toFixed(2)} resolved</span>
            </div>
          ))}
        </details>
        <button onClick={() => open("files", "customer_orders")}>Customer orders ↗</button>
      </section>
      <section>
        <h3>Production scheduling</h3>
        <p>{status(schedule)}</p>
        <dl>
          <div><dt>Planned setups</dt><dd>{schedule.before} → {schedule.after}</dd></div>
          <div><dt>Hours freed</dt><dd>{(schedule.saved_minutes / 60).toFixed(1)}</dd></div>
          <div><dt>Material yield</dt><dd>{pct(measures.yield)}</dd></div>
          <div><dt>Cost per kWh</dt><dd>${measures.cost_kwh.toFixed(2)}</dd></div>
        </dl>
        <p>Grouping similar orders added {(100 * schedule.yield_gain).toFixed(2)} percentage points to planned yield. Estimated on-time delivery was {pct(measures.on_time)}.</p>
        <details><summary>Planning sequence from prior orders</summary><p>{schedule.sequence.join(" · ") || "No orders"}</p></details>
        <button onClick={() => open("files", "stock")}>Inventory movements ↗</button>
      </section>
    </div>
  );
}

function BusinessApp({
  modules,
  product,
  id,
  target,
  query,
  data,
  open,
  period,
  snapshot,
  live,
  instanceId,
  teamId,
  alerts,
}) {
  const [selected, choose] = useState(target);
  const { invoices } = live;
  const props = {
    apiClient,
    instanceId,
    teamId,
    invoices,
    totalRounds: live.totalRounds,
    initialSnapshot: snapshot,
  };
  if (id === "registers") return <Registers {...{ props, period, target }} />;
  if (product && invoices.implementations && product.kind !== "register")
    return <ScopedProduct {...{ product, props, period, open }} />;
  const ownerKey = id === "erp" ? invoices.register.owner : product?.key;
  const assigned = Object.entries(invoices.implementations?.books || {}).filter(([, b]) => b.owner === ownerKey);
  if (id === "systems")
    return (
      <div className="wd-scroll wd-mail">
        <h2>IT services</h2>
        <p>Company systems · {periodLabel(period)}</p>
        <HostAssignments plan={invoices.implementations} names={invoices.names} period={period} />
        {Object.entries(modules)
          .filter(([key]) => key.startsWith("service-"))
          .map(([key, m]) => (
            <button key={key} onClick={() => open(key)}>
              <Tile id={key} />
              <span>
                <strong>{m.name}</strong>
                {m.area}
              </span>
              <ChevronRight />
            </button>
          ))}
      </div>
    );
  if (id === "archive") {
    const cut = data.round_results.rows.findLast(
      (r) => r.migration_action === "switch" && r.migration_source === "erp",
    );
    return (
      <div className="wd-scroll co-history">
        <h2>Sage 300 · Historical records</h2>
        {cut ? (
          <CompanyRecords {...props} initialTable="invoices" frozenRound={cut.round_no - 1} />
        ) : (
          <p>No Sage handover on file.</p>
        )}
      </div>
    );
  }
  if (id === "processes")
    return <OperatingReview report={invoices.workspace.processes} data={data} period={period} open={open} />;
  if (id === "reports")
    return (
      <div className="wd-scroll company-page">
        <InvoiceOperations workspace initialFilter={target} live={live} instanceId={instanceId} teamId={teamId} />
      </div>
    );
  if (id === "mail")
    return (
      <div className="wd-scroll wd-mail">
        <h2>Company notices</h2>
        <p>Latest close · {periodLabel(period)}</p>
        {alerts.map(([sender, message, action]) => (
          <button key={sender} onClick={action}>
            <Tile id="mail" />
            <span>
              <strong>{sender}</strong>
              {message}
            </span>
            <ChevronRight />
          </button>
        ))}
      </div>
    );
  if (id === "files")
    return (
      <div className="wd-scroll co-history">
        <CompanyRecords {...props} initialTable={target} initialQuery={query} />
      </div>
    );
  const comparing = id === "erp" && invoices.register.owner === "erp" && invoices.register.migration?.shadow;
  const sections = product
    ? ["overview", ...product.tables]
    : comparing || id === "comparison"
      ? ["migration"]
      : apps[id][3];
  const list = sections.filter((key) =>
    key === "overview" || key === "migration"
      ? !!invoices.register.migration
      : key === "receivables"
        ? data.sales_invoices && data.collections && data.sales_results?.rows.length
        : data[key],
  );
  const tab = list.includes(selected) ? selected : list[0];
  const latest = invoices.periods.at(-1);
  return (
    <div className="wd-business">
      <nav aria-label="Application sections">
        {assigned.map(([k, b]) => (
          <button key={k} onClick={() => open("registers", "book:" + k)}>
            Active · {b.title} ↗
          </button>
        ))}
        {list.map((key) => (
          <button key={key} aria-current={tab === key ? "page" : undefined} onClick={() => choose(key)}>
            {labels[key] || data[key].label}
          </button>
        ))}
        <button onClick={() => open("files")}>
          <FolderOpen size={16} /> All records
        </button>
      </nav>
      <div className="wd-scroll">
        {id === "erp" && (
          <div className="wd-sync">
            <Database size={16} /> {comparing ? "Parallel run" : "Active register"} ·{" "}
            {latest?.sales?.connected ? "Dispatch connected" : "Separate dispatch log"}
            <button onClick={() => choose("migration")}>Transfer history ↗</button>
          </div>
        )}
        {tab === "overview" ? (
          <Portfolio plan={invoices.implementations} systemNames={invoices.names} {...{ product, data, period, open, choose }} />
        ) : tab === "migration" ? (
          <Migration {...{ data, invoices, open }} />
        ) : tab === "receivables" ? (
          <Receivables
            {...{ data, open, period }}
            initial={query}
            summary={data.sales_results.rows.at(-1)}
            integrated={id === "erp" && latest?.sales?.connected}
          />
        ) : tab ? (
          <div className="co-history">
            <h2>{data[tab].label}</h2>
            <CompanyRecords key={tab} {...props} initialTable={tab} spreadsheet={id === "excel"} focus />
          </div>
        ) : (
          <p>
            No records available yet. <button onClick={() => open("files")}>Browse company files</button>
          </p>
        )}
      </div>
    </div>
  );
}

export default function Workspace({ company, live, instanceId, teamId }) {
  const { invoices, round } = live;
  const { register, periods } = invoices;
  const period = periods.at(-1)?.period ?? 0;
  const [snapshot, setSnapshot] = useState(null);
  const [failed, fail] = useState(false);
  const [attempt, retry] = useState(0);
  const [windows, setWindows] = useState([]);
  const [menu, toggle] = useState(false);
  const [term, search] = useState("");
  const serial = useRef(0);
  const current = windows.filter((w) => !w.hidden).at(-1)?.id;
  const initials = company
    .split(/\s+/)
    .slice(0, 2)
    .map((s) => s[0])
    .join("")
    .toUpperCase();
  const erp = register.owner !== "erp";
  const accounting = erp ? "erp" : "finance";
  const erpKey = erp ? register.owner : register.migration?.shadow?.target;
  const modules = Object.fromEntries(
    (invoices.portfolio || [])
      .filter(
        (m) =>
          (invoices.implementations &&
            m.kind === "register" &&
            m.key !== erpKey &&
            m.key !== register.migration?.shadow?.target) ||
          m.kind !== "register" ||
          ![
            register.owner,
            register.migration?.shadow?.target,
            register.migration?.reserve?.owner,
            ...(register.migration?.retired || []),
          ].includes(m.key),
      )
      .map((m) => (m.kind === "register" ? { ...m, area: "ERP planning", tables: ["sales_results", "stock"] } : m))
      .map((m) => [
        m.kind === "infrastructure" && !["knowledge", "collab"].includes(m.key) ? "service-" + m.key : m.key,
        m,
      ]),
  );
  const services = Object.keys(modules).filter((id) => id.startsWith("service-"));
  const applications = Object.keys(modules).filter((id) => !services.includes(id));
  const comparison = erp && register.migration?.shadow?.target;
  const names = {
    ...Object.fromEntries(Object.entries(modules).map(([id, m]) => [id, m.name])),
    comparison: invoices.names?.[comparison] || "Parallel run",
    erp: erpKey === "kingdee" ? "Kingdee ERP" : invoices.names?.[erpKey] || "ERP",
    finance: "Sage 300",
  };
  const name = (id) => names[id] || apps[id][0];
  const data = Object.fromEntries((snapshot?.tables || []).map((t) => [t.key, t]));
  const desktop = [
    accounting,
    ...(invoices.implementations ? ["registers"] : []),
    ...applications,
    ...(services.length || Object.values(invoices.implementations?.hosting?.hosts || {}).some((t) => t <= period) ? ["systems"] : []),
    ...(comparison ? ["comparison"] : []),
    ...(invoices.workspace?.processes ? ["processes"] : []),
    ...shortcuts,
    ...(!erp && erpKey ? ["erp"] : []),
    ...(erp &&
    data.round_results?.rows.some((r) => r.migration_source === "erp" && r.migration_action === "switch")
      ? ["archive"]
      : []),
  ];
  const dock = [...new Set(["files", "mail", accounting, "excel", "reports", ...windows.map((w) => w.id)])];
  const summary = periods.at(-1)?.sales;
  useEffect(() => {
    const controller = new AbortController();
    fail(false);
    apiClient
      .get("/instances/" + instanceId + "/transformation/company-history", {
        signal: controller.signal,
        params: { team_id: teamId, through_round: period },
      })
      .then(({ data }) => {
        if (!Array.isArray(data.tables) || data.through_round !== period) throw Error();
        if (!controller.signal.aborted) setSnapshot(data);
      })
      .catch(() => {
        if (!controller.signal.aborted) fail(true);
      });
    return () => controller.abort();
  }, [instanceId, teamId, period, attempt]);
  function dismiss() {
    toggle(false);
    search("");
  }
  function open(id, target, query = "") {
    dismiss();
    const token = ++serial.current;
    setWindows((old) => {
      const existing = old.find((w) => w.id === id);
      const next = existing && !target ? { ...existing, hidden: false } : { id, target, query, token };
      return [...old.filter((w) => w.id !== id), next];
    });
  }
  const minimize = (id) => setWindows((old) => old.map((w) => (w.id === id ? { ...w, hidden: true } : w)));
  const close = (id) => setWindows((old) => old.filter((w) => w.id !== id));
  const notices = [];
  if (summary?.overdue_cents)
    notices.push([
      "Finance team",
      "Review overdue accounts · " + cash(summary.overdue_cents),
      () => open(accounting, "receivables", "Overdue"),
    ]);
  if (summary?.open_milli)
    notices.push([
      "Dispatch",
      "Open customer orders · " + summary.open_milli / 1000 + " units",
      () => open("files", "sales_results"),
    ]);
  if (periods.at(-1)?.workforce?.backlog_count)
    notices.push([
      "Accounts payable",
      periods.at(-1).workforce.backlog_count + " invoices awaiting verification",
      () => open("reports", "Queued at close"),
    ]);
  const recent = periods.at(-1)?.rows || [];
  const interruptions = recent.filter((row) => row.interruption).length;
  const agent = recent.filter((row) => row.actor === "AI");
  if (interruptions)
    notices.push([
      "IT support",
      interruptions + " invoices affected by receipt interruptions",
      () => open("reports", "Interruptions"),
    ]);
  if (agent.length)
    notices.push([
      "Invoice automation",
      agent.length +
        " AI reviews · " +
        agent.filter((row) => row.cleared && row.issue).length +
        " incorrect approvals",
      () => open("reports", "AI"),
    ]);
  if (data.staffing?.rows.at(-1)?.vacancies)
    notices.push([
      "Human resources",
      data.staffing.rows.at(-1).vacancies + " vacant positions at close",
      () => open("hr", "staffing"),
    ]);
  if (!notices.length) notices.push(["Company records", "Review the latest company records", () => open("files")]);
  const appList = [...desktop, ...services, "reports"];
  const matches = (text) => text.toLowerCase().includes(term.trim().toLowerCase());
  const showApps = appList.filter((id) => matches(name(id)));
  const showFiles = term.trim() ? Object.values(data).filter((t) => matches(t.label + " " + t.key)) : [];
  return (
    <main
      className="wd"
      aria-label="Workspace"
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          if (menu) dismiss();
          else if (current) minimize(current);
        }
      }}
    >
      <div className="wd-facade" aria-hidden="true">
        <span>
          <Zap fill="currentColor" />
          {company}
        </span>
      </div>
      <div className="wd-top">
        <strong>
          <Zap fill="currentColor" />
          {company}
        </strong>
        <span>Workspace</span>
        <button onClick={() => toggle(!menu)} aria-label="Search apps and files">
          <Search size={17} />
          <span>Search apps and files</span>
        </button>
        <span>
          Round {round} · Q{((round - 1) % 4) + 1} {2026 + Math.floor((round - 1) / 4)}
        </span>
        <button aria-label="Notifications" onClick={() => open("mail")}>
          <Bell size={19} />
        </button>
        <b>{initials}</b>
      </div>
      <div
        className="wd-home"
        onPointerDown={() => {
          if (menu) dismiss();
        }}
      >
        <div className={"wd-apps" + (desktop.length > 10 ? " expanded" : "")}>
          {desktop.map((id) => (
            <button key={id} onClick={() => open(id)}>
              <Tile id={id} />
              {name(id)}
            </button>
          ))}
        </div>
        <div className="wd-widgets">
          {summary && (
            <section>
              <div className="wd-between">
                <strong>Finance</strong>
                {periodLabel(period)}
              </div>
              Receivables<b>{compact(summary.closing_cents)}</b>
              <div className="wd-bar">
                <i
                  style={{
                    width:
                      (summary.closing_cents ? (100 * summary.overdue_cents) / summary.closing_cents : 0) + "%",
                  }}
                />
              </div>
              <small>● {compact(summary.overdue_cents)} overdue</small>
              <hr />
              Payables<b>{compact(periods.at(-1).credit.closing)}</b>
              <button onClick={() => open(accounting, "receivables")}>
                Open {name(accounting)} <ArrowUpRight size={17} />
              </button>
            </section>
          )}
          <button className="wd-alert" onClick={notices[0][2]}>
            <Tile id="mail" />
            <span>
              <strong>{notices[0][0]}</strong>
              {notices[0][1].split(" · ")[0]}
            </span>
            <ChevronRight />
          </button>
        </div>
      </div>
      {windows.map((w) => (
        <Window
          key={w.id}
          {...w}
          active={w.id === current}
          title={name(w.id) + "   /   " + company}
          focus={() => {
            if (current !== w.id) open(w.id);
          }}
          close={() => close(w.id)}
          minimize={() => minimize(w.id)}
        >
          {snapshot || ["mail", "reports", "processes"].includes(w.id) ? (
            <BusinessApp
              modules={modules}
              product={modules[w.id]}
              key={w.token}
              {...w}
              {...{ data, open, period, snapshot, live, instanceId, teamId }}
              alerts={notices}
            />
          ) : (
            <div className="wd-scroll" role="status">
              {failed ? (
                <button onClick={() => retry(attempt + 1)}>Records unavailable. Try again</button>
              ) : (
                "Opening company records…"
              )}
            </div>
          )}
        </Window>
      ))}
      <div className="wd-bottom">
        <Link to="/">
          <ArrowLeft size={18} /> MIS-Sim
        </Link>
        <nav aria-label="Taskbar">
          <button aria-label="Launcher" onClick={() => toggle(!menu)}>
            <Grid3X3 />
          </button>
          {dock.map((id) => (
            <button
              key={id}
              aria-label={name(id)}
              title={name(id)}
              className={windows.some((w) => w.id === id) ? "running" : ""}
              aria-pressed={current === id}
              onClick={() => (current === id ? minimize(id) : open(id))}
            >
              <Tile id={id} />
            </button>
          ))}
        </nav>
        <Link to="/operations">
          Operations <ArrowUpRight size={16} />
        </Link>
      </div>
      {menu && (
        <>
          <button className="wd-shade" aria-label="Dismiss launcher" onClick={dismiss} />
          <div className="wd-menu">
            <input
              autoFocus
              type="search"
              aria-label="Find apps or tables"
              placeholder="Search apps and files"
              value={term}
              onChange={(e) => search(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  if (showApps.length) open(showApps[0]);
                  else if (showFiles.length) open("files", showFiles[0].key);
                }
              }}
            />
            {showApps.map((id) => (
              <button key={id} onClick={() => open(id)}>
                <Tile id={id} />
                {name(id)}
              </button>
            ))}
            {showFiles.map((t) => (
              <button key={t.key} onClick={() => open("files", t.key)}>
                <FileText />
                {t.label}
              </button>
            ))}
            {!showApps.length && !showFiles.length && <p>No matching apps or files</p>}
          </div>
        </>
      )}
    </main>
  );
}
