/* eslint-disable react/prop-types */
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { BuildingDiagram, RackDiagram } from "./MobileDiagram.jsx";
import FirmBuilding3D from "./FirmBuilding3D.jsx";
import PlatformWorkbench3D from "../studio/PlatformWorkbench3D.jsx";
import "./FirmBuilding.css";

const NOOP = () => {};
const LIFECYCLE_TEXT = {
  online: "Online · Ready",
  provisioning: "Provisioning",
  legacy: "Legacy server room",
  available: "Available",
};

function lifecycleLine(item) {
  if (!item) return "";
  if (item.lifecycle === "online") return item.liveRound ? `Online · Ready since round ${item.liveRound}` : "Online · Ready";
  if (item.lifecycle === "provisioning") return `Provisioning / installing · ready round ${item.readyRound ?? "—"}`;
  if (item.lifecycle === "legacy") return "Inherited server room";
  return item.statusText || "Available";
}

function edgeLabel(edge) {
  const bits = [];
  if (edge.label) bits.push(edge.label);
  if (edge.volume_label) bits.push(edge.volume_label);
  return bits.join(" · ");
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

export default function FirmBuildingExplorer({
  lens = "infrastructure",
  estate,
  ops,
  onAdd,
  addLabel = "Add or upgrade platform",
  onOpenInfrastructure,
  openInfrastructureLabel = "Open IT Infrastructure",
  fill = false,
}) {
  const navigate = useNavigate();
  const compact = useCompactLayout();
  const canvasRef = useRef(null);
  const [selectedKey, setSelectedKey] = useState(null);
  const [closeup, setCloseup] = useState(false);
  const [sceneFailed, setSceneFailed] = useState(false);
  const [flat, setFlat] = useState(false);
  const diagram = compact && (sceneFailed || flat);
  const [resetToken, setResetToken] = useState(0);
  const [zoomCmd, setZoomCmd] = useState({ token: 0, factor: 1 });
  const [presetCmd, setPresetCmd] = useState({ token: 0, name: "overview" });

  useEffect(() => {
    setSelectedKey(null);
    setCloseup(false);
    setPresetCmd((current) => ({ token: current.token + 1, name: "overview" }));
  }, [lens]);

  useEffect(() => {
    setSelectedKey((current) => {
      if (!current) return null;
      if (lens === "infrastructure") return estate?.byKey?.[current] ? current : null;
      if (current.startsWith("role:")) return ops?.roles?.some((role) => `role:${role.key}` === current) ? current : null;
      return ops?.nodeById?.[current] ? current : null;
    });
  }, [lens, estate, ops]);

  useEffect(() => {
    function onKeyDown(event) {
      if (event.key === "Escape") {
        setSelectedKey(null);
        setCloseup(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  useEffect(() => {
    if (closeup && compact) canvasRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [closeup, compact]);

  const infraItems = useMemo(() => (lens === "infrastructure" ? estate?.zones.flatMap((zone) => zone.options) || [] : []), [lens, estate]);
  const opsObjects = useMemo(() => {
    if (lens !== "operations" || !ops) return [];
    return [
      ...ops.systems.map((node) => ({ key: node.id, label: node.label, kind: "system" })),
      ...ops.units.map((node) => ({ key: node.id, label: node.label, kind: "unit" })),
      ...ops.externals.map((node) => ({ key: node.id, label: node.label, kind: "external" })),
      ...ops.roles.map((role) => ({ key: `role:${role.key}`, label: `${role.label} · ${role.statusText}`, kind: "role" })),
    ];
  }, [lens, ops]);

  const selectedItem = lens === "infrastructure" && selectedKey ? estate?.byKey?.[selectedKey] || null : null;
  const selectedNode = lens === "operations" && selectedKey && !selectedKey.startsWith("role:") ? ops?.nodeById?.[selectedKey] || null : null;
  const selectedRole = lens === "operations" && selectedKey?.startsWith("role:") ? ops?.roles.find((role) => `role:${role.key}` === selectedKey) || null : null;
  const canCloseup = lens === "infrastructure" && selectedItem && !selectedItem.legacy;
  const hasPanel = Boolean(selectedItem || selectedNode || selectedRole);
  const firmName = estate?.firmName || ops?.firmName || "";
  const presets = useMemo(() => {
    if (lens === "infrastructure") {
      return [{ key: "overview", label: "Overview" }, ...(estate?.zones || []).map((zone) => ({ key: zone.key, label: zone.label }))];
    }
    return [
      { key: "overview", label: "Overview" },
      { key: "flow", label: "Value chain" },
      { key: "systems", label: "Systems" },
      { key: "control", label: "Control room" },
    ];
  }, [lens, estate]);

  const compactGroups = useMemo(() => {
    if (lens === "infrastructure") {
      return (estate?.zones || []).map((zone) => ({
        key: zone.key,
        label: zone.label,
        color: zone.color,
        rows: zone.options.map((item) => ({
          key: item.key,
          label: item.label,
          meta: lifecycleLine(item),
          detail: item.legacy ? "" : [item.asBuilt?.tierLabel, item.category].filter(Boolean).join(" · "),
          lifecycle: item.lifecycle,
        })),
      }));
    }
    if (!ops) return [];
    return [
      {
        key: "units",
        label: "Units & external parties",
        rows: [...ops.units, ...ops.externals].map((node) => ({
          key: node.id,
          label: node.label,
          meta: node.status_label || node.kind || "Business node",
          detail: node.kind || "",
        })),
      },
      {
        key: "systems",
        label: "Systems & applications",
        rows: ops.systems.map((node) => ({
          key: node.id,
          label: node.label,
          meta: node.status_label || node.kind || "System",
          detail: node.kind || "",
        })),
      },
      {
        key: "roles",
        label: "Control room roles",
        rows: ops.roles.map((role) => ({
          key: `role:${role.key}`,
          label: role.name,
          meta: role.statusText || role.label || "",
          detail: role.label || "",
        })),
      },
    ];
  }, [lens, estate, ops]);

  function selectKey(key) {
    setSelectedKey(key);
    setCloseup(false);
  }

  function closePanel() {
    setSelectedKey(null);
    setCloseup(false);
  }

  function choosePreset(name) {
    setSelectedKey(null);
    setCloseup(false);
    setPresetCmd((current) => ({ token: current.token + 1, name }));
  }

  function resetView() {
    setSelectedKey(null);
    setCloseup(false);
    setResetToken((value) => value + 1);
    setPresetCmd((current) => ({ token: current.token + 1, name: "overview" }));
  }

  function zoomBy(factor) {
    setZoomCmd((current) => ({ token: current.token + 1, factor }));
  }

  const infraRelations = useMemo(() => {
    if (!selectedKey || !ops) return { flows: [], links: [] };
    const flows = (ops.flows || []).filter((edge) => edge.from === selectedKey || edge.to === selectedKey);
    const links = (ops.links || []).filter((edge) => edge.from === selectedKey || edge.to === selectedKey);
    return { flows, links };
  }, [selectedKey, ops]);

  return (
    <div className={`firm-explorer${fill ? " firm-explorer--fill" : ""}${compact ? " is-compact" : ""}`}>
      <div className="firm-explorer__main">
        <div className={diagram ? "firm-canvas is-diagram" : "firm-canvas"} ref={canvasRef}>
          <div className="firm-overlay-top">
            <div className="firm-overlay-label">
              <span className="firm-kicker">{firmName ? `${firmName} · ` : ""}{lens === "infrastructure" ? "Infrastructure lens" : "Operations lens"}</span>
              <strong>
                {lens === "infrastructure"
                  ? selectedItem ? selectedItem.label : "Shared infrastructure estate"
                  : selectedRole ? selectedRole.name : selectedNode ? selectedNode.label : "Units, flows, systems & control"}
              </strong>
            </div>
            <div className="firm-overlay-actions">
              {lens === "infrastructure" && selectedItem ? (
                <span className={`firm-state is-${selectedItem.lifecycle}`}>{lifecycleLine(selectedItem)}</span>
              ) : null}
              {!closeup && !sceneFailed && !compact ? (
                <div className="firm-viewcontrols">
                  <button type="button" className="firm-zoombtn" aria-label="Zoom in" title="Zoom in" onClick={() => zoomBy(0.82)}>+</button>
                  <button type="button" className="firm-zoombtn" aria-label="Zoom out" title="Zoom out" onClick={() => zoomBy(1.22)}>−</button>
                  <button type="button" className="firm-resetview" onClick={resetView} title="Return the camera to the whole-building overview">Reset view</button>
                </div>
              ) : null}
            </div>
          </div>

          {closeup && canCloseup ? (
            <div className="firm-closeup">
              <div className="firm-closeup__bar">
                <span>Close-up · read-only as-built</span>
                <button type="button" className="firm-btn" onClick={() => setCloseup(false)}>Back to building</button>
              </div>
              <div className="firm-closeup__stage">
                {diagram || sceneFailed ? (
                  <RackDiagram option={selectedItem} addons={selectedItem.asBuilt.addons} />
                ) : <PlatformWorkbench3D
                  option={selectedItem}
                  tierKey={selectedItem.asBuilt.tier || "standard"}
                  addons={selectedItem.asBuilt.addons || {}}
                  lifecycle={selectedItem.lifecycle === "online" ? "online" : "provisioning"}
                  onToggleAddon={NOOP}
                  onFail={() => setSceneFailed(true)}
                />}
              </div>
            </div>
          ) : diagram ? (
            <BuildingDiagram groups={compactGroups} selectedKey={selectedKey} />
          ) : sceneFailed ? (
            <div className="firm-fallback">
              <p>3D building view is unavailable. The estate list remains usable.</p>
              <div className="firm-a11y-visible">
                {(lens === "infrastructure" ? infraItems : opsObjects).map((row) => (
                  <button key={row.key} type="button" onClick={() => selectKey(row.key)}>{row.label}</button>
                ))}
              </div>
            </div>
          ) : (
            <FirmBuilding3D
              lens={lens}
              estate={estate}
              ops={ops}
              firmName={firmName}
              selectedKey={selectedKey}
              onSelect={selectKey}
              onFail={() => setSceneFailed(true)}
              resetToken={resetToken}
              zoomToken={zoomCmd.token}
              zoomFactor={zoomCmd.factor}
              presetToken={presetCmd.token}
              presetName={presetCmd.name}
              onPreset={(name) => setPresetCmd((current) => (current.name === name ? current : { ...current, name }))}
              compact={compact}
            />
          )}

          {!closeup && !compact ? (
            <div className="firm-overlay-bottom">
              <div className="firm-campresets" role="group" aria-label="Camera views">
                {presets.map((preset) => (
                  <button
                    key={preset.key}
                    type="button"
                    className={`firm-presetbtn${presetCmd.name === preset.key ? " is-on" : ""}`}
                    aria-pressed={presetCmd.name === preset.key}
                    onClick={() => choosePreset(preset.key)}
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
              {lens === "infrastructure" ? (
                <div className="firm-zonebar" role="group" aria-label="Infrastructure zones">
                  {(estate?.zones || []).map((zone) => (
                    <button
                      key={zone.key}
                      type="button"
                      className="firm-zonechip"
                      onClick={() => zone.options[0] && selectKey(zone.options[0].key)}
                      disabled={!zone.options.length}
                    >
                      <i style={{ background: `#${Number(zone.color).toString(16).padStart(6, "0")}` }} />
                      {zone.label} <b>{zone.options.length}</b>
                    </button>
                  ))}
                </div>
              ) : (
                <div className="firm-flowbar" aria-label="Material flows">
                  {(ops?.flows || []).slice(0, 5).map((edge) => (
                    <span key={edge.id}>
                      {ops.nodeById[edge.from]?.short_label || ops.nodeById[edge.from]?.label || edge.from}
                      {" → "}
                      {ops.nodeById[edge.to]?.short_label || ops.nodeById[edge.to]?.label || edge.to}
                      {edge.volume_label ? ` · ${edge.volume_label}` : ""}
                    </span>
                  ))}
                </div>
              )}
              <span className="firm-hint">
                {lens === "infrastructure"
                  ? "Use the view buttons to reframe the estate; click a platform to inspect it"
                  : "Use the view buttons to move between value chain, systems and control room; click an object to inspect it"}
              </span>
            </div>
          ) : null}

          <div className="firm-a11y" aria-label={lens === "infrastructure" ? "Infrastructure estate components" : "Operations objects"}>
            {(lens === "infrastructure" ? infraItems : opsObjects).map((row) => (
              <button
                key={row.key}
                type="button"
                className="firm-a11y-btn"
                data-key={row.key}
                data-kind={row.kind || (row.legacy ? "legacy" : "platform")}
                aria-pressed={selectedKey === row.key}
                onClick={() => selectKey(row.key)}
              >
                {row.label}
              </button>
            ))}
          </div>
        </div>

        {compact && !closeup && !sceneFailed ? (
          <div className="firm-mobile-nav">
            <div className="firm-mobile-presets" role="group" aria-label="Camera views">
              <button type="button" className="firm-presetbtn" onClick={() => setFlat(!flat)}>
                {flat ? "Show 3D" : "Show 2D"}
              </button>
              {!flat && presets.map((preset) => (
                <button
                  key={preset.key}
                  type="button"
                  className={`firm-presetbtn${presetCmd.name === preset.key ? " is-on" : ""}`}
                  aria-pressed={presetCmd.name === preset.key}
                  onClick={() => choosePreset(preset.key)}
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>
        ) : null}

        {compact ? (
          <div className="firm-board" aria-label={lens === "infrastructure" ? "Estate overview" : "Operations overview"}>
            {compactGroups.map((group) => (
              <section key={group.key} className="firm-board__group">
                <h3>
                  {group.color != null ? <i style={{ background: `#${Number(group.color || 0).toString(16).padStart(6, "0")}` }} /> : null}
                  {group.label}
                  <span>{group.rows.length}</span>
                </h3>
                {group.rows.length ? (
                  <div className="firm-board__items">
                    {group.rows.map((row) => (
                      <button
                        key={row.key}
                        type="button"
                        className={`firm-board__item${selectedKey === row.key ? " is-selected" : ""}`}
                        data-key={row.key}
                        aria-pressed={selectedKey === row.key}
                        onClick={() => selectKey(row.key)}
                      >
                        <strong>{row.label}</strong>
                        <span className={`firm-board__meta${row.lifecycle ? ` is-${row.lifecycle}` : ""}`}>{row.meta}</span>
                        {row.detail ? <small>{row.detail}</small> : null}
                      </button>
                    ))}
                  </div>
                ) : <p className="firm-muted firm-board__empty">No platforms provisioned in this zone yet.</p>}
              </section>
            ))}
          </div>
        ) : null}

        {hasPanel ? (
        <aside className="firm-panel" aria-label={lens === "infrastructure" ? "Platform state" : "Operations detail"}>
          <button type="button" className="firm-panel__close" aria-label="Close details" onClick={closePanel}>× Close</button>
          {lens === "infrastructure" ? (
            selectedItem ? (
              <>
                <div className="firm-panel__head">
                  <span className="firm-kicker">{selectedItem.legacy ? "Inherited estate" : selectedItem.hosting ? "Base platform (hosting)" : "Shared platform"}</span>
                  <h2>{selectedItem.label}</h2>
                  <div className="firm-meta">
                    <span>{selectedItem.category}</span>
                    {!selectedItem.legacy ? <span>Tier: {selectedItem.asBuilt.tierLabel}</span> : null}
                    <span className={`firm-state is-${selectedItem.lifecycle}`}>{LIFECYCLE_TEXT[selectedItem.lifecycle]}</span>
                  </div>
                  {selectedItem.statusText ? <p className="firm-status-text">{selectedItem.statusText}</p> : null}
                  {selectedItem.summary ? <p className="firm-summary">{selectedItem.summary}</p> : null}
                </div>

                {selectedItem.legacy ? (
                  <section className="firm-section">
                    <h3>Inherited baseline</h3>
                    <p className="firm-muted">No managed shared platforms yet. The firm still runs on its inherited server room.</p>
                    <ul className="firm-list">
                      {(selectedItem.baselineInfra || []).slice(0, 3).map((asset) => (
                        <li key={asset.key}>
                          <strong>{asset.name}</strong>
                          <span>{asset.category}{asset.vendor ? ` · ${asset.vendor}` : ""}</span>
                        </li>
                      ))}
                    </ul>
                    {(selectedItem.baselineInfra || []).length > 3 ? (
                      <details className="firm-details">
                        <summary>View {selectedItem.baselineInfra.length - 3} more inherited assets</summary>
                        <ul className="firm-list">
                          {selectedItem.baselineInfra.slice(3).map((asset) => (
                            <li key={asset.key}>
                              <strong>{asset.name}</strong>
                              <span>{asset.category}{asset.vendor ? ` · ${asset.vendor}` : ""}</span>
                            </li>
                          ))}
                        </ul>
                      </details>
                    ) : null}
                  </section>
                ) : (
                  <>
                    <section className="firm-section">
                      <h3>As-built configuration</h3>
                      <p className="firm-muted">Tier: <strong>{selectedItem.asBuilt.tierLabel}</strong></p>
                      {selectedItem.asBuilt.addonRows.length ? (
                        <ul className="firm-list">
                          {selectedItem.asBuilt.addonRows.map((row) => (
                            <li key={row.key}>
                              <strong>{row.label}</strong>
                              <span>{row.level}%{row.band ? ` · ${row.band}` : ""}</span>
                            </li>
                          ))}
                        </ul>
                      ) : <p className="firm-muted">No add-on modules recorded for this platform.</p>}
                    </section>
                    <section className="firm-section">
                      <h3>Live integrations</h3>
                      {selectedItem.integrations?.length ? (
                        <ul className="firm-list">
                          {selectedItem.integrations.map((dep, index) => (
                            <li key={`${dep.id}-${index}`}>
                              <strong>{dep.otherLabel}</strong>
                              <span>Live · {dep.state === "blocked" ? "Blocked" : "Connected"}{dep.label ? ` · ${dep.label}` : ""}</span>
                            </li>
                          ))}
                        </ul>
                      ) : <p className="firm-muted">No live integrations to other owned platforms.</p>}
                    </section>
                    {selectedItem.hosting ? (
                      <section className="firm-section">
                        <h3>Applications</h3>
                        {selectedItem.lifecycle === "online" ? (
                          <>
                            <p className="firm-muted">
                              {estate.hostedAppSummary?.live || 0} live · {estate.hostedAppSummary?.inherited || 0} inherited · {estate.hostedAppSummary?.onOrder || 0} on order
                            </p>
                            <button type="button" className="firm-btn firm-btn--primary" onClick={() => navigate("/applications")}>Open Applications</button>
                          </>
                        ) : (
                          <p className="firm-muted">Applications unlock when this platform is online{selectedItem.readyRound ? ` in round ${selectedItem.readyRound}` : ""}.</p>
                        )}
                      </section>
                    ) : null}
                  </>
                )}

                <section className="firm-section">
                  <h3>Platform facts</h3>
                  <dl className="firm-facts">
                    {selectedItem.capexText ? <div><dt>Capital</dt><dd>{selectedItem.capexText}</dd></div> : null}
                    {selectedItem.opexText ? <div><dt>Operating</dt><dd>{selectedItem.opexText}</dd></div> : null}
                    {selectedItem.leadText ? <div><dt>Lead time</dt><dd>{selectedItem.leadText}</dd></div> : null}
                    {selectedItem.riskLabel ? <div><dt>Risk</dt><dd>{selectedItem.riskLabel}</dd></div> : null}
                    <div><dt>Firm platform</dt><dd>{estate.currentPlatformLabel}</dd></div>
                  </dl>
                </section>

                <div className="firm-actions">
                  {canCloseup ? (
                    <button type="button" className="firm-btn" onClick={() => setCloseup((value) => !value)}>
                      {closeup ? "Back to building" : "Inspect close-up"}
                    </button>
                  ) : null}
                  {onAdd ? <button type="button" className="firm-btn firm-btn--primary" onClick={onAdd}>{addLabel}</button> : null}
                  {onOpenInfrastructure ? <button type="button" className="firm-btn" onClick={onOpenInfrastructure}>{openInfrastructureLabel}</button> : null}
                </div>
              </>
            ) : (
              <div className="firm-panel__head">
                <span className="firm-kicker">Estate inspector</span>
                <h2>No platform selected</h2>
                <p className="firm-muted">Select an owned platform in the rack room to inspect its as-built state.</p>
              </div>
            )
          ) : selectedRole ? (
            <>
              <div className="firm-panel__head">
                <span className="firm-kicker">Control room role</span>
                <h2>{selectedRole.name}</h2>
                <div className="firm-meta">
                  <span>{selectedRole.label}</span>
                  <span className={`firm-state ${selectedRole.active ? "is-online" : "is-provisioning"}`}>{selectedRole.statusText}</span>
                </div>
                {selectedRole.description ? <p className="firm-summary">{selectedRole.description}</p> : null}
              </div>
              <section className="firm-section">
                <h3>Role details</h3>
                {selectedRole.effect ? <p className="firm-muted">{selectedRole.effect}</p> : null}
                {selectedRole.note ? <p className="firm-muted">{selectedRole.note}</p> : null}
                {selectedRole.sources.length ? (
                  <div className="firm-apps">{selectedRole.sources.map((source) => <span key={source}>{source}</span>)}</div>
                ) : null}
              </section>
              <section className="firm-section">
                <h3>Requirements</h3>
                {selectedRole.prerequisites.length ? (
                  <ul className="firm-list">
                    {selectedRole.prerequisites.map((row) => (
                      <li key={row.label} className={row.passed ? "" : "is-blocked"}>
                        <strong>{row.passed ? "✓" : "○"} {row.label}</strong>
                        <span>{row.actual}</span>
                      </li>
                    ))}
                  </ul>
                ) : <p className="firm-muted">{selectedRole.failed.length ? selectedRole.failed.join(" · ") : "No prerequisites listed."}</p>}
              </section>
            </>
          ) : selectedNode ? (
            <>
              <div className="firm-panel__head">
                <span className="firm-kicker">{selectedNode.cluster === "unit" ? "Business unit" : selectedNode.cluster === "external" ? "External party" : "System / application"}</span>
                <h2>{selectedNode.label}</h2>
                <div className="firm-meta">
                  {selectedNode.status_label ? <span>{selectedNode.status_label}</span> : null}
                  {selectedNode.kind ? <span>{selectedNode.kind}</span> : null}
                </div>
                {selectedNode.summary ? <p className="firm-summary">{selectedNode.summary}</p> : null}
              </div>
              {Array.isArray(selectedNode.metrics) && selectedNode.metrics.length ? (
                <section className="firm-section">
                  <h3>Facts</h3>
                  <dl className="firm-facts">
                    {selectedNode.metrics.map((metric, index) => (
                      <div key={`${metric.label}-${index}`}><dt>{metric.label}</dt><dd>{metric.value}</dd></div>
                    ))}
                  </dl>
                </section>
              ) : null}
              {(infraRelations.flows.length || infraRelations.links.length) ? (
                <section className="firm-section">
                  <h3>Links &amp; flows</h3>
                  <ul className="firm-list">
                    {[...infraRelations.flows, ...infraRelations.links].slice(0, 8).map((edge, index) => {
                      const otherId = edge.from === selectedKey ? edge.to : edge.from;
                      const other = ops?.nodeById?.[otherId];
                      return (
                        <li key={`${edge.id}-${index}`}>
                          <strong>{other?.label || otherId}</strong>
                          <span>{edgeLabel(edge) || "Connected"}</span>
                        </li>
                      );
                    })}
                  </ul>
                </section>
              ) : null}
              {selectedNode.cluster === "unit" ? (
                <section className="firm-section">
                  <h3>Material flows</h3>
                  {(ops?.materialByNode.get(selectedNode.id) || []).length ? (
                    <ul className="firm-list">
                      {ops.materialByNode.get(selectedNode.id).map((edge, index) => {
                        const otherId = edge.from === selectedNode.id ? edge.to : edge.from;
                        const other = ops.nodeById[otherId];
                        return (
                          <li key={`${edge.id}-${index}`}>
                            <strong>{other?.label || otherId}</strong>
                            <span>{edge.volume_label || edge.label || "Material flow"}</span>
                          </li>
                        );
                      })}
                    </ul>
                  ) : <p className="firm-muted">No material flows recorded for this unit.</p>}
                </section>
              ) : null}
            </>
          ) : (
            <>
              <div className="firm-panel__head">
                <span className="firm-kicker">Firm building</span>
                <h2>Operations overview</h2>
                <p className="firm-muted">The same firm building as the infrastructure lens, focused on units, material flows, systems and the control room. Click any object to inspect it.</p>
              </div>
              <section className="firm-section">
                <h3>Estate summary</h3>
                <dl className="firm-facts">
                  <div><dt>Business units</dt><dd>{ops?.units.length ?? 0}</dd></div>
                  <div><dt>External parties</dt><dd>{ops?.externals.length ?? 0}</dd></div>
                  <div><dt>Systems &amp; applications</dt><dd>{ops?.systems.length ?? 0}</dd></div>
                  <div><dt>Control-room roles</dt><dd>{ops?.roles.length ?? 0}</dd></div>
                  <div><dt>Material flows</dt><dd>{ops?.flows.length ?? 0}</dd></div>
                </dl>
              </section>
              {ops?.kpis?.metrics?.length ? (
                <section className="firm-section">
                  <h3>Scorecard snapshot</h3>
                  <dl className="firm-facts">
                    {ops.kpis.metrics.slice(0, 4).map((metric, index) => (
                      <div key={`${metric.label}-${index}`}><dt>{metric.label}</dt><dd>{metric.value}</dd></div>
                    ))}
                  </dl>
                </section>
              ) : null}
            </>
          )}
        </aside>
        ) : null}
      </div>
    </div>
  );
}
