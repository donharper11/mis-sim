/* eslint-disable react/prop-types */
import { useEffect, useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";

function planFrom(decisions) {
  return {
    buys: (decisions || []).filter((row) => row.op === "model_buy").map((row) => ({
      option: row.option, rollout: row.rollout, cutover: row.cutover, train: row.train, licences: row.licences,
    })),
    data: (decisions || []).filter((row) => row.op === "model_data").map((row) => ({ action: row.action, entity: row.entity })),
    hires: (decisions || []).filter((row) => row.op === "model_hire").map((row) => ({ kind: row.kind, units: row.units })),
  };
}

function share(text) {
  if (text === "") return null;
  const value = Number(text);
  if (!Number.isFinite(value) || value < 0 || value > 100) return null;
  return value / 100;
}

function percentField(shareValue) {
  if (shareValue == null || Number.isNaN(Number(shareValue))) return "";
  const percent = Number(shareValue) * 100;
  return String(Math.round(percent * 10) / 10);
}

export function ModelResults({ history }) {
  if (!history?.length) {
    return (
      <section className="controls-empty">
        <h2>No market results yet</h2>
        <p>The round is scored when it is advanced. The firm score, the four perspectives, and the market appear here after that.</p>
      </section>
    );
  }
  return (
    <div className="market-results">
      {history.map((round) => (
        <section key={round.round} className="market-block" aria-label={`Round ${round.round} results`}>
          <h3>Round {round.round}</h3>
          {round.firm_score && <p className="market-score">Firm score {round.firm_score}</p>}
          {round.perspectives?.length > 0 && (
            <ul className="market-lines">
              {round.perspectives.map((item) => <li key={item.name}><span>{item.name}</span><strong>{item.text}</strong></li>)}
            </ul>
          )}
          {round.market?.length > 0 && (
            <>
              <h4>Market</h4>
              <ul className="market-lines">
                {round.market.map((item) => <li key={item.name}><span>{item.name}</span><strong>{item.text}</strong></li>)}
              </ul>
            </>
          )}
          {round.measures?.length > 0 && (
            <>
              <h4>Measures</h4>
              <ul className="market-lines">
                {round.measures.map((item) => <li key={item.name}><span>{item.name}</span><strong>{item.text}</strong></li>)}
              </ul>
            </>
          )}
        </section>
      ))}
    </div>
  );
}

function commandsFrom(plan) {
  const commands = [];
  for (const buy of plan.buys) {
    commands.push({
      key: `buy_${buy.option}`, op: "model_buy", option: buy.option, rollout: buy.rollout,
      train: buy.train, licences: buy.licences, cutover: buy.cutover,
    });
  }
  for (const row of plan.data) {
    commands.push({ key: `data_${row.action}_${row.entity}`, op: "model_data", action: row.action, entity: row.entity });
  }
  for (const hire of plan.hires) {
    if (hire.units > 0) commands.push({ key: `hire_${hire.kind}`, op: "model_hire", kind: hire.kind, units: hire.units });
  }
  return commands;
}

export default function MarketPage({ instanceId }) {
  const [view, setView] = useState(null);
  const [plan, setPlan] = useState(planFrom([]));
  const [drafts, setDrafts] = useState({});
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiClient.get(`/instances/${instanceId}/transformation`).then((response) => {
      if (!active) return;
      setView(response.data);
      setPlan(planFrom(response.data.decisions));
      setLoading(false);
    }).catch((requestError) => {
      if (!active) return;
      setError(errorMessage(requestError, "The marketplace could not be loaded."));
      setLoading(false);
    });
    return () => { active = false; };
  }, [instanceId]);

  if (loading) return <div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div>;
  if (!view) return <section className="page-problem" role="alert"><h2>The marketplace could not be loaded</h2><p>{error}</p></section>;
  if (!view.enabled) {
    return <section className="controls-empty"><h2>This case does not use the marketplace</h2><p>Use the decision pages in the sidebar. Those choices are the ones this case scores.</p></section>;
  }

  const locked = view.locked;
  const held = locked || saving;
  const byOption = Object.fromEntries(plan.buys.map((buy) => [buy.option, buy]));
  const hireUnits = Object.fromEntries(plan.hires.map((hire) => [hire.kind, hire.units]));
  const rolloutName = Object.fromEntries(view.rollouts.map((row) => [row.key, row.label]));
  const cutoverName = Object.fromEntries(view.cutovers.map((row) => [row.key, row.label]));

  function draft(key) {
    return drafts[key] || { rollout: "", cutover: "", train: "", licences: "" };
  }

  function setDraft(key, patch) {
    setDrafts((current) => ({
      ...current,
      [key]: { rollout: "", cutover: "", train: "", licences: "", ...current[key], ...patch },
    }));
  }

  function addBuy(option) {
    const row = draft(option.key);
    const train = share(row.train);
    const licences = share(row.licences);
    if (!row.rollout || !row.cutover || train == null || licences == null) return;
    setPlan((current) => ({
      ...current,
      buys: [...current.buys.filter((buy) => buy.option !== option.key), {
        option: option.key, rollout: row.rollout, cutover: row.cutover, train, licences,
      }],
    }));
  }

  function removeBuy(optionKey) {
    setPlan((current) => ({ ...current, buys: current.buys.filter((buy) => buy.option !== optionKey) }));
  }

  function toggleData(entity, action, on) {
    setPlan((current) => {
      const rest = current.data.filter((row) => !(row.entity === entity && row.action === action));
      return { ...current, data: on ? [...rest, { entity, action }] : rest };
    });
  }

  function setHire(kind, raw) {
    const units = raw === "" ? 0 : Number(raw);
    setPlan((current) => ({
      ...current,
      hires: Number.isInteger(units) && units > 0
        ? [...current.hires.filter((hire) => hire.kind !== kind), { kind, units }]
        : current.hires.filter((hire) => hire.kind !== kind),
    }));
  }

  async function save() {
    setSaving(true);
    setError("");
    try {
      const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
        expected_revision: view.revision,
        commands: commandsFrom(plan),
      });
      setView(response.data);
      setPlan(planFrom(response.data.decisions));
      setDrafts({});
    } catch (requestError) {
      setError(errorMessage(requestError, "These decisions could not be saved."));
    } finally {
      setSaving(false);
    }
  }

  const latest = view.history?.length ? [view.history[view.history.length - 1]] : [];

  return (
    <div className="market-page">
      <section className="market-block" aria-labelledby="market-budget">
        <h2 id="market-budget">Transformation budget</h2>
        <p>Round {view.round} of {view.total_rounds}. Current platform: {view.platform.label}.</p>
        <p>{view.budget.per_round_text} is added this round. Available now: {view.budget.available_text}.</p>
        <p>{view.budget.capital_note}</p>
        {view.budget.after_decisions_text && <p>After the decisions below: {view.budget.after_decisions_text}.</p>}
        {view.budget.problem && <p className="components-error" role="alert">{view.budget.problem}</p>}
        {locked && <p>This round is locked, so the plan can no longer be changed.</p>}
      </section>

      <section aria-labelledby="market-systems">
        <h2 id="market-systems">Systems</h2>
        {view.needs.map((need) => (
          <section key={need.id} className="market-need" aria-label={need.name}>
            <h3>{need.name}</h3>
            <div className="market-grid">
              {view.options.filter((option) => option.need === need.id).map((option) => {
                const chosen = byOption[option.key];
                const row = draft(option.key);
                const ready = row.rollout && row.cutover && share(row.train) != null && share(row.licences) != null;
                return (
                  <article key={option.key} className="market-option" aria-label={option.label}>
                    <h4>{option.label}</h4>
                    <p>{option.kind_label} · {option.risk_label} risk · {option.status_text}</p>
                    <p>Capital cost {option.capex_text}. Operating cost {option.opex_text}.</p>
                    <p>Lead time {option.lead_text}. {option.fit_text}.</p>
                    {option.slip_text && <p>{option.slip_text}</p>}
                    {option.adoption_text && <p>{option.adoption_text}</p>}
                    <p>Serves {option.units.join(", ")}.</p>
                    {option.capabilities.length > 0 && (
                      <ul className="market-caps">
                        {option.capabilities.map((cap) => <li key={cap.label}>{cap.label} {cap.level_text}</li>)}
                      </ul>
                    )}
                    {chosen && (
                      <div className="market-chosen">
                        <p>In this round: {rolloutName[chosen.rollout]}, {cutoverName[chosen.cutover]}, {percentField(chosen.train)}% trained, {percentField(chosen.licences)}% licensed.</p>
                        <button type="button" className="components-secondary" disabled={held} onClick={() => removeBuy(option.key)}>Remove from this round</button>
                      </div>
                    )}
                    {!chosen && option.status === "available" && (
                      <div className="market-choice">
                        <fieldset disabled={held}>
                          <legend>Rollout</legend>
                          {view.rollouts.map((item) => (
                            <label key={item.key}>
                              <input type="radio" name={`rollout-${option.key}`} checked={row.rollout === item.key} onChange={() => setDraft(option.key, { rollout: item.key })} />
                              {item.label} ({item.training_text})
                            </label>
                          ))}
                        </fieldset>
                        <fieldset disabled={held}>
                          <legend>Cut-over</legend>
                          {view.cutovers.map((item) => (
                            <label key={item.key}>
                              <input type="radio" name={`cutover-${option.key}`} checked={row.cutover === item.key} onChange={() => setDraft(option.key, { cutover: item.key })} />
                              {item.label} ({item.capital_text})
                            </label>
                          ))}
                        </fieldset>
                        <label>People trained, percent
                          <input inputMode="decimal" value={row.train} disabled={held} onChange={(event) => setDraft(option.key, { train: event.target.value })} />
                        </label>
                        <label>Licences, percent
                          <input inputMode="decimal" value={row.licences} disabled={held} onChange={(event) => setDraft(option.key, { licences: event.target.value })} />
                        </label>
                        <button type="button" className="components-secondary" disabled={held || !ready} onClick={() => addBuy(option)}>Add to this round</button>
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          </section>
        ))}
      </section>

      <section className="market-block" aria-labelledby="market-data">
        <h2 id="market-data">Data</h2>
        <p>{view.data_actions.audit.effect}</p>
        <p>{view.data_actions.cleanse.effect}</p>
        <p>{view.data_actions.govern.effect}</p>
        <div className="market-grid">
          {view.data.map((row) => (
            <article key={row.entity} className="market-option" aria-label={row.label}>
              <h3>{row.label}</h3>
              {row.audited ? <p>Audited. Error rate {row.error_text}.</p> : <p>{row.symptom}</p>}
              {row.cleansing ? <p>Cleansing is underway.</p> : (
                <label>
                  <input type="checkbox" disabled={held} checked={plan.data.some((item) => item.entity === row.entity && item.action === "cleanse")} onChange={(event) => toggleData(row.entity, "cleanse", event.target.checked)} />
                  Start cleansing {row.label} this round
                </label>
              )}
              {row.governed ? <p>Governed.</p> : (
                <label>
                  <input type="checkbox" disabled={held} checked={plan.data.some((item) => item.entity === row.entity && item.action === "govern")} onChange={(event) => toggleData(row.entity, "govern", event.target.checked)} />
                  Start governance for {row.label} this round
                </label>
              )}
              {!row.audited && (
                <label>
                  <input type="checkbox" disabled={held} checked={plan.data.some((item) => item.entity === row.entity && item.action === "audit")} onChange={(event) => toggleData(row.entity, "audit", event.target.checked)} />
                  Audit {row.label} this round
                </label>
              )}
            </article>
          ))}
        </div>
      </section>

      <section className="market-block" aria-labelledby="market-hires">
        <h2 id="market-hires">Hiring</h2>
        <p>{view.hiring_note}</p>
        <div className="market-grid">
          {view.hires.map((role) => (
            <article key={role.key} className="market-option" aria-label={role.label}>
              <h3>{role.label}</h3>
              <p>Already hired: {role.count}. {role.cost_text}.</p>
              <label>Additional {role.label}
                <input type="number" min="0" step="1" disabled={held} value={hireUnits[role.key] || ""} onChange={(event) => setHire(role.key, event.target.value)} />
              </label>
            </article>
          ))}
        </div>
      </section>

      {latest.length > 0 && (
        <section aria-labelledby="market-last">
          <h2 id="market-last">Latest result</h2>
          <ModelResults history={latest} />
        </section>
      )}

      {error && <p className="components-error" role="alert">{error}</p>}
      <button type="button" className="components-primary" disabled={held} onClick={save}>{saving ? "Saving…" : "Save decisions"}</button>
    </div>
  );
}
