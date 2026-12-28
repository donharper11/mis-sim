/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { createStage, disposeObject, makeLabel } from "../world/worldKernel.js";
import { addBox, addHit, buildGate, buildMachine, buildRoleStation, buildUnit, mat } from "../world/mapObjects.js";
import { buildChassis } from "../studio/PlatformWorkbench3D.jsx";

const POSES = {
  infrastructure: { target: [0, 1.0, 0.15], yaw: 0.18, pitch: 0.98, radius: 15.2 },
  operations: { target: [0, 1.15, 0.1], yaw: 0.16, pitch: 1.0, radius: 15.3 },
};
const ZOOM = { targetOffsetY: 0.8, radius: 5.1, yaw: 0.28, pitch: 0.94 };

function overviewPose(lens, host) {
  const pose = POSES[lens] || POSES.infrastructure;
  const width = host?.clientWidth || 900;
  const height = host?.clientHeight || 700;
  const aspect = width / Math.max(1, height);
  const radius = Math.min(24, Math.max(pose.radius, pose.radius * (1.12 / Math.max(0.55, aspect))));
  return { ...pose, radius };
}

function hexColor(value) {
  return `#${Number(value || 0x5b8def).toString(16).padStart(6, "0")}`;
}

function collectMaterials(group) {
  const rows = [];
  const seen = new Set();
  group.traverse((child) => {
    if (!child.isMesh || !child.material) return;
    const mats = Array.isArray(child.material) ? child.material : [child.material];
    for (const material of mats) {
      if (seen.has(material)) continue;
      seen.add(material);
      rows.push({
        material,
        opacity: material.opacity,
        transparent: material.transparent,
      });
    }
  });
  return rows;
}

function buildShell(root) {
  // Building shell: floor, back wall with workshop windows, partial side walls and roof frame.
  const floorMat = stdShell(0xe7f0fa, 0.82, 0.08);
  const wallMat = stdShell(0xdbe8f5, 0.78, 0.1);
  const frameMat = stdShell(0x8fa8c1, 0.42, 0.5);
  const glassMat = stdShell(0x24476b, 0.25, 0.55, { emissive: 0x18324f, emissiveIntensity: 0.25 });
  const floor = addBox(root, 12.4, 0.18, 7.6, floorMat, 0, -0.1, 0.05);
  floor.receiveShadow = false;
  const grid = new THREE.GridHelper(12, 20, 0xc5d7e9, 0xd9e6f2);
  grid.position.set(0, 0.005, 0.05);
  grid.scale.z = 0.62;
  grid.material.transparent = true;
  grid.material.opacity = 0.55;
  root.add(grid);
  // Back wall + window band.
  addBox(root, 12.4, 4.35, 0.18, wallMat, 0, 2.08, -3.55);
  addBox(root, 9.6, 1.05, 0.06, glassMat, 0, 2.7, -3.44);
  for (let i = 0; i < 7; i += 1) addBox(root, 0.09, 1.15, 0.12, frameMat, -4.8 + i * 1.6, 2.7, -3.4);
  addBox(root, 9.9, 0.1, 0.14, frameMat, 0, 3.28, -3.4);
  addBox(root, 9.9, 0.1, 0.14, frameMat, 0, 2.12, -3.4);
  for (let i = 0; i <= 8; i += 1) addBox(root, 0.12, 4.35, 0.22, frameMat, -6.1 + i * 1.525, 2.08, -3.5);
  // Low side walls for a cutaway-building read.
  addBox(root, 0.18, 1.15, 6.7, wallMat, -6.14, 0.55, 0.05);
  addBox(root, 0.18, 1.15, 6.7, wallMat, 6.14, 0.55, 0.05);
  // Roof frame beams.
  for (const x of [-6.05, -4.0, -2.0, 0, 2.0, 4.0, 6.05]) {
    addBox(root, 0.12, 0.14, 6.4, frameMat, x, 4.4, -0.25);
  }
  addBox(root, 12.3, 0.16, 0.18, frameMat, 0, 4.4, -3.45);
  addBox(root, 12.3, 0.16, 0.18, frameMat, 0, 4.4, 2.95);
  const sign = makeLabel("QUELLIS ENERGY SYSTEMS · FIRM BUILDING", {
    fontSize: 23,
    color: "#172B4D",
    border: "#9db8d6",
    background: "rgba(255,255,255,.94)",
    heightWorld: 0.34,
    maxWidth: 560,
  });
  sign.position.set(0, 4.0, -3.36);
  root.add(sign);
}

function stdShell(color, roughness = 0.6, metalness = 0.2, extra = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness, ...extra });
}

function legacyRack(group, x, z, color) {
  const body = mat(0x4a5563, { roughness: 0.6, metalness: 0.3 });
  const dark = mat(0x27313d);
  addBox(group, 0.52, 1.02, 0.56, body, x, 0.55, z);
  addBox(group, 0.44, 0.86, 0.05, dark, x, 0.55, z + 0.3);
  for (let i = 0; i < 4; i += 1) {
    addBox(group, 0.36, 0.1, 0.05, mat(i === 1 ? color : 0x7a8796), x, 0.26 + i * 0.18, z + 0.34);
    const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.025, 8, 8), new THREE.MeshStandardMaterial({ color: 0x36b37e, emissive: 0x36b37e, emissiveIntensity: 0.7 }));
    lamp.position.set(x - 0.16, 0.26 + i * 0.18, z + 0.38);
    group.add(lamp);
  }
}

function spreadGrid(count, padW, padD) {
  if (count <= 1) return [[0, 0]];
  const cols = count <= 2 ? 2 : 2;
  const rows = Math.ceil(count / cols);
  const xs = cols === 1 ? [0] : [-(padW * 0.24), padW * 0.24];
  const zs = rows === 1 ? [0] : rows === 2 ? [-(padD * 0.2), padD * 0.2] : [-(padD * 0.3), 0, padD * 0.3];
  const positions = [];
  for (let i = 0; i < count; i += 1) {
    const col = i % cols;
    const row = Math.floor(i / cols);
    positions.push([xs[col], zs[row] || 0]);
  }
  return positions;
}

export default function FirmBuilding3D({ lens, estate, ops, selectedKey, onSelect, onFail }) {
  const hostRef = useRef(null);
  const apiRef = useRef(null);
  const latestRef = useRef({});
  latestRef.current = { lens, estate, ops, selectedKey, onSelect };

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    const stage = createStage(host, {
      ...POSES[lens] || POSES.infrastructure,
      fov: 40,
      minRadius: 4.2,
      maxRadius: 26,
      background: 0xedf4fc,
      onPick: (data) => {
        if (data?.objectKey) latestRef.current.onSelect?.(data.objectKey);
      },
      onFail,
    });
    if (!stage) return undefined;

    // Soft backdrop gradient + lights.
    const canvas = document.createElement("canvas");
    canvas.width = 256;
    canvas.height = 256;
    const ctx = canvas.getContext("2d");
    const grad = ctx.createLinearGradient(0, 0, 0, 256);
    grad.addColorStop(0, "#dce9f8");
    grad.addColorStop(0.6, "#eef5fc");
    grad.addColorStop(1, "#f9fcff");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 256, 256);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    const backdrop = new THREE.Mesh(new THREE.PlaneGeometry(20, 11), new THREE.MeshBasicMaterial({ map: texture, depthWrite: false }));
    backdrop.position.set(0, 3, -4.4);
    stage.scene.add(backdrop);
    const rim = new THREE.PointLight(0x9fd6ff, 1.4, 18);
    rim.position.set(-5, 5, 4.5);
    stage.scene.add(rim);
    const warm = new THREE.PointLight(0xffd9b0, 0.8, 16);
    warm.position.set(5, 3.5, 4);
    stage.scene.add(warm);

    const root = new THREE.Group();
    stage.scene.add(root);
    let builtKey = "";
    let objects = new Map();
    let targets = [];
    let selectionRing = null;
    let pulseRings = [];
    let flowItems = [];

    function clearRoot() {
      for (const child of [...root.children]) {
        disposeObject(child);
        root.remove(child);
      }
      objects = new Map();
      targets = [];
      pulseRings = [];
      flowItems = [];
      selectionRing = null;
    }

    function registerObject(key, group, baseScale, basePos, extra = {}) {
      const materials = collectMaterials(group);
      const hit = addHit(root, extra.hitW || 0.95, extra.hitH || 1.2, extra.hitD || 0.85, { objectKey: key }, 0);
      hit.position.set(basePos.x, basePos.y + (extra.hitY || 0.62), basePos.z);
      targets.push(hit);
      objects.set(key, { key, group, materials, baseScale, basePos, hit, ...extra });
    }

    function buildInfrastructure(data) {
      const model = data.estate;
      for (const zone of model?.zones || []) {
        const padMat = stdShell(0xc8dbed, 0.78, 0.15);
        addBox(root, zone.w, 0.14, zone.d, padMat, zone.x, 0.02, zone.z);
        const edge = new THREE.LineSegments(
          new THREE.EdgesGeometry(new THREE.BoxGeometry(zone.w, 0.14, zone.d)),
          new THREE.LineBasicMaterial({ color: zone.color, transparent: true, opacity: 0.85 }),
        );
        edge.position.set(zone.x, 0.02, zone.z);
        root.add(edge);
        addBox(root, zone.w * 0.86, 0.035, 0.07, stdShell(zone.color, 0.45, 0.3, { emissive: zone.color, emissiveIntensity: 0.2 }), zone.x, 0.11, zone.z + zone.d / 2 - 0.2);
        const count = zone.options.length;
        const label = makeLabel(`${zone.label}${count ? "" : " · EMPTY"}`, {
          fontSize: 21,
          color: "#172B4D",
          border: hexColor(zone.color),
          background: "rgba(255,255,255,.95)",
          heightWorld: 0.27,
          maxWidth: 330,
        });
        label.position.set(zone.x, 1.72, zone.z - zone.d / 2 + 0.18);
        root.add(label);

        if (!count) continue;
        const offsets = spreadGrid(count, zone.w, zone.d);
        zone.options.forEach((item, index) => {
          const [dx, dz] = offsets[index];
          const basePos = new THREE.Vector3(zone.x + dx, 0.25, zone.z + dz - 0.06);
          if (item.legacy) {
            const legacyGroup = new THREE.Group();
            legacyRack(legacyGroup, -0.36, 0, 0x7a8796);
            legacyRack(legacyGroup, 0.36, 0, 0x7a8796);
            legacyGroup.position.copy(basePos);
            legacyGroup.scale.setScalar(0.78);
            root.add(legacyGroup);
            registerObject("legacy", legacyGroup, 0.78, basePos, { hitW: 1.5, hitH: 1.0, hitD: 0.7, hitY: 0.45 });
            return;
          }
          const built = buildChassis(
            { ...item, tiers: item.tiers || [] },
            item.asBuilt.tier || "standard",
            item.asBuilt.tierLabel || "",
          );
          const group = built.group;
          group.position.copy(basePos);
          group.scale.setScalar(0.3);
          root.add(group);
          registerObject(item.key, group, 0.3, basePos, { hitW: 0.95, hitH: 1.05, hitD: 0.78, hitY: 0.55, item });
          if (item.lifecycle === "provisioning") {
            const ring = new THREE.Mesh(
              new THREE.TorusGeometry(0.46, 0.028, 8, 32),
              new THREE.MeshBasicMaterial({ color: 0xe2a03f, transparent: true, opacity: 0.8 }),
            );
            ring.rotation.x = Math.PI / 2;
            ring.position.set(basePos.x, 0.13, basePos.z);
            root.add(ring);
            pulseRings.push(ring);
          }
        });
      }
      // Show "no owned platforms yet" prompt as a physical empty core? Already legacy item in base zone.
    }

    function buildOperations(data) {
      const model = data.ops;
      if (!model) return;
      // Three large zones on the hall floor.
      addBox(root, 11.3, 0.1, 2.3, stdShell(0xd4e4f2, 0.8, 0.1), 0, 0.03, 1.95);
      addBox(root, 11.3, 0.1, 2.1, stdShell(0xd4e4f2, 0.8, 0.1), 0, 0.03, -0.95);
      addBox(root, 8.2, 0.42, 1.25, stdShell(0x2c4662, 0.6, 0.3), 0, 0.21, -2.82);
      const zoneLabel = (text, x, y, z, width = 330) => {
        const sprite = makeLabel(text, {
          fontSize: 20,
          color: "#172B4D",
          border: "#8fb0d0",
          background: "rgba(255,255,255,.94)",
          heightWorld: 0.25,
          maxWidth: width,
        });
        sprite.position.set(x, y, z);
        root.add(sprite);
      };
      zoneLabel("UNITS & MATERIAL FLOWS", -3.5, 0.8, 3.0);
      zoneLabel("SYSTEMS & APPLICATIONS", -3.5, 1.38, -1.72);
      zoneLabel("CONTROL ROOM · TPS / MIS / DSS / ESS / KMS", -2.45, 2.25, -3.02, 430);

      const positions = new Map();
      // Units along the front floor.
      const units = model.units || [];
      units.forEach((node, index) => {
        const step = units.length > 1 ? Math.min(1.08, 8.8 / (units.length - 1)) : 0;
        const x = (index - (units.length - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.12, 1.62);
        const group = buildUnit(node, index);
        group.position.copy(pos);
        group.scale.setScalar(0.78);
        root.add(group);
        positions.set(node.id, pos);
        registerObject(node.id, group, 0.78, pos, { hitW: 0.95, hitH: 1.0, hitD: 0.9, hitY: 0.45, kind: "unit", node });
      });
      // External gates at the front edge.
      const externals = model.externals || [];
      externals.forEach((node, index) => {
        const step = externals.length > 1 ? Math.min(2.2, 7.6 / (externals.length - 1)) : 0;
        const x = (index - (externals.length - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.12, 2.95);
        const group = buildGate(node, index);
        group.position.copy(pos);
        group.scale.setScalar(0.62);
        root.add(group);
        positions.set(node.id, pos);
        registerObject(node.id, group, 0.62, pos, { hitW: 0.9, hitH: 0.75, hitD: 0.7, hitY: 0.35, kind: "external", node });
      });
      // Systems and applications along the rear rows.
      const systems = model.systems || [];
      const rows = systems.length > 7 ? 2 : 1;
      const perRow = Math.max(1, Math.ceil(systems.length / rows));
      const rowZ = rows === 2 ? [-1.55, -0.7] : [-1.05];
      systems.forEach((node, index) => {
        const row = Math.min(rows - 1, Math.floor(index / perRow));
        const col = index % perRow;
        const count = Math.min(perRow, systems.length - row * perRow);
        const step = count > 1 ? Math.min(1.12, 8.8 / (count - 1)) : 0;
        const x = (col - (count - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.15, rowZ[row]);
        const built = buildMachine(node);
        built.group.position.copy(pos);
        built.group.scale.setScalar(0.46);
        root.add(built.group);
        positions.set(node.id, pos);
        registerObject(node.id, built.group, 0.46, pos, { hitW: 0.72, hitH: 0.72, hitD: 0.65, hitY: 0.36, kind: "system", node });
      });
      // Control room roles on the raised platform.
      const roles = model.roles || [];
      roles.forEach((role, index) => {
        const step = roles.length > 1 ? Math.min(1.42, 6.2 / (roles.length - 1)) : 0;
        const x = (index - (roles.length - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.8, -2.82);
        const group = buildRoleStation(role);
        group.position.copy(pos);
        group.scale.setScalar(0.78);
        root.add(group);
        const key = `role:${role.key}`;
        positions.set(key, pos);
        registerObject(key, group, 0.78, pos, { hitW: 0.9, hitH: 0.9, hitD: 0.78, hitY: 0.45, kind: "role", role });
      });
      // Material flow lanes with real MWh labels kept for the panel; tokens animate along the lanes.
      for (const edge of model.flows || []) {
        const source = positions.get(edge.from);
        const target = positions.get(edge.to);
        if (!source || !target) continue;
        const start = new THREE.Vector3(source.x, 0.25, source.z);
        const end = new THREE.Vector3(target.x, 0.25, target.z);
        if (start.distanceTo(end) < 0.1) continue;
        const curve = new THREE.QuadraticBezierCurve3(
          start,
          new THREE.Vector3((start.x + end.x) / 2, 0.85, (start.z + end.z) / 2 + 0.25),
          end,
        );
        const tube = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 22, 0.032, 6, false),
          new THREE.MeshBasicMaterial({ color: 0xf5a623, transparent: true, opacity: 0.5, depthWrite: false }),
        );
        tube.renderOrder = 3;
        root.add(tube);
        for (let i = 0; i < 2; i += 1) {
          const cargo = new THREE.Mesh(
            new THREE.BoxGeometry(0.13, 0.1, 0.13),
            new THREE.MeshStandardMaterial({ color: i ? 0x36b37e : 0xffffff, roughness: 0.5 }),
          );
          cargo.renderOrder = 6;
          root.add(cargo);
          flowItems.push({ mesh: cargo, curve, offset: i * 0.5 + flowItems.length * 0.11 });
        }
      }
    }

    function build(data) {
      clearRoot();
      buildShell(root);
      if (data.lens === "operations") buildOperations(data);
      else buildInfrastructure(data);
      selectionRing = new THREE.Mesh(
        new THREE.TorusGeometry(0.56, 0.032, 8, 44),
        new THREE.MeshBasicMaterial({ color: 0x0c66e4, transparent: true, opacity: 0.95 }),
      );
      selectionRing.rotation.x = Math.PI / 2;
      selectionRing.visible = false;
      root.add(selectionRing);
      const estateSig = data.lens === "infrastructure"
        ? (data.estate?.items || []).map((row) => `${row.id}:${row.lifecycle}:${row.asBuilt?.tier}`).join(",")
        : [(data.ops?.units || []).length, (data.ops?.systems || []).length, (data.ops?.roles || []).length].join(",");
      builtKey = `${data.lens}|${estateSig}`;
    }

    function apply() {
      const data = latestRef.current;
      const selected = data.selectedKey && objects.has(data.selectedKey) ? objects.get(data.selectedKey) : null;
      for (const obj of objects.values()) {
        const isSelected = obj.key === data.selectedKey;
        const dim = Boolean(data.selectedKey) && !isSelected;
        const scale = obj.baseScale * (isSelected ? 1.55 : 1);
        obj.group.scale.setScalar(scale);
        const lift = isSelected ? 0.1 : 0;
        obj.group.position.y = obj.basePos.y + lift;
        for (const row of obj.materials) {
          row.material.transparent = dim || row.transparent;
          row.material.opacity = row.opacity * (dim ? 0.16 : 1);
        }
      }
      if (selectionRing) {
        if (selected) {
          selectionRing.visible = true;
          selectionRing.position.set(selected.basePos.x, 0.14, selected.basePos.z);
          selectionRing.scale.setScalar(selected.key === "legacy" ? 1.45 : 1);
        } else {
          selectionRing.visible = false;
        }
      }
      if (selected) {
        stage.setPose({
          target: [selected.basePos.x, ZOOM.targetOffsetY, selected.basePos.z],
          yaw: ZOOM.yaw,
          pitch: ZOOM.pitch,
          radius: ZOOM.radius,
        });
      } else {
        stage.setPose(overviewPose(data.lens, host));
      }
      stage.setTargets(targets);
    }

    stage.setFrame((elapsed, delta, reduced) => {
      for (const ring of pulseRings) {
        if (!ring.material) continue;
        ring.material.opacity = reduced ? 0.6 : 0.42 + Math.sin(elapsed * 3) * 0.28;
      }
      for (const item of flowItems) {
        const t = reduced ? 0.5 : (((elapsed * 0.13 + item.offset) % 1) + 1) % 1;
        item.mesh.position.copy(item.curve.getPoint(Math.min(0.999, t)));
        item.mesh.rotation.y = t * Math.PI * 2;
      }
    });

    apiRef.current = {
      update(next) {
        const estateSig = next.lens === "infrastructure"
          ? (next.estate?.items || []).map((row) => `${row.id}:${row.lifecycle}:${row.asBuilt?.tier}`).join(",")
          : [(next.ops?.units || []).length, (next.ops?.systems || []).length, (next.ops?.roles || []).length].join(",");
        const key = `${next.lens}|${estateSig}`;
        if (key !== builtKey) build(next);
        apply();
      },
      apply,
    };
    apiRef.current.update(latestRef.current);

    return () => {
      clearRoot();
      texture.dispose();
      stage.dispose();
      apiRef.current = null;
    };
    // Mount-only scene lifecycle; updates flow through apiRef.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    apiRef.current?.update({ lens, estate, ops, selectedKey, onSelect });
  }, [lens, estate, ops, selectedKey, onSelect]);

  return <div className="firm-stage" ref={hostRef} />;
}
