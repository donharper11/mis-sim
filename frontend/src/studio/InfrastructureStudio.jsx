/* eslint-disable react/prop-types */
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { DesignPageHeader } from "../components/DesignShell.jsx";
import { buildStudioModel, buyForOption, buyKey, studioPlanFromLive } from "../world/studioModel.js";
import InfrastructureStudio3D from "./InfrastructureStudio3D.jsx";
import "./InfrastructureStudio.css";

const MODES = [
  ["now", "Now"],
  ["plan", "Plan"],
  ["golive", "At go-live"],
];

function pct(share) {
  return String(Math.round(Number(share) * 1000) / 10);
}

function shareOf(text) {
  if (text === "" || text == null) return null;
  const n = Number(text);
  if (!Number.isFinite(n) || n < 0 || n > 100) return null;
  return Math.round(n * 10) / 1000;
}

function statusBadge(option, planBuy, savedBuy) {
  if (option.status === "live") return "Live";
  if (option.status === "locked") return "Locked";
  if (planBuy && savedBuy) return "On order";
  if (planBuy) return "Draft";
  if (option.status === "ordered") return "On order";
  return "Available";
}

function draftFromBuy(buy, option) {
  const tiers = option?.tiers || [];
  const defaultTier = buy?.tier || (tiers.some((row) => row.key === "standard") ? "standard" : tiers[0]?.key || "");
  return {
    rollout: buy?.rollout || "",
    cutover: buy?.cutover || "",
    train: buy && buy.train != null ? pct(buy.train) : "",
    licences: buy && buy.licences != null ? pct(buy.licences) : "",
    tier: defaultTier,
    addons: { ...(buy?.addons || {}) },
  };
}

function addonBand(addon, level) {
  const bands = addon?.levels || [];
  const band = bands.find((row) => level >= row.min && level <= row.max);
  return band?.label || "";
}

function depStateText(dep) {
  if (dep.state === "blocked") return "Blocked";
  if (dep.state === "legacy") return "Legacy";
  if (dep.state === "planned") return "Planned";
  return "Connected";
}

function depDirectionText(dep) {
  if (dep.otherId === "decision:hub") return "Supports decisions";
  return dep.incoming ? "Linked from" : "Links to";
}

export default function InfrastructureStudio({ live, onSave }) {
  const navigate = useNavigate();
  const model = useMemo(() => buildStudioModel(live), [live]);
  const allProducts = useMemo(() => Object.fromEntries((live?.products || []).map((product) => [product.id, product])), [live]);
  const factRows = useMemo(() => (live?.rollouts || []), [live]);
  const cutRows = useMemo(() => (live?.cutovers || []), [live]);
  const [selectedKey, setSelectedKey] = useState(null);
  const [selectedExistingId, setSelectedExistingId] = useState(null);
  const [mode, setMode] = useState("plan");
  const [plan, setPlan] = useState(() => studioPlanFromLive(live));
  const [draft, setDraft] = useState(null);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [problem, setProblem] = useState("");
  const [localError, setLocalError] = useState("");
  const [sceneFailed, setSceneFailed] = useState(false);

  useEffect(() => {
    setPlan(studioPlanFromLive(live));
  }, [live]);

  useEffect(() => {
    if (selectedKey && !model.optionByKey[selectedKey]) setSelectedKey(null);
  }, [model, selectedKey]);

  useEffect(() => {
    if (!selectedKey) {
      setDraft(null);
      return;
    }
    const option = model.optionByKey[selectedKey];
    if (!option) return;
    const buy = buyForOption(plan, selectedKey);
    setDraft(draftFromBuy(buy, option));
    // Re-sync when the selection or the live/saved plan changes.
  }, [selectedKey, live, model, plan]);

  const selectedOption = selectedKey ? model.optionByKey[selectedKey] : null;
  const selectedExisting = selectedExistingId ? model.currentSystems.find((node) => node.id === selectedExistingId) || null : null;
  const selectedBuy = selectedOption ? buyForOption(plan, selectedOption.id) : null;
  const livePlan = useMemo(() => studioPlanFromLive(live), [live]);
  const dirty = buyKey(plan) !== buyKey(livePlan);
  const planKeys = useMemo(() => plan.buys.map((buy) => buy.option), [plan]);
  const infraBuys = useMemo(() => plan.buys.filter((buy) => {
    const product = allProducts[buy.option];
    if (product) return product.assetClass === "infrastructure";
    return true;
  }), [plan, allProducts]);
  const locked = Boolean(live?.locked);
  const held = locked || saving;

  function chooseOption(key) {
    setSelectedKey(key);
    setSelectedExistingId(null);
    setProblem("");
    setLocalError("");
    setMsg("");
    setMode((current) => (current === "now" ? "plan" : current));
  }

  function chooseExisting(nodeId) {
    const node = model.currentSystems.find((row) => row.id === nodeId);
    const keyFromId = nodeId?.startsWith("opt:") ? nodeId.slice(4) : "";
    const key = keyFromId || (node?.key && model.optionByKey[node.key] ? node.key : "");
    if (key && model.optionByKey[key]) {
      chooseOption(key);
      return;
    }
    setSelectedKey(null);
    setSelectedExistingId(nodeId);
    setDraft(null);
    setProblem("");
    setLocalError("");
    setMsg("");
  }

  function updateDraft(patch) {
    setLocalError("");
    setDraft((current) => ({ ...current, ...patch }));
  }

  function updateAddon(key, level) {
    setLocalError("");
    setDraft((current) => ({ ...current, addons: { ...(current?.addons || {}), [key]: level } }));
  }

  function addOrUpdatePlan() {
    if (!selectedOption || held || !draft || !selectedOption.editable) return;
    const train = shareOf(draft.train);
    const licences = shareOf(draft.licences);
    if (!draft.rollout || !draft.cutover || train == null || licences == null) {
      setLocalError("Choose a rollout, a cut-over, the percent of people trained, and the percent of licences.");
      return;
    }
    const existing = buyForOption(plan, selectedOption.id) || {};
    const nextBuy = {
      ...existing,
      option: selectedOption.id,
      rollout: draft.rollout,
      cutover: draft.cutover,
      train,
      licences,
    };
    if (draft.tier) nextBuy.tier = draft.tier;
    const levels = {};
    for (const [key, raw] of Object.entries(draft.addons || {})) {
      const n = Math.round(Number(raw));
      if (Number.isFinite(n) && n > 0) levels[key] = Math.max(0, Math.min(100, n));
    }
    if (Object.keys(levels).length) nextBuy.addons = levels;
    else delete nextBuy.addons;
    setPlan((current) => ({
      ...current,
      buys: current.buys.filter((row) => row.option !== selectedOption.id).concat([nextBuy]),
    }));
    setLocalError("");
    setProblem("");
    setMsg(buyForOption(plan, selectedOption.id) ? "Updated in this round. Save to keep it." : "Added to this round. Save to keep it.");
  }

  function removeFromPlan() {
    if (!selectedOption || held) return;
    setPlan((current) => ({ ...current, buys: current.buys.filter((row) => row.option !== selectedOption.id) }));
    setLocalError("");
    setProblem("");
    setMsg("Removed from this round. Save to keep it.");
  }

  function discardEdits() {
    setPlan(studioPlanFromLive(live));
    setLocalError("");
    setProblem("");
    setMsg("");
    const option = selectedOption;
    if (option) setDraft(draftFromBuy(buyForOption(livePlan, option.id), option));
  }

  async function savePlan() {
    if (!onSave || held || !dirty) return;
    setSaving(true);
    setProblem("");
    setLocalError("");
    setMsg("");
    const result = await onSave(plan);
    setSaving(false);
    if (!result || result.error) {
      setProblem(result?.error || "These decisions could not be saved.");
      return;
    }
    const nextPlan = studioPlanFromLive(result);
    setPlan(nextPlan);
    setMsg(result.budget?.after_decisions_text
      ? `Saved for this round. After these choices: ${result.budget.after_decisions_text}.`
      : "Saved for this round.");
  }

  const selectedStatusLabel = selectedOption ? statusBadge(selectedOption, selectedBuy, buyForOption(livePlan, selectedOption.id) || selectedOption.buy) : "";
  const existingAsset = selectedExisting
    ? (live?.baseline?.assets || []).find((asset) => asset.key === selectedExisting.key || asset.key === selectedExisting.id?.replace(/^asset:/, ""))
    : null;

  return (
    <div className="studio-page">
      <DesignPageHeader
        icon="infrastructure"
        title="IT infrastructure"
        subtitle="Architecture command table for the firm's systems hall. Select a live option to place its blueprint, inspect dependencies, units and roles, then plan it with the existing rollout, cost and save rules."
      />

      <div className="studio-command">
        <aside className="studio-rail studio-rail--parts" aria-label="Infrastructure options">
          <div className="studio-rail__head">
            <span className="studio-kicker">Parts rail</span>
            <span className="studio-rail__sub">Live options · {model.options.length}</span>
          </div>
          {model.groups.length ? model.groups.map((group) => (
            <section key={group.id} className="studio-group" aria-label={`Need: ${group.name}`}>
              <h2>{group.name}</h2>
              <div className="studio-part-list">
                {group.options.map((option) => {
                  const buy = buyForOption(plan, option.id);
                  const savedBuy = buyForOption(livePlan, option.id) || option.buy;
                  const badge = statusBadge(option, buy, savedBuy);
                  return (
                    <button
                      key={option.id}
                      type="button"
                      className={`studio-part is-${option.status}${selectedKey === option.id ? " is-selected" : ""}`}
                      aria-pressed={selectedKey === option.id}
                      data-option-key={option.id}
                      data-status={option.status}
                      onClick={() => chooseOption(option.id)}
                    >
                      <span className="studio-part__name">{option.label}</span>
                      <span className="studio-part__meta">{option.category}{option.riskLabel ? ` · ${option.riskLabel} risk` : ""}</span>
                      <span className={`studio-part__status is-${option.status}`}>{badge}</span>
                    </button>
                  );
                })}
              </div>
            </section>
          )) : (
            <p className="studio-empty">No live infrastructure options are included in this case stage.</p>
          )}
        </aside>

        <main className="studio-world">
          <div className="studio-strip">
            <span className="studio-strip__mode">COMMAND TABLE</span>
            <span className="studio-strip__round">Round {live.round ?? "—"}{live.totalRounds ? ` of ${live.totalRounds}` : ""}</span>
            <span className={`studio-strip__lock${locked ? " is-held" : ""}`}>Decisions {locked ? "locked" : "open"}</span>
            <span className="studio-strip__hint">Drag to orbit · scroll to zoom · click a system or blueprint</span>
          </div>
          {sceneFailed ? (
            <div className="studio-fallback" role="region" aria-label="Architecture workbench fallback">
              <div>
                <h2>Current estate</h2>
                <div className="studio-fallback__list">
                  {model.currentSystems.map((node) => (
                    <button key={node.id} type="button" onClick={() => chooseExisting(node.id)}>{node.label} · {node.status_label || node.status}</button>
                  ))}
                </div>
              </div>
              <div>
                <h2>Blueprint bay</h2>
                <div className="studio-fallback__list">
                  {model.options.filter((option) => option.status !== "live").map((option) => (
                    <button key={option.id} type="button" onClick={() => chooseOption(option.id)}>{option.label} · {statusBadge(option, buyForOption(plan, option.id))}</button>
                  ))}
                </div>
              </div>
              {selectedOption ? (
                <p className="studio-fallback__note">
                  Selected blueprint: {selectedOption.label}. {selectedOption.deps.length} existing dependency edge(s); {selectedOption.unitsText}.
                </p>
              ) : null}
            </div>
          ) : (
            <InfrastructureStudio3D
              model={model}
              selectedKey={selectedKey}
              selectedExistingId={selectedExistingId}
              mode={mode}
              planKeys={planKeys}
              onSelectOption={chooseOption}
              onSelectExisting={chooseExisting}
              onFail={() => setSceneFailed(true)}
            />
          )}
          <div className="studio-a11y-current studio-sr" aria-label="Current estate systems">
            {model.currentSystems.map((node) => (
              <button key={node.id} type="button" onClick={() => chooseExisting(node.id)}>{node.label}</button>
            ))}
          </div>
        </main>

        <aside className="studio-console" aria-label="Item console">
          {selectedOption ? (
            <>
              <div className="studio-console__head">
                <span className="studio-kicker">Item console</span>
                <h2 className="studio-console__title">{selectedOption.label}</h2>
                <div className="studio-console__meta">
                  <span>{selectedOption.needName}</span>
                  <span>{selectedOption.category}</span>
                  <span className={`studio-badge is-${selectedOption.status}`} data-status={selectedOption.status}>{selectedStatusLabel}</span>
                </div>
                {selectedOption.statusText ? <p className="studio-status-text">{selectedOption.statusText}</p> : null}
                {selectedOption.summary ? <p className="studio-summary">{selectedOption.summary}</p> : null}
              </div>

              <section className="studio-section" aria-label="Blueprint dependencies">
                <h3>Blueprint dependencies</h3>
                {selectedOption.deps.length ? (
                  <ul className="studio-deps">
                    {selectedOption.deps.map((dep, index) => (
                      <li key={`${dep.id}-${index}`} className={`is-${dep.state}`}>
                        <span>{depDirectionText(dep)} <strong>{dep.otherLabel}</strong></span>
                        <em>{depStateText(dep)}{dep.label ? ` · ${dep.label}` : ""}{dep.volume ? ` · ${dep.volume}` : ""}</em>
                      </li>
                    ))}
                  </ul>
                ) : <p className="studio-muted">No existing map dependency edges for this option.</p>}
                {selectedOption.blocker ? <p className="studio-warn">Blocked: {selectedOption.blocker}</p> : null}
                {selectedOption.objectiveGate || selectedOption.requiresObjectives.length ? (
                  <div className="studio-gate">
                    <div>
                      <strong>Strategy gate</strong>
                      <span>{selectedOption.objectiveGate || selectedOption.requiresObjectives.join(", ")}</span>
                      {selectedOption.requiresObjectives.length ? <small>{selectedOption.requiresObjectives.join(" · ")}</small> : null}
                    </div>
                    <button type="button" className="studio-link" onClick={() => navigate("/strategy")}>Open in Strategy</button>
                  </div>
                ) : null}
                <dl className="studio-facts">
                  {selectedOption.entities.length ? (
                    <div><dt>Entities</dt><dd className="studio-chips">{selectedOption.entities.map((row) => <span key={row}>{row}</span>)}</dd></div>
                  ) : null}
                  {selectedOption.capabilities.length ? (
                    <div><dt>Capabilities</dt><dd>{selectedOption.capabilities.join(" · ")}</dd></div>
                  ) : null}
                  <div><dt>Units served</dt><dd>{selectedOption.unitsText}</dd></div>
                  {selectedOption.roleTags.length ? (
                    <div><dt>Role contribution</dt><dd>{selectedOption.roleTags.join(" · ")}{selectedOption.roleTooltip ? ` — ${selectedOption.roleTooltip}` : ""}</dd></div>
                  ) : null}
                </dl>
              </section>

              {selectedOption.status !== "live" && selectedOption.status !== "locked" ? (
                <section className="studio-section" aria-label="Purchase fields">
                  <h3>Purchase fields</h3>
                  <fieldset className="studio-fields" disabled={held || !selectedOption.editable || !draft}>
                    <div className="studio-field">
                      <span className="studio-label">Rollout</span>
                      <div className="studio-chips" role="group" aria-label="Rollout">
                        {factRows.map((row) => (
                          <button
                            key={row.key}
                            type="button"
                            className={`studio-chip${draft?.rollout === row.key ? " is-on" : ""}`}
                            aria-pressed={draft?.rollout === row.key}
                            onClick={() => updateDraft({ rollout: row.key })}
                          >
                            {row.label}{row.training_text ? ` · ${row.training_text}` : ""}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div className="studio-field">
                      <span className="studio-label">Cut-over</span>
                      <div className="studio-chips" role="group" aria-label="Cut-over">
                        {cutRows.map((row) => (
                          <button
                            key={row.key}
                            type="button"
                            className={`studio-chip${draft?.cutover === row.key ? " is-on" : ""}`}
                            aria-pressed={draft?.cutover === row.key}
                            onClick={() => updateDraft({ cutover: row.key })}
                          >
                            {row.label}{row.capital_text ? ` · ${row.capital_text}` : ""}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div className="studio-field studio-field--pair">
                      <label>
                        <span className="studio-label">People trained, percent</span>
                        <input
                          type="number"
                          inputMode="decimal"
                          min="0"
                          max="100"
                          step="1"
                          aria-label="People trained, percent"
                          value={draft?.train ?? ""}
                          onChange={(event) => updateDraft({ train: event.target.value })}
                        />
                      </label>
                      <label>
                        <span className="studio-label">Licences, percent</span>
                        <input
                          type="number"
                          inputMode="decimal"
                          min="0"
                          max="100"
                          step="1"
                          aria-label="Licences, percent"
                          value={draft?.licences ?? ""}
                          onChange={(event) => updateDraft({ licences: event.target.value })}
                        />
                      </label>
                    </div>
                    {selectedOption.tiers.length ? (
                      <div className="studio-field">
                        <span className="studio-label">Tier</span>
                        <div className="studio-chips" role="group" aria-label="Tier">
                          {selectedOption.tiers.map((tier) => (
                            <button
                              key={tier.key}
                              type="button"
                              className={`studio-chip${draft?.tier === tier.key ? " is-on" : ""}`}
                              aria-pressed={draft?.tier === tier.key}
                              onClick={() => updateDraft({ tier: tier.key })}
                            >
                              {tier.label} · {tier.cost_text}
                            </button>
                          ))}
                        </div>
                      </div>
                    ) : null}
                    {selectedOption.addons.length ? (
                      <div className="studio-field">
                        <span className="studio-label">Add-ons</span>
                        <div className="studio-addons">
                          {selectedOption.addons.map((addon) => {
                            const level = Number(draft?.addons?.[addon.key] || 0);
                            const band = addonBand(addon, level);
                            return (
                              <div key={addon.key} className="studio-addon">
                                <div className="studio-addon__head">
                                  <strong>{addon.label}</strong>
                                  <span>{level}%{band ? ` · ${band}` : ""}</span>
                                </div>
                                <input
                                  type="range"
                                  aria-label={`${addon.label} level`}
                                  min={selectedOption.addonScale.min}
                                  max={selectedOption.addonScale.max}
                                  step={selectedOption.addonScale.step}
                                  value={level}
                                  onChange={(event) => updateAddon(addon.key, Number(event.target.value))}
                                />
                                <small>{addon.description} · {addon.capex_text} capital · {addon.opex_text}</small>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    ) : null}
                  </fieldset>
                  <div className="studio-actions">
                    <button type="button" className="studio-add" disabled={held || !selectedOption.editable} onClick={addOrUpdatePlan}>
                      {selectedBuy ? "Update plan item" : "Add to plan"}
                    </button>
                    {selectedBuy ? (
                      <button type="button" className="studio-remove" disabled={held} onClick={removeFromPlan}>Remove from plan</button>
                    ) : null}
                  </div>
                  {localError ? <p className="studio-error" role="alert">{localError}</p> : null}
                </section>
              ) : selectedOption.status === "locked" ? (
                <section className="studio-section">
                  <h3>Locked option</h3>
                  <p className="studio-warn">{selectedOption.statusText || selectedOption.blocker || "This option is not available yet."}</p>
                  {selectedOption.blocker && selectedOption.statusText ? <p className="studio-muted">{selectedOption.blocker}</p> : null}
                </section>
              ) : (
                <section className="studio-section">
                  <h3>In service</h3>
                  <p className="studio-muted">This option is already live in the firm. Inspect its dependencies and contribution above.</p>
                </section>
              )}

              <section className="studio-section" aria-label="Option facts">
                <h3>Option facts</h3>
                <dl className="studio-facts">
                  {selectedOption.capexText ? <div><dt>Capital</dt><dd>{selectedOption.capexText}</dd></div> : null}
                  {selectedOption.opexText ? <div><dt>Operating</dt><dd>{selectedOption.opexText}</dd></div> : null}
                  {selectedOption.leadText ? <div><dt>Lead time</dt><dd>{selectedOption.leadText}</dd></div> : null}
                  {selectedOption.goliveRound != null ? <div><dt>Go-live round</dt><dd>{selectedOption.goliveRound}</dd></div> : null}
                  {selectedOption.riskLabel ? <div><dt>Risk</dt><dd>{selectedOption.riskLabel}</dd></div> : null}
                  {selectedOption.adoptionText ? <div><dt>Adoption</dt><dd>{selectedOption.adoptionText}</dd></div> : null}
                  {selectedOption.slipText ? <div><dt>Skill risk</dt><dd>{selectedOption.slipText}</dd></div> : null}
                  {selectedOption.fitText ? <div><dt>Fit</dt><dd>{selectedOption.fitText}</dd></div> : null}
                </dl>
              </section>
            </>
          ) : selectedExisting ? (
            <div className="studio-console__head">
              <span className="studio-kicker">Current estate</span>
              <h2 className="studio-console__title">{selectedExisting.label}</h2>
              <div className="studio-console__meta">
                {selectedExisting.status_label ? <span>{selectedExisting.status_label}</span> : null}
                {selectedExisting.asset_class ? <span>{selectedExisting.asset_class}</span> : null}
              </div>
              {selectedExisting.summary ? <p className="studio-summary">{selectedExisting.summary}</p> : null}
              {existingAsset ? (
                <dl className="studio-facts">
                  {existingAsset.category ? <div><dt>Category</dt><dd>{existingAsset.category}</dd></div> : null}
                  {existingAsset.vendor ? <div><dt>Vendor</dt><dd>{existingAsset.vendor}</dd></div> : null}
                  {existingAsset.used_for ? <div><dt>Used for</dt><dd>{existingAsset.used_for}</dd></div> : null}
                  {existingAsset.rating != null ? <div><dt>Current rating</dt><dd>{existingAsset.rating}</dd></div> : null}
                  {existingAsset.implemented != null ? <div><dt>Implemented</dt><dd>{String(existingAsset.implemented)}</dd></div> : null}
                </dl>
              ) : null}
              <p className="studio-muted">Current estate systems are read-only here; choose a live option from the Parts Rail to plan a change.</p>
            </div>
          ) : (
            <div className="studio-console__empty">
              <span className="studio-kicker">Item console</span>
              <h2>Select a blueprint</h2>
              <p>Choose a live infrastructure option from the Parts Rail, or click a system in the hall, to inspect its dependencies, units, roles and plan fields.</p>
              <p className="studio-muted">Blueprints are placed in the bay; existing systems stay in the Systems Hall. Nothing here changes the firm until you save with the existing plan contract.</p>
            </div>
          )}
        </aside>
      </div>

      <section className="studio-tray" aria-label="Plan tray">
        <div className="studio-modes" role="group" aria-label="Architecture view">
          {MODES.map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={mode === key ? "is-on" : ""}
              aria-pressed={mode === key}
              onClick={() => setMode(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="studio-plan">
          <div className="studio-plan__head">
            <span className="studio-kicker">Plan tray</span>
            <span className="studio-rail__sub">{infraBuys.length} infrastructure item{infraBuys.length === 1 ? "" : "s"} this round</span>
            {selectedOption && mode === "golive" ? (
              <span className="studio-golive">
                {selectedOption.status === "locked"
                  ? "Locked · not scheduled"
                  : `Scheduled go-live: ${selectedOption.goliveRound != null ? `round ${selectedOption.goliveRound}` : "not in plan"}`}
              </span>
            ) : null}
          </div>
          <ul className="studio-plan-list">
            {infraBuys.length ? infraBuys.map((buy) => {
              const product = allProducts[buy.option];
              const option = model.optionByKey[buy.option];
              const saved = livePlan.buys.some((row) => row.option === buy.option);
              return (
                <li key={buy.option} className={saved ? "is-saved" : "is-draft"} data-option-key={buy.option}>
                  <strong>{option?.label || product?.name || buy.option}</strong>
                  <span>{saved ? "In plan" : "Draft"}</span>
                  <span>Go-live round {option?.goliveRound ?? product?.goliveRound ?? "—"}</span>
                  {option?.capexText ? <span>{option.capexText}</span> : null}
                </li>
              );
            }) : <li className="studio-plan-empty">No infrastructure purchases in this round plan.</li>}
          </ul>
        </div>
        <div className="studio-budget" aria-label="Budget">
          <div><span>Available</span><strong>{live?.budget?.available_text || "—"}</strong></div>
          <div><span>Per round</span><strong>{live?.budget?.per_round_text || "—"}</strong></div>
          <div><span>After saved choices</span><strong>{live?.budget?.after_decisions_text || "—"}</strong></div>
        </div>
        <div className="studio-tray__actions">
          <button type="button" className="studio-save" disabled={!dirty || held || !onSave} onClick={savePlan}>
            {saving ? "Saving…" : "Save plan"}
          </button>
          <button type="button" className="studio-discard" disabled={!dirty || saving} onClick={discardEdits}>Discard edits</button>
        </div>
        {(msg || problem || live?.budget?.problem) ? (
          <div className={`studio-status${problem || live?.budget?.problem ? " is-error" : ""}`} role="status">
            {problem || live?.budget?.problem || msg}
          </div>
        ) : null}
      </section>
    </div>
  );
}
