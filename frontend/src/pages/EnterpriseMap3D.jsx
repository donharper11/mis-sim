/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { createStage, disposeObject, makeLabel } from "../world/worldKernel.js";
import { nodeLayer, roleSourceMatches } from "../world/worldModel.js";
import { addHit, addBox, buildGate, buildMachine, buildRoleStation, buildUnit, mat, unitColor } from "../world/mapObjects.js";

const LAYER_POSES = {
  all: { target: [0, 2.0, 0.4], yaw: 0.28, pitch: 0.9, radius: 16.4 },
  flow: { target: [0, 0.45, 1.5], yaw: 0.24, pitch: 0.86, radius: 10.6 },
  systems: { target: [0, 2.75, -0.65], yaw: 0.26, pitch: 0.86, radius: 12.4 },
  control: { target: [0, 4.85, -2.0], yaw: 0.22, pitch: 0.88, radius: 9.8 },
};

const LENS_COLOR = {
  material: 0xf5a623,
  data: 0x0c66e4,
  master: 0x0e7c86,
  decisions: 0x7b61ff,
  platform: 0x7a869a,
};

export default function EnterpriseMap3D({
  world,
  lens,
  lensNodes,
  selectedId,
  neighborIds,
  selectedRoleKey,
  layer,
  running,
  onSelect,
  onSelectRole,
  onFail,
}) {
  const hostRef = useRef(null);
  const apiRef = useRef(null);
  const latestRef = useRef({});
  latestRef.current = { world, lens, lensNodes, selectedId, neighborIds, selectedRoleKey, layer, running, onSelect, onSelectRole };

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    const view = { hoveredNodeId: null, hoveredRoleKey: null };
    let builtKey = "";
    let builtLayer = null;
    let nodeObjects = new Map();
    let edgeObjects = [];
    let flowPickTargets = [];
    let systemPickTargets = [];
    let controlPickTargets = [];
    let roleObjects = new Map();
    let pulseItems = [];
    let flowNodePositions = new Map();

    const stage = createStage(host, {
      ...LAYER_POSES.all,
      fov: 40,
      minRadius: 6,
      maxRadius: 25,
      onHover: (data) => {
        view.hoveredNodeId = data?.nodeId || null;
        view.hoveredRoleKey = data?.roleKey || null;
        apiRef.current?.apply();
      },
      onPick: (data) => {
        if (data?.nodeId) latestRef.current.onSelect?.(data.nodeId);
        else if (data?.roleKey) latestRef.current.onSelectRole?.(data.roleKey);
      },
      onFail,
    });
    if (!stage) return undefined;

    const { scene } = stage;
    const flowRoot = new THREE.Group();
    const systemsRoot = new THREE.Group();
    const controlRoot = new THREE.Group();
    const bridgeRoot = new THREE.Group();
    scene.add(flowRoot, systemsRoot, controlRoot, bridgeRoot);

    function clearRoot(root) {
      for (const child of [...root.children]) {
        disposeObject(child);
        root.remove(child);
      }
    }

    function storeySlab(root, y, z, width, depth, color, title, titleX = -4.9, titleZ = null) {
      const slab = new THREE.Group();
      const base = new THREE.Mesh(
        new THREE.BoxGeometry(width, 0.12, depth),
        new THREE.MeshStandardMaterial({ color, roughness: 0.9, metalness: 0 }),
      );
      base.position.set(0, y - 0.14, z);
      slab.add(base);
      const edges = new THREE.LineSegments(
        new THREE.EdgesGeometry(new THREE.BoxGeometry(width, 0.12, depth)),
        new THREE.LineBasicMaterial({ color: 0xc4d3e5, transparent: true, opacity: 0.9 }),
      );
      edges.position.set(0, y - 0.14, z);
      slab.add(edges);
      const grid = new THREE.GridHelper(Math.max(width, depth), Math.round(width / 0.7), 0xd6e2ef, 0xe4edf6);
      grid.position.set(0, y - 0.065, z);
      grid.scale.z = depth / Math.max(width, depth);
      grid.material.transparent = true;
      grid.material.opacity = 0.42;
      slab.add(grid);
      const label = makeLabel(title, {
        fontSize: 18,
        color: "#44546F",
        background: "rgba(255,255,255,.82)",
        border: "#D5DEEA",
        heightWorld: 0.2,
        maxWidth: 260,
      });
      label.position.set(titleX, y + 0.28, titleZ == null ? z + depth / 2 - 0.2 : titleZ);
      slab.add(label);
      root.add(slab);
    }

    function buildScene(data) {
      const worldData = data.world;
      const nodes = worldData.nodes || [];
      const edges = worldData.edges || [];
      const roles = worldData.roles || [];
      clearRoot(flowRoot);
      clearRoot(systemsRoot);
      clearRoot(controlRoot);
      clearRoot(bridgeRoot);
      nodeObjects = new Map();
      edgeObjects = [];
      flowPickTargets = [];
      systemPickTargets = [];
      controlPickTargets = [];
      roleObjects = new Map();
      pulseItems = [];
      flowNodePositions = new Map();

      // ----------------------------- FLOW FLOOR -----------------------------
      const flowY = 0;
      storeySlab(flowRoot, flowY, 1.25, 11.8, 3.5, 0xf7fafc, "FLOW FLOOR · material, units & external world");
      const floorTint = new THREE.Mesh(
        new THREE.PlaneGeometry(11.2, 2.9),
        new THREE.MeshBasicMaterial({ color: 0xedf4fb, transparent: true, opacity: 0.65 }),
      );
      floorTint.rotation.x = -Math.PI / 2;
      floorTint.position.set(0, flowY + 0.01, 1.25);
      flowRoot.add(floorTint);

      const flowNodes = nodes.filter((node) => nodeLayer(node) === "flow");
      const units = flowNodes.filter((node) => node.cluster === "unit");
      const externals = flowNodes.filter((node) => node.cluster === "external");
      const unitStep = units.length > 1 ? Math.min(1.12, 9.6 / (units.length - 1)) : 0;
      const unitStart = (units.length - 1) * unitStep / -2;
      units.forEach((node, index) => {
        const x = unitStart + index * unitStep;
        const z = 2.02;
        const group = buildUnit(node, index);
        group.position.set(x, flowY, z);
        const color = unitColor(node, index);
        const label = makeLabel(node.short_label || node.label, {
          fontSize: 20,
          color: "#172B4D",
          border: `#${color.toString(16).padStart(6, "0")}`,
          maxWidth: 180,
          heightWorld: 0.2,
        });
        label.position.set(0, 0.8, 0);
        group.add(label);
        const hit = addHit(group, 0.92, 0.95, 0.9, { nodeId: node.id, layer: "flow" }, 0.35);
        flowPickTargets.push(hit);
        flowRoot.add(group);
        flowNodePositions.set(node.id, new THREE.Vector3(x, flowY + 0.16, z));
        nodeObjects.set(node.id, { group, label, baseY: flowY, layer: "flow", node, height: 0.7 });
      });

      const extStep = externals.length > 1 ? Math.min(2.3, 8.8 / (externals.length - 1)) : 0;
      const extStart = (externals.length - 1) * extStep / -2;
      externals.forEach((node, index) => {
        const x = extStart + index * extStep;
        const z = -0.03;
        const group = buildGate(node, index);
        group.position.set(x, flowY, z);
        const label = makeLabel(node.label, {
          fontSize: 19,
          color: "#172B4D",
          border: "#B8C7DA",
          maxWidth: 180,
          heightWorld: 0.19,
        });
        label.position.set(0, 0.86, 0);
        group.add(label);
        const hit = addHit(group, 1.0, 0.85, 0.65, { nodeId: node.id, layer: "flow" }, 0.38);
        flowPickTargets.push(hit);
        flowRoot.add(group);
        flowNodePositions.set(node.id, new THREE.Vector3(x, flowY + 0.16, z));
        nodeObjects.set(node.id, { group, label, baseY: flowY, layer: "flow", node, height: 0.62 });
      });

      for (const edge of edges) {
        if (edge.lens !== "material") continue;
        const source = flowNodePositions.get(edge.from);
        const target = flowNodePositions.get(edge.to);
        if (!source || !target) continue;
        const mid = source.clone().add(target).multiplyScalar(0.5);
        mid.y = 0.24;
        const curve = new THREE.QuadraticBezierCurve3(
          new THREE.Vector3(source.x, 0.12, source.z),
          mid,
          new THREE.Vector3(target.x, 0.12, target.z),
        );
        const tube = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 28, 0.055, 6, false),
          new THREE.MeshBasicMaterial({ color: 0xf5a623, transparent: true, opacity: 0.52, depthWrite: false }),
        );
        tube.renderOrder = 2;
        flowRoot.add(tube);
        const particles = [];
        for (let i = 0; i < 2; i += 1) {
          const cargo = new THREE.Mesh(
            new THREE.BoxGeometry(0.13, 0.1, 0.13),
            new THREE.MeshStandardMaterial({ color: i ? 0x36b37e : 0xffffff, roughness: 0.5 }),
          );
          cargo.renderOrder = 5;
          flowRoot.add(cargo);
          particles.push(cargo);
          pulseItems.push({ mesh: cargo, curve, offset: i * 0.5 + (edge.index || 0) * 0.07, speed: 0.055, layer: "flow" });
        }
        let label = null;
        if (edge.volume_label) {
          label = makeLabel(edge.volume_label, {
            fontSize: 17,
            color: "#7F5F01",
            border: "#F0D491",
            background: "rgba(255,251,242,.96)",
            heightWorld: 0.17,
            maxWidth: 250,
          });
          label.position.set(mid.x, 0.64, (source.z + target.z) / 2);
          flowRoot.add(label);
        }
        edgeObjects.push({ mesh: tube, particles, label, lens: edge.lens, state: edge.state, from: edge.from, to: edge.to, layer: "flow" });
      }

      // ----------------------------- SYSTEMS HALL ----------------------------
      const sysY = 2.35;
      storeySlab(systemsRoot, sysY, -0.9, 11.5, 3.15, 0xfbfdff, "SYSTEMS HALL · systems, records & legacy loops");
      const systemNodes = nodes.filter((node) => nodeLayer(node) === "systems");
      const rows = Math.min(3, Math.max(1, Math.ceil(systemNodes.length / 8)));
      const perRow = Math.ceil(systemNodes.length / rows);
      const rowZ = rows === 1 ? [-0.9] : rows === 2 ? [0.12, -1.55] : [0.28, -0.9, -2.08];
      const sysPositions = new Map();
      systemNodes.forEach((node, index) => {
        const row = Math.min(rows - 1, Math.floor(index / perRow));
        const column = index % perRow;
        const count = Math.min(perRow, systemNodes.length - row * perRow);
        const step = count > 1 ? Math.min(1.45, 10.4 / (count - 1)) : 0;
        const start = (count - 1) * step / -2;
        const x = start + column * step;
        const z = rowZ[row];
        const built = buildMachine(node);
        const group = built.group;
        group.position.set(x, sysY, z);
        const label = makeLabel(node.short_label || node.label, {
          fontSize: 18,
          color: "#172B4D",
          border: node.status === "planned" ? "#85B8FF" : node.status === "inherited" ? "#D9B77C" : "#B9D4FF",
          background: node.status === "planned" ? "rgba(233,242,255,.92)" : "rgba(255,255,255,.94)",
          maxWidth: 150,
          heightWorld: 0.19,
        });
        label.position.set(0, built.height + 0.48, 0);
        group.add(label);
        const hit = addHit(group, 0.95, built.height + 0.52, 0.75, { nodeId: node.id, layer: "systems" }, (built.height + 0.3) / 2);
        systemPickTargets.push(hit);
        systemsRoot.add(group);
        sysPositions.set(node.id, { x, z, y: sysY + built.height * 0.55, height: built.height });
        nodeObjects.set(node.id, { group, label, baseY: sysY, layer: "systems", node, height: built.height });
      });

      for (const edge of edges) {
        if (edge.lens === "material") continue;
        const source = sysPositions.get(edge.from);
        const target = sysPositions.get(edge.to);
        if (!source || !target) continue;
        const legacy = edge.state === "legacy";
        const color = legacy ? 0xe2a03f : (LENS_COLOR[edge.lens] || 0x0c66e4);
        const lift = legacy ? 0.34 : 0.5;
        const start = new THREE.Vector3(source.x, sysY + 0.16, source.z);
        const end = new THREE.Vector3(target.x, sysY + 0.16, target.z);
        const ctrl = new THREE.Vector3((source.x + target.x) / 2, sysY + lift + (Math.abs(source.z - target.z) > 1 ? 0.5 : 0), (source.z + target.z) / 2);
        const curve = new THREE.QuadraticBezierCurve3(start, ctrl, end);
        const mesh = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 26, legacy ? 0.026 : 0.018, 5, false),
          new THREE.MeshBasicMaterial({ color, transparent: true, opacity: legacy ? 0.7 : 0.46, depthWrite: false }),
        );
        mesh.renderOrder = legacy ? 4 : 2;
        systemsRoot.add(mesh);
        const particles = [];
        if (edge.state !== "blocked") {
          for (let i = 0; i < 1; i += 1) {
            const particle = legacy
              ? new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.03, 0.09), new THREE.MeshStandardMaterial({ color: 0xf7f2e7, roughness: 0.8 }))
              : new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 10), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.95 }));
            particle.renderOrder = 6;
            systemsRoot.add(particle);
            particles.push(particle);
            pulseItems.push({
              mesh: particle,
              curve,
              offset: 0.15 + ((edge.index || 0) % 5) * 0.17,
              speed: legacy ? 0.025 : edge.lens === "decisions" ? 0.04 : 0.05,
              layer: "systems",
            });
          }
        }
        edgeObjects.push({ mesh, particles, label: null, lens: edge.lens, state: edge.state, from: edge.from, to: edge.to, layer: "systems" });
      }

      for (const node of systemNodes) {
        const target = sysPositions.get(node.id);
        if (!target || !Array.isArray(node.units)) continue;
        for (const unitName of node.units) {
          const unit = units.find((row) => row.label === unitName || row.short_label === unitName);
          if (!unit) continue;
          const source = flowNodePositions.get(unit.id);
          if (!source) continue;
          const curve = new THREE.QuadraticBezierCurve3(
            new THREE.Vector3(source.x, flowY + 0.22, source.z - 0.25),
            new THREE.Vector3((source.x + target.x) / 2, 1.8, (source.z + target.z) / 2),
            new THREE.Vector3(target.x, sysY + 0.1, target.z),
          );
          bridgeRoot.add(new THREE.Mesh(
            new THREE.TubeGeometry(curve, 20, 0.008, 4, false),
            new THREE.MeshBasicMaterial({ color: unitColor(unit), transparent: true, opacity: 0.22, depthWrite: false }),
          ));
        }
      }

      // ----------------------------- CONTROL GALLERY -------------------------
      const ctlY = 4.45;
      storeySlab(controlRoot, ctlY, -2.0, 9.0, 2.0, 0xf9fcff, "CONTROL GALLERY · management roles & scorecard", -3.8);
      const roleStep = roles.length > 1 ? Math.min(1.8, 6.6 / (roles.length - 1)) : 0;
      const roleStart = (roles.length - 1) * roleStep / -2;
      roles.forEach((role, index) => {
        const x = roleStart + index * roleStep;
        const z = -1.78;
        const group = buildRoleStation(role);
        group.position.set(x, ctlY, z);
        const label = makeLabel(`${role.label} · ${role.statusText}`, {
          fontSize: 18,
          color: "#172B4D",
          border: role.active ? "#7ADCB0" : "#F0D491",
          background: role.active ? "rgba(230,250,241,.95)" : "rgba(255,251,242,.95)",
          heightWorld: 0.19,
          maxWidth: 200,
        });
        label.position.set(0, 0.92, 0);
        group.add(label);
        const hit = addHit(group, 0.9, 0.95, 0.8, { roleKey: role.key, layer: "control" }, 0.45);
        controlPickTargets.push(hit);
        if (!role.active) {
          const missing = Math.min(5, Math.max(1, role.failed.length));
          for (let i = 0; i < missing; i += 1) {
            const px = x + (i - (missing - 1) / 2) * 0.18;
            const cable = new THREE.Mesh(
              new THREE.CylinderGeometry(0.012, 0.012, 0.42, 6),
              new THREE.MeshBasicMaterial({ color: 0xc9372c, transparent: true, opacity: 0.65 }),
            );
            cable.position.set(px, ctlY + 0.08, z + 0.28 + i * 0.02);
            cable.rotation.x = 0.35;
            controlRoot.add(cable);
            const socket = new THREE.Mesh(
              new THREE.SphereGeometry(0.045, 10, 10),
              new THREE.MeshBasicMaterial({ color: 0xc9372c }),
            );
            socket.position.set(px, ctlY + 0.02, z + 0.48 + i * 0.02);
            controlRoot.add(socket);
          }
        }
        controlRoot.add(group);
        roleObjects.set(role.key, { group, label, role, x, z, y: ctlY });
      });

      const kpiBoard = new THREE.Group();
      addBox(kpiBoard, 2.4, 1.0, 0.08, mat(0x1f3552, { roughness: 0.45 }), 0, 4.96, -2.62);
      addBox(kpiBoard, 2.1, 0.72, 0.02, mat(0x2c4b70, { emissive: 0x1b3654, emissiveIntensity: 0.3 }), 0, 4.96, -2.57);
      controlRoot.add(kpiBoard);
      const kpis = worldData.kpis || {};
      const metricLine = (kpis.metrics || []).slice(0, 2).map((row) => `${row.label}: ${row.value}`).join(" · ");
      const kpiText = [
        "Decision makers & scorecard",
        [kpis.meta?.kpiMeasures ? `${kpis.meta.kpiMeasures} KPI measures` : "", kpis.meta?.entities ? `${kpis.meta.entities} entities` : "", kpis.meta?.demand || ""].filter(Boolean).join(" · "),
        metricLine,
      ].filter(Boolean).join("   ");
      const kpiLabel = makeLabel(kpiText, {
        fontSize: 18,
        color: "#EAF2FF",
        background: "rgba(31,53,82,.96)",
        border: "#5B7FAF",
        heightWorld: 0.26,
        maxWidth: 520,
      });
      kpiLabel.position.set(0, 5.14, -2.58);
      controlRoot.add(kpiLabel);

      for (const role of roles) {
        for (const node of systemNodes) {
          if (!roleSourceMatches(role, node)) continue;
          const sys = sysPositions.get(node.id);
          const station = roleObjects.get(role.key);
          if (!sys || !station) continue;
          const curve = new THREE.QuadraticBezierCurve3(
            new THREE.Vector3(sys.x, sysY + sys.height * 0.75, sys.z),
            new THREE.Vector3((sys.x + station.x) / 2, (sysY + ctlY) / 2, (sys.z + station.z) / 2),
            new THREE.Vector3(station.x, ctlY + 0.28, station.z),
          );
          bridgeRoot.add(new THREE.Mesh(
            new THREE.TubeGeometry(curve, 18, 0.008, 4, false),
            new THREE.MeshBasicMaterial({ color: role.active ? 0x36b37e : 0xe2a03f, transparent: true, opacity: role.active ? 0.34 : 0.18, depthWrite: false }),
          ));
        }
      }

      builtKey = [
        nodes.map((node) => `${node.id}:${node.status}:${node.short_label || node.label}`).join(","),
        edges.map((edge) => `${edge.id}:${edge.state}:${edge.lens}`).join(","),
        roles.map((role) => `${role.key}:${role.active}:${role.failed.join("|")}`).join(","),
      ].join("|");
    }

    function apply() {
      const data = latestRef.current;
      const worldData = data.world;
      if (!worldData) return;
      const layerKey = data.layer || "all";
      const selectedNodeId = data.selectedId;
      const selectedRole = data.selectedRoleKey;
      const lensNodes = data.lensNodes;
      const neighborIds = data.neighborIds;
      const layerVisible = (value) => layerKey === "all" || layerKey === value;

      flowRoot.visible = layerVisible("flow");
      systemsRoot.visible = layerVisible("systems");
      controlRoot.visible = layerVisible("control");
      bridgeRoot.visible = layerKey === "all";

      for (const [id, obj] of nodeObjects) {
        const isSelected = id === selectedNodeId;
        const isNeighbor = neighborIds?.has?.(id);
        const isHover = id === view.hoveredNodeId;
        const inLens = !lensNodes || lensNodes.has(id);
        const dim = (selectedNodeId && !isSelected && !isNeighbor) || !inLens;
        const scale = isSelected ? 1.14 : isHover ? 1.07 : isNeighbor ? 1.03 : 1;
        obj.group.scale.setScalar(scale);
        obj.group.position.y = obj.baseY + (isSelected ? 0.04 : 0);
        obj.group.traverse((child) => {
          if (child.isSprite && child.material) child.material.opacity = dim ? 0.16 : 1;
          if (!child.isMesh || !child.material) return;
          const mats = Array.isArray(child.material) ? child.material : [child.material];
          for (const material of mats) {
            if (material.opacity <= 0.002) continue;
            if (material.userData.baseOpacity == null) material.userData.baseOpacity = material.opacity;
            if (material.userData.baseTransparent == null) material.userData.baseTransparent = material.transparent;
            material.transparent = dim || material.userData.baseTransparent;
            material.opacity = material.userData.baseOpacity * (dim ? 0.2 : 1);
          }
        });
      }

      for (const obj of roleObjects.values()) {
        const active = obj.role.key === selectedRole;
        const hover = obj.role.key === view.hoveredRoleKey;
        obj.group.scale.setScalar(active ? 1.12 : hover ? 1.05 : 1);
        obj.group.position.y = obj.y + (active ? 0.03 : 0);
        obj.label.material.opacity = selectedRole && !active ? 0.45 : 1;
      }

      for (const edge of edgeObjects) {
        const lensOk = data.lens === "all" || edge.lens === data.lens;
        const connected = selectedNodeId && (edge.from === selectedNodeId || edge.to === selectedNodeId);
        const dimmed = !lensOk || (selectedNodeId && !connected);
        if (edge.mesh?.material) {
          edge.mesh.material.opacity = dimmed ? (lensOk ? 0.1 : 0.025) : connected ? 0.95 : (edge.state === "legacy" ? 0.7 : 0.48);
        }
        if (edge.label?.material) edge.label.material.opacity = dimmed ? 0.12 : 1;
        for (const particle of edge.particles || []) particle.visible = data.running && !dimmed && edge.state !== "blocked";
      }

      for (const item of pulseItems) {
        const parentEdge = edgeObjects.find((edge) => edge.particles?.includes(item.mesh));
        const visible = data.running && (!parentEdge || parentEdge.mesh?.material?.opacity > 0.12);
        item.mesh.visible = visible;
      }

      if (layerKey !== builtLayer) {
        stage.setPose(LAYER_POSES[layerKey] || LAYER_POSES.all);
        builtLayer = layerKey;
      }
      const activeTargets = [
        ...(layerVisible("flow") ? flowPickTargets : []),
        ...(layerVisible("systems") ? systemPickTargets : []),
        ...(layerVisible("control") ? controlPickTargets : []),
      ];
      stage.setTargets(activeTargets);
    }

    stage.setFrame((elapsed, delta, reduced) => {
      for (const item of pulseItems) {
        if (!item.mesh.visible) continue;
        const t = reduced ? 0.5 : (((elapsed * item.speed + item.offset) % 1) + 1) % 1;
        item.mesh.position.copy(item.curve.getPoint(Math.min(0.999, t)));
        if (item.mesh.geometry?.type === "BoxGeometry") item.mesh.rotation.y = t * Math.PI * 2;
      }
    });

    apiRef.current = {
      update(next) {
        const worldData = next.world;
        if (!worldData) return;
        const nodes = worldData.nodes || [];
        const edges = worldData.edges || [];
        const roles = worldData.roles || [];
        const key = [
          nodes.map((node) => `${node.id}:${node.status}:${node.short_label || node.label}`).join(","),
          edges.map((edge) => `${edge.id}:${edge.state}:${edge.lens}`).join(","),
          roles.map((role) => `${role.key}:${role.active}:${role.failed.join("|")}`).join(","),
        ].join("|");
        if (key !== builtKey) buildScene(next);
        apply();
      },
      apply,
    };
    if (latestRef.current.world) {
      buildScene(latestRef.current);
      apply();
    }

    return () => {
      clearRoot(flowRoot);
      clearRoot(systemsRoot);
      clearRoot(controlRoot);
      clearRoot(bridgeRoot);
      stage.dispose();
      if (apiRef.current) apiRef.current = null;
    };
    // Mount-only scene lifecycle; updates flow through apiRef.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    apiRef.current?.update({ world, lens, lensNodes, selectedId, neighborIds, selectedRoleKey, layer, running });
  }, [world, lens, lensNodes, selectedId, neighborIds, selectedRoleKey, layer, running]);

  return <div className="em-map3d" ref={hostRef} />;
}
