/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { createStage, disposeObject } from "../world/worldKernel.js";
import { addHit, buildGate, buildMachine, buildRoleStation, buildUnit, mat } from "../world/mapObjects.js";
import {
  addRoundedBox,
  backdropTexture,
  consoleTexture,
  enableShadows,
  floorTextures,
  glowSprite,
  perforatedTexture,
  radialGlowTexture,
  wallPanelTexture,
} from "../world/visualKit.js";
import { buildChassis } from "../studio/PlatformWorkbench3D.jsx";

const POSES = {
  infrastructure: { target: [0, 1.0, 0.15], yaw: 0.18, pitch: 0.98, radius: 18.0 },
  operations: { target: [0, 1.15, 0.1], yaw: 0.16, pitch: 1.0, radius: 18.1 },
};
const ZOOM = { targetOffsetY: 0.8, radius: 5.6, yaw: 0.28, pitch: 0.94 };
const LIFE_COLORS = {
  online: 0x46d6a0,
  provisioning: 0xf0b45c,
  available: 0x5d9dff,
  legacy: 0xd6a45a,
};

function overviewPose(lens, host) {
  const pose = POSES[lens] || POSES.infrastructure;
  const width = host?.clientWidth || 900;
  const height = host?.clientHeight || 700;
  const aspect = width / Math.max(1, height);
  const radius = Math.min(24, Math.max(pose.radius, pose.radius * (1.12 / Math.max(0.55, aspect))));
  return { ...pose, radius };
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

function addMonitorBank(root, x, y, z, cols, rows, glowTex) {
  const screenW = 0.78;
  const screenH = 0.44;
  const gap = 0.055;
  const totalW = cols * screenW + (cols - 1) * gap;
  const totalH = rows * screenH + (rows - 1) * gap;
  const mountMat = mat(0x08182b, { roughness: 0.34, metalness: 0.62 });
  const bezelMat = mat(0x14263b, { roughness: 0.3, metalness: 0.56 });
  addRoundedBox(root, totalW + 0.28, totalH + 0.28, 0.1, mountMat, x, y, z - 0.05, { radius: 0.05 });
  addRoundedBox(root, totalW + 0.16, 0.035, 0.16, mat(0x4a90e2, { emissive: 0x2d7bdc, emissiveIntensity: 1.1 }), x, y - totalH / 2 - 0.1, z + 0.02, { radius: 0.015 });
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const sx = x - totalW / 2 + screenW / 2 + c * (screenW + gap);
      const sy = y - totalH / 2 + screenH / 2 + r * (screenH + gap);
      addRoundedBox(root, screenW, screenH, 0.055, bezelMat, sx, sy, z, { radius: 0.022 });
      const texture = consoleTexture(r * cols + c + 1, {
        accent: ["#4ca7ff", "#53d8b0", "#7db6ff"][(r * cols + c) % 3],
      });
      const screenMat = new THREE.MeshStandardMaterial({
        map: texture,
        emissiveMap: texture,
        emissive: 0xffffff,
        emissiveIntensity: 0.56,
        roughness: 0.25,
        metalness: 0.1,
      });
      const plane = new THREE.Mesh(new THREE.PlaneGeometry(screenW - 0.07, screenH - 0.07), screenMat);
      plane.position.set(sx, sy, z + 0.034);
      root.add(plane);
    }
  }
  if (glowTex) glowSprite(root, glowTex, { x, y, z: z + 0.12, color: 0x3c8fff, size: totalW + 2.2, opacity: 0.16 });
}

function addCableRun(root, points, color, radius = 0.018) {
  const curve = new THREE.CatmullRomCurve3(points.map(([px, py, pz]) => new THREE.Vector3(px, py, pz)));
  const mesh = new THREE.Mesh(
    new THREE.TubeGeometry(curve, 36, radius, 6, false),
    mat(color, { roughness: 0.5, metalness: 0.32, emissive: color, emissiveIntensity: 0.08 }),
  );
  root.add(mesh);
  return mesh;
}

function buildShell(root, firmName, assets, domLabels, compact = false) {
  const { glowTex, fans } = assets;
  const floor = floorTextures({ repeat: [6, 4], seed: 23 });
  const wallMap = wallPanelTexture({ repeat: [4, 1], seed: 11 });
  const wallMapSide = wallPanelTexture({ repeat: [2, 1], seed: 14 });
  const perfMap = perforatedTexture({ repeat: [1, 1] });
  const floorMat = new THREE.MeshStandardMaterial({
    map: floor.map,
    roughnessMap: floor.roughnessMap,
    roughness: 0.72,
    metalness: 0.36,
    envMapIntensity: 0.7,
  });
  const wallMat = new THREE.MeshStandardMaterial({
    map: wallMap,
    roughness: 0.7,
    metalness: 0.34,
    envMapIntensity: 0.55,
  });
  const sideWallMat = new THREE.MeshStandardMaterial({
    map: wallMapSide,
    roughness: 0.7,
    metalness: 0.34,
    envMapIntensity: 0.55,
  });
  const trimMat = mat(0x1a334e, { roughness: 0.36, metalness: 0.64 });
  const darkMetal = mat(0x0b1a2c, { roughness: 0.38, metalness: 0.66 });
  const steel = mat(0x5f86ad, { roughness: 0.28, metalness: 0.74 });
  const glassMat = new THREE.MeshStandardMaterial({
    color: 0x2b648f,
    roughness: 0.14,
    metalness: 0.62,
    transparent: true,
    opacity: 0.36,
    envMapIntensity: 1.5,
    emissive: 0x13395a,
    emissiveIntensity: 0.35,
  });

  // Backdrop beyond the cutaway (studio night gradient and soft grid).
  const backdrop = new THREE.Mesh(
    new THREE.PlaneGeometry(30, 15),
    new THREE.MeshBasicMaterial({ map: backdropTexture(), depthWrite: false, fog: false }),
  );
  backdrop.position.set(0, 4.2, -9.5);
  root.add(backdrop);
  const horizonFloor = new THREE.Mesh(new THREE.PlaneGeometry(36, 22), mat(0x071322, { roughness: 0.85, metalness: 0.24 }));
  horizonFloor.rotation.x = -Math.PI / 2;
  horizonFloor.position.set(0, -0.34, -4.8);
  horizonFloor.receiveShadow = true;
  root.add(horizonFloor);

  // Raised server-room floor.
  const floorMesh = addRoundedBox(root, 13.25, 0.24, 8.55, floorMat, 0, -0.11, 0.05, { radius: 0.05 });
  floorMesh.receiveShadow = true;
  floorMesh.castShadow = false;
  addRoundedBox(root, 13.35, 0.09, 8.65, darkMetal, 0, -0.22, 0.05, { radius: 0.04 });
  // Perimeter inlay light for a clear diorama edge.
  for (const [w, d, x, z] of [[12.9, 0.035, 0, 4.28], [0.035, 8.1, -6.34, 0.05], [0.035, 8.1, 6.34, 0.05]]) {
    addRoundedBox(root, w, 0.024, d, mat(0x54b4ff, { emissive: 0x2f8ae6, emissiveIntensity: 1.7 }), x, -0.02, z, { radius: 0.01, castShadow: false, receiveShadow: false });
  }

  // Back wall and acoustic/metal panel details.
  addRoundedBox(root, 12.65, 4.32, 0.3, wallMat, 0, 2.06, -3.7, { radius: 0.03 });
  addRoundedBox(root, 12.65, 0.46, 0.15, darkMetal, 0, 0.25, -3.52, { radius: 0.025 });
  addRoundedBox(root, 12.65, 0.085, 0.04, mat(0x4aa6ff, { emissive: 0x2c79d6, emissiveIntensity: 1.5 }), 0, 0.5, -3.43, { radius: 0.012, castShadow: false, receiveShadow: false });
  addRoundedBox(root, 12.65, 0.16, 0.2, trimMat, 0, 4.26, -3.55, { radius: 0.025 });
  for (const x of [-4.2, -2.1, 2.1, 4.2]) {
    addRoundedBox(root, 0.07, 3.5, 0.09, steel, x, 2.2, -3.54, { radius: 0.02 });
    addRoundedBox(root, 0.025, 2.8, 0.02, mat(0x5ba8f0, { emissive: 0x3284d6, emissiveIntensity: 1.1 }), x + 0.05, 2.05, -3.475, { radius: 0.008, castShadow: false, receiveShadow: false });
  }

  // Side walls, door and glazed panel.
  for (const side of [-1, 1]) {
    addRoundedBox(root, 0.3, 3.45, 7.6, sideWallMat, side * 6.3, 1.72, 0.08, { radius: 0.03 });
    addRoundedBox(root, 0.34, 0.46, 7.6, darkMetal, side * 6.29, 0.25, 0.08, { radius: 0.025 });
    addRoundedBox(root, 0.32, 0.14, 7.6, trimMat, side * 6.28, 3.43, 0.08, { radius: 0.02 });
    addRoundedBox(root, 0.06, 3.1, 0.04, steel, side * 6.14, 1.78, -2.2, { radius: 0.012 });
    addRoundedBox(root, 0.06, 3.1, 0.04, steel, side * 6.14, 1.78, 2.35, { radius: 0.012 });
  }
  addRoundedBox(root, 0.11, 2.22, 1.12, darkMetal, -6.14, 1.16, 1.78, { radius: 0.03 });
  addRoundedBox(root, 0.14, 1.9, 0.84, mat(0x12304b, { roughness: 0.3, metalness: 0.55 }), -6.09, 1.16, 1.78, { radius: 0.025 });
  addRoundedBox(root, 0.16, 0.07, 0.26, steel, -6.04, 1.13, 2.18, { radius: 0.02 });
  addRoundedBox(root, 0.18, 0.11, 0.36, mat(0x62e0b6, { emissive: 0x36b37e, emissiveIntensity: 1.8 }), -6.03, 1.62, 0.95, { radius: 0.018, castShadow: false });
  addRoundedBox(root, 0.11, 1.4, 2.25, glassMat, 6.14, 2.05, -0.58, { radius: 0.025 });
  for (const z of [-1.7, -0.58, 0.55]) addRoundedBox(root, 0.14, 1.5, 0.08, steel, 6.1, 2.05, z, { radius: 0.022 });

  // Ceiling soffits and suspended light bars.
  addRoundedBox(root, 12.5, 0.18, 0.66, trimMat, 0, 4.12, -3.34, { radius: 0.03 });
  addRoundedBox(root, 0.5, 0.18, 7.3, trimMat, -6.0, 4.12, 0.1, { radius: 0.03 });
  addRoundedBox(root, 0.5, 0.18, 7.3, trimMat, 6.0, 4.12, 0.1, { radius: 0.03 });
  const beamMat = new THREE.MeshBasicMaterial({ color: 0xcfefff, toneMapped: false });
  const coneMat = new THREE.MeshBasicMaterial({
    color: 0x86c8ff, transparent: true, opacity: 0.026, depthWrite: false,
    side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false,
  });
  for (const x of [-3.75, 0, 3.75]) {
    addRoundedBox(root, 2.55, 0.1, 0.3, darkMetal, x, 4.05, -1.32, { radius: 0.035 });
    addRoundedBox(root, 2.28, 0.045, 0.2, beamMat, x, 4.0, -1.32, { radius: 0.018, castShadow: false, receiveShadow: false });
    glowSprite(root, glowTex, { x, y: 3.92, z: -1.32, color: 0x9bd7ff, size: 2.8, opacity: 0.3 });
    const cone = new THREE.Mesh(new THREE.ConeGeometry(1.05, 2.9, 26, 1, true), coneMat);
    cone.position.set(x, 2.5, -1.32);
    cone.renderOrder = 2;
    root.add(cone);
  }

  // Wall cable tray, individual cables and vertical drops.
  addRoundedBox(root, 11.9, 0.11, 0.42, darkMetal, 0, 3.13, -3.34, { radius: 0.025 });
  addRoundedBox(root, 11.7, 0.055, 0.3, steel, 0, 3.23, -3.36, { radius: 0.02 });
  const cableColors = [0x2f80ed, 0x1f9f9a, 0xe2a03f, 0x7a5af5, 0x5bc0be, 0xd9694a];
  for (let i = 0; i < 8; i += 1) {
    const x = -4.85 + i * 1.38;
    const color = cableColors[i % cableColors.length];
    addCableRun(root, [
      [x - 0.62, 3.18, -3.2],
      [x - 0.25, 3.05, -3.16],
      [x + 0.12, 3.23, -3.18],
      [x + 0.55, 3.12, -3.22],
    ], color, 0.017);
    if (i % 3 === 0) {
      addCableRun(root, [
        [x + 0.12, 3.23, -3.18],
        [x + 0.18, 2.5, -3.18],
        [x + 0.06, 1.55, -3.15],
        [x + 0.1, 0.75, -3.12],
      ], color, 0.014);
    }
  }
  for (const x of [-5.15, 5.15]) {
    addRoundedBox(root, 0.88, 0.48, 0.15, mat(0x1d3650, { roughness: 0.42, metalness: 0.58 }), x, 3.32, -3.5, { radius: 0.03 });
    for (let i = 0; i < 4; i += 1) addRoundedBox(root, 0.7, 0.035, 0.05, darkMetal, x, 3.2 + i * 0.085, -3.4, { radius: 0.012 });
  }

  // Command-centre wall display bank (abstract panels, no fabricated metrics).
  addMonitorBank(root, 0, 2.5, -3.46, 4, 2, glowTex);

  // Wall control panel, extinguisher and fixtures.
  addRoundedBox(root, 0.11, 0.52, 0.4, darkMetal, -6.13, 1.5, 0.96, { radius: 0.025 });
  const swatches = [0x36e5a0, 0x5b9dff, 0xf0b45c];
  for (let i = 0; i < 3; i += 1) {
    const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.023, 10, 8), mat(swatches[i], { emissive: swatches[i], emissiveIntensity: 2.4 }));
    lamp.position.set(-6.06, 1.66 - i * 0.105, 0.9 + (i % 2) * 0.09);
    root.add(lamp);
  }
  const extBody = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 0.48, 18), mat(0xc43a2d, { roughness: 0.34, metalness: 0.38 }));
  addRoundedBox(root, 0.19, 0.06, 0.19, darkMetal, -6.02, 0.77, 2.55, { radius: 0.025 });
  const extValve = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.04, 0.11, 12), mat(0x1b2a3a, { roughness: 0.4, metalness: 0.6 }));
  extValve.position.set(-6.02, 0.73, 2.55);
  root.add(extValve);
  extBody.position.set(-6.02, 0.49, 2.55);
  root.add(extBody);

  // Cooling unit with rotating fan.
  addRoundedBox(root, 0.68, 1.36, 0.58, mat(0x2a4a68, { roughness: 0.42, metalness: 0.5 }), 5.5, 0.68, 2.85, { radius: 0.055 });
  addRoundedBox(root, 0.58, 0.94, 0.07, mat(0x0b1b2c, { roughness: 0.5, metalness: 0.44, map: perfMap }), 5.5, 0.7, 3.16, { radius: 0.025 });
  const fanHousing = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.032, 8, 30), steel);
  fanHousing.position.set(5.5, 0.95, 3.23);
  root.add(fanHousing);
  const fanBlades = new THREE.Group();
  fanBlades.position.set(5.5, 0.95, 3.21);
  for (let i = 0; i < 5; i += 1) {
    const blade = addRoundedBox(fanBlades, 0.19, 0.055, 0.018, steel, 0, 0, 0, { radius: 0.012 });
    blade.geometry.translate(0.095, 0, 0);
    blade.rotation.z = (i * Math.PI * 2) / 5;
  }
  root.add(fanBlades);
  fans.push(fanBlades);
  addRoundedBox(root, 0.11, 0.045, 0.04, mat(0x52f0bd, { emissive: 0x36b37e, emissiveIntensity: 2.2 }), 5.5, 1.25, 3.18, { radius: 0.012, castShadow: false });

  // UPS cabinet.
  addRoundedBox(root, 0.58, 1.14, 0.52, mat(0x172f49, { roughness: 0.4, metalness: 0.56 }), -5.5, 0.58, 2.85, { radius: 0.045 });
  addRoundedBox(root, 0.48, 0.72, 0.055, darkMetal, -5.5, 0.65, 3.13, { radius: 0.02 });
  for (let i = 0; i < 4; i += 1) addRoundedBox(root, 0.34, 0.055, 0.028, mat(i === 0 ? 0x3a7bd5 : 0x27415f, { emissive: i === 0 ? 0x2f6fc9 : 0x000000, emissiveIntensity: i === 0 ? 1.4 : 0 }), -5.5, 0.46 + i * 0.14, 3.166, { radius: 0.01, castShadow: false });
  addRoundedBox(root, 0.12, 0.05, 0.04, mat(0x52f0bd, { emissive: 0x36b37e, emissiveIntensity: 2.2 }), -5.5, 1.0, 3.18, { radius: 0.012, castShadow: false });

  // Floor cable vents down the centre aisle.
  for (const z of [0.25, 1.05, 2.15]) {
    addRoundedBox(root, 0.56, 0.03, 0.34, mat(0x0a1728, { roughness: 0.5, metalness: 0.55 }), 0, 0.007, z, { radius: 0.015, castShadow: false });
    for (let i = 0; i < 5; i += 1) addRoundedBox(root, 0.46, 0.014, 0.025, steel, 0, 0.022, z - 0.11 + i * 0.055, { radius: 0.006, castShadow: false });
  }

  // Firm sign as an illuminated plaque.
  addRoundedBox(root, 3.75, 0.68, 0.09, mat(0x0a1a2d, { roughness: 0.35, metalness: 0.56 }), 0, 3.67, -3.53, { radius: 0.045, castShadow: false });
  addRoundedBox(root, 3.55, 0.035, 0.05, mat(0x4bafff, { emissive: 0x2f8fe8, emissiveIntensity: 1.9 }), 0, 3.32, -3.47, { radius: 0.012, castShadow: false });
  const title = firmName ? firmName.toUpperCase() : "FIRM SERVER ROOM";
  if (!compact) {
    domLabels.push({
      text: title,
      position: [0, 3.68, -3.36],
      className: "firm-domlabel firm-domlabel--sign",
      title: "Firm operating estate",
    });
  }
}

function buildLegacyRackSet(group) {
  const dark = mat(0x1b2b3d, { roughness: 0.44, metalness: 0.56 });
  const body = mat(0x70849a, { roughness: 0.5, metalness: 0.45 });
  const amber = mat(0xe2a03f, { emissive: 0xe2a03f, emissiveIntensity: 1.4 });
  const green = mat(0x42d5a0, { emissive: 0x36b37e, emissiveIntensity: 2.0 });
  const perf = perforatedTexture({ repeat: [1, 1] });
  const doorMat = new THREE.MeshStandardMaterial({ map: perf, roughness: 0.5, metalness: 0.5 });
  for (const x of [-0.36, 0.36]) {
    addRoundedBox(group, 0.56, 1.08, 0.58, body, x, 0.56, 0, { radius: 0.045 });
    addRoundedBox(group, 0.5, 0.97, 0.05, doorMat, x, 0.56, 0.3, { radius: 0.02 });
    for (let i = 0; i < 4; i += 1) {
      addRoundedBox(group, 0.42, 0.12, 0.06, i === 1 ? amber : dark, x, 0.26 + i * 0.18, 0.335, { radius: 0.015 });
      const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.024, 8, 8), i === 2 ? amber : green);
      lamp.position.set(x - 0.16, 0.28 + i * 0.18, 0.37);
      group.add(lamp);
    }
    addRoundedBox(group, 0.48, 0.06, 0.5, dark, x, 1.13, 0, { radius: 0.02 });
    addRoundedBox(group, 0.36, 0.4, 0.07, dark, x, 0.62, -0.32, { radius: 0.025 });
    addRoundedBox(group, 0.28, 0.28, 0.025, mat(0x243f58, { roughness: 0.42, metalness: 0.4 }), x, 0.62, -0.28, { radius: 0.015 });
  }
  addRoundedBox(group, 1.14, 0.45, 0.36, dark, 0, 0.24, -0.25, { radius: 0.04 });
  const cableColors = [0x2f80ed, 0xe2a03f, 0x7a5af5];
  for (let i = 0; i < 3; i += 1) {
    addCableRun(group, [
      [-0.3 + i * 0.3, 1.12, -0.1],
      [-0.23 + i * 0.3, 0.85, -0.35],
      [-0.3 + i * 0.3, 0.5, -0.5],
    ], cableColors[i], 0.013);
  }
  enableShadows(group);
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

export default function FirmBuilding3D({ lens, estate, ops, firmName, selectedKey, onSelect, onFail, resetToken = 0, zoomToken = 0, zoomFactor = 1, presetToken = 0, presetName = "overview", onPreset, compact = false }) {
  const hostRef = useRef(null);
  const apiRef = useRef(null);
  const latestRef = useRef({});
  const lastPresetTokenRef = useRef(presetToken);
  latestRef.current = { lens, estate, ops, firmName, selectedKey, onSelect, onPreset, compact };

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    let hoverKey = null;
    let domLabels = [];
    let lastSelectedKey = null;
    let currentPreset = "overview";
    const stage = createStage(host, {
      ...POSES[lens] || POSES.infrastructure,
      fov: 34,
      minRadius: 4.2,
      maxRadius: 26,
      orbit: false,
      zoomable: true,
      background: 0x071423,
      environmentIntensity: 0.95,
      toneMappingExposure: 1.28,
      ariaLabel: "Fixed isometric 3D view of the firm estate. Click an object to inspect it.",
      onPick: (data) => {
        if (!data?.objectKey) return;
        const current = latestRef.current;
        current.onSelect?.(data.objectKey === current.selectedKey ? null : data.objectKey);
      },
      onHover: (data) => {
        const next = data?.objectKey || null;
        if (next === hoverKey) return;
        hoverKey = next;
        apiRef.current?.apply();
      },
      onFail,
    });
    if (!stage) return undefined;
    stage.scene.fog = new THREE.FogExp2(0x071423, 0.012);

    const practicalCool = new THREE.PointLight(0x66c7ff, 68, 17, 2);
    practicalCool.position.set(-4.8, 3.25, 2.4);
    stage.scene.add(practicalCool);
    const practicalWarm = new THREE.PointLight(0xffb675, 52, 16, 2);
    practicalWarm.position.set(4.8, 3.0, 1.8);
    stage.scene.add(practicalWarm);

    const root = new THREE.Group();
    stage.scene.add(root);
    let builtKey = "";
    let objects = new Map();
    let targets = [];
    let selectionRing = null;
    let pulseRings = [];
    let flowItems = [];
    let linkRows = [];
    let fans = [];

    function clearRoot() {
      for (const child of [...root.children]) {
        disposeObject(child);
        root.remove(child);
      }
      objects = new Map();
      targets = [];
      selectionRing = null;
      pulseRings = [];
      flowItems = [];
      linkRows = [];
      fans = [];
      domLabels = [];
    }

    function registerObject(key, group, baseScale, basePos, extra = {}) {
      const materials = collectMaterials(group);
      const hit = addHit(root, extra.hitW || 0.95, extra.hitH || 1.2, extra.hitD || 0.85, { objectKey: key }, 0);
      hit.position.set(basePos.x, basePos.y + (extra.hitY || 0.62), basePos.z);
      targets.push(hit);
      objects.set(key, { key, group, materials, baseScale, basePos, hit, ...extra });
    }

    function buildInfrastructure(data, assets) {
      const model = data.estate;
      const { glowTex } = assets;
      const placed = new Map();
      for (const zone of model?.zones || []) {
        const padMat = new THREE.MeshStandardMaterial({
          color: 0x0d2137,
          roughness: 0.58,
          metalness: 0.44,
          emissive: zone.color,
          emissiveIntensity: 0.055,
          envMapIntensity: 0.8,
        });
        addRoundedBox(root, zone.w, 0.15, zone.d, padMat, zone.x, 0.035, zone.z, { radius: 0.06 });
        addRoundedBox(root, zone.w - 0.12, 0.025, 0.055, mat(zone.color, { emissive: zone.color, emissiveIntensity: 1.5 }), zone.x, 0.115, zone.z + zone.d / 2 - 0.1, { radius: 0.012, castShadow: false, receiveShadow: false });
        addRoundedBox(root, 0.055, 0.025, zone.d - 0.2, mat(zone.color, { emissive: zone.color, emissiveIntensity: 1.1 }), zone.x - zone.w / 2 + 0.1, 0.115, zone.z, { radius: 0.012, castShadow: false, receiveShadow: false });
        const edge = new THREE.LineSegments(
          new THREE.EdgesGeometry(new THREE.BoxGeometry(zone.w, 0.15, zone.d)),
          new THREE.LineBasicMaterial({ color: zone.color, transparent: true, opacity: 0.42 }),
        );
        edge.position.set(zone.x, 0.035, zone.z);
        root.add(edge);
        const count = zone.options.length;
        if (!data.compact) {
          domLabels.push({
            text: `${zone.label}${count ? "" : " · EMPTY"}`,
            position: [zone.x, 0.6, zone.z + zone.d / 2 + 0.14],
            className: "firm-domlabel firm-domlabel--zone",
            title: `Focus ${zone.label}`,
            onClick: () => applyPreset(zone.key),
          });
        }

        if (!count) continue;
        const offsets = spreadGrid(count, zone.w, zone.d);
        zone.options.forEach((item, index) => {
          const [dx, dz] = offsets[index];
          const x = zone.x + dx;
          const z = zone.z + dz - 0.04;
          const lifeColor = LIFE_COLORS[item.lifecycle] || LIFE_COLORS.available;
          // Shared pedestal keeps every chassis grounded on the raised floor.
          addRoundedBox(root, 1.36, 0.13, 1.08, mat(0x0a192b, { roughness: 0.42, metalness: 0.58 }), x, 0.175, z, { radius: 0.045 });
          addRoundedBox(root, 1.16, 0.025, 0.9, mat(lifeColor, { emissive: lifeColor, emissiveIntensity: 0.62 }), x, 0.245, z, { radius: 0.012, castShadow: false });
          const lifeRing = new THREE.Mesh(new THREE.TorusGeometry(0.63, 0.026, 8, 42), new THREE.MeshBasicMaterial({ color: lifeColor, transparent: true, opacity: 0.7, toneMapped: false }));
          lifeRing.rotation.x = Math.PI / 2;
          lifeRing.scale.set(1.05, 0.72, 1);
          lifeRing.position.set(x, 0.25, z);
          root.add(lifeRing);
          if (item.lifecycle === "provisioning") pulseRings.push(lifeRing);

          if (item.legacy) {
            const legacyGroup = new THREE.Group();
            buildLegacyRackSet(legacyGroup);
            legacyGroup.scale.setScalar(0.86);
            const basePos = new THREE.Vector3(x, 0.245, z);
            legacyGroup.position.copy(basePos);
            root.add(legacyGroup);
            registerObject("legacy", legacyGroup, 0.86, basePos, { hitW: 1.75, hitH: 1.25, hitD: 1.02, hitY: 0.58, ringY: 0.26 });
            placed.set("legacy", basePos);
            return;
          }
          const built = buildChassis(
            { ...item, tiers: item.tiers || [] },
            item.asBuilt.tier || "standard",
            item.asBuilt.tierLabel || "",
          );
          const group = built.group;
          const scale = 0.42;
          group.scale.setScalar(scale);
          group.updateMatrixWorld(true);
          const box = new THREE.Box3().setFromObject(group);
          const basePos = new THREE.Vector3(x, 0.245 - box.min.y, z);
          group.position.copy(basePos);
          root.add(group);
          enableShadows(group);
          registerObject(item.key, group, scale, basePos, { hitW: 1.58, hitH: 1.62, hitD: 1.28, hitY: 0.7, item, ringY: 0.26 });
          placed.set(item.optionKey, basePos);
          addRoundedBox(root, 0.09, 0.08, 0.09, mat(lifeColor, { emissive: lifeColor, emissiveIntensity: 2.1 }), x - 0.56, 0.27, z + 0.42, { radius: 0.02, castShadow: false });
        });
      }

      // Existing live integrations as illuminated floor conduits with pulses.
      const seen = new Set();
      for (const item of model?.items || []) {
        if (item.lifecycle !== "online") continue;
        for (const dep of item.integrations || []) {
          const a = placed.get(item.optionKey);
          const b = placed.get(dep.otherKey);
          if (!a || !b) continue;
          const pair = [item.optionKey, dep.otherKey].sort().join("|");
          if (seen.has(pair) || seen.size >= 14) continue;
          seen.add(pair);
          const start = new THREE.Vector3(a.x, 0.28, a.z);
          const end = new THREE.Vector3(b.x, 0.28, b.z);
          const mid = new THREE.Vector3((a.x + b.x) / 2, 0.72, (a.z + b.z) / 2 + 0.18);
          const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
          const outer = new THREE.Mesh(
            new THREE.TubeGeometry(curve, 36, 0.045, 6, false),
            new THREE.MeshBasicMaterial({ color: 0x3a9cff, transparent: true, opacity: 0.16, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }),
          );
          const core = new THREE.Mesh(
            new THREE.TubeGeometry(curve, 36, 0.016, 5, false),
            new THREE.MeshBasicMaterial({ color: 0x8bd8ff, transparent: true, opacity: 0.72, depthWrite: false, toneMapped: false }),
          );
          outer.renderOrder = 3;
          core.renderOrder = 4;
          root.add(outer, core);
          const pulse = glowSprite(root, glowTex, { size: 0.33, color: 0x86d8ff, opacity: 0.85 });
          pulse.position.copy(curve.getPointAt(0.25));
          linkRows.push({
            from: item.key, to: `opt:${dep.otherKey}`,
            outer, core, outerOpacity: 0.16, coreOpacity: 0.72,
          });
          flowItems.push({ mesh: pulse, curve, offset: linkRows.length * 0.31, speed: 0.075, spin: 0 });
        }
      }
    }

    function buildOperations(data, assets) {
      const model = data.ops;
      if (!model) return;
      const { glowTex } = assets;
      // Raised decks for the three operational bands.
      const flowDeck = mat(0x0f243a, { roughness: 0.56, metalness: 0.42, envMapIntensity: 0.75 });
      addRoundedBox(root, 11.45, 0.14, 2.5, flowDeck, 0, 0.04, 1.92, { radius: 0.06 });
      addRoundedBox(root, 11.45, 0.14, 2.15, flowDeck, 0, 0.04, -0.98, { radius: 0.06 });
      addRoundedBox(root, 8.35, 0.44, 1.36, mat(0x102943, { roughness: 0.5, metalness: 0.46 }), 0, 0.22, -2.8, { radius: 0.065 });
      addRoundedBox(root, 8.1, 0.035, 0.055, mat(0x4ba6ff, { emissive: 0x2f7fe0, emissiveIntensity: 1.6 }), 0, 0.455, -2.13, { radius: 0.012, castShadow: false });
      addRoundedBox(root, 11.2, 0.02, 0.04, mat(0xf0b45c, { emissive: 0xf0a43f, emissiveIntensity: 1.2 }), 0, 0.115, 3.12, { radius: 0.01, castShadow: false });
      addRoundedBox(root, 11.2, 0.02, 0.04, mat(0x4ba6ff, { emissive: 0x2f7fe0, emissiveIntensity: 1.2 }), 0, 0.115, -2.12, { radius: 0.01, castShadow: false });

      const zoneLabel = (text, x, y, z, presetKey) => {
        if (data.compact) return;
        domLabels.push({
          text,
          position: [x, y, z],
          className: "firm-domlabel firm-domlabel--zone",
          title: "Focus this view",
          onClick: () => applyPreset(presetKey),
        });
      };
      zoneLabel("UNITS & MATERIAL FLOWS", -3.45, 0.84, 3.05, "flow");
      zoneLabel("SYSTEMS & APPLICATIONS", -3.45, 1.42, -1.78, "systems");
      zoneLabel("CONTROL ROOM", -3.5, 2.06, -2.34, "control");

      const positions = new Map();
      const units = model.units || [];
      units.forEach((node, index) => {
        const step = units.length > 1 ? Math.min(1.08, 8.8 / (units.length - 1)) : 0;
        const x = (index - (units.length - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.115, 1.62);
        const group = buildUnit(node, index);
        group.scale.setScalar(0.88);
        group.position.copy(pos);
        root.add(group);
        positions.set(node.id, pos);
        registerObject(node.id, group, 0.88, pos, { hitW: 1.15, hitH: 1.15, hitD: 1.02, hitY: 0.55, kind: "unit", node, ringY: 0.13 });
      });

      const externals = model.externals || [];
      externals.forEach((node, index) => {
        const step = externals.length > 1 ? Math.min(2.2, 7.6 / (externals.length - 1)) : 0;
        const x = (index - (externals.length - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.115, 2.95);
        const group = buildGate(node, index);
        group.scale.setScalar(0.72);
        group.position.copy(pos);
        root.add(group);
        positions.set(node.id, pos);
        registerObject(node.id, group, 0.72, pos, { hitW: 1.02, hitH: 0.9, hitD: 0.82, hitY: 0.43, kind: "external", node, ringY: 0.13 });
      });

      const systems = model.systems || [];
      const rows = systems.length > 7 ? 2 : 1;
      const perRow = Math.max(1, Math.ceil(systems.length / rows));
      const rowZ = rows === 2 ? [-1.55, -0.68] : [-1.08];
      systems.forEach((node, index) => {
        const row = Math.min(rows - 1, Math.floor(index / perRow));
        const col = index % perRow;
        const count = Math.min(perRow, systems.length - row * perRow);
        const step = count > 1 ? Math.min(1.12, 8.8 / (count - 1)) : 0;
        const x = (col - (count - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.115, rowZ[row]);
        const built = buildMachine(node);
        built.group.scale.setScalar(0.62);
        built.group.position.copy(pos);
        root.add(built.group);
        const dot = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.02, 6, 28), new THREE.MeshBasicMaterial({ color: node.status === "inherited" ? 0xf0b45c : 0x5fa8ff, transparent: true, opacity: 0.42 }));
        dot.rotation.x = Math.PI / 2;
        dot.position.set(x, 0.13, pos.z);
        root.add(dot);
        positions.set(node.id, pos);
        registerObject(node.id, built.group, 0.62, pos, { hitW: 0.95, hitH: 0.95, hitD: 0.86, hitY: 0.47, kind: "system", node, ringY: 0.14 });
      });

      const roles = model.roles || [];
      roles.forEach((role, index) => {
        const step = roles.length > 1 ? Math.min(1.42, 6.2 / (roles.length - 1)) : 0;
        const x = (index - (roles.length - 1) / 2) * step;
        const pos = new THREE.Vector3(x, 0.42, -2.82);
        const group = buildRoleStation(role);
        group.scale.setScalar(0.92);
        group.position.copy(pos);
        root.add(group);
        const key = `role:${role.key}`;
        positions.set(key, pos);
        registerObject(key, group, 0.92, pos, { hitW: 1.12, hitH: 1.12, hitD: 0.98, hitY: 0.54, kind: "role", role, ringY: 0.46 });
      });

      // Material flows: luminous lanes, direction chevrons and moving cargo tokens.
      for (const edge of model.flows || []) {
        const source = positions.get(edge.from);
        const target = positions.get(edge.to);
        if (!source || !target) continue;
        const start = new THREE.Vector3(source.x, 0.3, source.z);
        const end = new THREE.Vector3(target.x, 0.3, target.z);
        if (start.distanceTo(end) < 0.1) continue;
        const curve = new THREE.QuadraticBezierCurve3(
          start,
          new THREE.Vector3((start.x + end.x) / 2, 0.96, (start.z + end.z) / 2 + 0.3),
          end,
        );
        const glowTube = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 32, 0.055, 6, false),
          new THREE.MeshBasicMaterial({ color: 0xf3a63a, transparent: true, opacity: 0.12, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }),
        );
        const coreTube = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 32, 0.018, 5, false),
          new THREE.MeshBasicMaterial({ color: 0xffc56a, transparent: true, opacity: 0.76, depthWrite: false, toneMapped: false }),
        );
        glowTube.renderOrder = 3;
        coreTube.renderOrder = 4;
        root.add(glowTube, coreTube);
        for (const t of [0.26, 0.55, 0.82]) {
          const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.18, 4), new THREE.MeshBasicMaterial({ color: 0xffd07a, transparent: true, opacity: 0.88, toneMapped: false }));
          arrow.position.copy(curve.getPointAt(t));
          arrow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), curve.getTangentAt(t).normalize());
          root.add(arrow);
        }
        for (let i = 0; i < 2; i += 1) {
          const cargo = addRoundedBox(root, 0.105, 0.09, 0.105, mat(i ? 0x42d6a2 : 0xe9f2ff, { roughness: 0.42, metalness: 0.3 }), 0, 0, 0, { radius: 0.025 });
          cargo.renderOrder = 6;
          flowItems.push({ mesh: cargo, curve, offset: i * 0.5 + flowItems.length * 0.09, speed: 0.13, spin: 1 });
        }
        const pulse = glowSprite(root, glowTex, { size: 0.42, color: 0xffb347, opacity: 0.55 });
        pulse.position.copy(curve.getPointAt(0.15));
        flowItems.push({ mesh: pulse, curve, offset: flowItems.length * 0.17, speed: 0.16, spin: 0 });
      }
    }

    function signatureFor(data) {
      if (data.lens === "infrastructure") {
        return (data.estate?.items || []).map((row) => `${row.id}:${row.lifecycle}:${row.asBuilt?.tier}`).join(",");
      }
      return [
        (data.ops?.units || []).map((row) => row.id).join(","),
        (data.ops?.systems || []).map((row) => `${row.id}:${row.status}`).join(","),
        (data.ops?.roles || []).map((row) => `${row.key}:${row.active}`).join(","),
      ].join("|");
    }

    function fitRadius(base, margin = 1) {
      const width = host.clientWidth || 900;
      const height = host.clientHeight || 700;
      const aspect = width / Math.max(1, height);
      return Math.min(26, Math.max(base, base * margin * (1.12 / Math.max(0.55, aspect))));
    }

    function presetPose(name) {
      const data = latestRef.current;
      const lensKey = data.lens || "infrastructure";
      if (!name || name === "overview") return overviewPose(lensKey, host);
      if (lensKey === "operations") {
        if (name === "flow") return { target: [0, 0.75, 1.75], yaw: 0.14, pitch: 0.92, radius: fitRadius(9.8) };
        if (name === "systems") return { target: [0, 0.85, -1.05], yaw: 0.14, pitch: 0.9, radius: fitRadius(10.2) };
        if (name === "control") return { target: [0, 1.05, -2.75], yaw: 0.1, pitch: 0.88, radius: fitRadius(7.6) };
        return overviewPose(lensKey, host);
      }
      const zone = (data.estate?.zones || []).find((row) => row.key === name);
      if (zone) return { target: [zone.x, 0.8, zone.z], yaw: 0.18, pitch: 0.96, radius: fitRadius(9.8) };
      return overviewPose(lensKey, host);
    }

    function applyPreset(name) {
      currentPreset = name || "overview";
      stage.setPose(presetPose(currentPreset));
      latestRef.current.onPreset?.(currentPreset);
      if (latestRef.current.selectedKey) latestRef.current.onSelect?.(null);
    }

    function build(data) {
      clearRoot();
      const assets = { glowTex: radialGlowTexture(), fans };
      buildShell(root, data.firmName, assets, domLabels, Boolean(data.compact));
      if (data.lens === "operations") buildOperations(data, assets);
      else buildInfrastructure(data, assets);
      selectionRing = new THREE.Mesh(
        new THREE.TorusGeometry(0.7, 0.042, 10, 52),
        new THREE.MeshBasicMaterial({ color: 0xffbd45, transparent: true, opacity: 0.96, toneMapped: false }),
      );
      selectionRing.rotation.x = Math.PI / 2;
      selectionRing.visible = false;
      root.add(selectionRing);
      stage.setDomLabels(domLabels);
      builtKey = `${data.lens}|${data.firmName || ""}|${data.compact ? "compact" : "full"}|${signatureFor(data)}`;
    }

    function apply(updateCamera = false) {
      const data = latestRef.current;
      const selected = data.selectedKey && objects.has(data.selectedKey) ? objects.get(data.selectedKey) : null;
      for (const obj of objects.values()) {
        const isSelected = obj.key === data.selectedKey;
        const isHovered = !selected && obj.key === hoverKey;
        const dim = Boolean(data.selectedKey) && !isSelected;
        const scale = obj.baseScale * (isSelected ? 1.95 : isHovered ? 1.055 : 1);
        obj.group.scale.setScalar(scale);
        const lift = isSelected ? 0.16 : isHovered ? 0.035 : 0;
        obj.group.position.y = obj.basePos.y + lift;
        for (const row of obj.materials) {
          row.material.transparent = dim || row.transparent;
          row.material.opacity = row.opacity * (dim ? 0.1 : 1);
        }
      }
      if (selectionRing) {
        if (selected) {
          selectionRing.visible = true;
          const ringY = selected.ringY ?? (data.lens === "infrastructure" ? 0.26 : 0.13);
          selectionRing.position.set(selected.basePos.x, ringY, selected.basePos.z);
          selectionRing.scale.setScalar(selected.key === "legacy" ? 1.55 : 1.28);
        } else {
          selectionRing.visible = false;
        }
      }
      for (const row of linkRows) {
        const focus = Boolean(data.selectedKey) && (row.from === data.selectedKey || row.to === data.selectedKey);
        const dim = Boolean(data.selectedKey) && !focus;
        row.outer.material.opacity = row.outerOpacity * (dim ? 0.25 : focus ? 1.7 : 1);
        row.core.material.opacity = row.coreOpacity * (dim ? 0.18 : focus ? 1.25 : 1);
      }
      if (updateCamera) {
        if (selected) {
          stage.setPose({
            target: [selected.basePos.x, ZOOM.targetOffsetY, selected.basePos.z],
            yaw: ZOOM.yaw,
            pitch: ZOOM.pitch,
            radius: ZOOM.radius,
          });
        } else {
          stage.setPose(presetPose(currentPreset));
        }
      }
      stage.setTargets(targets);
    }

    stage.setFrame((elapsed, delta, reduced) => {
      for (const ring of pulseRings) {
        if (!ring.material) continue;
        ring.material.opacity = reduced ? 0.6 : 0.42 + Math.sin(elapsed * 3) * 0.28;
      }
      for (const item of flowItems) {
        const t = reduced ? 0.5 : (((elapsed * item.speed + item.offset) % 1) + 1) % 1;
        item.mesh.position.copy(item.curve.getPointAt(Math.min(0.999, Math.max(0.001, t))));
        if (item.spin) item.mesh.rotation.y = t * Math.PI * 2;
      }
      if (!reduced) {
        for (const fan of fans) fan.rotation.z += delta * 2.6;
      }
    });

    apiRef.current = {
      update(next) {
        const key = `${next.lens}|${next.firmName || ""}|${next.compact ? "compact" : "full"}|${signatureFor(next)}`;
        const changed = key !== builtKey;
        if (changed) {
          build(next);
          currentPreset = "overview";
        }
        const selection = next.selectedKey || null;
        const selectionChanged = selection !== lastSelectedKey;
        lastSelectedKey = selection;
        apply(changed || selectionChanged);
      },
      apply,
      setPreset(name) {
        applyPreset(name);
      },
      resetView() {
        currentPreset = "overview";
        stage.setPose(overviewPose(latestRef.current.lens, host));
      },
      zoomBy(factor) {
        stage.zoomBy(factor);
      },
    };
    apiRef.current.update(latestRef.current);

    return () => {
      clearRoot();
      stage.dispose();
      apiRef.current = null;
    };
    // Mount-only scene lifecycle; updates flow through apiRef.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    apiRef.current?.update({ lens, estate, ops, firmName, selectedKey, onSelect, compact });
  }, [lens, estate, ops, firmName, selectedKey, onSelect, compact]);

  useEffect(() => {
    if (resetToken) apiRef.current?.resetView();
  }, [resetToken]);

  useEffect(() => {
    if (zoomToken) apiRef.current?.zoomBy(zoomFactor);
  }, [zoomToken, zoomFactor]);

  useEffect(() => {
    if (presetToken && presetToken !== lastPresetTokenRef.current) {
      lastPresetTokenRef.current = presetToken;
      apiRef.current?.setPreset(presetName);
    }
  }, [presetToken, presetName]);

  return <div className="firm-stage" ref={hostRef} />;
}
