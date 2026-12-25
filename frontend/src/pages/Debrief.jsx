/* eslint-disable react/prop-types */
import { useEffect, useState } from "react";
import { apiClient } from "../api/client.js";
import { ModelResults } from "./MarketPage.jsx";
import { CompetitionDebrief } from "../components/CompetitionCockpit.jsx";
import DebriefNarration from "../components/DebriefNarration.jsx";

const TERMS = { tech: "technology", org: "organisation", mgmt: "management" };

function dollars(value) {
  return typeof value === "number" && Number.isFinite(value) ? `$${Math.round(value).toLocaleString("en-US")}` : "—";
}

function percent(value) {
  return typeof value === "number" && Number.isFinite(value) ? `${Math.round(value * 100)}%` : "—";
}

export default function Debrief({ data, instanceId, transformation }) {
  const [view, setView] = useState(data);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => setView(data), [data]);
  if (transformation?.competition?.enabled) {
    return <div className="cc-page"><CompetitionDebrief transformation={transformation} instanceId={instanceId} /></div>;
  }
  if (transformation?.enabled) {
    const history = [...(transformation.history || [])].reverse();
    const objectives = transformation.objectives || {};
    const advantage = objectives.competitive_advantage || null;
    const latestAudit = [...(transformation.history || [])].reverse().find((row) => row.audit_report)?.audit_report || null;
    const latestBullwhip = [...(transformation.history || [])].reverse().find((row) => row.bullwhip)?.bullwhip || null;
    const latestCrm = [...(transformation.history || [])].reverse().find((row) => row.crm)?.crm || null;
    const latestSystem = [...(transformation.history || [])].reverse().find((row) => row.system_types)?.system_types || null;
    const inboxResponses = (transformation.history || []).flatMap((row) => (row.request_responses || []).map((item) => ({ ...item, closed_round: row.round })));
    const latestPrograms = [...(transformation.history || [])].reverse().find((row) => Array.isArray(row.programs) && row.programs.length)?.programs || [];
    const latestLab = [...(transformation.history || [])].reverse().find((row) => Array.isArray(row.lab) && row.lab.length)?.lab || [];
    const challengeHistory = (transformation.history || []).flatMap((row) => (
      (Array.isArray(row.challenges) ? row.challenges : []).map((item) => ({ ...item, round: row.round ?? item.round }))
    ));
    return (
      <div className="debrief-page">
        <section className="components-context">
          <div>
            <p className="eyebrow">Market results</p>
            <p className="components-muted">Firm score and the four perspectives, from the transformation model.</p>
          </div>
        </section>
        <DebriefNarration instanceId={instanceId} />
        {advantage && (
          <section className="debrief-score" aria-label="Competitive advantage">
            <div><p className="eyebrow">Competitive advantage</p><strong>{advantage.label}</strong></div>
            <div><span>Derived measure</span><strong>{advantage.score_text}</strong></div>
            <div><span>Measured after round</span><strong>{advantage.round}</strong></div>
            {(advantage.components || []).map((item) => <div key={item.key}><span>{item.label}</span><strong>{item.value_text}</strong></div>)}
          </section>
        )}
        {objectives.selected && objectives.selected.length > 0 && (
          <section className="components-context">
            <div>
              <p className="eyebrow">IS strategic objectives</p>
              <p className="components-muted">{(objectives.catalog || []).filter((item) => objectives.selected.includes(item.key)).map((item) => item.label).join(" · ")}</p>
            </div>
          </section>
        )}
        {latestAudit && (
          <section className="debrief-causal" aria-label="Data-quality audit">
            <div className="components-panel-heading">
              <div>
                <h2>Data-quality audit</h2>
                <p className="components-muted">{latestAudit.summary} {latestAudit.sample_note}</p>
              </div>
              <span className="components-muted">Round {latestAudit.round} · {latestAudit.label}</span>
            </div>
            <div className="debrief-grid">
              <article><h3>Coverage</h3><p>{latestAudit.coverage_label}</p><p>Confidence {Math.round((latestAudit.confidence || 0) * 100)}%</p></article>
              <article><h3>Issues found</h3><p>{latestAudit.issues_count} of {latestAudit.checked_count} checked data areas</p><p>Average error {latestAudit.average_error_text}</p></article>
              <article><h3>Remediation</h3><p>{(latestAudit.entities || []).filter((entry) => entry.checked && entry.issue).slice(0, 3).map((entry) => `${entry.name}: ${entry.remediation}`).join(" · ") || "No material issues in the checked areas."}</p></article>
            </div>
          </section>
        )}
        {latestBullwhip && (
          <section className="debrief-causal" aria-label="Bullwhip diagnostic">
            <div className="components-panel-heading">
              <div>
                <h2>Bullwhip diagnostic</h2>
                <p className="components-muted">{latestBullwhip.explanation}</p>
              </div>
              <span className="components-muted">Round {latestBullwhip.round} · {latestBullwhip.policy_label}</span>
            </div>
            <div className="debrief-grid">
              <article><h3>Bullwhip Index</h3><p>{latestBullwhip.value_text}</p><p>Raw {latestBullwhip.raw_text} · damp {latestBullwhip.damp_text}</p></article>
              <article><h3>What drives it</h3><p>{(latestBullwhip.components || []).slice(1, 5).map((row) => `${row.label}: ${row.value_text}`).join(" · ")}</p></article>
              <article><h3>Link to operations</h3><p>{(latestBullwhip.effects_used && latestBullwhip.effects_used.effects_enabled) ? `Prior ${Number(latestBullwhip.effects_used.prior || 0).toFixed(2)} · forecast penalty ${Math.round((latestBullwhip.effects_used.forecast_penalty || 0) * 100)}% · supplier stability penalty ${Number(latestBullwhip.effects_used.supplier_stability_penalty || 0).toFixed(2)} · safety stock ${Math.round((latestBullwhip.effects_used.buffer_share || 0) * 100)}%` : "Diagnostic only; no supply-chain signal-sharing effects this round."}</p></article>
            </div>
          </section>
        )}
        {latestCrm && (
          <section className="debrief-causal" aria-label="CRM roles">
            <div className="components-panel-heading">
              <div>
                <h2>CRM capabilities</h2>
                <p className="components-muted">{latestCrm.intro}</p>
              </div>
              <span className="components-muted">Operational {latestCrm.operational.status_text} · Analytical {latestCrm.analytical.status_text}</span>
            </div>
            <div className="debrief-grid">
              <article><h3>Operational CRM</h3><p>{latestCrm.operational.status_text}</p><p>{latestCrm.operational.note}</p><p>{latestCrm.operational.sources_text}</p></article>
              <article><h3>Analytical CRM</h3><p>{latestCrm.analytical.status_text}</p><p>{latestCrm.analytical.note}</p><p>{(latestCrm.analytical.prerequisites || []).map((row) => `${row.label}: ${row.actual_text}`).join(" · ")}</p></article>
              <article><h3>Effects and data dependencies</h3><p>{(latestCrm.analytical.contributions || []).map((row) => `${row.kpi_label}: ${row.capability_label} ${row.weight_text}`).join(" · ") || latestCrm.analytical.no_double_count_note}</p><p>{latestCrm.analytical.no_double_count_note}</p></article>
            </div>
          </section>
        )}
        {latestSystem && (
          <section className="debrief-causal" aria-label="System roles">
            <div className="components-panel-heading">
              <div>
                <h2>System roles</h2>
                <p className="components-muted">{latestSystem.intro}</p>
              </div>
              <span className="components-muted">{(latestSystem.roles || []).map((role) => `${role.label}: ${role.status_text}`).join(" · ")}</span>
            </div>
            <div className="debrief-grid">
              {(latestSystem.roles || []).filter((role) => role.key === "dss" || role.key === "ess").map((role) => (
                <article key={role.key}>
                  <h3>{role.label} · {role.status_text}</h3>
                  <p>{role.note}</p>
                  <p>{(role.prerequisites || []).map((row) => `${row.passed ? "✓" : "○"} ${row.label}: ${row.actual_text}`).join(" · ")}</p>
                </article>
              ))}
              <article>
                <h3>TPS, MIS and KMS</h3>
                <p>{(latestSystem.roles || []).filter((role) => ["tps", "mis", "kms"].includes(role.key)).map((role) => `${role.label}: ${role.status_text}${role.sources_text && role.sources_text !== "none" ? ` (${role.sources_text})` : ""}`).join(" · ")}</p>
              </article>
            </div>
          </section>
        )}
        <section className="debrief-causal" aria-label="Inbox responses">
          <div className="components-panel-heading">
            <div>
              <h2>Inbox responses</h2>
              <p className="components-muted">Structured responses are applied to real state and measures when a round closes. Notes and persona replies are narration only.</p>
            </div>
            <span className="components-muted">{inboxResponses.length} answered</span>
          </div>
          {inboxResponses.length === 0 ? (
            <p className="components-muted">No Inbox requests have been answered in the rounds closed so far.</p>
          ) : (
            <div className="debrief-grid">
              {inboxResponses.map((item) => (
                <article key={`${item.closed_round}-${item.request}`}>
                  <h3>Round {item.closed_round} · {item.title}</h3>
                  <p><span className="dc-chip">{item.level_label || item.level} · {item.system_role}</span> {item.persona_name} — {item.persona_role}</p>
                  <p><strong>{item.choice_label}</strong></p>
                  <p>{item.effect_text}</p>
                  {item.note ? <p><em>Note (non-scoring): {item.note}</em></p> : null}
                </article>
              ))}
            </div>
          )}
        </section>
        {latestPrograms.length > 0 && (
          <section className="debrief-causal" aria-label="IT Powerhouse programs">
            <div className="components-panel-heading">
              <div>
                <h2>IT Powerhouse programs</h2>
                <p className="components-muted">Programs are one-off operating spend; repeats count for less. Active programs modify rollout and adoption only while active.</p>
              </div>
              <span className="components-muted">{latestPrograms.length} in plan</span>
            </div>
            <div className="debrief-grid">
              {latestPrograms.map((row) => (
                <article key={`${row.code}-${row.bought_round}-${row.target || ""}`}>
                  <h3>{row.code} · {row.name}</h3>
                  <p><span className="dc-chip">{row.status_label}</span> {row.target_text} · {row.works_in}</p>
                  <p>{row.cost_text} · effect {row.effect_multiplier_text} · {row.complement_label}</p>
                  <p>{row.effect_note}</p>
                </article>
              ))}
            </div>
          </section>
        )}
        {latestLab.length > 0 && (
          <section className="debrief-causal" aria-label="IT Lab modules">
            <div className="components-panel-heading">
              <div>
                <h2>IT Lab modules</h2>
                <p className="components-muted">Tests replay last quarter events. Deployed configurations affect the engine from the next round close.</p>
              </div>
              <span className="components-muted">{latestLab.length} started</span>
            </div>
            <div className="debrief-grid">
              {latestLab.map((row) => (
                <article key={row.code}>
                  <h3>{row.code} · {row.name}</h3>
                  <p><span className="dc-chip">{row.status_label}</span> {row.config_text}</p>
                  {row.replay?.summary ? <p>Replay: {row.replay.summary}</p> : null}
                  <p>{row.effect_note}</p>
                </article>
              ))}
            </div>
          </section>
        )}
        {challengeHistory.length > 0 && (
          <section className="debrief-causal" aria-label="Ethics and social challenges">
            <div className="components-panel-heading">
              <div>
                <h2>Ethics and social challenges</h2>
                <p className="components-muted">Answers apply deterministic costs, delays, trust, adoption, data-risk and KPI effects at round close. Optional notes are narration only and never scored.</p>
              </div>
              <span className="components-muted">{challengeHistory.length} response{challengeHistory.length === 1 ? "" : "s"}</span>
            </div>
            <div className="debrief-grid">
              {challengeHistory.map((row) => (
                <article key={`${row.round}-${row.id}`}>
                  <h3>{row.chapter} · {row.title}</h3>
                  <p><span className="dc-chip">{row.dimension_label}</span> · {row.level_label} · Round {row.round}</p>
                  <p><strong>{row.response_label}</strong></p>
                  <p>{row.tradeoff}</p>
                  <p>{row.effect_text}</p>
                  {row.note ? <p className="components-muted">Note (non-scoring): {row.note}</p> : null}
                </article>
              ))}
            </div>
          </section>
        )}
        <ModelResults history={history} />
      </div>
    );
  }
  const team = view?.team;
  if (!team) return <section className="components-empty"><h2>Your team has not entered the runtime yet</h2><p>The debrief will appear after a round has been advanced.</p></section>;
  const latest = team.rounds[team.rounds.length - 1];
  async function download() {
    setDownloading(true); setError("");
    try {
      const response = await apiClient.get(`/instances/${instanceId}/debrief/download`, { responseType: "blob" });
      const url = URL.createObjectURL(response.data); const anchor = document.createElement("a"); anchor.href = url; anchor.download = `mis-sim-debrief-${instanceId}.txt`; anchor.click(); URL.revokeObjectURL(url);
    } catch { setError("The debrief could not be downloaded."); }
    finally { setDownloading(false); }
  }
  if (!latest) return <div className="debrief-page"><section className="components-empty"><h2>No results yet</h2><p>Your first round runs at the deadline. Advance a locked round before opening the report.</p></section></div>;
  const score = latest.score || {}; const scorecard = latest.scorecard || {}; const changes = latest.state_changes || {}; const financials = latest.financials || {}; const model = latest.financial_model || {}; const debt = latest.technical_debt || {}; const freshness = latest.data_freshness || changes.data_freshness || {};
  const rationaleSummary = (response) => {
    const review = response.rationale_review;
    if (!review || review.status === "not_scored") return "review not scored";
    if (review.status === "scored") return `reviewed ${Math.round((review.quality || 0) * 100)}%`;
    return "review unavailable";
  };
  return <div className="debrief-page">
    <section className="components-context"><div><p className="eyebrow">Business status report</p><p className="components-muted">{team.name} · through round {team.latest_round}</p></div><button type="button" className="components-primary" onClick={download} disabled={downloading}>{downloading ? "Preparing…" : "Download report"}</button></section>
    <section className="debrief-score"><div><p className="eyebrow">Firm score</p><strong>{percent(score.firm_score)}</strong></div>{Object.entries(scorecard).filter(([key]) => key !== "financial_partial").map(([key, value]) => <div key={key}><span>{key.replaceAll("_", " ")}</span><strong>{percent(value)}</strong></div>)}</section>
    <section className="debrief-causal"><div className="components-panel-heading"><div><h2>What changed</h2><p className="components-muted">The round result records what arrived, what was adopted, and what fired.</p></div><span className="components-muted">Round {latest.round}</span></div><div className="debrief-grid"><article><h3>State changes</h3><p>Arrived: {changes.arrived?.length ? (changes.arrived_labels || changes.arrived).join(", ") : "none"}</p><p>Retired: {changes.retired?.length ? (changes.retired_labels || changes.retired).join(", ") : "none"}</p><p>Rollout changes: {changes.changed_rollouts?.length || 0}</p></article><article><h3>Signals and events</h3><p>Events: {latest.events.length ? latest.events.map((event) => event.label || event.key).join(", ") : "none"}</p><p>Prevented: {latest.prevented_events.length || 0}</p><p>Responses: {latest.responses?.length ? latest.responses.map((response) => `${response.event_label ? `${response.event_label}: ` : ""}${response.option_label || response.option} (${response.rationale_label || response.rationale_tag}) · ${rationaleSummary(response)}${response.note ? ` — ${response.note}` : ""}`).join("; ") : "none"}</p></article><article><h3>Financial result</h3><p>Revenue this round: {dollars(model.revenue)}</p><p>Capital spend: {dollars(financials.capital_spend)}</p><p>IT run-rate: {dollars(financials.opex_runrate)}</p>{typeof model.profit_margin === "number" ? <><p>Operating margin: {(model.profit_margin * 100).toFixed(1)}% (target {(model.margin_target * 100).toFixed(1)}%)</p><p>Value from processes this round: {dollars(model.benefit)}</p></> : <p>Revenue kept after IT costs and losses: {typeof model.operating_margin === "number" ? `${Math.round(model.operating_margin * 100)}%` : "—"}</p>}<p>Technical debt: {dollars(debt.closing)}</p><p>Fresh data coverage: {typeof freshness.coverage === "number" ? `${Math.round(freshness.coverage * 100)}%` : "—"}</p></article></div></section>
    {score.capabilities?.length > 0 && <section className="debrief-capabilities"><h2>Capability explanation</h2><div className="debrief-capability-list">{score.capabilities.map((item) => <article key={item.capability}><strong>{item.label || item.capability.replaceAll("_", " ")}</strong><span>{percent(item.realised)} realised</span><span>Limited most by {TERMS[item.throttle] || item.throttle?.replaceAll("_", " ") || "—"}</span></article>)}</div></section>}
    {error && <p className="components-error" role="alert">{error}</p>}
  </div>;
}
