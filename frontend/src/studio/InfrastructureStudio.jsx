/* eslint-disable react/prop-types */
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { DesignPageHeader } from "../components/DesignShell.jsx";
import { buildStudioModel, buyForOption, buyKey, studioPlanFromLive } from "../world/studioModel.js";
import { buildBuildingOperations, buildEstateModel } from "../world/estateModel.js";
import FirmBuildingExplorer from "../visuals/FirmBuildingExplorer.jsx";
import PlatformWorkbench3D from "./PlatformWorkbench3D.jsx";
import "./InfrastructureStudio.css";

const MODULE_VISUAL = {
  integration: "NICs & network links",
  analytics: "Accelerator card",
  automation: "Workflow controller",
  security: "Security module",
  mobile_portal: "Wireless / portal card",
};
const ADDON_COLOR = {
  integration: "#36b37e",
  analytics: "#7b61ff",
  automation: "#e56910",
  security: "#0c66e4",
  mobile_portal: "#d946a8",
};
const LIFECYCLE_LABEL = {
  available: "Proposed setup",
  draft: "Draft configuration",
  provisioning: "Provisioning / installing",
  online: "Online · Ready",
  locked: "Locked",
};

function pct(share) {
  return String(Math.round(Number(share) * 1000) / 10);
}

function shareOf(text) {
  if (text === "" || text == null) return null;
  const n = Number(text);
  if (!Number.isFinite(n) || n < 0 || n > 100) return null;
  return Math.round(n * 10) / 1000;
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
  return (addon?.levels || []).find((row) => level >= row.min && level <= row.max) || null;
}

function moneyWhole(amount) {
  return `$${Math.round(Number(amount || 0)).toLocaleString("en-US")}`;
}

function addonCostAt(addon, level) {
  const ratio = Math.max(0, Math.min(100, Number(level || 0))) / 100;
  const capex = Math.round(Number(addon?.capex || 0) * 1_000_000 * ratio);
  const opex = Math.round(Number(addon?.opex || 0) * 1_000_000 * ratio);
  return `${moneyWhole(capex)} capital · ${moneyWhole(opex)} per round`;
}

function depStateText(dep) {
  if (dep.state === "blocked") return "Blocked";
  if (dep.state === "legacy") return "Legacy";
  if (dep.state === "planned") return "Planned";
  return "Connected";
}

export default function InfrastructureStudio({ live, onSave }) {
  const navigate = useNavigate();
  const model = useMemo(() => buildStudioModel(live), [live]);
  const estate = useMemo(() => buildEstateModel(live), [live]);
  const ops = useMemo(() => buildBuildingOperations(live), [live]);
  const allProducts = useMemo(() => Object.fromEntries((live?.products || []).map((product) => [product.id, product])), [live]);
  const [selectedKey, setSelectedKey] = useState(null);
  const [plan, setPlan] = useState(() => studioPlanFromLive(live));
  const [tierKey, setTierKey] = useState("standard");
  const [addons, setAddons] = useState({});
  const [rollout, setRollout] = useState("");
  const [cutover, setCutover] = useState("");
  const [train, setTrain] = useState("");
  const [licences, setLicences] = useState("");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [problem, setProblem] = useState("");
  const [localError, setLocalError] = useState("");
  const [sceneFailed, setSceneFailed] = useState(false);
  const [mode, setMode] = useState("view");
  const [consoleOpen, setConsoleOpen] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);

  useEffect(() => {
    setSettingsOpen(false);
  }, [mode]);

  useEffect(() => {
    if (!settingsOpen) return undefined;
    function onKeyDown(event) {
      if (event.key === "Escape") setSettingsOpen(false);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [settingsOpen]);

  useEffect(() => {
    setPlan(studioPlanFromLive(live));
  }, [live]);

  useEffect(() => {
    if (selectedKey && !model.optionByKey[selectedKey]) setSelectedKey(null);
  }, [model, selectedKey]);

  useEffect(() => {
    if (selectedKey) return;
    const initial = model.currentBase?.id
      || model.baseOptions.find((row) => row.status === "available")?.id
      || model.baseOptions[0]?.id
      || model.options[0]?.id
      || null;
    if (initial) setSelectedKey(initial);
  }, [model, selectedKey]);

  useEffect(() => {
    if (!selectedKey) return;
    const option = model.optionByKey[selectedKey];
    if (!option) return;
    const buy = buyForOption(plan, selectedKey);
    const next = draftFromBuy(buy, option);
    setTierKey(next.tier);
    setAddons(next.addons);
    setRollout(next.rollout);
    setCutover(next.cutover);
    setTrain(next.train);
    setLicences(next.licences);
    // Re-sync when selection or saved/live plan changes, not on each keystroke.
  }, [selectedKey, live, model, plan]);

  const selectedOption = selectedKey ? model.optionByKey[selectedKey] : null;
  const livePlan = useMemo(() => studioPlanFromLive(live), [live]);
  const selectedBuy = selectedOption ? buyForOption(plan, selectedOption.id) : null;
  const savedBuy = selectedOption ? buyForOption(livePlan, selectedOption.id) || selectedOption.buy : null;
  const dirty = buyKey(plan) !== buyKey(livePlan);
  const infraBuys = useMemo(() => plan.buys.filter((buy) => {
    const product = allProducts[buy.option];
    return !product || product.assetClass === "infrastructure";
  }), [plan, allProducts]);
  const locked = Boolean(live?.locked);
  const held = locked || saving;

  const lifecycle = !selectedOption
    ? null
    : selectedOption.status === "live"
      ? "online"
      : selectedOption.status === "locked"
        ? "locked"
        : savedBuy || selectedOption.status === "ordered"
          ? "provisioning"
          : selectedBuy
            ? "draft"
            : "available";
  const lifecycleReadyRound = selectedOption
    ? lifecycle === "online"
      ? selectedOption.liveRound
      : selectedOption.readyRound
    : null;
  const isHosting = Boolean(selectedOption?.hosting);
  const appsUnlocked = isHosting && lifecycle === "online";
  const tierLabel = selectedOption?.tiers.find((row) => row.key === tierKey)?.label || tierKey || "Standard";

  function selectOption(key) {
    setSelectedKey(key);
    setProblem("");
    setLocalError("");
    setMsg("");
  }

  function updateAddon(key, level) {
    setLocalError("");
    setAddons((current) => ({ ...current, [key]: level }));
  }

  function toggleAddon(key) {
    if (!selectedOption || held || !selectedOption.editable) return;
    const current = Number(addons?.[key] || 0);
    updateAddon(key, current > 0 ? 0 : 50);
  }

  function addOrUpdatePlan() {
    if (!selectedOption || held || !selectedOption.editable) return;
    const trainShare = shareOf(train);
    const licenceShare = shareOf(licences);
    if (!rollout || !cutover || trainShare == null || licenceShare == null) {
      setLocalError("Choose a rollout, a cut-over, the percent of people trained, and the percent of licences.");
      return;
    }
    const existing = buyForOption(plan, selectedOption.id) || {};
    const nextBuy = {
      ...existing,
      option: selectedOption.id,
      rollout,
      cutover,
      train: trainShare,
      licences: licenceShare,
    };
    if (tierKey) nextBuy.tier = tierKey;
    const levels = {};
    for (const [key, raw] of Object.entries(addons || {})) {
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
    setMsg(existing.option ? "Updated in this round. Save to keep it." : "Added to this round. Save to keep it.");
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
    setPlan(studioPlanFromLive(result));
    setMsg(result.budget?.after_decisions_text
      ? `Saved for this round. After these choices: ${result.budget.after_decisions_text}.`
      : "Saved for this round.");
  }

  function planItemState(buy) {
    const option = model.optionByKey[buy.option] || allProducts[buy.option];
    const saved = livePlan.buys.some((row) => row.option === buy.option);
    if (!saved) return "Draft";
    if (option?.status === "live" || allProducts[buy.option]?.status === "live") return "Online";
    return "Provisioning";
  }

  function lifecycleText() {
    if (!selectedOption || !lifecycle) return "";
    if (lifecycle === "online") return selectedOption.liveRound ? `Online · Ready since round ${selectedOption.liveRound}` : "Online · Ready";
    if (lifecycle === "provisioning") return `Provisioning / installing · ready round ${lifecycleReadyRound ?? "—"}`;
    if (lifecycle === "locked") return selectedOption.statusText || "Locked";
    if (lifecycle === "draft") return `Draft configuration · ready round ${lifecycleReadyRound ?? "—"} after save`;
    return `Proposed setup · ready round ${lifecycleReadyRound ?? "—"} (${selectedOption.leadText})`;
  }

  function enterAdd() {
    setMode("add");
    if (selectedKey && model.optionByKey[selectedKey]?.status === "available") return;
    const available = model.options.find((option) => option.status === "available" && option.hosting)
      || model.options.find((option) => option.status === "available");
    if (available) setSelectedKey(available.id);
  }

  function renderSettings() {
    return (
      <>
              <div className="studio-console__head">
                <span className="studio-kicker">{selectedOption.hosting ? "Base hosting platform" : "Shared platform"}</span>
                <h2 className="studio-console__title">{selectedOption.label}</h2>
                <div className="studio-console__meta">
                  <span>{selectedOption.category}</span>
                  <span>Tier: {tierLabel}</span>
                  <span className={`studio-badge is-${lifecycle}`} data-lifecycle={lifecycle}>{LIFECYCLE_LABEL[lifecycle]}</span>
                </div>
                {selectedOption.statusText ? <p className="studio-status-text">{selectedOption.statusText}</p> : null}
                {selectedOption.summary ? <p className="studio-summary">{selectedOption.summary}</p> : null}
                {selectedOption.blocker ? <p className="studio-warn">Blocked: {selectedOption.blocker}</p> : null}
              </div>

              <section className="studio-section" aria-label="Platform lifecycle">
                <h3>Lifecycle</h3>
                <p className={`studio-lifecyclebox is-${lifecycle}`}>{lifecycleText()}</p>
                {lifecycle === "provisioning" ? (
                  <p className="studio-muted">Approved and installing. It cannot run applications until it returns online in round {lifecycleReadyRound ?? "—"}.</p>
                ) : lifecycle === "online" ? (
                  <p className="studio-muted">Platform is online and ready. The application layer is unlocked below.</p>
                ) : lifecycle === "draft" ? (
                  <p className="studio-muted">Draft setup in the plan tray. Save the plan to approve provisioning.</p>
                ) : lifecycle === "available" ? (
                  <p className="studio-muted">Configure the chassis and modules, then add it to this round&apos;s plan. Approval starts provisioning; it comes online at round {lifecycleReadyRound ?? "—"}.</p>
                ) : null}
              </section>

              {selectedOption.status !== "live" && selectedOption.status !== "locked" ? (
                <section className="studio-section" aria-label="Modules and configuration">
                  <h3>Install modules</h3>
                  <fieldset className="studio-fields" disabled={held || !selectedOption.editable}>
                    <div className="studio-modules">
                      {(selectedOption.addons || []).map((addon) => {
                        const level = Number(addons?.[addon.key] || 0);
                        const band = addonBand(addon, level);
                        return (
                          <div key={addon.key} className={`studio-module${level > 0 ? " is-on" : ""}`}>
                            <div className="studio-module__head">
                              <button
                                type="button"
                                className="studio-addon-toggle"
                                aria-pressed={level > 0}
                                aria-label={`${level > 0 ? "Remove" : "Install"} ${addon.label}`}
                                onClick={() => toggleAddon(addon.key)}
                              >
                                <i style={{ background: ADDON_COLOR[addon.key] || "#5b8def" }} />
                                {level > 0 ? "Installed" : "Install"}
                              </button>
                              <div>
                                <strong>{addon.label}</strong>
                                <small>{MODULE_VISUAL[addon.key] || "Platform module"}</small>
                              </div>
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
                            <div className="studio-module__level">
                              <span>{level}%{band ? ` · ${band.label}` : ""}</span>
                              <small className="studio-module__cost">Cost at {level}%: {addonCostAt(addon, level)}</small>
                              <small>{band ? band.description : addon.description}</small>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                    {selectedOption.tiers.length ? (
                      <div className="studio-field">
                        <span className="studio-label">Chassis tier</span>
                        <div className="studio-chips" role="group" aria-label="Tier">
                          {selectedOption.tiers.map((tier) => (
                            <button
                              key={tier.key}
                              type="button"
                              className={`studio-chip${tierKey === tier.key ? " is-on" : ""}`}
                              aria-pressed={tierKey === tier.key}
                              onClick={() => setTierKey(tier.key)}
                            >
                              {tier.label} · {tier.cost_text}
                            </button>
                          ))}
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
                  <h3>Locked platform</h3>
                  <p className="studio-warn">{selectedOption.statusText || selectedOption.blocker || "This platform is not available yet."}</p>
                </section>
              ) : (
                <section className="studio-section">
                  <h3>Online platform</h3>
                  <p className="studio-muted">This platform is already online in the firm.</p>
                </section>
              )}

              {selectedOption.editable || selectedBuy ? (
                <section className="studio-section" aria-label="Purchase fields">
                  <h3>Rollout &amp; plan fields</h3>
                  <fieldset className="studio-fields" disabled={held || !selectedOption.editable}>
                    <div className="studio-field">
                      <span className="studio-label">Rollout</span>
                      <div className="studio-chips" role="group" aria-label="Rollout">
                        {(live?.rollouts || []).map((row) => (
                          <button key={row.key} type="button" className={`studio-chip${rollout === row.key ? " is-on" : ""}`} aria-pressed={rollout === row.key} onClick={() => setRollout(row.key)}>
                            {row.label}{row.training_text ? ` · ${row.training_text}` : ""}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div className="studio-field">
                      <span className="studio-label">Cut-over</span>
                      <div className="studio-chips" role="group" aria-label="Cut-over">
                        {(live?.cutovers || []).map((row) => (
                          <button key={row.key} type="button" className={`studio-chip${cutover === row.key ? " is-on" : ""}`} aria-pressed={cutover === row.key} onClick={() => setCutover(row.key)}>
                            {row.label}{row.capital_text ? ` · ${row.capital_text}` : ""}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div className="studio-field studio-field--pair">
                      <label>
                        <span className="studio-label">People trained, percent</span>
                        <input type="number" inputMode="decimal" min="0" max="100" step="1" aria-label="People trained, percent" value={train} onChange={(event) => setTrain(event.target.value)} />
                      </label>
                      <label>
                        <span className="studio-label">Licences, percent</span>
                        <input type="number" inputMode="decimal" min="0" max="100" step="1" aria-label="Licences, percent" value={licences} onChange={(event) => setLicences(event.target.value)} />
                      </label>
                    </div>
                  </fieldset>
                </section>
              ) : null}

              {selectedOption.deps.length || selectedOption.objectiveGate || selectedOption.requiresObjectives.length ? (
                <section className="studio-section" aria-label="Platform dependencies">
                  <h3>Dependencies &amp; gates</h3>
                  {selectedOption.deps.length ? (
                    <ul className="studio-deps">
                      {selectedOption.deps.map((dep, index) => (
                        <li key={`${dep.id}-${index}`} className={`is-${dep.state}`}>
                          <span>{dep.incoming ? "Linked from" : "Links to"} <strong>{dep.otherLabel}</strong></span>
                          <em>{depStateText(dep)}{dep.label ? ` · ${dep.label}` : ""}</em>
                        </li>
                      ))}
                    </ul>
                  ) : null}
                  {selectedOption.objectiveGate || selectedOption.requiresObjectives.length ? (
                    <div className="studio-gate">
                      <div>
                        <strong>Strategy gate</strong>
                        <span>{selectedOption.objectiveGate || selectedOption.requiresObjectives.join(", ")}</span>
                      </div>
                      <button type="button" className="studio-link" onClick={() => navigate("/strategy")}>Open in Strategy</button>
                    </div>
                  ) : null}
                </section>
              ) : null}

              {isHosting ? (
                <section className="studio-section" aria-label="Hosted applications">
                  <h3>Applications on this platform</h3>
                  {appsUnlocked ? (
                    <>
                      <div className="studio-apps">
                        {model.hostedApps.length ? model.hostedApps.map((app) => (
                          <span key={app.id} className={`is-${app.status}`}>{app.label} · {app.status === "inherited" ? "Inherited" : app.status === "live" ? "Live" : "On order"}</span>
                        )) : <span>No applications live or on order yet.</span>}
                      </div>
                      <button type="button" className="studio-add" onClick={() => navigate("/applications")}>Install application</button>
                    </>
                  ) : (
                    <p className="studio-muted">Applications can be installed once this platform is online in round {lifecycleReadyRound ?? "—"}.</p>
                  )}
                </section>
              ) : null}

              <section className="studio-section" aria-label="Platform facts">
                <h3>Platform facts</h3>
                <dl className="studio-facts">
                  {selectedOption.capexText ? <div><dt>Capital</dt><dd>{selectedOption.capexText}</dd></div> : null}
                  {selectedOption.opexText ? <div><dt>Operating</dt><dd>{selectedOption.opexText}</dd></div> : null}
                  {selectedOption.leadText ? <div><dt>Lead time</dt><dd>{selectedOption.leadText}</dd></div> : null}
                  {selectedOption.riskLabel ? <div><dt>Risk</dt><dd>{selectedOption.riskLabel}</dd></div> : null}
                  {selectedOption.roleTags.length ? <div><dt>Role contribution</dt><dd>{selectedOption.roleTags.join(" · ")}{selectedOption.roleTooltip ? ` — ${selectedOption.roleTooltip}` : ""}</dd></div> : null}
                </dl>
              </section>
      </>
    );
  }

  return (
    <div className="studio-page">
      <DesignPageHeader
        icon="infrastructure"
        title="IT infrastructure"
        subtitle="View the firm's shared platforms as-built in the rack room, or switch to Add or upgrade to configure a new hosting server or shared platform."
      />

      <div className="studio-modebar" role="group" aria-label="Infrastructure mode">
        <button type="button" className={mode === "view" ? "is-on" : ""} aria-pressed={mode === "view"} onClick={() => setMode("view")}>View estate</button>
        <button type="button" className={mode === "add" ? "is-on" : ""} aria-pressed={mode === "add"} onClick={enterAdd}>Add or upgrade</button>
      </div>

      {mode === "view" ? (
        <FirmBuildingExplorer
          lens="infrastructure"
          estate={estate}
          ops={ops}
          onAdd={enterAdd}
          addLabel={estate.currentHost?.lifecycle === "legacy" ? "Set up a hosting platform" : "Add or upgrade platform"}
        />
      ) : (
      <>
      <div className={`studio-command${consoleOpen ? "" : " is-console-closed"}`}>
        <aside className="studio-rail" aria-label="Infrastructure platforms">
          <div className="studio-rail__head">
            <span className="studio-kicker">Platforms</span>
            <span className="studio-rail__sub">{model.options.length} live infrastructure options</span>
          </div>
          {model.groups.map((group) => (
            <section key={group.key} className="studio-group" aria-label={group.name}>
              <h2>{group.name}</h2>
              <div className="studio-part-list">
                {group.options.map((option) => {
                  const buy = buyForOption(plan, option.id);
                  const saved = buyForOption(livePlan, option.id) || option.buy;
                  const badge = option.status === "live" ? "Live"
                    : option.status === "locked" ? "Locked"
                      : saved ? "Provisioning"
                        : buy ? "Draft" : "Available";
                  return (
                    <button
                      key={option.id}
                      type="button"
                      className={`studio-part is-${option.status}${selectedKey === option.id ? " is-selected" : ""}`}
                      aria-pressed={selectedKey === option.id}
                      data-option-key={option.id}
                      data-status={option.status}
                      data-group={option.group}
                      onClick={() => selectOption(option.id)}
                    >
                      <span className="studio-part__name" title={option.fullLabel || option.label}>{option.label}</span>
                      <span className={`studio-part__status is-${option.status}`}>{badge}</span>
                    </button>
                  );
                })}
              </div>
            </section>
          ))}
        </aside>

        <main className="studio-world">
          <div className="workbench-top">
            <div>
              <span className="studio-kicker">Architecture workbench</span>
              <strong className="workbench-title">{selectedOption ? selectedOption.label : "No platform selected"}</strong>
            </div>
            <div className="workbench-top__side">
              {selectedOption ? (
                <div className="workbench-status">
                  <span className={`workbench-state is-${lifecycle}`}>{lifecycleText()}</span>
                  <span className="workbench-current">Current firm platform: {model.currentPlatformLabel}</span>
                </div>
              ) : null}
              {!consoleOpen ? (
                <button type="button" className="workbench-reopen" onClick={() => setConsoleOpen(true)}>
                  Show configuration
                </button>
              ) : null}
            </div>
          </div>

          <div className="workbench-lifecycle" role="group" aria-label="Platform lifecycle">
            {[
              ["configure", "Configure", ["available", "draft", "locked"]],
              ["provisioning", "Provisioning", ["provisioning"]],
              ["online", "Online · Ready", ["online"]],
            ].map(([key, label, states]) => (
              <span key={key} className={`workbench-step${states.includes(lifecycle) ? " is-current" : ""}`} aria-current={states.includes(lifecycle) ? "step" : undefined}>
                {label}
              </span>
            ))}
            {selectedOption && lifecycle === "provisioning" ? (
              <span className="studio-golive">Scheduled go-live: round {lifecycleReadyRound ?? "—"}</span>
            ) : null}
          </div>

          {sceneFailed ? (
            <div className="studio-fallback" role="region" aria-label="Platform workbench fallback">
              <div>
                <h2>Platforms</h2>
                <div className="studio-fallback__list">
                  {model.options.map((option) => (
                    <button key={option.id} type="button" onClick={() => selectOption(option.id)}>{option.label} · {option.status}</button>
                  ))}
                </div>
              </div>
              <div>
                <h2>{selectedOption ? `${selectedOption.label} modules` : "Modules"}</h2>
                {selectedOption ? (
                  <div className="studio-fallback__list">
                    {selectedOption.addons.map((addon) => (
                      <button key={addon.key} type="button" onClick={() => toggleAddon(addon.key)}>
                        {Number(addons?.[addon.key] || 0) > 0 ? "Installed" : "Install"}: {addon.label} · {Number(addons?.[addon.key] || 0)}%
                      </button>
                    ))}
                  </div>
                ) : <p>Select a platform.</p>}
              </div>
            </div>
          ) : (
            <div className="workbench-wrap">
              <PlatformWorkbench3D
                option={selectedOption}
                tierKey={tierKey}
                addons={addons}
                lifecycle={lifecycle || "available"}
                onToggleAddon={toggleAddon}
                onFail={() => setSceneFailed(true)}
              />
              {selectedOption ? (
                <div className="workbench-legend" aria-label="Installed modules">
                  {(selectedOption.addons || []).map((addon) => {
                    const level = Number(addons?.[addon.key] || 0);
                    return (
                      <span key={addon.key} className={level > 0 ? "is-on" : ""}>
                        <i style={{ background: ADDON_COLOR[addon.key] || "#5b8def" }} />
                        {addon.label} <b>{level > 0 ? `${level}%` : "not installed"}</b>
                      </span>
                    );
                  })}
                </div>
              ) : null}
              {selectedOption ? (
                <div className="workbench-apps" aria-label="Application layer">
                  <strong>Applications</strong>
                  {appsUnlocked ? (
                    <>
                      <div className="workbench-apps__list">
                        {model.hostedApps.length ? model.hostedApps.slice(0, 6).map((app) => (
                          <span key={app.id}>{app.label} · {app.status === "inherited" ? "Inherited" : app.status === "live" ? "Live" : "On order"}</span>
                        )) : <span>No applications live or on order yet.</span>}
                      </div>
                      <button type="button" className="studio-link" onClick={() => navigate("/applications")}>Open Applications</button>
                    </>
                  ) : (
                    <span className="workbench-apps__locked">
                      {isHosting ? "Applications unlock when this platform is online." : "Application hosting uses a base platform."}
                    </span>
                  )}
                </div>
              ) : null}
            </div>
          )}
        </main>

        {consoleOpen ? (
        <aside className="studio-console" aria-label="Platform configuration">
          <div className="studio-console__toolbar">
            {selectedOption && selectedOption.status !== "live" && selectedOption.status !== "locked" ? (
              <button type="button" className="studio-console__expand" onClick={() => setSettingsOpen(true)}>
                Open settings in large panel
              </button>
            ) : <span className="studio-console__toolbar-spacer" />}
            <button type="button" className="studio-console__close" aria-label="Close configuration" onClick={() => setConsoleOpen(false)}>× Close</button>
          </div>
          {selectedOption ? renderSettings() : (
            <div className="studio-console__empty">
              <span className="studio-kicker">Configuration</span>
              <h2>Select a platform</h2>
              <p>Choose a base hosting platform or a shared platform from the left to set it up.</p>
            </div>
          )}
        </aside>
        ) : null}
      </div>

      <section className="studio-tray" aria-label="Plan tray">
        <div className="studio-plan">
          <div className="studio-plan__head">
            <span className="studio-kicker">Plan tray</span>
            <span className="studio-rail__sub">{infraBuys.length} infrastructure item{infraBuys.length === 1 ? "" : "s"} this round</span>
          </div>
          <ul className="studio-plan-list">
            {infraBuys.length ? infraBuys.map((buy) => {
              const product = allProducts[buy.option];
              const option = model.optionByKey[buy.option];
              const saved = livePlan.buys.some((row) => row.option === buy.option);
              const state = planItemState(buy);
              return (
                <li key={buy.option} className={saved ? "is-saved" : "is-draft"} data-option-key={buy.option}>
                  <strong>{option?.label || product?.name || buy.option}</strong>
                  <span>{state}</span>
                  <span>{saved && state === "Provisioning" ? `Ready round ${option?.readyRound ?? "—"}` : `Ready round ${option?.readyRound ?? option?.goliveRound ?? "—"}`}</span>
                  {option?.capexText ? <span>{option.capexText}</span> : null}
                </li>
              );
            }) : <li className="studio-plan-empty">No infrastructure platforms or modules in this round plan.</li>}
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

      {settingsOpen && selectedOption ? (
        <div
          className="studio-settings-overlay"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setSettingsOpen(false);
          }}
        >
          <div className="studio-settings-modal" role="dialog" aria-modal="true" aria-label="Platform settings">
            <div className="studio-settings-modal__head">
              <div>
                <span className="studio-kicker">Platform settings</span>
                <h2>{selectedOption.label}</h2>
              </div>
              <button type="button" className="studio-settings-modal__close" aria-label="Close settings" onClick={() => setSettingsOpen(false)}>× Close</button>
            </div>
            <div className="studio-settings-modal__body">{renderSettings()}</div>
            <div className="studio-settings-modal__foot">
              <span>Changes stay in this round&apos;s draft until you save the plan.</span>
              <button type="button" className="studio-settings-modal__done" onClick={() => setSettingsOpen(false)}>Done</button>
            </div>
          </div>
        </div>
      ) : null}
      </>
      )}
    </div>
  );
}
