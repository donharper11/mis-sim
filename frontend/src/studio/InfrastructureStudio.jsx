/* eslint-disable react/prop-types */
import { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { DesignPageHeader } from "../components/DesignShell.jsx";
import { buildStudioModel, buyForOption, buyKey, studioPlanFromLive } from "../world/studioModel.js";
import { buildBuildingOperations, buildEstateModel } from "../world/estateModel.js";
import { RackDiagram } from "../visuals/MobileDiagram.jsx";
import FirmBuildingExplorer from "../visuals/FirmBuildingExplorer.jsx";
import PlatformWorkbench3D from "./PlatformWorkbench3D.jsx";
import "./InfrastructureStudio.css";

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

function useCompactLayout() {
  const [compact, setCompact] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.matchMedia?.("(max-width: 760px)")?.matches || false;
  });
  useEffect(() => {
    if (typeof window === "undefined") return undefined;
    const query = window.matchMedia("(max-width: 760px)");
    const sync = () => setCompact(query.matches);
    sync();
    query.addEventListener?.("change", sync);
    return () => query.removeEventListener?.("change", sync);
  }, []);
  return compact;
}

function InstallBayBoard({ option, tierKey, lifecycle, addons, onToggleAddon, disabled }) {
  if (!option) {
    return (
      <div className="install-bay install-bay--empty">
        <strong>Select a platform</strong>
        <span>Choose a product from the catalogue to configure it.</span>
      </div>
    );
  }
  const tierLabel = (option.tiers || []).find((row) => row.key === tierKey)?.label || tierKey || "Standard";
  const modules = option.addons || [];
  return (
    <div className="install-bay" aria-label="Optional capabilities">
      <div className="install-bay__head">
        <div>
          <span className="studio-kicker">{option.category}</span>
          <strong>{option.label}</strong>
        </div>
        <div className="install-bay__tags">
          <span>{tierLabel}</span>
          <span className={`studio-badge is-${lifecycle}`}>{LIFECYCLE_LABEL[lifecycle] || lifecycle}</span>
        </div>
      </div>
      <div className={`install-bay__chassis is-${lifecycle}`}>
        <div className="install-bay__plate">
          <span>Add-ons</span>
          <span>{modules.filter((addon) => Number(addons?.[addon.key] || 0) > 0).length} / {modules.length} add-ons enabled</span>
        </div>
        <div className="install-bay__bays">
          {modules.length ? modules.map((addon, index) => {
            const level = Number(addons?.[addon.key] || 0);
            const band = addonBand(addon, level);
            const installed = level > 0;
            return (
              <button
                key={addon.key}
                type="button"
                className={`install-bay__bay${installed ? " is-installed" : ""}`}
                style={{ "--bay-color": ADDON_COLOR[addon.key] || "#5b8def" }}
                aria-pressed={installed}
                aria-label={`${installed ? "Remove" : "Install"} ${addon.label}`}
                disabled={disabled}
                onClick={() => onToggleAddon(addon.key)}
              >
                <span className="install-bay__slot">{installed ? `${index + 1}` : "+"}</span>
                <span className="install-bay__copy">
                  <strong>{addon.label}</strong>
                  <small>{addon.description}</small>
                  <em>{installed ? `${level}%${band ? ` · ${band.label}` : ""}` : "Tap to install"}</em>
                </span>
              </button>
            );
          }) : <p className="install-bay__none">No add-ons are available for this platform.</p>}
        </div>
      </div>
      <p className="install-bay__hint">Tap an add-on to enable or remove it. Adjust its level in the configuration panel.</p>
    </div>
  );
}

export default function InfrastructureStudio({ live, onSave }) {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const compact = useCompactLayout();
  const model = useMemo(() => buildStudioModel(live), [live]);
  const estate = useMemo(() => buildEstateModel(live), [live]);
  const ops = useMemo(() => buildBuildingOperations(live), [live]);
  const allProducts = useMemo(() => Object.fromEntries((live?.products || []).map((product) => [product.id, product])), [live]);
  const savedPlan = useMemo(() => studioPlanFromLive(live), [live]);
  const rawView = searchParams.get("view");
  const activeView = rawView === "estate" || rawView === "workbench" ? rawView : null;
  const [selectedKey, setSelectedKey] = useState(() => {
    const requested = searchParams.get("product");
    return model.optionByKey[requested]?.id || null;
  });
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
  const [flat, setFlat] = useState(false);
  const [consoleOpen, setConsoleOpen] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [workbenchView, setWorkbenchView] = useState({ name: "quarter", token: 0 });

  useEffect(() => {
    setSettingsOpen(false);
  }, [activeView]);

  useEffect(() => {
    if (!settingsOpen) return undefined;
    function onKeyDown(event) {
      if (event.key === "Escape") setSettingsOpen(false);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [settingsOpen]);

  useEffect(() => {
    if (!activeView) return undefined;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    function onKeyDown(event) {
      if (event.key === "Escape" && !settingsOpen) setSearchParams({}, { replace: true });
    }
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [activeView, settingsOpen, setSearchParams]);

  useEffect(() => {
    setWorkbenchView((current) => ({ name: "quarter", token: current.token + 1 }));
  }, [selectedKey]);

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
  const savedInfraBuys = useMemo(() => savedPlan.buys.filter((buy) => {
    const product = allProducts[buy.option];
    return !product || product.assetClass === "infrastructure";
  }), [savedPlan, allProducts]);
  const onlineItems = useMemo(() => (estate?.items || []).filter((item) => item.lifecycle === "online"), [estate]);
  const provisioningItems = useMemo(() => (estate?.items || []).filter((item) => item.lifecycle === "provisioning"), [estate]);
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

  function defaultRolloutKey() {
    const rows = live?.rollouts || [];
    return rows.some((row) => row.key === "role") ? "role" : (rows[0]?.key || "");
  }

  function defaultCutoverKey() {
    const rows = live?.cutovers || [];
    return rows.some((row) => row.key === "phased") ? "phased" : (rows[0]?.key || "");
  }

  function addOrUpdatePlan() {
    if (!selectedOption || held || !selectedOption.editable) return;
    const trainShare = shareOf(train) ?? 1;
    const licenceShare = shareOf(licences) ?? 1;
    const rolloutValue = rollout || defaultRolloutKey();
    const cutoverValue = cutover || defaultCutoverKey();
    if (!rolloutValue || !cutoverValue) {
      setLocalError("This case has no rollout or cut-over options.");
      return;
    }
    const existing = buyForOption(plan, selectedOption.id) || {};
    const nextBuy = {
      ...existing,
      option: selectedOption.id,
      rollout: rolloutValue,
      cutover: cutoverValue,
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

  function openView(name) {
    if (name === "workbench") {
      setConsoleOpen(true);
      if (!(selectedKey && model.optionByKey[selectedKey]?.status === "available")) {
        const available = model.options.find((option) => option.status === "available" && option.hosting)
          || model.options.find((option) => option.status === "available");
        if (available) setSelectedKey(available.id);
      }
    }
    setSearchParams({ view: name }, { replace: true });
  }

  function closeView() {
    setSettingsOpen(false);
    setSearchParams({}, { replace: true });
  }

  function enterAdd() {
    openView("workbench");
  }

  function chooseWorkbenchView(name) {
    setWorkbenchView((current) => ({ name, token: current.token + 1 }));
  }

  function renderSettings() {
    return (
      <>
        <div className="studio-console__head">
          <span className="studio-kicker">{selectedOption.hosting ? "Hosting" : "Shared service"}</span>
          <h2 className="studio-console__title">{selectedOption.label}</h2>
          <div className="studio-console__meta">
            <span className={`studio-badge is-${lifecycle}`} data-lifecycle={lifecycle}>{LIFECYCLE_LABEL[lifecycle]}</span>
            {selectedOption.statusText ? <span>{selectedOption.statusText}</span> : null}
          </div>
          {selectedOption.blocker ? <p className="studio-warn">Blocked: {selectedOption.blocker}</p> : null}
        </div>

        {selectedOption.status === "locked" ? (
          <section className="studio-section">
            <h3>Locked platform</h3>
            <p className="studio-warn">{selectedOption.statusText || selectedOption.blocker || "This platform is not available yet."}</p>
          </section>
        ) : (
          <section className="studio-section" aria-label="Modules and configuration">
            <h3>Add-ons</h3>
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
                          <small>{addon.description}</small>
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
            </fieldset>
            {!(selectedOption.addons || []).length ? <p className="studio-muted">No add-ons are available for this platform.</p> : null}
          </section>
        )}
      </>
    );
  }

  return (
    <div className="studio-page">
      <DesignPageHeader
        icon="infrastructure"
        title="IT infrastructure"
        subtitle="Review what is running, what is provisioning, and open the estate overview or the configuration workbench."
      />

      <section className="studio-landing" aria-label="Infrastructure estate overview">
        {compact && (
          <button type="button" className="studio-rack-preview" aria-label="Inspect hosting platform in estate" onClick={() => openView("estate")}>
            <RackDiagram option={estate.currentHost} addons={estate.currentHost?.asBuilt.addons} />
          </button>
        )}
        <p className="studio-landing__note">Product names illustrate the business case. Prices, implementation times and performance are simulation assumptions.</p>
        <div className="studio-landing__summary">
          <article className="studio-summary-card">
            <span className="studio-kicker">Hosting platform</span>
            <strong>{estate.currentHost?.label || "Legacy server room"}</strong>
            <p>
              {estate.currentHost
                ? estate.currentHost.legacy
                  ? "Inherited baseline still carrying firm operations"
                  : estate.currentHost.lifecycle === "online"
                    ? `Online · Ready${estate.currentHost.liveRound ? ` since round ${estate.currentHost.liveRound}` : ""}`
                    : "Provisioning / installing"
                : "No managed hosting platform yet"}
            </p>
          </article>
          <article className="studio-summary-card">
            <span className="studio-kicker">Running platforms</span>
            <strong>{onlineItems.length}</strong>
            <p>{onlineItems.length ? onlineItems.slice(0, 2).map((item) => item.label).join(" · ") : "No managed platforms online yet"}</p>
          </article>
          <article className="studio-summary-card">
            <span className="studio-kicker">Installing / on order</span>
            <strong>{provisioningItems.length}</strong>
            <p>{provisioningItems.length ? provisioningItems.slice(0, 2).map((item) => `${item.label}${item.readyRound ? ` · round ${item.readyRound}` : ""}`).join(" · ") : "Nothing currently provisioning"}</p>
          </article>
          <article className="studio-summary-card">
            <span className="studio-kicker">Saved plan</span>
            <strong>{savedInfraBuys.length}</strong>
            <p>{savedInfraBuys.length ? savedInfraBuys.slice(0, 2).map((buy) => model.optionByKey[buy.option]?.label || buy.option).join(" · ") : "No saved infrastructure decisions yet"}</p>
          </article>
        </div>

        <div className="studio-action-cards">
          <button type="button" className="studio-action-card" aria-label="View estate" aria-haspopup="dialog" onClick={() => openView("estate")}>
            <span className="studio-action-card__tag">Fixed isometric overview</span>
            <span className="studio-action-card__title">View estate</span>
            <span className="studio-action-card__copy">See the rack room as a readable overview: what is online, what is provisioning, and how the estate supports the firm.</span>
            <span className="studio-action-card__cta">Open View estate →</span>
          </button>
          <button type="button" className="studio-action-card studio-action-card--primary" aria-label="Add or upgrade" aria-haspopup="dialog" onClick={() => openView("workbench")}>
            <span className="studio-action-card__tag">Product configuration</span>
            <span className="studio-action-card__title">Add or upgrade</span>
            <span className="studio-action-card__copy">Open the full-screen workbench to choose a platform, select add-ons and save this round&apos;s configuration.</span>
            <span className="studio-action-card__cta">Open workbench →</span>
          </button>
        </div>
        <p className="studio-landing__note">Both experiences open in a focused window. Use Close or Escape to return to this overview.</p>
      </section>

      {activeView ? (
        <div
          className="studio-overlay"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeView();
          }}
        >
          <div
            className={`studio-modal studio-modal--${activeView}`}
            role="dialog"
            aria-modal="true"
            aria-label={activeView === "estate" ? "View estate" : "Add or upgrade workbench"}
          >
            <header className="studio-modal__head">
              <div>
                <span className="studio-kicker">IT infrastructure</span>
                <h2>{activeView === "estate" ? "View estate" : "Add or upgrade workbench"}</h2>
                <p>
                  {activeView === "estate"
                    ? "Fixed isometric overview of the estate and what it is driving."
                    : "Choose a platform, select add-ons and save this round's configuration."}
                </p>
              </div>
              <div className="studio-modal__head-actions">
                <button
                  type="button"
                  className="studio-modal__switch"
                  onClick={() => openView(activeView === "estate" ? "workbench" : "estate")}
                >
                  {activeView === "estate" ? "Add or upgrade" : "View estate"}
                </button>
                <button type="button" className="studio-modal__close" aria-label="Close" onClick={closeView}>× Close</button>
              </div>
            </header>
            <div className="studio-modal__body">
              {activeView === "estate" ? (
                <FirmBuildingExplorer
                  lens="infrastructure"
                  estate={estate}
                  ops={ops}
                  onAdd={enterAdd}
                  addLabel={estate.currentHost?.lifecycle === "legacy" ? "Set up a hosting platform" : "Add or upgrade platform"}
                  fill
                />
              ) : (
      <>
      <div className={`studio-command${consoleOpen ? "" : " is-console-closed"}`}>
        <aside className="studio-rail" aria-label="Infrastructure platforms">
          <div className="studio-rail__head">
            <span className="studio-kicker">Platforms</span>
            <span className="studio-rail__sub">{model.options.length} products</span>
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
              <span className="studio-kicker">IT infrastructure</span>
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
              {selectedOption && (selectedOption.editable || selectedBuy) ? (
                <div className="workbench-plan-actions">
                  {selectedOption.editable ? (
                    <button type="button" className="studio-add" disabled={held} onClick={addOrUpdatePlan}>
                      {selectedBuy ? "Update plan item" : "Add to plan"}
                    </button>
                  ) : null}
                  {selectedBuy ? (
                    <button type="button" className="studio-remove" disabled={held} onClick={removeFromPlan}>
                      Remove from plan
                    </button>
                  ) : null}
                </div>
              ) : null}
              {localError ? <p className="studio-error workbench-error" role="alert">{localError}</p> : null}
            </div>
          </div>

          {selectedOption && (
            <div className="studio-product">
              <strong>{selectedOption.category}</strong> {selectedOption.vendor && <span> · {selectedOption.vendor}</span>}
              <p>{selectedOption.summary}</p>
              <details key={selectedOption.id}>
                <summary>Costs, requirements and uses</summary>
                <dl>
                  <dt>Base investment</dt><dd>{selectedOption.capexText} · {selectedOption.capexNote}</dd>
                  <dt>Operations</dt><dd>{selectedOption.opexText}</dd>
                  <dt>Implementation</dt><dd>{selectedOption.leadText}</dd>
                  <dt>Requirements</dt>
                  <dd>{[selectedOption.objectiveGate, ...selectedOption.requiresLive.map(group => (group.join(" or ") + " must be live"))].filter(Boolean).join(". ") || "No prior investment required"}</dd>
                  {selectedOption.relatedProducts.length > 0 && <><dt>Related investments</dt><dd>{selectedOption.relatedProducts.join(", ")}. Additional requirements may apply.</dd></>}
                  {selectedOption.relatedLabs.length > 0 && <><dt>IT Lab when live</dt><dd>{selectedOption.relatedLabs.join(", ")}</dd></>}
                  {selectedOption.capabilities.length > 0 && <><dt>Case capabilities</dt><dd>{selectedOption.capabilities.join(" · ")}</dd></>}
                </dl>
                <p>Base costs exclude add-ons. The model illustrates business capabilities. Add-ons represent services and features.</p>
              </details>
            </div>
          )}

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

          {sceneFailed && !compact ? (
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
            <div className={`workbench-wrap${compact ? " is-compact" : ""}`}>
              {compact ? (
                <div className="workbench-mobile-stage">
                  {sceneFailed || flat ? (
                    <RackDiagram option={selectedOption} addons={addons} />
                  ) : (
                    <PlatformWorkbench3D
                      option={selectedOption}
                      tierKey={tierKey}
                      addons={addons}
                      lifecycle={lifecycle || "available"}
                      viewPreset={workbenchView.name}
                      viewToken={workbenchView.token}
                      onToggleAddon={toggleAddon}
                      onFail={() => setSceneFailed(true)}
                    />
                  )}
                </div>
              ) : (
                <PlatformWorkbench3D
                  option={selectedOption}
                  tierKey={tierKey}
                  addons={addons}
                  lifecycle={lifecycle || "available"}
                  viewPreset={workbenchView.name}
                  viewToken={workbenchView.token}
                  onToggleAddon={toggleAddon}
                  onFail={() => setSceneFailed(true)}
                />
              )}
              {!sceneFailed ? (
                <div className="workbench-viewbar" role="group" aria-label="Workbench camera views">
                  {compact && <button type="button" className="workbench-viewbtn" onClick={() => setFlat(!flat)}>
                    {flat ? "Show 3D" : "Show 2D"}
                  </button>}
                  {(!compact || !flat) && [
                    ["quarter", "Quarter"],
                    ["front", "Front"],
                    ["cutaway", "Cutaway"],
                    ["top", "Top"],
                  ].map(([key, label]) => (
                    <button
                      key={key}
                      type="button"
                      className={`workbench-viewbtn${workbenchView.name === key ? " is-on" : ""}`}
                      aria-pressed={workbenchView.name === key}
                      aria-label={`${label} view`}
                      onClick={() => chooseWorkbenchView(key)}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              ) : null}
              {compact ? (
                <InstallBayBoard
                  option={selectedOption}
                  tierKey={tierKey}
                  lifecycle={lifecycle || "available"}
                  addons={addons}
                  onToggleAddon={toggleAddon}
                  disabled={held || !selectedOption?.editable}
                />
              ) : null}
              {!compact && selectedOption ? (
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
          </div>
        </div>
      ) : null}
    </div>
  );
}
