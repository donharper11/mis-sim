/* eslint-disable react/prop-types */
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { deviceModelFor } from "../visuals/deviceModels.js";
import { DesignPageHeader } from "../components/DesignShell.jsx";
import { CUTAWAY_LAYERS, buildFirmWorld } from "../world/worldModel.js";
import "./EnterpriseMap.css";

const DeviceStage3D = lazy(() => import("../visuals/DeviceStage3D.jsx"));
const EnterpriseMap3D = lazy(() => import("./EnterpriseMap3D.jsx"));

const BOARD_W = 1040;
const BOARD_H = 620;
const LENSES = [
  ["all", "All flows"],
  ["material", "Material"],
  ["data", "Data"],
  ["master", "Master data"],
  ["decisions", "Decisions"],
  ["platform", "Platform"],
];
const EDGE_COLOR = {
  material: "#F5A623",
  data: "#0C66E4",
  master: "#0C66E4",
  decisions: "#7B61FF",
  platform: "#7A869A",
  blocked: "#E2A03F",
  legacy: "#8E9AAF",
};
function layoutNodes(nodes) {
  const groups = { external: [], unit: [], operations: [], data_core: [], analytics: [], platform: [], inherited: [], decision: [] };
  for (const node of nodes) (groups[node.cluster] || groups.operations).push(node);
  const positions = {};
  const placeRow = (list, y, spacing, maxWidth) => {
    if (!list.length) return;
    const step = list.length > 1 ? Math.min(spacing, maxWidth / (list.length - 1)) : 0;
    const start = (BOARD_W - step * (list.length - 1)) / 2;
    list.forEach((node, index) => { positions[node.id] = { x: start + index * step, y }; });
  };
  const systems = [...groups.operations, ...groups.data_core, ...groups.analytics, ...groups.platform];
  const rows = [];
  if (groups.external.length) rows.push("external");
  if (groups.unit.length) rows.push("unit");
  if (systems.length) rows.push("systems");
  if (groups.inherited.length) rows.push("inherited");
  const weights = { external: 0.95, unit: 1.05, systems: systems.length > 7 ? 1.7 : 1.05, inherited: 1.05 };
  const usable = 500;
  const top = 76;
  const totalWeight = rows.reduce((sum, key) => sum + weights[key], 0) || 1;
  let cursor = top;
  const centers = {};
  for (const key of rows) {
    const height = (usable * weights[key]) / totalWeight;
    centers[key] = cursor + height / 2;
    cursor += height;
  }
  if (groups.external.length) placeRow(groups.external, centers.external, 175, 860);
  if (groups.unit.length) placeRow(groups.unit, centers.unit, 115, 900);
  if (systems.length) {
    if (systems.length <= 7) {
      placeRow(systems, centers.systems, 150, 900);
    } else {
      const half = Math.ceil(systems.length / 2);
      placeRow(systems.slice(0, half), centers.systems - 56, 145, 940);
      placeRow(systems.slice(half), centers.systems + 56, 145, 940);
    }
  }
  if (groups.inherited.length) placeRow(groups.inherited, centers.inherited, 104, 950);
  return positions;
}

function statusClass(status) {
  if (status === "live") return "is-live";
  if (status === "planned") return "is-planned";
  if (status === "inherited") return "is-inherited";
  if (status === "locked") return "is-locked";
  return "is-available";
}

function edgeMarker(edge) {
  if (edge.state === "blocked") return "url(#em-arrow-blocked)";
  if (edge.state === "legacy") return "url(#em-arrow-legacy)";
  if (edge.lens === "material") return "url(#em-arrow-material)";
  if (edge.lens === "decisions") return "url(#em-arrow-decisions)";
  if (edge.lens === "platform") return "url(#em-arrow-platform)";
  return "url(#em-arrow-data)";
}

function edgeColor(edge) {
  if (edge.state === "blocked") return EDGE_COLOR.blocked;
  if (edge.state === "legacy") return EDGE_COLOR.legacy;
  return EDGE_COLOR[edge.lens] || EDGE_COLOR.data;
}

function packetDuration(edge, index) {
  const base = edge.lens === "material" ? 4.2 : edge.lens === "decisions" ? 4.4 : edge.lens === "master" ? 4.0 : edge.state === "legacy" ? 6.0 : 3.6;
  return (base + (index % 4) * 0.35) * (edge.state === "planned" ? 1.25 : 1);
}

function mention(items) {
  return Array.isArray(items) && items.length ? items : [];
}

export default function EnterpriseMap({ transformation }) {
  const navigate = useNavigate();
  const map = transformation?.map;
  const world = useMemo(() => buildFirmWorld(map), [map]);
  const nodes = world.nodes;
  const edges = world.edges;
  const nodeMap = useMemo(() => Object.fromEntries(nodes.map((node) => [node.id, node])), [nodes]);
  const positions = useMemo(() => layoutNodes(nodes), [nodes]);
  const [selectedId, setSelectedId] = useState(null);
  const [selectedRoleKey, setSelectedRoleKey] = useState(null);
  const [layer, setLayer] = useState("all");
  const [lens, setLens] = useState("all");
  const [pulse, setPulse] = useState(true);
  const [scale, setScale] = useState(1);
  const [scene3dFailed, setScene3dFailed] = useState(false);
  const [drawerPowered, setDrawerPowered] = useState(true);
  const wrapRef = useRef(null);

  useEffect(() => {
    if (typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches) setPulse(false);
  }, []);

  useEffect(() => {
    setDrawerPowered(true);
  }, [selectedId]);

  useEffect(() => {
    if (selectedId && !nodeMap[selectedId]) setSelectedId(null);
  }, [nodeMap, selectedId]);

  useEffect(() => {
    if (selectedRoleKey && !world.roles.some((role) => role.key === selectedRoleKey)) setSelectedRoleKey(null);
  }, [world.roles, selectedRoleKey]);

  useEffect(() => {
    function onKey(event) {
      if (event.key === "Escape") {
        setSelectedId(null);
        setSelectedRoleKey(null);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    const element = wrapRef.current;
    if (!element) return undefined;
    const update = () => {
      const width = element.clientWidth;
      const height = element.clientHeight;
      if (!width || !height) return;
      setScale(Math.max(0.42, Math.min(1.2, Math.min((width - 12) / BOARD_W, (height - 12) / BOARD_H))));
    };
    update();
    if (typeof ResizeObserver === "undefined") return undefined;
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, [selectedId, nodes.length]);

  const selected = selectedId ? nodeMap[selectedId] : null;
  const selectedRole = selectedRoleKey ? world.roles.find((role) => role.key === selectedRoleKey) || null : null;
  const changeLayer = (key) => {
    setLayer(key);
    setSelectedId(null);
    setSelectedRoleKey(null);
  };
  const selectedDevice = useMemo(() => {
    if (!selected) return null;
    const model = deviceModelFor({
      id: selected.id,
      name: selected.label,
      category: selected.category || selected.kind_label,
      type: selected.kind_label,
    });
    const modelLabel = model === "rack" ? "Server / platform" : model === "desktop" ? "End-user device"
      : model === "cloud" ? "Cloud platform" : model === "database" ? "Data platform"
        : model === "network" ? "Network node" : model === "ai" ? "AI system" : "Application";
    return {
      id: selected.id,
      name: selected.label || selected.short_label || "Enterprise map node",
      model,
      modelLabel,
      statusLabel: selected.status_label || selected.status || "Node",
      eyebrow: selected.asset_class_label || selected.category || selected.kind_label || "Enterprise map node",
    };
  }, [selected]);
  const edgePaths = useMemo(() => edges.map((edge, index) => {
    const source = positions[edge.from];
    const target = positions[edge.to];
    if (!source || !target) return null;
    const dx = target.x - source.x;
    const dy = target.y - source.y;
    const length = Math.hypot(dx, dy) || 1;
    const bend = Number(edge.bend || (edge.lens === "material" ? -0.05 : (index % 2 ? 0.12 : -0.12)));
    const nx = -dy / length;
    const ny = dx / length;
    const cx = (source.x + target.x) / 2 + nx * length * bend;
    const cy = (source.y + target.y) / 2 + ny * length * bend;
    return {
      ...edge,
      index,
      sx: source.x,
      sy: source.y,
      cx,
      cy,
      tx: target.x,
      ty: target.y,
      d: `M ${source.x} ${source.y} Q ${cx} ${cy} ${target.x} ${target.y}`,
    };
  }).filter(Boolean), [edges, positions]);

  const neighborIds = useMemo(() => {
    const ids = new Set();
    if (!selectedId) return ids;
    for (const edge of edges) {
      if (edge.from === selectedId) ids.add(edge.to);
      if (edge.to === selectedId) ids.add(edge.from);
    }
    return ids;
  }, [edges, selectedId]);

  const lensOptions = useMemo(
    () => LENSES.filter(([key]) => key === "all" || edges.some((edge) => edge.lens === key)),
    [edges],
  );
  const activeLens = lensOptions.some(([key]) => key === lens) ? lens : "all";

  const lensNodes = useMemo(() => {
    if (activeLens === "all") return null;
    const ids = new Set();
    for (const edge of edgePaths) {
      if (edge.lens === activeLens) { ids.add(edge.from); ids.add(edge.to); }
    }
    return ids;
  }, [edgePaths, activeLens]);

  const selectedFlows = useMemo(() => {
    if (!selectedId) return [];
    return edges
      .filter((edge) => edge.from === selectedId || edge.to === selectedId)
      .map((edge) => ({
        id: edge.id,
        outgoing: edge.from === selectedId,
        other: edge.from === selectedId ? (nodeMap[edge.to]?.label || edge.to) : (nodeMap[edge.from]?.label || edge.from),
        label: edge.label,
        volume: edge.volume_label,
        state: edge.state,
      }));
  }, [edges, nodeMap, selectedId]);

  const visibleLabels = useMemo(() => {
    const candidates = edgePaths.filter((edge) => {
      if (activeLens !== "all" && edge.lens !== activeLens) return false;
      if (selectedId) return edge.from === selectedId || edge.to === selectedId;
      return edge.lens === "material";
    }).slice(0, 12);
    const overlap = (a, b) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
    // Conservative rectangles: node heights grow with wrapped labels and CSS
    // padding, so leave a clear margin around every node. A candidate is only
    // accepted when it overlaps neither a node nor an already placed label.
    const nodeRects = nodes.map((node) => {
      const pos = positions[node.id];
      if (!pos) return null;
      const w = node.kind === "external" ? 128 : node.kind === "unit" ? 122 : node.kind === "inherited" ? 106 : node.kind === "decision" ? 150 : 138;
      const h = node.kind === "unit" ? 46 : node.kind === "inherited" ? 38 : node.kind === "external" ? 38 : 52;
      return { x: pos.x - w / 2, y: pos.y - h / 2, w, h };
    }).filter(Boolean);
    const placed = [];
    const placedRects = [];
    for (const edge of candidates) {
      const text = `${edge.label}${edge.volume_label ? ` · ${edge.volume_label}` : ""}`;
      const w = Math.min(214, Math.max(62, text.length * 5.0 + 20));
      const h = 22;
      const choices = [];
      for (const t of [0.5, 0.38, 0.62, 0.28, 0.72, 0.18, 0.82, 0.1, 0.9]) {
        const mt = 1 - t;
        const px = mt * mt * edge.sx + 2 * mt * t * edge.cx + t * t * edge.tx;
        const py = mt * mt * edge.sy + 2 * mt * t * edge.cy + t * t * edge.ty;
        const dx = 2 * mt * (edge.cx - edge.sx) + 2 * t * (edge.tx - edge.cx);
        const dy = 2 * mt * (edge.cy - edge.sy) + 2 * t * (edge.ty - edge.cy);
        const len = Math.hypot(dx, dy) || 1;
        const nx = -dy / len;
        const ny = dx / len;
        for (let offset = -132; offset <= 132; offset += 6) {
          choices.push({ x: px + nx * offset, y: py + ny * offset });
        }
      }
      let best = null;
      for (const point of choices) {
        const rect = { x: point.x - w / 2, y: point.y - h / 2, w, h };
        if (rect.x < 3 || rect.y < 3 || rect.x + w > BOARD_W - 3 || rect.y + h > BOARD_H - 3) continue;
        let score = 0;
        for (const nodeRect of nodeRects) if (overlap(rect, nodeRect)) score += 100;
        for (const labelRect of placedRects) if (overlap(rect, labelRect)) score += 70;
        if (!best || score < best.score) best = { score, x: point.x, y: point.y, rect };
        if (score === 0) break;
      }
      if (best && best.score === 0) {
        placedRects.push(best.rect);
        placed.push({ ...edge, mx: best.x, my: best.y, labelText: text });
      }
    }
    return placed;
  }, [edgePaths, activeLens, nodes, positions, selectedId]);

  if (!map || !nodes.length) {
    return (
      <div className="em-page">
        <DesignPageHeader
          icon="map"
          title="Enterprise map"
          subtitle="Live operating picture of systems, units, flows and dependencies. Click any node to inspect it, or click another node to switch."
        />
        <section className="em-empty">
          <h2>Enterprise map is not available yet</h2>
          <p>This case does not carry the transformation map data.</p>
        </section>
      </div>
    );
  }

  const meta = map.meta || {};
  const round = map.round || transformation.round || 1;
  const totalRounds = map.total_rounds || transformation.total_rounds || 10;
  const running = pulse;
  const metricRows = selected ? (selected.metrics || []).filter((row) => !["Capital cost", "Operating/round"].includes(row.label)) : [];

  return (
    <div className="em-page">
      <DesignPageHeader
        icon="map"
        title="Enterprise map"
        subtitle="Live operating picture of the firm's flow floor, systems hall and control gallery. Click any node or management role to inspect it."
      />
      <div className="em-head">
        <div className="em-lenses" role="group" aria-label="Flow lens">
          {lensOptions.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={activeLens === key} className={activeLens === key ? "is-on" : ""} onClick={() => setLens(key)}>{label}</button>
          ))}
        </div>
        {!scene3dFailed ? (
          <div className="em-layers" role="group" aria-label="Cutaway layer">
            {CUTAWAY_LAYERS.map(([key, label]) => (
              <button key={key} type="button" aria-pressed={layer === key} className={layer === key ? "is-on" : ""} onClick={() => changeLayer(key)}>{label}</button>
            ))}
          </div>
        ) : null}
        <div className="em-head-tools">
          <div className="em-legend" aria-label="Status legend">
            <span><i className="is-live" />Live</span>
            <span><i className="is-planned" />Planned</span>
            <span><i className="is-inherited" />Inherited</span>
          </div>
          <button type="button" className="em-ctrl" aria-pressed={pulse} onClick={() => setPulse((value) => !value)}>{pulse ? "Pause pulse" : "Resume pulse"}</button>
        </div>
      </div>

      <div className="em-body">
        <div className="em-canvas-card">
          <div className="em-canvas-hint">
            <strong>Round {round} of {totalRounds}</strong>
            <span>{map.company || transformation.company || "Quellis Energy System"}</span>
            <span>{map.strategy_label || "Strategy in progress"}</span>
            <span>{transformation.budget?.available_text || "—"} budget</span>
          </div>
          <div className="em-canvas-caption"><b>Flow labels use model quantities</b><span>MWh per round · users · master entities · KPI measures</span></div>
          <div className={"em-canvas-wrap" + (selected || selectedRole ? " has-drawer" : "")} ref={wrapRef}>
            {scene3dFailed ? (
            <div className="em-board-frame" style={{ width: BOARD_W * scale, height: BOARD_H * scale }}>
              <div className="em-board" style={{ width: BOARD_W, height: BOARD_H, transform: `scale(${scale})` }}>
                <svg className="em-edges" viewBox={`0 0 ${BOARD_W} ${BOARD_H}`} aria-hidden="true">
                  <defs>
                    <marker id="em-arrow-material" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill={EDGE_COLOR.material} /></marker>
                    <marker id="em-arrow-data" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill={EDGE_COLOR.data} /></marker>
                    <marker id="em-arrow-decisions" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill={EDGE_COLOR.decisions} /></marker>
                    <marker id="em-arrow-platform" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill={EDGE_COLOR.platform} /></marker>
                    <marker id="em-arrow-blocked" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill={EDGE_COLOR.blocked} /></marker>
                    <marker id="em-arrow-legacy" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill={EDGE_COLOR.legacy} /></marker>
                    <filter id="em-glow"><feGaussianBlur stdDeviation="1.8" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
                  </defs>
                  {edgePaths.map((edge) => {
                    const lensOk = lens === "all" || edge.lens === lens;
                    const connected = selectedId && (edge.from === selectedId || edge.to === selectedId);
                    const dimmed = !lensOk || (selectedId && !connected);
                    const color = edgeColor(edge);
                    const opacity = dimmed ? (lensOk ? 0.09 : 0.025) : connected ? 0.98 : 0.42;
                    const width = connected ? 2.7 : edge.lens === "material" ? 2.2 : 1.35;
                    const dashed = edge.state === "blocked" || edge.state === "legacy" || edge.state === "planned";
                    const animate = running && !dimmed && edge.state !== "blocked";
                    const packetColor = edge.state === "legacy" ? "#A6B0C0" : color;
                    return (
                      <g key={edge.id} className={`em-edge is-${edge.lens} is-${edge.state}`} style={{ opacity }}>
                        <path d={edge.d} fill="none" stroke={color} strokeWidth={width} strokeDasharray={dashed ? "6 5" : undefined} markerEnd={edgeMarker(edge)} filter={connected ? "url(#em-glow)" : undefined} />
                        {animate ? (
                          <>
                            <path d={edge.d} fill="none" stroke={packetColor} strokeWidth={connected ? 2 : 1.25}
                                  strokeDasharray="1.5 10" strokeLinecap="round" opacity={connected ? 0.9 : 0.64}
                                  className="em-edge-trace" />
                            <circle r={connected ? 6.5 : 4.4} fill={packetColor} opacity={0.18}>
                              <animateMotion dur={`${packetDuration(edge, edge.index)}s`} begin={`${(edge.index % 5) * 0.45}s`} repeatCount="indefinite" path={edge.d} />
                            </circle>
                            <circle r={connected ? 3.6 : 2.5} fill={packetColor} opacity={edge.state === "legacy" ? 0.65 : 1}>
                              <animateMotion dur={`${packetDuration(edge, edge.index)}s`} begin={`${(edge.index % 5) * 0.45}s`} repeatCount="indefinite" path={edge.d} />
                            </circle>
                          </>
                        ) : null}
                      </g>
                    );
                  })}
                </svg>

                {nodes.map((node) => {
                  const pos = positions[node.id];
                  if (!pos) return null;
                  const isSelected = selectedId === node.id;
                  const isNeighbor = neighborIds.has(node.id);
                  const dim = (selectedId && !isSelected && !isNeighbor) || (lensNodes && !lensNodes.has(node.id));
                  const classes = [
                    "em-node", `kind-${node.kind}`, statusClass(node.status),
                    node.cluster === "decision" ? "is-hub" : "",
                    isSelected ? "is-selected" : "",
                    isNeighbor ? "is-neighbor" : "",
                    dim ? "is-dim" : "",
                  ].filter(Boolean).join(" ");
                  return (
                    <button
                      key={node.id}
                      type="button"
                      className={classes}
                      style={{ left: pos.x, top: pos.y }}
                      aria-pressed={isSelected}
                      title={node.label}
                      onClick={() => setSelectedId(node.id)}
                    >
                      <span className="em-node-tile">{node.tile}</span>
                      <span className="em-node-text">
                        <span className="em-node-name">{node.short_label || node.label}</span>
                        <span className="em-node-status"><i />{node.status_label}</span>
                      </span>
                    </button>
                  );
                })}

                {visibleLabels.map((edge) => (
                  <div
                    key={`label-${edge.id}`}
                    className={`em-edge-label is-${edge.lens} is-${edge.state}`}
                    style={{ left: edge.mx, top: edge.my }}
                  >
                    {edge.labelText}
                  </div>
                ))}
              </div>
            </div>
            ) : (
              <Suspense fallback={<div className="em-map3d-loading">Loading interactive 3D map…</div>}>
                <EnterpriseMap3D
                  world={world}
                  lens={activeLens}
                  lensNodes={lensNodes}
                  selectedId={selectedId}
                  neighborIds={neighborIds}
                  selectedRoleKey={selectedRoleKey}
                  layer={layer}
                  running={running}
                  onSelect={(id) => { setSelectedRoleKey(null); setSelectedId(id); }}
                  onSelectRole={(key) => { setSelectedId(null); setSelectedRoleKey((current) => (current === key ? null : key)); }}
                  onFail={() => setScene3dFailed(true)}
                />
              </Suspense>
            )}
          </div>
          {!scene3dFailed ? (
            <>
              <div className="em-a11y-nodes" aria-label="Map nodes">
                {nodes.map((node) => (
                  <button
                    key={node.id}
                    type="button"
                    className="em-a11y-node"
                    aria-pressed={selectedId === node.id}
                    data-status={node.status}
                    onClick={() => { setSelectedRoleKey(null); setSelectedId(node.id); }}
                  >
                    {node.label} — {node.status_label}
                  </button>
                ))}
              </div>
              {world.roles.length ? (
                <div className="em-a11y-nodes" aria-label="Control gallery roles">
                  {world.roles.map((role) => (
                    <button
                      key={role.key}
                      type="button"
                      className="em-a11y-node em-a11y-role"
                      aria-pressed={selectedRoleKey === role.key}
                      data-role={role.key}
                      onClick={() => { setSelectedId(null); setSelectedRoleKey(role.key); }}
                    >
                      {role.label} — {role.statusText}
                    </button>
                  ))}
                </div>
              ) : null}
            </>
          ) : null}
        </div>

        {selected ? (
          <aside className="em-drawer" role="dialog" aria-label={selected.label}>
            <div className="em-drawer-head">
              <span className="em-node-tile">{selected.tile}</span>
              <div className="em-drawer-title-wrap">
                <div className="em-drawer-title">{selected.label}</div>
                <div className="em-drawer-sub">
                  {selected.kind === "option"
                    ? `${selected.asset_class_label || "System"} · ${selected.category || "Shared service"} · ${selected.kind_label || ""}`
                    : selected.kind === "inherited" ? `${selected.asset_class_label || "Inherited"} · ${selected.category || "Inherited estate"}`
                      : selected.kind === "unit" ? "Value-chain unit"
                        : selected.kind === "decision" ? "Decision layer"
                          : "External world"}
                </div>
              </div>
              <button type="button" className="em-drawer-close" aria-label="Close node details" onClick={() => setSelectedId(null)}>×</button>
            </div>
            <div className="em-drawer-body">
              {selectedDevice ? (
                <section className="em-drawer-visual" aria-label={`${selectedDevice.name} 3D preview`}>
                  <div className={`em-drawer-stage ${drawerPowered ? "is-on" : "is-off"}`}>
                    <Suspense fallback={<div className="em-drawer-stage-loading">Loading 3D view…</div>}>
                      <DeviceStage3D
                        item={selectedDevice}
                        powered={drawerPowered}
                        onTogglePower={() => setDrawerPowered((value) => !value)}
                      />
                    </Suspense>
                  </div>
                  <div className="em-drawer-stage-bar">
                    <span className={`em-status-pill ${drawerPowered ? "is-live" : ""}`}><i />{drawerPowered ? "Power on" : "Power off"}</span>
                    <button type="button" className="em-ctrl" aria-pressed={drawerPowered} onClick={() => setDrawerPowered((value) => !value)}>
                      {drawerPowered ? "Power off" : "Power on"}
                    </button>
                  </div>
                  <div className="em-hint">3D preview only · drag to rotate · click the device to toggle power</div>
                </section>
              ) : null}
              <span className={`em-status-pill ${statusClass(selected.status)}`}><i />{selected.status_label}</span>
              {selected.summary ? <p className="em-summary">{selected.summary}</p> : null}
              {selected.blocker ? <div className="em-blocker"><strong>Blocker</strong><span>{selected.blocker}</span></div> : null}
              {selected.kind === "option" ? (
                <div className="em-cost-box">
                  <div><div className="em-small-label">Capital cost</div><strong>{selected.capex_text}</strong><small>{selected.capex_note}</small></div>
                  <div><div className="em-small-label">Operating / round</div><strong>{selected.opex_text}</strong><small>{selected.opex_note}</small></div>
                  <div className="em-cost-note">Capital is paid in equal parts over lead time, starting this round. Operating cost is recurring and starts at go-live.</div>
                </div>
              ) : null}
              {metricRows.length ? (
                <div className="em-metric-grid">
                  {metricRows.slice(0, 8).map((row) => (
                    <div key={row.label} className="em-metric"><span>{row.label}</span><strong>{row.value}</strong></div>
                  ))}
                </div>
              ) : null}
              {selectedFlows.length ? (
                <div>
                  <div className="em-small-label">Connected flows</div>
                  <div className="em-flow-list">
                    {selectedFlows.slice(0, 7).map((flow) => (
                      <div key={flow.id} className={`em-flow-row is-${flow.state}`}>
                        <span>{flow.outgoing ? "→" : "←"} {flow.other}</span>
                        <strong>{[flow.label, flow.volume].filter(Boolean).join(" · ")}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
              {mention(selected.feeds).length ? (
                <div><div className="em-small-label">What it feeds</div><div className="em-chips">{selected.feeds.slice(0, 8).map((item) => <span key={item}>{item}</span>)}</div></div>
              ) : null}
              {mention(selected.depends_on).length ? (
                <div><div className="em-small-label">Depends on</div><div className="em-chips">{selected.depends_on.slice(0, 8).map((item) => <span key={item}>{item}</span>)}</div></div>
              ) : null}
              {mention(selected.entities).length ? (
                <div><div className="em-small-label">Data entities / measures</div><div className="em-chips">{selected.entities.slice(0, 10).map((item) => <span key={item}>{item}</span>)}</div></div>
              ) : null}
              {mention(selected.capabilities).length ? (
                <div><div className="em-small-label">Capabilities</div><div className="em-chips">{selected.capabilities.slice(0, 8).map((item) => <span key={item}>{item}</span>)}</div></div>
              ) : null}
            </div>
            <div className="em-drawer-foot">
              {selected.action ? (
                <button type="button" className="em-primary" onClick={() => navigate(selected.action.route)}>{selected.action.label}</button>
              ) : null}
              <div className="em-hint">Click another node to switch · Esc closes</div>
            </div>
          </aside>
        ) : null}

        {selectedRole ? (
          <aside className="em-drawer em-role-drawer" role="dialog" aria-label={selectedRole.name}>
            <div className="em-drawer-head">
              <span className="em-node-tile">{selectedRole.label}</span>
              <div className="em-drawer-title-wrap">
                <div className="em-drawer-title">{selectedRole.name}</div>
                <div className="em-drawer-sub">Control gallery · {selectedRole.statusText}</div>
              </div>
              <button type="button" className="em-drawer-close" aria-label="Close role details" onClick={() => setSelectedRoleKey(null)}>×</button>
            </div>
            <div className="em-drawer-body">
              <span className={`em-status-pill ${selectedRole.active ? "is-live" : ""}`}><i />{selectedRole.statusText}</span>
              {selectedRole.description ? <p className="em-summary">{selectedRole.description}</p> : null}
              {selectedRole.effect ? (
                <div>
                  <div className="em-small-label">What it does</div>
                  <p className="em-summary">{selectedRole.effect}</p>
                </div>
              ) : null}
              {selectedRole.note ? <p className="em-summary">{selectedRole.note}</p> : null}
              {selectedRole.sources.length ? (
                <div>
                  <div className="em-small-label">Fed by</div>
                  <div className="em-chips">{selectedRole.sources.map((source) => <span key={source}>{source}</span>)}</div>
                </div>
              ) : null}
              {selectedRole.prerequisites.length ? (
                <div>
                  <div className="em-small-label">Requirements</div>
                  <div className="em-flow-list">
                    {selectedRole.prerequisites.map((row, index) => (
                      <div key={`${row.label}-${index}`} className={`em-flow-row ${row.passed ? "" : "is-blocked"}`}>
                        <span>{row.passed ? "✓" : "○"} {row.label}</span>
                        <strong>{row.actual}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              ) : selectedRole.failed.length ? (
                <div>
                  <div className="em-small-label">Still missing</div>
                  <div className="em-chips">{selectedRole.failed.map((item) => <span key={item}>{item}</span>)}</div>
                </div>
              ) : null}
            </div>
            <div className="em-drawer-foot">
              <div className="em-hint">Click another role to switch · Esc closes</div>
            </div>
          </aside>
        ) : null}
      </div>

      <div className="em-footer">
        <span className="em-footer-label">Round timeline</span>
        <div className="em-timeline" aria-label={`Round ${round} of ${totalRounds}`}>
          {Array.from({ length: totalRounds + 1 }, (_, index) => (
            <span key={index} className={index === round ? "is-on" : ""}>{index === 0 ? "R0" : `R${index}`}</span>
          ))}
        </div>
        <div className="em-ticker"><b>Live model pulse</b><span>{meta.material_volume_text || "—"} demand</span><span>{meta.kpi_measures || "—"} KPI measures</span><span>{meta.entity_count || "—"} data entities</span></div>
        <span className="em-sleep">World that never sleeps</span>
      </div>
    </div>
  );
}
