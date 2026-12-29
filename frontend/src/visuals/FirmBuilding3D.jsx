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

function makeScreenTexture(seed) {
  const canvas = document.createElement("canvas");
  canvas.width = 192;
  canvas.height = 120;
  const ctx = canvas.getContext("2d");
  const bg = ctx.createLinearGradient(0, 0, 0, 120);
  bg.addColorStop(0, "#0b1d33");
  bg.addColorStop(1, "#102b48");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 192, 120);
  let state = (seed * 9301 + 49297) % 233280;
  const rnd = () => {
    state = (state * 9301 + 49297) % 233280;
    return state / 233280;
  };
  // Abstract command-centre panels; deliberately no numbers or fabricated metrics.
  const palette = ["#5b8def", "#36b37e", "#e2a03f", "#7a5af5", "#4cc3d9"];
  for (let p = 0; p < 3; p += 1) {
    const x = 8 + p * 61;
    ctx.fillStyle = "rgba(255,255,255,.07)";
    ctx.fillRect(x, 8, 55, 48);
    ctx.strokeStyle = "rgba(255,255,255,.2)";
    ctx.strokeRect(x + 0.5, 8.5, 54, 47);
    ctx.fillStyle = palette[(seed + p) % palette.length];
    for (let i = 0; i < 5; i += 1) {
      const h = 6 + rnd() * 26;
      ctx.globalAlpha = 0.65 + rnd() * 0.35;
      ctx.fillRect(x + 6 + i * 9, 48 - h, 5, h);
    }
    ctx.globalAlpha = 1;
  }
  ctx.strokeStyle = "rgba(91,141,239,.8)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  for (let i = 0; i <= 24; i += 1) {
    const x = 10 + i * 7.1;
    const y = 92 - Math.sin(i * 0.55 + seed) * 15 - rnd() * 6;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();
  ctx.fillStyle = "rgba(76,195,217,.65)";
  for (let i = 0; i < 7; i += 1) ctx.fillRect(10 + i * 24, 105, 14 + rnd() * 5, 5);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function addMonitorBank(root, x, y, z, cols, rows) {
  const screenW = 0.7;
  const screenH = 0.42;
  const gap = 0.055;
  const totalW = cols * screenW + (cols - 1) * gap;
  const totalH = rows * screenH + (rows - 1) * gap;
  addBox(root, totalW + 0.18, totalH + 0.18, 0.08, stdShell(0x172b40, 0.45, 0.5), x, y, z - 0.02);
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const sx = x - totalW / 2 + screenW / 2 + c * (screenW + gap);
      const sy = y - totalH / 2 + screenH / 2 + r * (screenH + gap);
      const plane = new THREE.Mesh(
        new THREE.PlaneGeometry(screenW - 0.035, screenH - 0.035),
        new THREE.MeshBasicMaterial({ map: makeScreenTexture(r * cols + c + 1), toneMapped: false }),
      );
      plane.position.set(sx, sy, z + 0.035);
      root.add(plane);
    }
  }
}

function buildShell(root, firmName) {
  // Server-room cutaway shell: floor, solid walls, ceiling soffit, cable trays, lights and the firm sign.
  const floorMat = stdShell(0xdde8f3, 0.82, 0.08);
  const wallMat = stdShell(0xe6eef7, 0.78, 0.1);
  const lowerWall = stdShell(0x9db2c8, 0.7, 0.2);
  const trimMat = stdShell(0x7d97b2, 0.45, 0.45);
  const darkMetal = stdShell(0x405a75, 0.55, 0.45);
  const glassMat = stdShell(0x284d73, 0.22, 0.55, { emissive: 0x17324e, emissiveIntensity: 0.25 });

  addBox(root, 12.6, 0.18, 7.8, floorMat, 0, -0.1, 0.05);
  const grid = new THREE.GridHelper(12, 20, 0xb9cee2, 0xcfe0ef);
  grid.position.set(0, 0.005, 0.05);
  grid.scale.z = 0.64;
  grid.material.transparent = true;
  grid.material.opacity = 0.65;
  root.add(grid);

  // Back wall with baseboard, panel seams and top trim.
  addBox(root, 12.6, 4.35, 0.28, wallMat, 0, 2.08, -3.7);
  addBox(root, 12.6, 0.42, 0.12, lowerWall, 0, 0.28, -3.53);
  addBox(root, 12.6, 0.14, 0.18, trimMat, 0, 4.27, -3.55);
  for (const x of [-4.2, -2.1, 2.1, 4.2]) addBox(root, 0.055, 3.5, 0.05, stdShell(0xc4d4e4), x, 2.2, -3.55);

  // Solid side walls with cutaway front opening.
  addBox(root, 0.25, 3.45, 7.45, wallMat, -6.3, 1.72, 0.08);
  addBox(root, 0.25, 3.45, 7.45, wallMat, 6.3, 1.72, 0.08);
  addBox(root, 0.27, 0.42, 7.45, lowerWall, -6.29, 0.28, 0.08);
  addBox(root, 0.27, 0.42, 7.45, lowerWall, 6.29, 0.28, 0.08);
  addBox(root, 0.28, 0.14, 7.45, trimMat, -6.28, 3.43, 0.08);
  addBox(root, 0.28, 0.14, 7.45, trimMat, 6.28, 3.43, 0.08);
  // Door on the left wall and a glazed panel on the right wall.
  addBox(root, 0.07, 2.15, 1.02, darkMetal, -6.15, 1.18, 1.8);
  addBox(root, 0.09, 0.05, 0.2, stdShell(0xd8e4f0, 0.3, 0.7), -6.1, 1.12, 2.18);
  addBox(root, 0.07, 1.05, 2.1, glassMat, 6.15, 2.05, -0.6);
  for (const z of [-1.65, -0.6, 0.45]) addBox(root, 0.09, 1.14, 0.08, trimMat, 6.12, 2.05, z);

  // Ceiling soffits around the cutaway and recessed light strips.
  addBox(root, 12.4, 0.16, 0.62, trimMat, 0, 4.13, -3.36);
  addBox(root, 0.46, 0.16, 7.2, trimMat, -6.02, 4.13, 0.1);
  addBox(root, 0.46, 0.16, 7.2, trimMat, 6.02, 4.13, 0.1);
  for (const x of [-3.7, 0, 3.7]) {
    addBox(root, 2.35, 0.07, 0.24, stdShell(0xf6fbff, 0.25, 0.05, { emissive: 0xffffff, emissiveIntensity: 0.75 }), x, 4.0, -1.35);
    addBox(root, 2.45, 0.06, 0.32, darkMetal, x, 4.07, -1.35);
  }

  // Wall-mounted cable trays and ventilation units.
  addBox(root, 11.5, 0.09, 0.34, darkMetal, 0, 3.16, -3.35);
  addBox(root, 11.5, 0.07, 0.22, stdShell(0xbfcfdf, 0.4, 0.5), 0, 3.27, -3.37);
  const cableColors = [0x2f80ed, 0x1f9f9a, 0xe2a03f, 0x7a5af5];
  for (let i = 0; i < 8; i += 1) {
    addBox(root, 1.1, 0.035, 0.08, stdShell(cableColors[i % cableColors.length], 0.5, 0.2), -4.6 + i * 1.32, 3.22, -3.27);
  }
  for (const x of [-5.15, 5.15]) {
    addBox(root, 0.82, 0.46, 0.12, stdShell(0xc9d7e6, 0.55, 0.35), x, 3.32, -3.5);
    for (let i = 0; i < 4; i += 1) addBox(root, 0.66, 0.035, 0.04, darkMetal, x, 3.2 + i * 0.085, -3.43);
  }

  // Command-centre wall display bank (abstract ambient panels, no fabricated metrics).
  addMonitorBank(root, 0, 2.55, -3.5, 4, 2);

  // Wall control panel beside the door.
  addBox(root, 0.08, 0.46, 0.34, darkMetal, -6.14, 1.5, 0.95);
  for (let i = 0; i < 3; i += 1) {
    const led = new THREE.Mesh(
      new THREE.SphereGeometry(0.022, 8, 8),
      new THREE.MeshStandardMaterial({ color: [0x36b37e, 0x5b8def, 0xe2a03f][i], emissive: [0x36b37e, 0x5b8def, 0xe2a03f][i], emissiveIntensity: 0.8 }),
    );
    led.position.set(-6.09, 1.66 - i * 0.1, 0.9 + (i % 2) * 0.09);
    root.add(led);
  }

  // Fire extinguisher by the door.
  const extinguisher = new THREE.Mesh(
    new THREE.CylinderGeometry(0.075, 0.075, 0.44, 12),
    new THREE.MeshStandardMaterial({ color: 0xc9372a, roughness: 0.45, metalness: 0.2 }),
  );
  extinguisher.position.set(-6.02, 0.5, 2.55);
  root.add(extinguisher);
  addBox(root, 0.14, 0.06, 0.14, darkMetal, -6.02, 0.78, 2.55);

  // Sparse floor-standing cooling unit and UPS cabinet at the open front corners.
  addBox(root, 0.58, 1.28, 0.52, stdShell(0xd4dee9, 0.6, 0.3), 5.5, 0.64, 2.85);
  addBox(root, 0.48, 0.86, 0.06, stdShell(0x405a75, 0.55, 0.35), 5.5, 0.68, 3.13);
  for (let i = 0; i < 5; i += 1) addBox(root, 0.4, 0.045, 0.04, stdShell(0x9fb2c6, 0.5, 0.3), 5.5, 0.38 + i * 0.14, 3.17);
  addBox(root, 0.05, 0.05, 0.04, stdShell(0x36b37e, 0.4, 0.2, { emissive: 0x36b37e, emissiveIntensity: 0.8 }), 5.5, 1.18, 3.18);
  addBox(root, 0.54, 1.05, 0.48, stdShell(0x2c3d53, 0.55, 0.5), -5.5, 0.53, 2.85);
  addBox(root, 0.44, 0.12, 0.05, stdShell(0x1f2d3e, 0.5, 0.4), -5.5, 0.8, 3.12);
  addBox(root, 0.05, 0.05, 0.04, stdShell(0x36b37e, 0.4, 0.2, { emissive: 0x36b37e, emissiveIntensity: 0.8 }), -5.5, 0.96, 3.14);

  // Flush floor cable vents in the centre aisle.
  for (const z of [0.25, 1.05, 2.15]) {
    addBox(root, 0.52, 0.025, 0.3, stdShell(0x7c93ab, 0.5, 0.55), 0, 0.015, z);
    for (let i = 0; i < 5; i += 1) addBox(root, 0.44, 0.012, 0.022, stdShell(0x475e77, 0.5, 0.4), 0, 0.03, z - 0.1 + i * 0.05);
  }

  // Firm name sign mounted on the back wall.
  const title = firmName ? firmName.toUpperCase() : "FIRM SERVER ROOM";
  const sign = makeLabel(title, {
    fontSize: 26,
    color: "#17324F",
    border: "#9db8d6",
    background: "rgba(255,255,255,.96)",
    heightWorld: 0.42,
    maxWidth: 640,
  });
  sign.position.set(0, 3.66, -3.5);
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

export default function FirmBuilding3D({ lens, estate, ops, firmName, selectedKey, onSelect, onFail, resetToken = 0 }) {
  const hostRef = useRef(null);
  const apiRef = useRef(null);
  const latestRef = useRef({});
  latestRef.current = { lens, estate, ops, firmName, selectedKey, onSelect };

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
        if (!data?.objectKey) return;
        const current = latestRef.current;
        // Tapping the selected component again returns to the whole-building overview.
        current.onSelect?.(data.objectKey === current.selectedKey ? null : data.objectKey);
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
        const padMat = stdShell(0xb9cde2, 0.82, 0.18);
        addBox(root, zone.w, 0.14, zone.d, padMat, zone.x, 0.02, zone.z);
        addBox(root, zone.w, 0.02, 0.06, stdShell(0xe2a03f, 0.5, 0.2, { emissive: 0xe2a03f, emissiveIntensity: 0.15 }), zone.x, 0.11, zone.z + zone.d / 2 - 0.08);
        const edge = new THREE.LineSegments(
          new THREE.EdgesGeometry(new THREE.BoxGeometry(zone.w, 0.14, zone.d)),
          new THREE.LineBasicMaterial({ color: zone.color, transparent: true, opacity: 0.85 }),
        );
        edge.position.set(zone.x, 0.02, zone.z);
        root.add(edge);

        const count = zone.options.length;
        const label = makeLabel(`${zone.label}${count ? "" : " · EMPTY"}`, {
          fontSize: 18,
          color: "#172B4D",
          border: hexColor(zone.color),
          background: "rgba(255,255,255,.94)",
          heightWorld: 0.22,
          maxWidth: 320,
        });
        label.position.set(zone.x, 0.56, zone.z + zone.d / 2 + 0.13);
        root.add(label);

        if (!count) continue;
        const offsets = spreadGrid(count, zone.w, zone.d);
        zone.options.forEach((item, index) => {
          const [dx, dz] = offsets[index];
          const basePos = new THREE.Vector3(zone.x + dx, 0.25, zone.z + dz - 0.04);
          if (item.legacy) {
            const legacyGroup = new THREE.Group();
            legacyRack(legacyGroup, -0.36, 0, 0x7a8796);
            legacyRack(legacyGroup, 0.36, 0, 0x7a8796);
            legacyGroup.position.copy(basePos);
            legacyGroup.scale.setScalar(0.86);
            root.add(legacyGroup);
            registerObject("legacy", legacyGroup, 0.86, basePos, { hitW: 1.85, hitH: 1.25, hitD: 0.95, hitY: 0.6 });
            return;
          }
          const built = buildChassis(
            { ...item, tiers: item.tiers || [] },
            item.asBuilt.tier || "standard",
            item.asBuilt.tierLabel || "",
          );
          const group = built.group;
          group.position.copy(basePos);
          group.scale.setScalar(0.38);
          root.add(group);
          registerObject(item.key, group, 0.38, basePos, { hitW: 1.3, hitH: 1.3, hitD: 1.02, hitY: 0.66, item });
          if (item.lifecycle === "provisioning") {
            const ring = new THREE.Mesh(
              new THREE.TorusGeometry(0.52, 0.03, 8, 32),
              new THREE.MeshBasicMaterial({ color: 0xe2a03f, transparent: true, opacity: 0.8 }),
            );
            ring.rotation.x = Math.PI / 2;
            ring.position.set(basePos.x, 0.13, basePos.z);
            root.add(ring);
            pulseRings.push(ring);
          }
        });
      }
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
      zoneLabel("CONTROL ROOM · TPS / MIS / DSS / ESS / KMS", -3.55, 2.02, -2.32, 430);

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
        registerObject(node.id, group, 0.78, pos, { hitW: 1.15, hitH: 1.2, hitD: 1.05, hitY: 0.55, kind: "unit", node });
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
        registerObject(node.id, group, 0.62, pos, { hitW: 1.05, hitH: 0.9, hitD: 0.85, hitY: 0.42, kind: "external", node });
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
        registerObject(node.id, built.group, 0.46, pos, { hitW: 0.88, hitH: 0.88, hitD: 0.8, hitY: 0.44, kind: "system", node });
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
        registerObject(key, group, 0.78, pos, { hitW: 1.05, hitH: 1.05, hitD: 0.92, hitY: 0.52, kind: "role", role });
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
      buildShell(root, data.firmName);
      if (data.lens === "operations") buildOperations(data);
      else buildInfrastructure(data);
      selectionRing = new THREE.Mesh(
        new THREE.TorusGeometry(0.68, 0.036, 8, 44),
        new THREE.MeshBasicMaterial({ color: 0xffb020, transparent: true, opacity: 0.95 }),
      );
      selectionRing.rotation.x = Math.PI / 2;
      selectionRing.visible = false;
      root.add(selectionRing);
      const estateSig = data.lens === "infrastructure"
        ? (data.estate?.items || []).map((row) => `${row.id}:${row.lifecycle}:${row.asBuilt?.tier}`).join(",")
        : [(data.ops?.units || []).length, (data.ops?.systems || []).length, (data.ops?.roles || []).length].join(",");
      builtKey = `${data.lens}|${data.firmName || ""}|${estateSig}`;
    }

    function apply() {
      const data = latestRef.current;
      const selected = data.selectedKey && objects.has(data.selectedKey) ? objects.get(data.selectedKey) : null;
      for (const obj of objects.values()) {
        const isSelected = obj.key === data.selectedKey;
        const dim = Boolean(data.selectedKey) && !isSelected;
        const scale = obj.baseScale * (isSelected ? 1.95 : 1);
        obj.group.scale.setScalar(scale);
        const lift = isSelected ? 0.16 : 0;
        obj.group.position.y = obj.basePos.y + lift;
        for (const row of obj.materials) {
          row.material.transparent = dim || row.transparent;
          row.material.opacity = row.opacity * (dim ? 0.1 : 1);
        }
      }
      if (selectionRing) {
        if (selected) {
          selectionRing.visible = true;
          selectionRing.position.set(selected.basePos.x, 0.14, selected.basePos.z);
          selectionRing.scale.setScalar(selected.key === "legacy" ? 1.7 : 1.35);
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
        const key = `${next.lens}|${next.firmName || ""}|${estateSig}`;
        if (key !== builtKey) build(next);
        apply();
      },
      apply,
      resetView() {
        stage.setPose(overviewPose(latestRef.current.lens, host));
      },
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
    apiRef.current?.update({ lens, estate, ops, firmName, selectedKey, onSelect });
  }, [lens, estate, ops, firmName, selectedKey, onSelect]);

  useEffect(() => {
    if (resetToken) apiRef.current?.resetView();
  }, [resetToken]);

  return <div className="firm-stage" ref={hostRef} />;
}
