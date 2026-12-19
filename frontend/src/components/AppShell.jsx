/* eslint-disable react/prop-types */
import { NavLink, useNavigate } from "react-router-dom";
import { Layers, LayoutDashboard, Compass, Server, AppWindow, Rocket, Zap, ClipboardCheck, BarChart3, Settings, Radio, Eye, GraduationCap, Database, Footprints, BookOpen, Library, Store, LogOut, Network, Inbox as InboxIcon, FlaskConical } from "lucide-react";
import { clearAccessToken } from "../api/client.js";

const resultItems = ["Dashboard", "Challenges", "Debrief"];

const phases = [
  { num: 1, label: "Strategy", to: "/strategy" },
  { num: 2, label: "IT Infrastructure", to: "/infrastructure" },
  { num: 3, label: "Applications", to: "/applications" },
  { num: 4, label: "Rollout & Adoption", to: "/rollout" },
  { num: 5, label: "Review & Budget", to: "/review" },
];

function resultPath(item) {
  if (item === "Dashboard") return "/";
  if (item === "Challenges") return "/challenges";
  if (item === "Review & Budget") return "/review";
  if (item === "Debrief") return "/debrief";
  return undefined;
}

const resultIcons = {
  Dashboard: LayoutDashboard,
  Challenges: Zap,
  "Review & Budget": BarChart3,
  Debrief: ClipboardCheck,
};

function NavItem({ label, active, to, icon: Icon }) {
  const className = `app-shell__nav-item product-shell__nav-item${active ? " product-shell__nav-item--active" : ""}`;
  const content = <>{Icon && <Icon size={16} />}{label}</>;
  return to ? <NavLink className={className} to={to} end={to === "/"}>{content}</NavLink> : <span className={className}>{content}</span>;
}

const phaseIcons = {
  1: Compass,
  2: Server,
  3: AppWindow,
  4: Rocket,
  5: BarChart3,
};

function PhaseItem({ num, label, to, active, icon }) {
  const Icon = icon || phaseIcons[num];
  return (
    <NavLink className={`product-shell__phase${active ? " product-shell__phase--active" : ""}`} to={to}>
      {Icon ? <Icon size={16} /> : <span className="product-shell__phase-num">{num}</span>}
      <span>{label}</span>
    </NavLink>
  );
}

function formatMoney(value) {
  return typeof value === "number" && Number.isFinite(value) ? `$${value.toLocaleString()}` : "—";
}

export default function AppShell({ me, instance, schedule, dashboard, transformation, activePath = "/", pageTitle = "Dashboard", pageIcon: PageIcon, children }) {
  const navigate = useNavigate();
  const staff = me?.role === "instructor" || me?.role === "admin";
  const model = Boolean(transformation?.enabled);
  const decisionPhases = model ? [{ num: 1, label: "Marketplace", to: "/market", icon: Store }] : phases;
  const shownResults = model ? ["Dashboard", "Debrief"] : resultItems;
  const round = instance ? Math.max(instance.current_round, 1) : null;
  const totalRounds = instance?.total_rounds || null;
  const team = dashboard?.teams?.find((item) => item.id === dashboard.selected_team_id) || dashboard?.teams?.[0];
  return (
    <div className="product-shell">
      <aside className="product-shell__sidebar">
        <div className="product-shell__brand"><span className="product-shell__brand-mark" aria-hidden="true"><Layers size={14} /></span>MIS Simulation</div>
        {me?.name && <div className="product-shell__user">{me.name}</div>}
        <nav aria-label="Main navigation">
          {staff && <div className="product-shell__nav-group product-shell__nav-group--staff">
            <NavItem label="Instructor setup" to="/instructor/setup" icon={Settings} active={activePath === "/instructor/setup"} />
            <NavItem label="Round control" to="/instructor/round-control" icon={Radio} active={activePath === "/instructor/round-control"} />
            <NavItem label="Monitoring" to="/instructor/monitoring" icon={Eye} active={activePath === "/instructor/monitoring"} />
            <NavItem label="Grading" to="/instructor/grading" icon={GraduationCap} active={activePath === "/instructor/grading"} />
            {me?.role === "admin" && <NavItem label="Registry" to="/instructor/registry" icon={Database} active={activePath === "/instructor/registry"} />}
          </div>}
          {!staff && <>
          <div className="product-shell__nav-label">Results</div>
          <div className="product-shell__nav-group">
            {shownResults.map((item) => <NavItem key={item} label={item} to={resultPath(item)} icon={resultIcons[item]} active={(item === "Dashboard" && activePath === "/") || (item === "Challenges" && activePath === "/challenges") || (item === "Review & Budget" && activePath === "/review") || (item === "Debrief" && activePath === "/debrief")} />)}
            {model && <NavItem label="Enterprise map" to="/map" icon={Network} active={activePath === "/map"} />}
            {transformation?.inbox && <NavItem label={`Inbox${transformation.inbox.open_count ? ` (${transformation.inbox.open_count})` : ""}`} to="/inbox" icon={InboxIcon} active={activePath === "/inbox"} />}
            {transformation?.programs && <NavItem label="IT Powerhouse" to="/powerhouse" icon={Zap} active={activePath === "/powerhouse"} />}
            {transformation?.lab && <NavItem label="IT Lab" to="/lab" icon={FlaskConical} active={activePath === "/lab"} />}
          </div>
          <div className="product-shell__nav-label">Learn</div>
          <div className="product-shell__nav-group">
            <NavItem label="Research" to="/research" icon={Footprints} active={activePath === "/research"} />
            <NavItem label="Lesson" to="/lesson" icon={BookOpen} active={activePath === "/lesson"} />
            <NavItem label="Data" to="/data" icon={Library} active={activePath === "/data"} />
          </div>
          <div className="product-shell__nav-label">Your Decisions</div>
          <div className="product-shell__nav-group">
            {decisionPhases.map((phase) => <PhaseItem key={phase.label} num={phase.num} label={phase.label} to={phase.to} icon={phase.icon} active={activePath === phase.to} />)}
          </div>
          </>}
        </nav>
        <button type="button" className="product-shell__nav-item product-shell__signout" onClick={() => { clearAccessToken(); navigate("/login", { replace: true }); }}>
          <LogOut size={16} />
          Sign out
        </button>
      </aside>
      <div className="product-shell__workspace">
        <header className="product-shell__topbar">
          <h1>{PageIcon && <PageIcon size={26} />} {pageTitle}</h1>
          {instance && <div className="product-shell__topbar-meta">
            {model ? <span className="product-shell__topbar-stat"><span>Model budget</span><strong>{transformation.budget?.available_text || "—"}</strong></span> : team && <span className="product-shell__topbar-stat"><span>Capital</span><strong>{formatMoney(team.capital_remaining)}</strong></span>}
            <span className="product-shell__topbar-stat"><span>Status</span><strong>{instance?.status === "completed" ? "Completed" : instance?.status === "paused" ? "Paused" : schedule?.decisions_locked || team?.status === "locked" ? "Locked" : "Open"}</strong></span>
            <div className="product-shell__round" aria-label={round ? `Round ${round} of ${totalRounds}` : "Round unavailable"}>
              <span className="product-shell__round-label">Round</span>
              <strong>{round ? `${round} of ${totalRounds}` : "—"}</strong>
            </div>
            {team?.name && <span className="product-shell__topbar-team">{team.name}</span>}
          </div>}
        </header>
        <main className="product-shell__content">{children}</main>
      </div>
    </div>
  );
}
