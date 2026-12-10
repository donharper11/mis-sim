/* eslint-disable react/prop-types */
import { useEffect, useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";

// PORT-01 wave 1: unit briefs, the first step before the process walks
// (unit brief -> process map -> walk). Content comes from the pack (learning/unit-briefs.json).

export default function UnitBriefs({ instanceId, onWalk }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(null);

  useEffect(() => {
    if (!instanceId) return undefined;
    let active = true;
    apiClient.get(`/instances/${instanceId}/learning/unit-briefs`)
      .then((response) => { if (active) setData(response.data); })
      .catch((requestError) => { if (active) setError(errorMessage(requestError, "The unit briefs could not be loaded.")); });
    return () => { active = false; };
  }, [instanceId]);

  if (error) return <section className="ub" aria-label="Unit briefs"><p className="workspace-message workspace-message--error" role="alert">{error}</p></section>;
  if (!data || !data.units?.length) return null;
  const brief = data.units.find((unit) => unit.code === open);
  const groups = [["primary", "Primary activities"], ["support", "Support activities"]];

  return (
    <section className="ub" aria-labelledby="ub-heading">
      <div className="ub__head">
        <h2 id="ub-heading">Start here: the business units</h2>
        <p className="page-lede">{data.lede}</p>
      </div>
      {groups.map(([chain, label]) => (
        <div key={chain} className="ub__group">
          <div className="ub__group-label">{label}</div>
          <div className="ub__grid" role="list">
            {data.units.filter((unit) => unit.chain === chain).map((unit) => (
              <button key={unit.code} type="button" role="listitem" className={`ub-card${open === unit.code ? " ub-card--open" : ""}`}
                aria-expanded={open === unit.code} onClick={() => setOpen(open === unit.code ? null : unit.code)}>
                <span className="ub-card__name">{unit.name}</span>
                <span className="ub-card__nums">{unit.headcount} people · {unit.system_users} use systems</span>
                <span className="ub-card__work">{unit.work}</span>
              </button>
            ))}
          </div>
        </div>
      ))}

      {brief && (
        <article className="ub-brief" aria-label={`${brief.name} brief`}>
          <header className="ub-brief__head">
            <div>
              <h3>{brief.name}</h3>
              <p className="ub-muted">{brief.head || "Head of unit not named in the case"} · {brief.headcount} people · {brief.system_users} system users</p>
            </div>
            <button type="button" className="ub-close" onClick={() => setOpen(null)}>Close</button>
          </header>
          <div className="ub-brief__grid">
            <div>
              <h4>Where it acts</h4>
              {brief.processes.length === 0 ? <p className="ub-muted">This unit has no step in the four process walks. Its work shows up in the people measures below.</p> : brief.processes.map((process) => (
                <div key={process.id} className="ub-process">
                  <div className="ub-process__head"><strong>{process.name}</strong>{onWalk && <button type="button" className="ub-link" onClick={() => onWalk(process.id)}>Walk this process</button>}</div>
                  <p>{process.role}</p>
                  <p className="ub-muted">Takes in: {process.in.join(", ") || "—"} · Hands on: {process.out.join(", ") || "—"}</p>
                  {process.steps.length > 0 && <ol className="ub-steps">{process.steps.map((step) => <li key={step.n} value={step.n}>{step.label}{step.who ? <span className="ub-muted"> · {step.who}</span> : null}</li>)}</ol>}
                </div>
              ))}
            </div>
            <div>
              <h4>Systems it uses today</h4>
              {brief.systems.length ? <ul className="ub-chips">{brief.systems.map((system) => <li key={system}>{system}</li>)}</ul> : <p className="ub-muted">None named in the walks.</p>}
              <h4>Judged on</h4>
              {brief.judged.length ? <p>{brief.judged.join(" · ")}</p> : <p className="ub-muted">See the measures below.</p>}
              <h4>Measures it owns</h4>
              <table className="detail-table ub-kpis">
                <thead><tr><th>Measure</th><th>Start</th><th>Best case</th><th>Scorecard</th></tr></thead>
                <tbody>{brief.kpis.map((kpi) => <tr key={kpi.id}><td>{kpi.name}</td><td>{kpi.start}</td><td>{kpi.best}</td><td>{kpi.perspective}</td></tr>)}</tbody>
              </table>
            </div>
          </div>
          <p className="ub-source">{data.source}</p>
        </article>
      )}
    </section>
  );
}
