/* eslint-disable react/prop-types */
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { apiClient } from "../api/client.js";
import DesignShell from "../components/DesignShell.jsx";
import { mapLive } from "./marketLive.js";
import Workspace from "./Workspace.jsx";
import InvoiceOperations from "./InvoiceOperations.jsx";

const transfers = ["model_ap_transfer", "model_ap_parallel", "model_ap_lifecycle"];

export default function CompanyPage({ view, context }) {
  const [saved, setSaved] = useState(null);
  const page = useRef(null);
  useEffect(() => {
    if (window.matchMedia("(max-width: 760px)").matches) {
      page.current?.closest(".design-shell__workspace")?.scrollIntoView();
    }
  }, []);
  const { transformation, instance, dashboard, schedule } = context;
  const current = saved && saved.revision >= transformation?.revision ? saved : transformation;
  const workspace = view === "workspace";
  const live = current?.competition?.payables ? mapLive(current) : null;
  const instanceId = instance?.instance_id;
  const periods = live?.invoices?.periods || [];
  const opening = workspace && !periods.some((p) => p.period > 0);
  const locked =
    live?.locked || schedule?.decisions_locked || ["paused", "completed", "archived"].includes(instance?.status);

  async function save(choice, key, host) {
    const op = "model_" + key;
    const replace = transfers.includes(op) ? transfers : [op];
    const modulePlan = key === "implementation";
    const commands = live.decisions.filter(
      (c) =>
        !replace.includes(c.op) ||
        (modulePlan && (c.module !== choice.module || (c.module === "service" && c.target !== choice.target))),
    );
    if (modulePlan) {
      if (choice.choice) commands.push({ key: "implement_" + choice.module + "_" + choice.target, op, ...choice });
    } else if (choice) commands.push({ key, op, choice, ...(host ? { target: host } : {}) });
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: live.revision,
      commands,
    });
    setSaved(response.data);
  }

  if (workspace && live?.invoices?.register?.delivery) {
    const { team_key, industry_board } = current.competition;
    const name = industry_board.find((team) => team.is_current_team)?.name || "Company";
    return (
      <Workspace
        key={[instanceId, team_key, periods.length].join("/")}
        company={name}
        instanceId={instanceId}
        teamId={team_key}
        live={live}
      />
    );
  }

  return (
    <DesignShell
      transformation={current}
      activePath={"/" + view}
      instance={instance}
      dashboard={dashboard}
      schedule={schedule}
    >
      <section ref={page} className="company-page">
        <div className="company-title">
          <div>
            <h1>{workspace ? "Workspace" : "Operations"}</h1>
            {live && (
              <p>
                {opening && periods.length
                  ? "Company handover · Explore 2025 Q1–Q4 before making your first decisions. Unpaid invoices, inventory and open orders carry into Round 1."
                  : opening
                    ? "Round 0 · Company handover"
                    : workspace
                      ? "Review company records and results from closed rounds."
                      : locked
                        ? "This round is closed for decisions."
                        : "Set operating policies and plan changes for this round."}
              </p>
            )}
          </div>
          {live && (
            <Link to={workspace ? "/operations" : "/workspace"}>
              {workspace ? "Go to Operations" : "View Workspace"} →
            </Link>
          )}
        </div>
        {!live ? (
          <p>
            Company operations are unavailable for this section. <Link to="/">Back to dashboard</Link>
          </p>
        ) : (
          <InvoiceOperations
            key={workspace ? periods.length : "controls"}
            workspace={workspace}
            apiClient={apiClient}
            save={save}
            live={{ ...live, locked }}
            instanceId={instanceId}
            teamId={current.competition.team_key}
          />
        )}
      </section>
    </DesignShell>
  );
}
