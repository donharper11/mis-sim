/* eslint-disable react/prop-types */
import { lazy, Suspense, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient, clearAccessToken } from "../api/client.js";
import { LayoutDashboard, Compass, Server, AppWindow, Rocket, ClipboardCheck, BarChart3, Zap, Footprints, BookOpen, Library, Store, Network } from "lucide-react";
import AppShell from "../components/AppShell.jsx";
import DesignShell from "../components/DesignShell.jsx";
import ErrorBoundary from "../components/ErrorBoundary.jsx";
import { errorMessage } from "../api/errors.js";
import Dashboard from "./Dashboard.jsx";
const Rollout = lazy(() => import("./Rollout.jsx"));
const Review = lazy(() => import("./Review.jsx"));
const Debrief = lazy(() => import("./Debrief.jsx"));
const Controls = lazy(() => import("./Controls.jsx"));
const StrategyPage = lazy(() => import("./StrategyPage.jsx"));
const InfrastructurePage = lazy(() => import("./InfrastructurePage.jsx"));
const ApplicationsPage = lazy(() => import("./ApplicationsPage.jsx"));
const ResearchPage = lazy(() => import("./ResearchPage.jsx"));
const LessonPage = lazy(() => import("./LessonPage.jsx"));
const MarketPage = lazy(() => import("./MarketPage.jsx"));
const CoachPage = lazy(() => import("./Coach.jsx"));
const EnterpriseMap = lazy(() => import("./EnterpriseMap.jsx"));
const CompanyPage = lazy(() => import("../design/CompanyPage.jsx"));
const DesignScreen = lazy(() => import("../design/DesignScreen.jsx"));
const DESIGN_VIEWS = new Set(["dashboard", "inbox", "research", "scorecard", "strategy", "infrastructure", "lab", "applications", "training", "rollout", "powerhouse", "market", "data"]);

const viewTitles = {
  dashboard: "Dashboard",
  strategy: "Strategy",
  infrastructure: "IT Infrastructure",
  applications: "Applications",
  map: "Enterprise map",
  rollout: "Rollout & Adoption",
  review: "Review & Budget",
  debrief: "Debrief",
  challenges: "Challenges",
  research: "Business Units",
  lesson: "Lesson",
  data: "Data quality & governance",
  market: "Marketplace",
  coach: "Coach & interviews",
};

const viewIcons = {
  dashboard: LayoutDashboard,
  strategy: Compass,
  infrastructure: Server,
  applications: AppWindow,
  map: Network,
  rollout: Rocket,
  review: BarChart3,
  debrief: ClipboardCheck,
  challenges: Zap,
  research: Footprints,
  lesson: BookOpen,
  data: Library,
  market: Store,
  coach: BookOpen,
};

// Data each page needs on top of the shared context. Requests run in parallel.
const pageRequests = {
  infrastructure: { platform: "/platform", controls: "/controls", hostPlatforms: "/host-platforms" },
  applications: { components: "/components", hostPlatforms: "/host-platforms" },
  rollout: { rollout: "/rollout", controls: "/controls", hostPlatforms: "/host-platforms", platform: "/platform" },
  review: { review: "/review", controls: "/controls" },
  strategy: { controls: "/controls" },
  challenges: { controls: "/controls" },
  debrief: { debrief: "/debrief" },
  research: { learning: "/learning" },
};

// Shared context (who you are, instance, schedule, dashboard) survives page
// changes, so the sidebar and top bar render at once and only the page's own
// data is awaited. It is refreshed in the background on every navigation.
let contextCache = null;

function currentToken() {
  return window.sessionStorage.getItem("mis_sim.access_token");
}

async function loadContext() {
  const me = (await apiClient.get("/auth/me")).data;
  if (!me.instance_id) return { me, instance: null, schedule: null, dashboard: null, transformation: { enabled: false } };
  const root = `/instances/${me.instance_id}`;
  const [instance, schedule, dashboard, transformation] = await Promise.all([
    apiClient.get(root).then((r) => r.data),
    apiClient.get(`${root}/schedule`).then((r) => r.data),
    apiClient.get(`${root}/dashboard`).then((r) => r.data),
    apiClient.get(`${root}/transformation`).then((r) => r.data).catch(() => ({ enabled: false })),
  ]);
  return { me, instance, schedule, dashboard, transformation };
}

async function loadPage(view, instanceId) {
  const requests = pageRequests[view];
  if (!requests || !instanceId) return {};
  const entries = await Promise.all(Object.entries(requests).map(async ([key, path]) => {
    if (key === "hostPlatforms") {
      // Optional panel: an unavailable host list must not block the page.
      const response = await apiClient.get(`/instances/${instanceId}${path}`).catch(() => null);
      return [key, response?.data?.platforms || []];
    }
    if (key === "learning") {
      // Saved walk progress is optional: without it the walk starts fresh.
      const response = await apiClient.get(`/instances/${instanceId}${path}`).catch(() => null);
      return [key, response?.data || { items: {} }];
    }
    return [key, (await apiClient.get(`/instances/${instanceId}${path}`)).data];
  }));
  return Object.fromEntries(entries);
}

export default function Shell({ view = "dashboard" }) {
  const navigate = useNavigate();
  const cached = contextCache?.token === currentToken() ? contextCache.value : null;
  const [context, setContext] = useState(cached);
  const [page, setPage] = useState({ view: null, status: "loading", data: {}, error: "" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!context) return;
    if (view === "scorecard" && !context.transformation?.competition?.enabled) {
      navigate("/", { replace: true });
      return;
    }
    if (!context.transformation?.enabled) {
      if (["inbox", "lab", "training", "powerhouse"].includes(view)) navigate("/", { replace: true });
      return;
    }
    // The 10-round preview uses the designed screens. Lesson, review, and challenges are the old pages.
    if (["lesson", "review", "challenges"].includes(view)) navigate("/", { replace: true });
  }, [context, navigate, view]);

  useEffect(() => {
    let active = true;
    const token = currentToken();
    setPage({ view, status: "loading", data: {}, error: "" });
    function fail(requestError, fallback) {
      if (!active) return;
      const status = requestError.response?.status;
      if (status === 401 || (status === 403 && !contextCache)) {
        contextCache = null;
        clearAccessToken();
        navigate("/login", { replace: true });
        return;
      }
      setPage({ view, status: "error", data: {}, error: errorMessage(requestError, fallback) });
    }
    async function load() {
      const known = contextCache?.token === token ? contextCache.value : null;
      const contextPromise = loadContext();
      // With a cached instance, page data starts at once alongside the context refresh.
      const pagePromise = known?.me?.instance_id
        ? loadPage(view, known.me.instance_id)
        : contextPromise.then((fresh) => loadPage(view, fresh.me.instance_id));
      // Observe a failure now; it is reported below once the context settles.
      pagePromise.catch(() => {});
      try {
        const fresh = await contextPromise;
        if (fresh.me?.role === "instructor" || fresh.me?.role === "admin") {
          // Student pages need a team; staff work from the instructor pages.
          navigate("/instructor/setup", { replace: true });
          return;
        }
        contextCache = { token, value: fresh };
        if (active) setContext(fresh);
      } catch (requestError) {
        fail(requestError, "Your simulation could not be loaded. Please try again.");
        return;
      }
      try {
        const data = await pagePromise;
        if (active) setPage({ view, status: "ready", data, error: "" });
      } catch (requestError) {
        fail(requestError, "This page could not be loaded. Please try again.");
      }
    }
    load();
    return () => { active = false; };
  }, [navigate, view, attempt]);

  if (!context) {
    if (page.status === "error") return <main className="app-shell plain-state"><section className="page-problem" role="alert"><h2>We could not open this simulation</h2><p>{page.error}</p><button type="button" className="btn-primary" onClick={() => setAttempt((n) => n + 1)}>Try again</button></section></main>;
    return <main className="app-shell plain-state"><div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div></main>;
  }
  const state = { ...context, ...(page.view === view ? page.data : {}) };

  if (view === "workspace" || view === "operations") {
    return <Suspense fallback={<p>Loading company…</p>}>
      <CompanyPage key={[view, state.instance?.instance_id, state.dashboard?.selected_team_id, state.instance?.current_round].join("/")} view={view} context={state}/>
    </Suspense>;
  }

  if (state.transformation?.enabled && DESIGN_VIEWS.has(view)) {
    return (
      <Suspense fallback={<main className="app-shell plain-state"><div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div></main>}>
        <DesignScreen view={view} context={state} />
      </Suspense>
    );
  }

  const title = viewTitles[view] || "Dashboard";
  const activePath = view === "dashboard" ? "/" : `/${view}`;

  // Map, Debrief and Coach are React pages rather than .dc.html screens. Keep the same design-canvas
  // sidebar (including the open Decisions group) instead of falling back to the legacy shell.
  if (state.transformation?.enabled && (view === "map" || view === "debrief" || view === "coach")) {
    return (
      <DesignShell
        transformation={state.transformation}
        activePath={activePath}
        pageTitle={title}
        instance={state.instance}
        schedule={state.schedule}
        dashboard={state.dashboard}
        onSignOut={() => {
          clearAccessToken();
          navigate("/login", { replace: true });
        }}
      >
        {renderBody()}
      </DesignShell>
    );
  }

  function renderView() {
    switch (view) {
      case "strategy":
        return <StrategyPage data={state.controls} instanceId={state.instance?.instance_id} />;
      case "infrastructure":
        return <InfrastructurePage platformData={state.platform} controlsData={state.controls} instanceId={state.instance?.instance_id} hostPlatforms={state.hostPlatforms} />;
      case "applications":
        return <ApplicationsPage data={state.components} instanceId={state.instance?.instance_id} hostPlatforms={state.hostPlatforms} />;
      case "map":
        return <EnterpriseMap transformation={state.transformation} />;
      case "rollout":
        return <Rollout data={state.rollout} platformData={state.platform} controlsData={state.controls} instanceId={state.instance?.instance_id} hostPlatforms={state.hostPlatforms} />;
      case "review":
        return <Review data={state.review} controlsData={state.controls} instanceId={state.instance?.instance_id} />;
      case "debrief":
        return <Debrief data={state.debrief} instanceId={state.instance?.instance_id} transformation={state.transformation} />;
      case "coach":
        return <CoachPage instanceId={state.instance?.instance_id} transformation={state.transformation} />;
      case "market":
        return <MarketPage instanceId={state.instance?.instance_id} />;
      case "research":
        return <Suspense fallback={<div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div>}><ResearchPage learning={state.learning} instanceId={state.instance?.instance_id} /></Suspense>;
      case "lesson":
        return <Suspense fallback={<div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div>}><LessonPage instanceId={state.instance?.instance_id} /></Suspense>;
      case "challenges":
        return <Controls data={state.controls} instanceId={state.instance?.instance_id} section="challenges" />;
      default:
        return <Dashboard data={state.dashboard} />;
    }
  }

  function renderBody() {
    if (page.view !== view || page.status === "loading") return <div className="loading-state" aria-live="polite"><div className="loading-spinner" /><span>Loading…</span></div>;
    if (page.status === "error") {
      return (
        <section className="page-problem" role="alert">
          <h2>This page could not be loaded</h2>
          <p>{page.error}</p>
          <button type="button" className="btn-primary" onClick={() => setAttempt((n) => n + 1)}>Try again</button>
        </section>
      );
    }
    return <ErrorBoundary resetKey={view}><Suspense fallback={<div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div>}>{renderView()}</Suspense></ErrorBoundary>;
  }

  return (
    <AppShell me={state.me} instance={state.instance} schedule={state.schedule} dashboard={state.dashboard} transformation={state.transformation} activePath={activePath} pageTitle={title} pageIcon={viewIcons[view]}>
      {renderBody()}
    </AppShell>
  );
}
