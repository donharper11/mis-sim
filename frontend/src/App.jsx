import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
const DevTokens = lazy(() => import("./pages/DevTokens.jsx"));
import Login from "./pages/Login.jsx";
const DevComponents = lazy(() => import("./pages/DevComponents.jsx"));
import Shell from "./pages/Shell.jsx";
import ErrorBoundary from "./components/ErrorBoundary.jsx";
const InstructorSetup = lazy(() => import("./pages/InstructorSetup.jsx"));
const InstructorRegistry = lazy(() => import("./pages/InstructorRegistry.jsx"));
const InstructorRoundControl = lazy(() => import("./pages/InstructorRoundControl.jsx"));
const InstructorMonitoring = lazy(() => import("./pages/InstructorMonitoring.jsx"));
const InstructorGrading = lazy(() => import("./pages/InstructorGrading.jsx"));

function NotFound() {
  return (
    <main className="app-shell">
      <section className="plain-state">
        <h1>404</h1>
        <p>Page not found.</p>
      </section>
    </main>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ErrorBoundary>
      <Suspense fallback={<main className="app-shell plain-state"><div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div></main>}>
      <Routes>
        <Route path="/" element={<Shell />} />
        <Route path="/scorecard" element={<Shell view="scorecard" />} />
        <Route path="/strategy" element={<Shell view="strategy" />} />
        <Route path="/infrastructure" element={<Shell view="infrastructure" />} />
        <Route path="/workspace" element={<Shell view="workspace" />} />
        <Route path="/operations" element={<Shell view="operations" />} />
        <Route path="/applications" element={<Shell view="applications" />} />
        <Route path="/map" element={<Shell view="map" />} />
        <Route path="/rollout" element={<Shell view="rollout" />} />
        <Route path="/review" element={<Shell view="review" />} />
        <Route path="/debrief" element={<Navigate to="/?tab=reports" replace />} />
        <Route path="/coach" element={<Shell view="coach" />} />
        <Route path="/challenges" element={<Shell view="challenges" />} />
        <Route path="/inbox" element={<Shell view="inbox" />} />
        <Route path="/research" element={<Shell view="research" />} />
        <Route path="/lab" element={<Shell view="lab" />} />
        <Route path="/training" element={<Shell view="training" />} />
        <Route path="/powerhouse" element={<Shell view="powerhouse" />} />
        <Route path="/lesson" element={<Shell view="lesson" />} />
        <Route path="/data" element={<Shell view="data" />} />
        <Route path="/market" element={<Shell view="market" />} />
        {/* Redirects from old routes */}
        <Route path="/platform" element={<Navigate to="/infrastructure" replace />} />
        <Route path="/services" element={<Navigate to="/infrastructure" replace />} />
        <Route path="/people" element={<Navigate to="/infrastructure" replace />} />
        <Route path="/security" element={<Navigate to="/infrastructure" replace />} />
        <Route path="/components" element={<Navigate to="/applications" replace />} />
        <Route path="/governance" element={<Navigate to="/rollout" replace />} />
        <Route path="/budget" element={<Navigate to="/review" replace />} />
        <Route path="/login" element={<Login />} />
        <Route path="/instructor/setup" element={<InstructorSetup />} />
        <Route path="/instructor/registry" element={<InstructorRegistry />} />
        <Route path="/instructor/round-control" element={<InstructorRoundControl />} />
        <Route path="/instructor/monitoring" element={<InstructorMonitoring />} />
        <Route path="/instructor/grading" element={<InstructorGrading />} />
        {import.meta.env.DEV && <Route path="/_dev/tokens" element={<DevTokens />} />}
        {import.meta.env.DEV && <Route path="/_dev/components" element={<DevComponents />} />}
        <Route path="*" element={<NotFound />} />
      </Routes>
      </Suspense>
      </ErrorBoundary>
    </BrowserRouter>
  );
}
