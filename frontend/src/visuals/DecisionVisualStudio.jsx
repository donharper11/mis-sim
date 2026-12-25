/* eslint-disable react/prop-types */
import { useMemo, useState } from "react";
import DeviceGlyph from "./DeviceGlyph.jsx";
import DeviceStage3D from "./DeviceStage3D.jsx";
import { buildShowcaseItems } from "./deviceModels.js";
import studioCss from "./DecisionVisualStudio.css?raw";

const KIND_COPY = {
  infrastructure: {
    title: "Interactive estate studio",
    blurb: "Servers, desktops, networks and data platforms. Click a device card to bring it into the 3D stage, flip its power to see the lights and status screen change, and add an available option to this round's plan.",
    allLabel: "View all infrastructure",
  },
  applications: {
    title: "Interactive application studio",
    blurb: "The systems people use to run the firm. Click a card to inspect it in 3D, switch power on or off as a preview, and add an available application to this round's plan.",
    allLabel: "View all applications",
  },
};

export default function DecisionVisualStudio({ kind = "infrastructure", live, vals = {}, onOpenStrategy }) {
  const [selectedId, setSelectedId] = useState("");
  const [poweredMap, setPoweredMap] = useState({});
  const items = useMemo(() => buildShowcaseItems(kind, live), [kind, live]);
  const selected = useMemo(
    () => items.find((item) => item.id === selectedId) || items[0] || null,
    [items, selectedId],
  );
  const copy = KIND_COPY[kind] || KIND_COPY.infrastructure;
  const locked = Boolean(vals.planLocked || live?.locked);
  const saving = Boolean(vals.planSaving);
  const busy = locked || saving;
  const isPowered = (id) => poweredMap[id] !== false;
  const togglePower = (id) => {
    if (!id) return;
    setPoweredMap((prev) => ({ ...prev, [id]: prev[id] === false ? true : false }));
  };
  const selectedPowered = selected ? isPowered(selected.id) : true;
  const blockReason = locked ? "This round is locked. Decisions are read-only." : "";

  const runQuickAdd = (item) => {
    if (busy || !item?.productId) return;
    if (typeof vals.planQuickAdd === "function") vals.planQuickAdd(item.productId);
    else vals.planAdd?.();
  };
  const runQuickRemove = (item) => {
    if (busy || !item?.productId) return;
    vals.planQuickRemove?.(item.productId);
  };
  const runConfigure = (item) => {
    if (busy || !item?.productId) return;
    if (typeof vals.planQuickConfigure === "function") vals.planQuickConfigure(item.productId);
    else vals.planAdd?.();
  };
  const openExisting = () => vals.planViewExisting?.();
  const openWizard = () => vals.planAdd?.();

  const runPrimary = (item) => {
    if (!item) return;
    if (item.status === "available") runQuickAdd(item);
    else if (item.status === "planned") runQuickRemove(item);
    else if (item.status === "locked") onOpenStrategy?.();
    else openExisting();
  };

  const renderStagePrimary = () => {
    if (!selected) return null;
    if (selected.status === "locked") {
      return (
        <button type="button" className="vis-btn" onClick={() => onOpenStrategy?.()}>
          Open Strategy
        </button>
      );
    }
    return (
      <button
        type="button"
        className={`vis-btn ${selected.status === "planned" ? "vis-btn--danger" : "vis-btn--primary"}`}
        disabled={busy && selected.status !== "installed" && selected.status !== "owned"}
        onClick={() => runPrimary(selected)}
      >
        {selected.status === "available" ? (saving ? "Saving…" : "Add selected to plan")
          : selected.status === "planned" ? (saving ? "Saving…" : "Remove selected")
            : "View existing estate"}
      </button>
    );
  };

  const renderCardAction = (item) => {
    if (item.status === "locked") {
      return (
        <button type="button" className="vis-btn" disabled title={item.gateText}>
          Needs objective
        </button>
      );
    }
    return (
      <button
        type="button"
        className={`vis-btn ${item.status === "available" ? "vis-btn--primary" : ""} ${item.status === "planned" ? "vis-btn--danger" : ""}`}
        disabled={busy && item.status === "planned"}
        onClick={() => runPrimary(item)}
      >
        {item.status === "available" ? (saving ? "Saving…" : "Add to plan")
          : item.status === "planned" ? "Remove"
            : "View estate"}
      </button>
    );
  };

  return (
    <section className="vis-studio" aria-label="Interactive visual studio">
      <style>{studioCss}</style>
      <div className="vis-hero">
        <div className="vis-stage-card">
          <div className="vis-stage-head">
            <div>
              <p className="vis-eyebrow">Interactive 3D · {copy.title}</p>
              <h3>{selected ? selected.name : "Choose a system to explore"}</h3>
            </div>
            <span className={`vis-status-pill ${selectedPowered ? "is-on" : "is-off"}`}>
              <i />{selectedPowered ? "Power on" : "Power off"}
            </span>
          </div>
          <div className="vis-stage">
            <DeviceStage3D
              item={selected}
              powered={selectedPowered}
              onTogglePower={() => selected && togglePower(selected.id)}
            />
            <div className="vis-stage-caption">
              <span>Drag to rotate · click the device or power button</span>
              <span>{selected?.modelLabel || ""}</span>
            </div>
          </div>
          <div className="vis-stage-actions">
            <button
              type="button"
              className={`vis-btn vis-btn--power ${selectedPowered ? "is-on" : "is-off"}`}
              aria-pressed={selectedPowered}
              disabled={!selected}
              onClick={() => selected && togglePower(selected.id)}
            >
              <i />{selectedPowered ? "Power off" : "Power on"}
            </button>
            {renderStagePrimary()}
            {blockReason ? <span className="vis-stage-note">{blockReason}</span> : null}
          </div>
          <p className="vis-stage-note">
            Power is a visual preview only and does not change the firm score. Adding a system saves the same plan decision as the wizard.
          </p>
        </div>

        <aside className="vis-inspector" aria-label="Selected device details">
          {selected ? (
            <>
              <span className={`vis-badge vis-badge--${selected.statusClass}`}>{selected.statusLabel}</span>
              <h3>{selected.name}</h3>
              <p className="vis-inspector-meta">{selected.meta}</p>
              <p className="vis-inspector-summary">{selected.summary}</p>
              <div className="vis-inspector-facts">
                {selected.facts.slice(0, 4).map((fact) => (
                  <div className="vis-fact" key={fact.label}>
                    <span>{fact.label}</span>
                    <strong>{fact.value}</strong>
                  </div>
                ))}
              </div>
              {selected.gateText ? <p className="vis-lock-note">{selected.gateText}</p> : null}
              <div className="vis-inspector-actions">
                <button
                  type="button"
                  className={`vis-btn vis-btn--power ${selectedPowered ? "is-on" : "is-off"}`}
                  aria-pressed={selectedPowered}
                  onClick={() => togglePower(selected.id)}
                >
                  <i />{selectedPowered ? "Power off" : "Power on"}
                </button>
                {selected.status === "available" ? (
                  <button type="button" className="vis-btn" disabled={busy} onClick={() => runConfigure(selected)}>
                    Configure options
                  </button>
                ) : null}
                {selected.status === "locked" ? (
                  <button type="button" className="vis-btn" onClick={() => onOpenStrategy?.()}>
                    Open Strategy
                  </button>
                ) : null}
                {selected.status === "planned" ? (
                  <button type="button" className="vis-btn vis-btn--danger" disabled={busy} onClick={() => runQuickRemove(selected)}>
                    Remove from plan
                  </button>
                ) : null}
              </div>
            </>
          ) : (
            <p className="vis-card-meta">No devices are available to show in this round.</p>
          )}
        </aside>
      </div>

      {vals.planError ? <p className="vis-msg vis-msg--err" role="alert">{vals.planError}</p> : null}
      {vals.planMsg ? <p className="vis-msg vis-msg--ok" role="status">{vals.planMsg}</p> : null}

      <div className="vis-cards-head">
        <div>
          <p className="vis-eyebrow">Pick a device</p>
          <h3>Installed estate and available options</h3>
          <p className="vis-card-meta">{copy.blurb}</p>
        </div>
        <div className="vis-stage-actions">
          <button type="button" className="vis-btn" onClick={openExisting}>{copy.allLabel}</button>
          <button type="button" className="vis-btn vis-btn--primary" disabled={locked} onClick={openWizard}>
            Open add wizard
          </button>
        </div>
      </div>

      {items.length ? (
        <div className="vis-card-grid">
          {items.map((item) => {
            const on = isPowered(item.id);
            const active = selected?.id === item.id;
            return (
              <article key={item.id} className={`vis-device-card${active ? " is-selected" : ""}`}>
                <button
                  type="button"
                  className="vis-device-select"
                  aria-pressed={active}
                  onClick={() => setSelectedId(item.id)}
                >
                  <div className="vis-glyph-wrap">
                    <DeviceGlyph model={item.model} powered={on} name={item.name} />
                  </div>
                  <div className="vis-card-badge-row">
                    <span className={`vis-badge vis-badge--${item.statusClass}`}>{item.statusLabel}</span>
                    <span className="vis-card-meta">{item.eyebrow}</span>
                  </div>
                  <span className="vis-card-name">{item.name}</span>
                  <span className="vis-card-meta">{item.meta}</span>
                </button>
                <div className="vis-card-price">{item.priceLine}</div>
                <div className="vis-card-actions">
                  <button
                    type="button"
                    className={`vis-btn vis-btn--power ${on ? "is-on" : "is-off"}`}
                    aria-pressed={on}
                    aria-label={`Power ${on ? "off" : "on"} ${item.name}`}
                    onClick={() => togglePower(item.id)}
                  >
                    <i />{on ? "On" : "Off"}
                  </button>
                  {renderCardAction(item)}
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="vis-empty">No devices are available to show right now. Open the full list or the add wizard to continue.</div>
      )}
    </section>
  );
}
