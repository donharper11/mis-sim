/* eslint-disable react/prop-types */
import { useNavigate } from "react-router-dom";
import { clearAccessToken } from "../api/client.js";
import "./DesignShell.css";

function NavIcon({ children }) {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {children}
    </svg>
  );
}

const ICONS = {
  dashboard: (
    <>
      <rect x="3" y="3" width="7" height="9" rx="1" />
      <rect x="14" y="3" width="7" height="5" rx="1" />
      <rect x="14" y="12" width="7" height="9" rx="1" />
      <rect x="3" y="16" width="7" height="5" rx="1" />
    </>
  ),
  infrastructure: (
    <>
      <polygon points="12 2 22 7 12 12 2 7 12 2" />
      <polyline points="2 12 12 17 22 12" />
      <polyline points="2 17 12 22 22 17" />
    </>
  ),
  map: (
    <>
      <circle cx="18" cy="5" r="3" />
      <circle cx="6" cy="12" r="3" />
      <circle cx="18" cy="19" r="3" />
      <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
      <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
    </>
  ),
  debrief: (
    <>
      <path d="M9 11l3 3L22 4" />
      <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
    </>
  ),
  inbox: (
    <>
      <rect x="2" y="4" width="20" height="16" rx="2" />
      <path d="M22 7l-10 6L2 7" />
    </>
  ),
  research: (
    <>
      <path d="M3 21h18" />
      <path d="M5 21V7l7-4 7 4v14" />
      <path d="M9 21v-6h6v6" />
      <path d="M9 10h.01M15 10h.01" />
    </>
  ),
  strategy: (
    <>
      <circle cx="12" cy="12" r="10" />
      <circle cx="12" cy="12" r="6" />
      <circle cx="12" cy="12" r="2" />
    </>
  ),
  decisions: (
    <>
      <line x1="4" y1="21" x2="4" y2="14" />
      <line x1="4" y1="10" x2="4" y2="3" />
      <line x1="12" y1="21" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12" y2="3" />
      <line x1="20" y1="21" x2="20" y2="16" />
      <line x1="20" y1="12" x2="20" y2="3" />
      <line x1="1" y1="14" x2="7" y2="14" />
      <line x1="9" y1="8" x2="15" y2="8" />
      <line x1="17" y1="16" x2="23" y2="16" />
    </>
  ),
  market: (
    <>
      <path d="M3 9l1.5-5h15L21 9" />
      <path d="M4 9v11h16V9" />
      <path d="M9 20v-6h6v6" />
    </>
  ),
  data: (
    <>
      <ellipse cx="12" cy="5" rx="9" ry="3" />
      <path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5" />
      <path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3" />
    </>
  ),
  coach: (
    <>
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
      <path d="M8 9h8" />
      <path d="M8 13h5" />
    </>
  ),
};

const NAV_PATHS = {
  dashboard: "/",
  map: "/map",
  debrief: "/debrief",
  inbox: "/inbox",
  research: "/research",
  strategy: "/strategy",
  scorecard: "/scorecard",
  infrastructure: "/infrastructure",
  lab: "/lab",
  applications: "/applications",
  training: "/training",
  rollout: "/rollout",
  powerhouse: "/powerhouse",
  market: "/market",
  data: "/data",
  coach: "/coach",
};

export const DESIGN_VIEW_PATHS = {
  dashboard: "/",
  inbox: "/inbox",
  research: "/research",
  strategy: "/strategy",
  scorecard: "/scorecard",
  infrastructure: "/infrastructure",
  lab: "/lab",
  applications: "/applications",
  training: "/training",
  rollout: "/rollout",
  powerhouse: "/powerhouse",
  market: "/market",
  data: "/data",
  map: "/map",
  debrief: "/debrief",
  coach: "/coach",
};

function SideLink({ item, activePath, onNavigate }) {
  const active = activePath === item.path;
  const className = `nav${item.sub ? " sub" : ""}${active ? " on" : ""}${item.old ? " old" : ""}`;
  return (
    <a
      className={className}
      href={item.path}
      aria-current={active ? "page" : undefined}
      onClick={(event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
        event.preventDefault();
        onNavigate(item.path);
      }}
    >
      {item.icon ? <NavIcon>{ICONS[item.icon]}</NavIcon> : null}
      {item.label}
      {item.badge ? <span className="badge" aria-label={`${item.badge} open Inbox requests`}>{item.badge}</span> : null}
    </a>
  );
}

export function DesignSidebar({ transformation, activePath, onSignOut }) {
  const navigate = useNavigate();
  const go = (path) => navigate(path);
  const signOut = () => {
    if (onSignOut) {
      onSignOut();
      return;
    }
    clearAccessToken();
    navigate("/login", { replace: true });
  };
  const links = {
    dashboard: { label: "Dashboard", path: NAV_PATHS.dashboard, icon: "dashboard" },
    map: { label: "Enterprise map", path: NAV_PATHS.map, icon: "map" },
    inbox: { label: transformation?.inbox?.requests_hidden ? "Ethics & challenges" : "Inbox", path: NAV_PATHS.inbox, icon: "inbox" },
    research: { label: "Business Units", path: NAV_PATHS.research, icon: "research" },
    coach: { label: transformation?.inbox?.requests_hidden ? "AI coach" : "AI coach & interviews", path: NAV_PATHS.coach, icon: "coach" },
    strategy: { label: "Strategy", path: NAV_PATHS.strategy, sub: true },
    data: { label: "Data quality & governance", path: NAV_PATHS.data, sub: true },
    infrastructure: { label: "IT infrastructure", path: NAV_PATHS.infrastructure, sub: true },
    lab: { label: "IT Lab", path: NAV_PATHS.lab, sub: true },
    applications: { label: "Applications", path: NAV_PATHS.applications, sub: true },
    training: { label: "Training", path: NAV_PATHS.training, sub: true },
    rollout: { label: "Rollout", path: NAV_PATHS.rollout, sub: true },
    powerhouse: { label: "IT Powerhouse", path: NAV_PATHS.powerhouse, sub: true },
    market: { label: "Marketplace", path: NAV_PATHS.market, icon: "market" },
  };
  const company = !!transformation?.competition?.payables;
  const decisions = [
    links.strategy,
    ...(transformation?.competition?.enabled ? [{ label: "Balanced scorecard", path: NAV_PATHS.scorecard, sub: true }] : []),
    links.infrastructure,
    links.applications,
    ...(company ? [{ label: "Operations", path: "/operations", sub: true }] : []),
    links.data,
    links.training,
    links.rollout,
    ...(transformation?.programs ? [links.powerhouse] : []),
    ...(transformation?.lab ? [links.lab] : []),
  ];
  return (
    <nav aria-label="Simulation screens" className="side">
      <div className="brand">
        <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
          <rect width="32" height="32" rx="4" fill="#0C66E4" />
          <rect x="7" y="17" width="4" height="8" rx="1" fill="#fff" />
          <rect x="14" y="12" width="4" height="13" rx="1" fill="#fff" />
          <rect x="21" y="7" width="4" height="18" rx="1" fill="#fff" />
          <path d="M7 12l7-5 4 3 7-5" fill="none" stroke="#85B8FF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <div><div className="brand-name">MIS-BNBU</div><div className="brand-sub">MIS simulation</div></div>
      </div>
      <SideLink item={links.dashboard} activePath={activePath} onNavigate={go} />
      <SideLink item={links.map} activePath={activePath} onNavigate={go} />
      <SideLink item={links.coach} activePath={activePath} onNavigate={go} />
      <details open>
        <summary className="nav">
          <NavIcon>{ICONS.decisions}</NavIcon>
          Decisions
          <svg className="chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><polyline points="9 18 15 12 9 6" /></svg>
        </summary>
        {decisions.map((item) => <SideLink key={item.path} item={item} activePath={activePath} onNavigate={go} />)}
      </details>
      {company && <SideLink item={{ label: "Workspace", path: "/workspace", icon: "data" }} activePath={activePath} onNavigate={go} />}
      {transformation?.inbox ? <SideLink item={links.inbox} activePath={activePath} onNavigate={go} /> : null}
      <SideLink item={links.market} activePath={activePath} onNavigate={go} />
      <SideLink item={links.research} activePath={activePath} onNavigate={go} />
      <button type="button" className="nav dc-signout" onClick={signOut}>Sign out</button>
    </nav>
  );
}

export function DesignPageHeader({ icon, title, subtitle, children }) {
  return (
    <header className="design-page-head">
      <div className="design-page-head__row">
        <span className="design-page-head__icon"><NavIcon>{ICONS[icon]}</NavIcon></span>
        <h1 className="design-page-head__title">{title}</h1>
      </div>
      {subtitle ? <p className="design-page-head__desc">{subtitle}</p> : null}
      {children}
    </header>
  );
}

export default function DesignShell({ transformation, activePath, instance, schedule, dashboard, onSignOut, children }) {
  const team = dashboard?.teams?.find((item) => item.id === dashboard?.selected_team_id) || dashboard?.teams?.[0];
  const round = instance ? Math.max(instance.current_round, 1) : null;
  const totalRounds = instance?.total_rounds || null;
  const caseLabel = transformation?.baseline?.industry || "Quellis Energy Systems";
  const teamLine = team?.name ? (team.strategy_label ? `${team.name} · ${team.strategy_label}` : team.name) : "";
  const budgetText = transformation?.budget?.after_decisions_text || transformation?.budget?.available_text || "—";
  const lockText = instance?.status === "completed" ? "Completed" : instance?.status === "paused" ? "Paused"
    : schedule?.decisions_locked || team?.status === "locked" ? "Locked" : "Open";
  return (
    <div className="design-shell">
      <DesignSidebar transformation={transformation} activePath={activePath} onSignOut={onSignOut} />
      <div className="product-shell__workspace design-shell__workspace">
        <header className="product-shell__topbar design-shell__topbar">
          <span className="design-shell__case">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M3 21h18" /><path d="M5 21V8l6-4v17" /><path d="M11 21V10l8 4v7" /><path d="M8 11v.01M8 15v.01M15 16v.01" />
            </svg>
            {caseLabel}
          </span>
          {teamLine ? <span className="design-shell__team">{teamLine}</span> : null}
          <span className="design-shell__topbar-spacer" />
          <span className="design-shell__topbar-item" title="IT budget remaining this round after saved choices">IT budget <strong>{budgetText}</strong></span>
          <span className="design-shell__topbar-item">Decisions lock <strong>{lockText}</strong></span>
          {round && totalRounds ? (
            <span className="design-shell__round-chip" aria-label={`Round ${round} of ${totalRounds}`}>Round {round} of {totalRounds}</span>
          ) : null}
        </header>
        <main className="product-shell__content design-shell__content">{children}</main>
      </div>
    </div>
  );
}
