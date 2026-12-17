/* eslint-disable react/prop-types */
import { useEffect, useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";

const SHORTLIST_LIMIT = 4;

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

function roundLine(buy, rolloutName, cutoverName) {
  return `In this round: ${rolloutName[buy.rollout]}, ${cutoverName[buy.cutover]}, ${percentField(buy.train)}% trained, ${percentField(buy.licences)}% licensed.`;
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

function OptionFacts({ option }) {
  return (
    <dl className="market-facts">
      <div><dt>Capital cost</dt><dd>{option.capex_text}</dd></div>
      <div><dt>Operating cost per round from go-live</dt><dd>{option.opex_text}</dd></div>
      <div><dt>Lead time</dt><dd>{option.lead_text}</dd></div>
      <div><dt>Catalog fit</dt><dd>{option.fit_text}</dd></div>
    </dl>
  );
}

export default function MarketPage({ instanceId }) {
  const [view, setView] = useState(null);
  const [plan, setPlan] = useState(planFrom([]));
  const [drafts, setDrafts] = useState({});
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState("catalogue");
  const [query, setQuery] = useState("");
  const [needFilter, setNeedFilter] = useState("");
  const [shortlist, setShortlist] = useState([]);
  const [openKey, setOpenKey] = useState("");
  const [note, setNote] = useState("");
  const [routeNeed, setRouteNeed] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiClient.get(`/instances/${instanceId}/transformation`).then((response) => {
      if (!active) return;
      setView(response.data);
      setPlan(planFrom(response.data.decisions));
      const bought = (response.data.decisions || []).filter((row) => row.op === "model_buy").map((row) => row.option);
      setShortlist(bought.slice(0, SHORTLIST_LIMIT));
      setLoading(false);
    }).catch((requestError) => {
      if (!active) return;
      setError(errorMessage(requestError, "The marketplace could not be loaded."));
      setLoading(false);
    });
    return () => { active = false; };
  }, [instanceId]);

  useEffect(() => {
    if (!openKey) return undefined;
    function onKey(event) {
      if (event.key === "Escape") setOpenKey("");
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [openKey]);

  if (loading) return <div className="loading-state"><div className="loading-spinner" /><span>Loading…</span></div>;
  if (!view) return <section className="page-problem" role="alert"><h2>The marketplace could not be loaded</h2><p>{error}</p></section>;
  if (!view.enabled) {
    return <section className="controls-empty"><h2>This case does not use the marketplace</h2><p>Use the decision pages in the sidebar. Those choices are the ones this case scores.</p></section>;
  }

  const locked = view.locked;
  const held = locked || saving;
  const byOption = Object.fromEntries(plan.buys.map((buy) => [buy.option, buy]));
  const byKey = Object.fromEntries(view.options.map((option) => [option.key, option]));
  const hireUnits = Object.fromEntries(plan.hires.map((hire) => [hire.kind, hire.units]));
  const rolloutName = Object.fromEntries(view.rollouts.map((row) => [row.key, row.label]));
  const cutoverName = Object.fromEntries(view.cutovers.map((row) => [row.key, row.label]));
  const needle = query.trim().toLowerCase();
  const visible = view.options.filter((option) => {
    if (needFilter !== "" && option.need !== needFilter) return false;
    if (!needle) return true;
    return `${option.label} ${option.need_name} ${option.kind_label}`.toLowerCase().includes(needle);
  });
  const shortOptions = shortlist.map((key) => byKey[key]).filter(Boolean);
  const openOption = byKey[openKey];
  const activeNeed = routeNeed ?? view.needs[0]?.id;
  const routeOptions = view.options.filter((option) => option.need === activeNeed);
  const latest = view.history?.length ? [view.history[view.history.length - 1]] : [];

  function draft(key) {
    return drafts[key] || { rollout: "", cutover: "", train: "", licences: "" };
  }

  function setDraft(key, patch) {
    setDrafts((current) => ({
      ...current,
      [key]: { rollout: "", cutover: "", train: "", licences: "", ...current[key], ...patch },
    }));
  }

  function toggleShort(key) {
    if (shortlist.includes(key)) {
      setShortlist(shortlist.filter((item) => item !== key));
      setNote("Removed from the shortlist.");
      return;
    }
    if (shortlist.length >= SHORTLIST_LIMIT) {
      setNote("The shortlist holds four. Remove one on Shortlist & compare first.");
      return;
    }
    setShortlist([...shortlist, key]);
    setNote("Added to the shortlist.");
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

  function optionCard(option) {
    const listed = shortlist.includes(option.key);
    return (
      <article key={option.key} className="market-option market-card" aria-label={option.label}>
        <h3>{option.label}</h3>
        <p>{option.need_name} · {option.kind_label} · {option.risk_label} risk</p>
        <OptionFacts option={option} />
        <p>{option.status_text}</p>
        <p>Serves {option.units.join(", ")}.</p>
        <div className="market-card-actions">
          <button type="button" className="components-secondary" onClick={() => setOpenKey(option.key)}>Details</button>
          <button type="button" className="components-secondary" onClick={() => toggleShort(option.key)}>
            {listed ? "Remove from shortlist" : "Add to shortlist"}
          </button>
        </div>
      </article>
    );
  }

  function configure(option) {
    const chosen = byOption[option.key];
    const row = draft(option.key);
    const ready = row.rollout && row.cutover && share(row.train) != null && share(row.licences) != null;
    if (chosen) {
      return <p>{roundLine(chosen, rolloutName, cutoverName)}</p>;
    }
    if (option.status !== "available") return <p>{option.status_text}</p>;
    return (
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
    );
  }

  return (
    <div className="market-page">
      <p className="market-intro">Browse the systems this case can buy, compare up to four on a shortlist, and record this round&apos;s choices in one place.</p>

      <section className="market-block" aria-labelledby="market-budget">
        <h2 id="market-budget">Transformation budget</h2>
        <p>Round {view.round} of {view.total_rounds}. Current platform: {view.platform.label}.</p>
        <p>{view.budget.per_round_text} is added this round. Available now: {view.budget.available_text}.</p>
        <p>{view.budget.capital_note}</p>
        <p>{view.budget.operating_note}</p>
        {view.budget.after_decisions_text && <p>After the decisions below: {view.budget.after_decisions_text}.</p>}
        {view.budget.problem && <p className="components-error" role="alert">{view.budget.problem}</p>}
        {locked && <p>This round is locked, so the plan can no longer be changed.</p>}
        {plan.buys.length > 0 && (
          <ul className="market-roundlist">
            {plan.buys.map((buy) => {
              const option = byKey[buy.option];
              if (!option) return null;
              return (
                <li key={buy.option}>
                  <span>{option.label}. {roundLine(buy, rolloutName, cutoverName)}</span>
                  <button type="button" className="components-secondary" disabled={held} onClick={() => removeBuy(buy.option)}>Remove from this round</button>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <div className="market-tabs" role="tablist" aria-label="Marketplace sections">
        {[
          ["catalogue", "Catalogue"],
          ["shortlist", `Shortlist & compare`],
          ["routes", "Build, buy or hybrid"],
          ["round", "This round"],
        ].map(([id, label]) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => setTab(id)}>
            {label}{id === "shortlist" ? ` ${shortlist.length}` : ""}
          </button>
        ))}
      </div>
      {note && <p className="market-note" role="status">{note}</p>}

      {tab === "catalogue" && (
        <>
          <div className="market-toolbar">
            <label className="market-search">
              <span className="market-sr">Search products</span>
              <input type="text" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search a system or need" />
            </label>
            <span className="market-count">{visible.length} of {view.options.length} systems</span>
          </div>
          <div className="market-chips" role="group" aria-label="Need">
            <button type="button" aria-pressed={needFilter === ""} onClick={() => setNeedFilter("")}>All</button>
            {view.needs.map((need) => (
              <button key={need.id} type="button" aria-pressed={needFilter === need.id} onClick={() => setNeedFilter(need.id)}>{need.name}</button>
            ))}
          </div>
          {visible.length === 0 ? (
            <p className="market-block market-note">No system matches. Clear the search or pick another need.</p>
          ) : (
            <div className="market-grid">{visible.map(optionCard)}</div>
          )}
        </>
      )}

      {tab === "shortlist" && (
        shortOptions.length === 0 ? (
          <section className="controls-empty">
            <h2>Your shortlist is empty</h2>
            <p>Open a system in the catalogue and add it to the shortlist. You can compare up to four.</p>
            <button type="button" className="components-primary" onClick={() => setTab("catalogue")}>Browse the catalogue</button>
          </section>
        ) : (
          <>
            <section className="market-block">
              <h2>Side by side</h2>
              <p className="market-note">Capital cost is paid over the lead time. Operating cost starts at go-live. These figures are the case prices.</p>
              <div className="market-table-wrap">
                <table className="market-table">
                  <thead>
                    <tr>
                      <th scope="col"></th>
                      {shortOptions.map((option) => <th key={option.key} scope="col">{option.label}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {[
                      ["Kind", (option) => option.kind_label],
                      ["Risk", (option) => `${option.risk_label} risk`],
                      ["Capital cost", (option) => option.capex_text],
                      ["Operating cost per round from go-live", (option) => option.opex_text],
                      ["Lead time", (option) => option.lead_text],
                      ["Catalog fit", (option) => option.fit_text],
                      ["Serves", (option) => option.units.join(", ")],
                      ["Status", (option) => option.status_text],
                    ].map(([label, cell]) => (
                      <tr key={label}>
                        <th scope="row">{label}</th>
                        {shortOptions.map((option) => <td key={option.key}>{cell(option)}</td>)}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
            <div className="market-grid">
              {shortOptions.map((option) => (
                <article key={option.key} className="market-option" aria-label={option.label}>
                  <h3>{option.label}</h3>
                  {configure(option)}
                  <button type="button" className="components-secondary" onClick={() => toggleShort(option.key)}>Remove from shortlist</button>
                </article>
              ))}
            </div>
          </>
        )
      )}

      {tab === "routes" && (
        <section className="market-block" aria-label="Build, buy or hybrid">
          <h2>Build, buy or hybrid?</h2>
          <p>Each need has the routes this case actually offers. The prices, lead time, risk, and fit are the case figures.</p>
          <div className="market-chips" role="group" aria-label="Need">
            {view.needs.map((need) => (
              <button key={need.id} type="button" aria-pressed={activeNeed === need.id} onClick={() => setRouteNeed(need.id)}>{need.name}</button>
            ))}
          </div>
          <div className="market-grid">
            {routeOptions.map((option) => (
              <article key={option.key} className="market-option market-card" aria-label={option.label}>
                <p className="market-kind">{option.kind_label}</p>
                <h3>{option.label}</h3>
                <p>{option.risk_label} risk · {option.status_text}</p>
                <OptionFacts option={option} />
                {option.slip_text && <p>{option.slip_text}</p>}
                <div className="market-card-actions">
                  <button type="button" className="components-secondary" onClick={() => { setOpenKey(option.key); }}>Details</button>
                  <button type="button" className="components-secondary" onClick={() => toggleShort(option.key)}>
                    {shortlist.includes(option.key) ? "Remove from shortlist" : "Add to shortlist"}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {tab === "round" && (
        <>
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
                  {!row.audited && (
                    <label>
                      <input type="checkbox" disabled={held} checked={plan.data.some((item) => item.entity === row.entity && item.action === "audit")} onChange={(event) => toggleData(row.entity, "audit", event.target.checked)} />
                      Audit {row.label} this round
                    </label>
                  )}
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
        </>
      )}

      {error && <p className="components-error" role="alert">{error}</p>}
      <button type="button" className="components-primary" disabled={held} onClick={save}>{saving ? "Saving…" : "Save decisions"}</button>

      {openOption && (
        <div className="market-dialog-back" onClick={() => setOpenKey("")}>
          <div role="dialog" aria-modal="true" aria-label={openOption.label} className="market-dialog" onClick={(event) => event.stopPropagation()}>
            <p className="market-note">{openOption.need_name} · {openOption.kind_label} · {openOption.risk_label} risk</p>
            <h2>{openOption.label}</h2>
            <p>{openOption.status_text}</p>
            <OptionFacts option={openOption} />
            <p>Serves {openOption.units.join(", ")}.</p>
            {openOption.slip_text && <p>{openOption.slip_text}</p>}
            {openOption.adoption_text && <p>{openOption.adoption_text}</p>}
            {openOption.capabilities.length > 0 && (
              <div>
                <h3>What it covers</h3>
                <ul className="market-caps">
                  {openOption.capabilities.map((cap) => <li key={cap.label}>{cap.label} {cap.level_text}</li>)}
                </ul>
              </div>
            )}
            <p className="market-note">Set the rollout on the shortlist, then add the system to this round.</p>
            <div className="market-card-actions">
              <button type="button" className="components-secondary" onClick={() => setOpenKey("")}>Close</button>
              <button type="button" className="components-secondary" onClick={() => toggleShort(openOption.key)}>
                {shortlist.includes(openOption.key) ? "Remove from shortlist" : "Add to shortlist"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
