/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { createStage, disposeObject, makeLabel } from "../world/worldKernel.js";
import { addBox, addHit, buildMachine, buildRoleStation, buildUnit, mat } from "../world/mapObjects.js";

const POSES = {
  now: { target: [0, 2.35, -0.45], yaw: 0.26, pitch: 0.88, radius: 15.2 },
  plan: { target: [0, 2.35, -0.45], yaw: 0.26, pitch: 0.88, radius: 14.7 },
  golive: { target: [0, 2.45, -0.6], yaw: 0.24, pitch: 0.86, radius: 14.3 },
};

const HALL = { y: 2.25, z: -0.55, w: 11.8, d: 4.5 };
const FLOW = { y: 0, z: 1.25, w: 11.8, d: 2.6 };
const CONTROL = { y: 4.45, z: -2.35, w: 10.6, d: 1.9 };

function slab(root, { y, z, w, d }, color, title, titleX, titleZ) {
  const group = new THREE.Group();
  const base = new THREE.Mesh(
    new THREE.BoxGeometry(w, 0.12, d),
    new THREE.MeshStandardMaterial({ color, roughness: 0.9, metalness: 0 }),
  );
  base.position.set(0, y - 0.14, z);
  group.add(base);
  const edges = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(w, 0.12, d)),
    new THREE.LineBasicMaterial({ color: 0xc4d3e5, transparent: true, opacity: 0.9 }),
  );
  edges.position.set(0, y - 0.14, z);
  group.add(edges);
  const grid = new THREE.GridHelper(Math.max(w, d), Math.round(w / 0.75), 0xd6e2ef, 0xe4edf6);
  grid.position.set(0, y - 0.065, z);
  grid.scale.z = d / Math.max(w, d);
  grid.material.transparent = true;
  grid.material.opacity = 0.4;
  group.add(grid);
  const label = makeLabel(title, {
    fontSize: 17,
    color: "#44546F",
    background: "rgba(255,255,255,.86)",
    border: "#D5DEEA",
    heightWorld: 0.2,
    maxWidth: 420,
  });
  label.position.set(titleX, y + 0.27, titleZ);
  group.add(label);
  root.add(group);
}

function uniqueMaterials(group) {
  const mats = new Set();
  group.traverse((child) => {
    if (!child.isMesh || !child.material) return;
    const list = Array.isArray(child.material) ? child.material : [child.material];
    for (const material of list) {
      if (material.opacity <= 0.01) continue;
      mats.add(material);
    }
  });
  return [...mats];
}

export default function InfrastructureStudio3D({
  model,
  selectedKey,
  selectedExistingId,
  mode,
  planKeys,
  onSelectOption,
  onSelectExisting,
  onFail,
}) {
  const hostRef = useRef(null);
  const apiRef = useRef(null);
  const latestRef = useRef({});
  latestRef.current = { model, selectedKey, selectedExistingId, mode, planKeys, onSelectOption, onSelectExisting };

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    const stage = createStage(host, {
      ...POSES.plan,
      fov: 40,
      minRadius: 6,
      maxRadius: 24,
      onPick: (data) => {
        if (data?.optionKey) latestRef.current.onSelectOption?.(data.optionKey);
        else if (data?.nodeId) latestRef.current.onSelectExisting?.(data.nodeId);
      },
      onFail,
    });
    if (!stage) return undefined;

    const flowRoot = new THREE.Group();
    const hallRoot = new THREE.Group();
    const controlRoot = new THREE.Group();
    const depRoot = new THREE.Group();
    stage.scene.add(flowRoot, hallRoot, controlRoot, depRoot);

    let builtKey = "";
    let hallObjects = new Map();
    let ghostObjects = new Map();
    let unitObjects = new Map();
    let roleObjects = new Map();
    let optionPositions = new Map();
    let allTargets = [];
    let pulseItems = [];
    let depSig = "";

    function clearRoot(root) {
      for (const child of [...root.children]) {
        disposeObject(child);
        root.remove(child);
      }
    }

    function build(data) {
      const world = data.model;
      clearRoot(flowRoot);
      clearRoot(hallRoot);
      clearRoot(controlRoot);
      clearRoot(depRoot);
      hallObjects = new Map();
      ghostObjects = new Map();
      unitObjects = new Map();
      roleObjects = new Map();
      optionPositions = new Map();
      allTargets = [];
      pulseItems = [];
      depSig = "";

      slab(controlRoot, CONTROL, 0xf7fbff, "CONTROL GALLERY · management roles & scorecard", -4.6, -3.08);
      slab(hallRoot, HALL, 0xfbfdff, "SYSTEMS HALL · architecture command table & blueprint bay", -5.65, 1.45);
      slab(flowRoot, FLOW, 0xf7fafc, "FLOW FLOOR · units served", -5.65, 2.36);

      // Units on the Flow Floor.
      const units = world.units || [];
      const unitStep = units.length > 1 ? Math.min(1.15, 9.8 / (units.length - 1)) : 0;
      const unitStart = (units.length - 1) * unitStep / -2;
      units.forEach((unit, index) => {
        const x = unitStart + index * unitStep;
        const z = 1.42;
        const group = buildUnit(unit, index);
        group.position.set(x, FLOW.y, z);
        group.scale.setScalar(0.85);
        const label = makeLabel(unit.short_label || unit.label, {
          fontSize: 16,
          color: "#172B4D",
          border: "#B8C7DA",
          maxWidth: 140,
          heightWorld: 0.18,
        });
        label.position.set(x, FLOW.y + 0.86, z + 0.2);
        flowRoot.add(group, label);
        unitObjects.set(unit.id, { group, label, baseScale: 0.85, node: unit });
        optionPositions.set(unit.id, new THREE.Vector3(x, FLOW.y + 0.22, z));
      });

      // Current estate in the Systems Hall (live + inherited + ordered/planned).
      const hallNodes = world.currentSystems || [];
      const hallRows = hallNodes.length > 6 ? 2 : 1;
      const perRow = Math.max(1, Math.ceil(hallNodes.length / hallRows));
      const zRows = hallRows === 2 ? [-2.32, -1.66] : [-2.05];
      const hallSpacingFor = (count) => (count > 1 ? Math.min(1.34, 10.6 / (count - 1)) : 0);
      hallNodes.forEach((node, index) => {
        const row = Math.min(hallRows - 1, Math.floor(index / perRow));
        const column = index % perRow;
        const count = Math.min(perRow, hallNodes.length - row * perRow);
        const step = hallSpacingFor(count);
        const start = (count - 1) * step / -2;
        const x = start + column * step;
        const z = zRows[row];
        const product = world.optionByKey[node.key] || (node.id?.startsWith("opt:") ? world.optionByKey[node.id.slice(4)] : null);
        const ordered = node.status === "planned" || product?.status === "ordered";
        const built = buildMachine(node);
        const group = built.group;
        group.position.set(x, HALL.y, z);
        group.scale.setScalar(0.86);
        const label = makeLabel(node.short_label || node.label, {
          fontSize: 16,
          color: "#172B4D",
          border: ordered ? "#85B8FF" : node.status === "inherited" ? "#D9B77C" : "#B9D4FF",
          background: ordered ? "rgba(233,242,255,.94)" : "rgba(255,255,255,.94)",
          maxWidth: 145,
          heightWorld: 0.17,
        });
        label.position.set(x, HALL.y + built.height * 0.86 + 0.42, z);
        hallRoot.add(group, label);
        const hit = addHit(group, 0.95, built.height + 0.35, 0.76, { nodeId: node.id }, (built.height + 0.2) / 2);
        allTargets.push(hit);
        const materials = uniqueMaterials(group);
        const key = node.id?.startsWith("opt:") ? node.id : (node.key ? `opt:${node.key}` : node.id);
        hallObjects.set(node.id, {
          group, label, materials, node, product, ordered, baseScale: 0.86,
          height: built.height, position: new THREE.Vector3(x, HALL.y, z),
        });
        optionPositions.set(node.id, new THREE.Vector3(x, HALL.y + 0.16, z));
        if (key && key !== node.id) optionPositions.set(key, new THREE.Vector3(x, HALL.y + 0.16, z));
        if (node.key) optionPositions.set(`opt:${node.key}`, new THREE.Vector3(x, HALL.y + 0.16, z));
      });

      // Existing flows among current systems.
      for (const edge of world.currentEdges || []) {
        const source = optionPositions.get(edge.from);
        const target = optionPositions.get(edge.to);
        if (!source || !target) continue;
        const start = new THREE.Vector3(source.x, HALL.y + 0.2, source.z);
        const end = new THREE.Vector3(target.x, HALL.y + 0.2, target.z);
        const curve = new THREE.QuadraticBezierCurve3(
          start,
          new THREE.Vector3((start.x + end.x) / 2, HALL.y + 0.8, (start.z + end.z) / 2),
          end,
        );
        const color = edge.state === "legacy" ? 0xe2a03f : edge.state === "blocked" ? 0xc9372c : 0x8fa8c7;
        hallRoot.add(new THREE.Mesh(
          new THREE.TubeGeometry(curve, 18, 0.014, 5, false),
          new THREE.MeshBasicMaterial({ color, transparent: true, opacity: edge.state === "legacy" ? 0.38 : 0.24, depthWrite: false }),
        ));
      }

      // Blueprint Bay: available and locked candidates (ordered/live options sit in the hall).
      const hallNodeKeys = new Set([...hallObjects.values()].map((row) => row.node.key || (row.node.id?.startsWith("opt:") ? row.node.id.slice(4) : "")));
      const bayOptions = world.options.filter((option) => option.status !== "live" && !(hallNodeKeys.has(option.id) && option.status === "ordered"));
      const bayRows = bayOptions.length > 6 ? 2 : 1;
      const bayPerRow = Math.max(1, Math.ceil(bayOptions.length / bayRows));
      const bayZ = bayRows === 2 ? [-0.86, -0.12] : [-0.5];
      bayOptions.forEach((option, index) => {
        const row = Math.min(bayRows - 1, Math.floor(index / bayPerRow));
        const column = index % bayPerRow;
        const count = Math.min(bayPerRow, bayOptions.length - row * bayPerRow);
        const step = count > 1 ? Math.min(1.52, 10.6 / (count - 1)) : 0;
        const start = (count - 1) * step / -2;
        const x = start + column * step;
        const z = bayZ[row];
        const built = buildMachine({ ...option.node, status: "available" });
        const group = built.group;
        group.position.set(x, HALL.y, z);
        group.scale.setScalar(0.62);
        const label = makeLabel(option.label, {
          fontSize: 13,
          color: "#172B4D",
          border: option.status === "locked" ? "#F0D491" : "#85B8FF",
          background: option.status === "locked" ? "rgba(255,251,242,.94)" : "rgba(245,250,255,.94)",
          maxWidth: 128,
          heightWorld: 0.15,
        });
        label.position.set(x, HALL.y + built.height * 0.62 + 0.4, z + 0.13);
        hallRoot.add(group, label);
        const hit = addHit(group, 0.95, built.height + 0.35, 0.8, { optionKey: option.id }, (built.height + 0.2) / 2);
        allTargets.push(hit);
        const position = new THREE.Vector3(x, HALL.y + 0.14, z);
        ghostObjects.set(option.id, {
          option, group, label, materials: uniqueMaterials(group), baseScale: 0.62,
          height: built.height, position,
        });
        optionPositions.set(`opt:${option.id}`, position);
      });

      // Control gallery roles + scorecard.
      const roles = world.roles || [];
      const roleStep = roles.length > 1 ? Math.min(1.22, 5.8 / (roles.length - 1)) : 0;
      const roleStart = (roles.length - 1) * roleStep / -2 - 1.0;
      roles.forEach((role, index) => {
        const x = roleStart + index * roleStep;
        const z = -2.32;
        const group = buildRoleStation(role);
        group.position.set(x, CONTROL.y, z);
        group.scale.setScalar(0.92);
        const label = makeLabel(`${role.label} · ${role.statusText}`, {
          fontSize: 14,
          color: "#172B4D",
          border: role.active ? "#7ADCB0" : "#F0D491",
          background: role.active ? "rgba(230,250,241,.95)" : "rgba(255,251,242,.95)",
          maxWidth: 175,
          heightWorld: 0.17,
        });
        label.position.set(x, CONTROL.y + 0.86, z);
        controlRoot.add(group, label);
        roleObjects.set(role.key, { group, label, baseScale: 0.92, role });
        if (!role.active) {
          const ring = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.02, 8, 22), mat(0xe2a03f));
          ring.rotation.x = Math.PI / 2;
          ring.position.set(x, CONTROL.y + 0.17, z);
          controlRoot.add(ring);
        }
      });
      const kpi = world.kpis || {};
      const metricText = (kpi.metrics || []).slice(0, 2).map((row) => `${row.label}: ${row.value}`).join(" · ");
      const board = new THREE.Group();
      addBox(board, 2.0, 0.86, 0.07, mat(0x1f3552, { roughness: 0.45 }), 0, 0, 0);
      board.position.set(3.55, 4.94, -2.55);
      controlRoot.add(board);
      const kpiLabel = makeLabel([
        "Scorecard",
        [kpi.meta?.kpiMeasures ? `${kpi.meta.kpiMeasures} KPI measures` : "", kpi.meta?.entities ? `${kpi.meta.entities} entities` : "", kpi.meta?.demand || ""].filter(Boolean).join(" · "),
        metricText,
      ].filter(Boolean).join("   "), {
        fontSize: 14,
        color: "#EAF2FF",
        background: "rgba(31,53,82,.96)",
        border: "#5B7FAF",
        maxWidth: 380,
        heightWorld: 0.22,
      });
      kpiLabel.position.set(3.55, 4.98, -2.52);
      controlRoot.add(kpiLabel);

      optionPositions.set("decision:hub", new THREE.Vector3(0, 4.66, -2.3));
      builtKey = [
        world.options.map((option) => `${option.id}:${option.status}:${option.inPlan}`).join(","),
        world.currentSystems.map((node) => `${node.id}:${node.status}`).join(","),
        world.roles.map((role) => `${role.key}:${role.active}`).join(","),
      ].join("|");
    }

    function drawDependencies(data) {
      clearRoot(depRoot);
      pulseItems = [];
      const world = data.model;
      const option = world.optionByKey[data.selectedKey];
      if (!option) return;
      const candidatePosition = optionPositions.get(`opt:${option.id}`)
        || hallObjects.get(`opt:${option.id}`)?.position;
      if (!candidatePosition) return;
      const selectedParent = hallObjects.get(`opt:${option.id}`);
      const base = selectedParent
        ? new THREE.Vector3(candidatePosition.x, HALL.y + 0.27, candidatePosition.z)
        : new THREE.Vector3(candidatePosition.x, candidatePosition.y + 0.15, candidatePosition.z);
      const blockedEdges = [];
      for (const dep of option.deps || []) {
        const other = optionPositions.get(dep.otherId);
        if (!other) continue;
        const start = base.clone();
        const end = new THREE.Vector3(other.x, Math.max(other.y + 0.12, 0.35), other.z);
        if (start.distanceTo(end) < 0.05) continue;
        const lift = 0.42 + Math.min(0.5, start.distanceTo(end) * 0.12);
        const curve = new THREE.QuadraticBezierCurve3(
          start,
          new THREE.Vector3((start.x + end.x) / 2, Math.max(start.y, end.y) + lift, (start.z + end.z) / 2),
          end,
        );
        const blocked = dep.state === "blocked";
        const color = blocked ? 0xc9372c : dep.incoming ? 0x0c66e4 : 0x1f845a;
        const mesh = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 22, blocked ? 0.03 : 0.022, 5, false),
          new THREE.MeshBasicMaterial({ color, transparent: true, opacity: blocked ? 0.85 : 0.72, depthWrite: false }),
        );
        mesh.renderOrder = 5;
        depRoot.add(mesh);
        if (blocked) {
          const socket = new THREE.Mesh(new THREE.SphereGeometry(0.085, 10, 10), new THREE.MeshBasicMaterial({ color: 0xc9372c }));
          socket.position.copy(end);
          depRoot.add(socket);
          blockedEdges.push(end);
        } else {
          const pulse = new THREE.Mesh(new THREE.SphereGeometry(0.045, 8, 8), new THREE.MeshBasicMaterial({ color }));
          pulse.renderOrder = 8;
          depRoot.add(pulse);
          pulseItems.push({ mesh: pulse, curve, offset: pulseItems.length * 0.35 });
        }
      }
      if (option.objectiveGate || option.requiresObjectives?.length) {
        const top = base.clone();
        top.y += 0.75;
        const curve = new THREE.LineCurve3(base.clone(), top);
        const gate = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 6, 0.02, 5, false),
          new THREE.MeshBasicMaterial({ color: 0xe2a03f, transparent: true, opacity: 0.85 }),
        );
        depRoot.add(gate);
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.12, 0.028, 8, 22), new THREE.MeshBasicMaterial({ color: 0xe2a03f }));
        ring.rotation.x = Math.PI / 2;
        ring.position.copy(top);
        depRoot.add(ring);
      }
      depSig = `${data.selectedKey}|${data.mode}|${[...(data.planKeys || [])].sort().join(",")}`;
    }

    function apply() {
      const data = latestRef.current;
      const world = data.model;
      if (!world) return;
      const option = world.optionByKey[data.selectedKey] || null;
      const mode = data.mode || "plan";
      const planSet = new Set(data.planKeys || []);
      const byId = new Map((world.options || []).map((row) => [row.id, row]));
      const selectedUnitIds = new Set(option?.unitIds || []);
      const selectedRoleKeys = new Set(option?.roleKeys || []);

      for (const [id, row] of unitObjects) {
        const on = selectedUnitIds.has(id);
        row.group.scale.setScalar(on ? 1.12 : row.baseScale);
        row.label.material.opacity = option && !on ? 0.55 : 1;
      }

      for (const [id, row] of roleObjects) {
        const on = selectedRoleKeys.has(id);
        row.group.scale.setScalar(on ? 1.12 : row.baseScale);
        row.label.material.opacity = option && !on ? 0.5 : 1;
      }

      for (const [nodeId, row] of hallObjects) {
        const isSelected = data.selectedExistingId === nodeId || (data.selectedKey && (row.node.key === data.selectedKey || nodeId === `opt:${data.selectedKey}`));
        row.group.scale.setScalar(isSelected ? row.baseScale * 1.08 : row.baseScale);
        for (const material of row.materials) {
          if (row.ordered) {
            const resolved = mode === "golive";
            material.wireframe = !resolved;
            material.transparent = !resolved;
            material.opacity = resolved ? 1 : mode === "now" ? 0.26 : isSelected ? 1 : 0.78;
            material.color.setHex(resolved ? 0xd6e6fb : 0x6ea2f5);
            if (material.emissive) material.emissive.setHex(resolved ? 0x2f6fbe : 0x0c66e4);
            if ("emissiveIntensity" in material) material.emissiveIntensity = resolved ? 0.12 : isSelected ? 0.35 : 0.1;
          } else {
            material.wireframe = false;
            material.transparent = false;
            material.opacity = 1;
            if (material.emissive) material.emissive.setHex(isSelected ? 0x2f6fbe : 0x000000);
            if ("emissiveIntensity" in material) material.emissiveIntensity = isSelected ? 0.22 : 0;
          }
        }
        row.label.material.opacity = mode === "now" && row.ordered ? 0.45 : isSelected ? 1 : 0.85;
      }

      for (const [id, row] of ghostObjects) {
        const rowOption = byId.get(id) || row.option;
        const isSelected = id === data.selectedKey;
        const inPlan = planSet.has(id) || rowOption.status === "ordered" || rowOption.inPlan;
        const locked = rowOption.status === "locked";
        let visible = true;
        if (mode === "now") visible = isSelected;
        if (mode === "golive") visible = inPlan || isSelected;
        row.group.visible = visible;
        row.label.visible = visible;
        if (!visible) continue;
        const resolved = mode === "golive" && inPlan;
        row.group.scale.setScalar(row.baseScale * (isSelected ? 1.36 : 1));
        row.group.position.y = HALL.y + (isSelected ? 0.03 : 0);
        for (const material of row.materials) {
          material.wireframe = !resolved;
          material.transparent = !resolved;
          material.opacity = resolved ? 1 : mode === "now" ? 0.42 : isSelected ? 1 : inPlan ? 0.9 : 0.52;
          material.color.setHex(resolved ? 0xd6e6fb : locked ? 0xd9822b : inPlan ? 0x0c66e4 : 0x5b8def);
          if (material.emissive) material.emissive.setHex(resolved ? 0x2f6fbe : locked ? 0x8a4b00 : 0x0c66e4);
          if ("emissiveIntensity" in material) material.emissiveIntensity = resolved ? 0.12 : isSelected ? 0.42 : 0.08;
        }
        row.label.material.opacity = mode === "now" ? 0.85 : isSelected ? 1 : 0.82;
      }

      const nextDep = `${data.selectedKey || ""}|${mode}|${[...planSet].sort().join(",")}`;
      if (nextDep !== depSig) drawDependencies(data);
      const active = allTargets.filter((target) => {
        let current = target;
        while (current) {
          if (!current.visible) return false;
          current = current.parent;
        }
        return true;
      });
      stage.setTargets(active);
      stage.setPose(POSES[mode] || POSES.plan);
    }

    stage.setFrame((elapsed, delta, reduced) => {
      for (const item of pulseItems) {
        if (!item.mesh.visible) continue;
        const t = reduced ? 0.5 : (((elapsed * 0.28 + item.offset) % 1) + 1) % 1;
        item.mesh.position.copy(item.curve.getPoint(Math.min(0.999, t)));
      }
    });

    apiRef.current = {
      update(next) {
        const world = next.model;
        if (!world) return;
        const key = [
          world.options.map((option) => `${option.id}:${option.status}:${option.inPlan}`).join(","),
          world.currentSystems.map((node) => `${node.id}:${node.status}`).join(","),
          world.roles.map((role) => `${role.key}:${role.active}`).join(","),
        ].join("|");
        if (key !== builtKey) {
          build(next);
        }
        apply();
      },
      apply,
    };
    if (latestRef.current.model) apiRef.current.update(latestRef.current);

    return () => {
      clearRoot(flowRoot);
      clearRoot(hallRoot);
      clearRoot(controlRoot);
      clearRoot(depRoot);
      stage.dispose();
      apiRef.current = null;
    };
    // Mount-only lifecycle; updates flow through apiRef.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    apiRef.current?.update({ model, selectedKey, selectedExistingId, mode, planKeys, onSelectOption, onSelectExisting });
  }, [model, selectedKey, selectedExistingId, mode, planKeys, onSelectOption, onSelectExisting]);

  return <div className="studio-stage" ref={hostRef} />;
}
