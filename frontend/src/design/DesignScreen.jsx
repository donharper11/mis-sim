/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { clearAccessToken } from "../api/client.js";
import { mountDesignScreen } from "./dcRuntime.js";

const loaders = {
  dashboard: () => import("./screens/Dashboard.dc.html?raw"),
  inbox: () => import("./screens/Inbox.dc.html?raw"),
  research: () => import("./screens/Research.dc.html?raw"),
  strategy: () => import("./screens/Strategy.dc.html?raw"),
  infrastructure: () => import("./screens/Platform.dc.html?raw"),
  lab: () => import("./screens/Lab.dc.html?raw"),
  applications: () => import("./screens/Applications.dc.html?raw"),
  training: () => import("./screens/Training.dc.html?raw"),
  rollout: () => import("./screens/Rollout.dc.html?raw"),
  powerhouse: () => import("./screens/Powerhouse.dc.html?raw"),
  market: () => import("./screens/Market.dc.html?raw"),
  data: () => import("./screens/Data.dc.html?raw"),
};

function liveFacts(context) {
  const instance = context?.instance;
  const dashboard = context?.dashboard;
  const team = dashboard?.teams?.find((item) => item.id === dashboard.selected_team_id) || dashboard?.teams?.[0];
  const round = instance ? Math.max(instance.current_round || 1, 1) : null;
  const total = instance?.total_rounds || null;
  const strategy = team?.strategy_label || "";
  return {
    team: team?.name ? (strategy ? `${team.name} · ${strategy}` : team.name) : "",
    budget: context?.transformation?.budget?.available_text || "",
    lock: context?.schedule?.decisions_locked ? "Locked" : "Open",
    round: round && total ? `Round ${round} of ${total}` : "",
    roundNumber: round || 1,
  };
}

export default function DesignScreen({ view, context }) {
  const hostRef = useRef(null);
  const navigate = useNavigate();
  const facts = liveFacts(context);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    let cancel = false;
    let unmount = () => {};
    const loader = loaders[view] || loaders.dashboard;
    loader().then((mod) => {
      if (cancel) return;
      unmount = mountDesignScreen(host, {
        html: mod.default,
        props: { round: facts.roundNumber },
        facts,
        onNavigate: (path) => navigate(path),
        onSignOut: () => {
          clearAccessToken();
          navigate("/login", { replace: true });
        },
      });
    }).catch((error) => {
      console.error(error);
      if (!cancel && host) host.textContent = "This screen could not be opened.";
    });
    return () => {
      cancel = true;
      unmount();
    };
  }, [view, navigate, facts.team, facts.budget, facts.lock, facts.round, facts.roundNumber]);

  return <div ref={hostRef} style={{ minHeight: "100vh", background: "#fff" }} />;
}
