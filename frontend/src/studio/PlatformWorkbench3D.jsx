/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { createStage, disposeObject, makeLabel } from "../world/worldKernel.js";
import { addHit } from "../world/mapObjects.js";
import { addRoundedBox, backdropTexture, floorTextures, glowSprite, radialGlowTexture } from "../world/visualKit.js";

const ADDON_COLORS = {
  integration: 0x36b37e,
  analytics: 0x7b61ff,
  automation: 0xe56910,
  security: 0x0c66e4,
  mobile_portal: 0xd946a8,
};
const LIFECYCLE_COLORS = {
  available: 0x5b8def,
  draft: 0x0c66e4,
  provisioning: 0xe2a03f,
  online: 0x36b37e,
  locked: 0xc9372c,
};
const THEME = {
  cloud: { accent: 0x0e8fd8, body: 0xf3f8ff, panel: 0x9fc3e8, metal: 0xc6d6e8 },
  onprem: { accent: 0x2fbf8f, body: 0x2a3542, panel: 0x4d5b6b, metal: 0xa9b6c5 },
  hybrid_plat: { accent: 0x7b61ff, body: 0x263a56, panel: 0x6a8fc0, metal: 0xb9c7da },
  warehouse: { accent: 0x0c66e4, body: 0x1e5fa8, panel: 0xdce9f8, metal: 0xb7c9de },
  lake: { accent: 0x12b5b0, body: 0x9adfe0, panel: 0xe6fbfb, metal: 0x6fb7b8 },
  nosql_store: { accent: 0xf08a24, body: 0x3a3130, panel: 0xf2d2ae, metal: 0xd9c1a3 },
  hadoop_platform: { accent: 0xd6a516, body: 0x3a3726, panel: 0xf2e2a0, metal: 0xd6c88f },
  integration: { accent: 0x0f9d8f, body: 0x214457, panel: 0x62c7ba, metal: 0xb4cbd6 },
  mdm: { accent: 0xd9a514, body: 0x2b3350, panel: 0x9a8fe0, metal: 0xd2d7ea },
  collab: { accent: 0xff7a59, body: 0x2d6fa3, panel: 0xf3f7fc, metal: 0xc8d9ed },
  knowledge: { accent: 0x7b61ff, body: 0x3d356b, panel: 0xe7defc, metal: 0xc6bce6 },
  edge_kit: { accent: 0xe56910, body: 0x3b3430, panel: 0xffb066, metal: 0xc7b49f },
  supplier_exchange: { accent: 0xe2a03f, body: 0x284653, panel: 0x9adfd6, metal: 0xb9cdd4 },
};

function std(color, opts = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.44, metalness: 0.34, envMapIntensity: 1.05, ...opts });
}

function box(group, w, h, d, material, x, y, z) {
  return addRoundedBox(group, w, h, d, material, x, y, z, {
    radius: Math.min(0.018, Math.min(w, h, d) * 0.22),
    segments: 1,
  });
}

function cyl(group, rTop, rBottom, h, material, x, y, z, segments = 20) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBottom, h, segments), material);
  mesh.position.set(x, y, z);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

function sphere(group, radius, material, x, y, z, width = 18, height = 14) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, width, height), material);
  mesh.position.set(x, y, z);
  group.add(mesh);
  return mesh;
}

function torus(group, radius, tube, material, x, y, z, rotX = Math.PI / 2, rotZ = 0) {
  const mesh = new THREE.Mesh(new THREE.TorusGeometry(radius, tube, 10, 40), material);
  mesh.position.set(x, y, z);
  mesh.rotation.x = rotX;
  mesh.rotation.z = rotZ;
  group.add(mesh);
  return mesh;
}

function outline(group, w, h, d, x, y, z, color = 0xb6cbe2, opacity = 0.45) {
  const lines = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(w, h, d)),
    new THREE.LineBasicMaterial({ color, transparent: true, opacity }),
  );
  lines.position.set(x, y, z);
  group.add(lines);
}

function led(group, x, y, z, color, radius = 0.04) {
  const material = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.85, roughness: 0.35 });
  const mesh = sphere(group, radius, material, x, y, z, 12, 10);
  return mesh;
}

function tube(group, points, color, radius = 0.02, opacity = 0.9) {
  const curve = new THREE.CatmullRomCurve3(points);
  const mesh = new THREE.Mesh(
    new THREE.TubeGeometry(curve, 32, radius, 6, false),
    new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.34, roughness: 0.4, metalness: 0.24, transparent: opacity < 1, opacity, envMapIntensity: 0.8 }),
  );
  mesh.castShadow = true;
  group.add(mesh);
  return mesh;
}

function baseBody(group, w, h, d, bottom, bodyMat, panelMat, metalMat, edgeColor = 0xb6cbe2) {
  box(group, w, h, d, bodyMat, 0, bottom + h / 2, 0);
  outline(group, w, h, d, 0, bottom + h / 2, 0, edgeColor, 0.5);
  box(group, w * 0.92, h * 0.9, 0.05, panelMat, 0, bottom + h / 2, d / 2 + 0.035);
  box(group, w * 1.02, 0.08, d * 1.02, metalMat, 0, bottom + h + 0.02, 0);
  box(group, w * 1.04, 0.08, d * 1.04, metalMat, 0, bottom - 0.02, 0);
  return { top: bottom + h, cy: bottom + h / 2 };
}

function buildCloudRack(group, tierIndex, palette, tierLabel) {
  const w = 2.25;
  const h = 2.55;
  const bottom = 0.38;
  const d = 1.4;
  const bodyMat = std(palette.body, { roughness: 0.42, metalness: 0.35 });
  const panelMat = std(palette.panel, { roughness: 0.3, metalness: 0.45 });
  const metal = std(palette.metal, { roughness: 0.25, metalness: 0.75 });
  const dark = std(0x1a2b40, { roughness: 0.6 });
  // Open silver rack frame.
  for (const x of [-w / 2, w / 2]) {
    for (const z of [-d / 2, d / 2]) box(group, 0.09, h + 0.2, 0.09, metal, x, bottom + h / 2, z);
  }
  box(group, w + 0.2, 0.1, d + 0.2, metal, 0, bottom + h + 0.07, 0);
  box(group, w + 0.2, 0.12, d + 0.2, dark, 0, bottom - 0.02, 0);
  outline(group, w + 0.2, 0.1, d + 0.2, 0, bottom + h + 0.07, 0, 0x9fbfe0, 0.6);
  // Cloud blades: tier adds lit sleds.
  const lit = [3, 4, 5, 5][Math.min(3, Math.max(0, tierIndex))];
  for (let i = 0; i < 5; i += 1) {
    const y = bottom + 0.36 + i * 0.42;
    const on = i < lit;
    box(group, w - 0.16, 0.33, d - 0.12, on ? bodyMat : dark, 0, y, 0);
    outline(group, w - 0.16, 0.33, d - 0.12, 0, y, 0, on ? 0x8ec7ff : 0x3a506b, 0.55);
    box(group, w - 0.32, 0.16, 0.04, on ? panelMat : std(0x2b3f57), 0, y, d / 2 - 0.02);
    for (let s = 0; s < 5; s += 1) box(group, 0.22, 0.03, 0.045, on ? std(0x5b8db8) : std(0x2a3c52), -0.55 + s * 0.28, y - 0.04, d / 2 + 0.01);
    box(group, 0.15, 0.05, 0.05, metal, -w / 2 + 0.19, y, d / 2 + 0.02);
    box(group, 0.15, 0.05, 0.05, metal, w / 2 - 0.19, y, d / 2 + 0.02);
    if (on) {
      led(group, -w / 2 + 0.36, y + 0.09, d / 2 + 0.05, palette.accent, 0.032);
      led(group, w / 2 - 0.36, y + 0.09, d / 2 + 0.05, 0x85e0ff, 0.03);
    }
  }
  // Stylised cloud-region puffs floating above the rack.
  const cloudMat = std(0xffffff, { roughness: 0.8, metalness: 0.05, emissive: 0xcfe8ff, emissiveIntensity: 0.14 });
  sphere(group, 0.26, cloudMat, -0.66, 3.12, -0.35);
  sphere(group, 0.34, cloudMat, -0.28, 3.2, -0.38);
  sphere(group, 0.24, cloudMat, 0.08, 3.12, -0.35);
  sphere(group, 0.2, cloudMat, -0.28, 3.35, -0.38);
  return { top: 3.3, bayY: 0.86, bayZ: 0.83, bayWidth: 1.72, restWidth: 2.55, dockLegs: false, dockPanel: true, dockColor: 0xdfeaf7, accent: palette.accent, tierLabel };
}

function buildOnPremTower(group, tierIndex, palette, tierLabel) {
  const w = 2.05;
  const h = 2.82;
  const bottom = 0.34;
  const d = 1.45;
  const bodyMat = std(palette.body, { roughness: 0.55, metalness: 0.35 });
  const panelMat = std(palette.panel, { roughness: 0.42, metalness: 0.5 });
  const metal = std(palette.metal, { roughness: 0.3, metalness: 0.72 });
  const dark = std(0x17222f, { roughness: 0.65 });
  baseBody(group, w, h, d, bottom, bodyMat, panelMat, metal, 0x9db3cc);
  // Feet and side handles.
  for (const x of [-0.72, 0.72]) for (const z of [-0.45, 0.45]) cyl(group, 0.08, 0.09, 0.14, dark, x, 0.1, z, 12);
  for (const x of [-w / 2 - 0.06, w / 2 + 0.06]) {
    box(group, 0.06, 0.6, 0.08, metal, x, 2.4, 0.5);
    box(group, 0.06, 0.6, 0.08, metal, x, 2.4, -0.5);
  }
  // Drive cage: lit caddies by tier.
  const drives = [3, 5, 7, 8][Math.min(3, Math.max(0, tierIndex))];
  box(group, 0.78, 1.94, 0.05, dark, -0.52, 1.94, d / 2 + 0.065);
  for (let i = 0; i < 8; i += 1) {
    const on = i < drives;
    const y = 1.12 + i * 0.21;
    box(group, 0.65, 0.14, 0.07, on ? metal : std(0x223346), -0.52, y, d / 2 + 0.11);
    box(group, 0.4, 0.035, 0.075, std(on ? 0x334d6e : 0x1b2c3e), -0.52, y + 0.025, d / 2 + 0.13);
    led(group, -0.78, y, d / 2 + 0.17, on ? 0x36b37e : 0x3a4d61, 0.028);
    if (on) led(group, -0.70, y, d / 2 + 0.17, 0x85b8ff, 0.02);
  }
  // Cutaway CPU/RAM window.
  box(group, 0.7, 0.78, 0.05, dark, 0.45, 2.42, d / 2 + 0.065);
  outline(group, 0.7, 0.78, 0.05, 0.45, 2.42, d / 2 + 0.065, 0x86a9cf, 0.6);
  const cpus = [1, 2, 2, 2][Math.min(3, Math.max(0, tierIndex))];
  for (let i = 0; i < 2; i += 1) {
    box(group, 0.22, 0.22, 0.07, i < cpus ? metal : std(0x24384d), 0.25 + i * 0.36, 2.52, d / 2 + 0.1);
    if (i < cpus) box(group, 0.14, 0.14, 0.08, std(palette.accent, { emissive: palette.accent, emissiveIntensity: 0.35, metalness: 0.5 }), 0.25 + i * 0.36, 2.52, d / 2 + 0.13);
  }
  const sticks = [2, 4, 6, 8][Math.min(3, Math.max(0, tierIndex))];
  for (let i = 0; i < 8; i += 1) {
    box(group, 0.045, 0.18, 0.07, i < sticks ? std(palette.accent, { emissive: palette.accent, emissiveIntensity: 0.4 }) : std(0x24384d), 0.15 + i * 0.085, 2.18, d / 2 + 0.1);
  }
  const psus = tierIndex >= 2 ? 2 : 1;
  for (let i = 0; i < psus; i += 1) box(group, 0.46, 0.22, 0.06, metal, 0.42 + i * 0.5, 3.04, d / 2 + 0.065);
  // Ventilation grille on right.
  for (let i = 0; i < 8; i += 1) box(group, 0.66, 0.04, 0.04, dark, 0.46, 1.18 + i * 0.11, d / 2 + 0.07);
  // Front control strip.
  box(group, 1.7, 0.1, 0.05, dark, 0, 3.04, d / 2 + 0.07);
  led(group, 0.64, 3.04, d / 2 + 0.11, 0x36b37e, 0.03);
  led(group, 0.74, 3.04, d / 2 + 0.11, palette.accent, 0.026);
  box(group, 0.3, 0.04, 0.05, std(0x0d1f33), 0.24, 3.04, d / 2 + 0.095);
  return { top: 3.18, bayY: 0.88, bayZ: 0.83, bayWidth: 1.62, restWidth: 2.55, dockLegs: false, dockPanel: true, dockColor: 0x334d6e, accent: palette.accent, tierLabel };
}

function buildHybridRack(group, tierIndex, palette, tierLabel) {
  const w = 2.7;
  const h = 2.6;
  const bottom = 0.34;
  const d = 1.45;
  const onBody = std(0x28333f, { roughness: 0.55, metalness: 0.35 });
  const cloudBody = std(0xf1f7ff, { roughness: 0.4, metalness: 0.3 });
  const cloudPanel = std(0xa8c8e9, { roughness: 0.35, metalness: 0.4 });
  const metal = std(0xbac8d8, { roughness: 0.28, metalness: 0.72 });
  const dark = std(0x16263a, { roughness: 0.65 });
  // Two linked half-stacks: on-prem left, cloud right.
  box(group, w / 2 - 0.06, h, d, onBody, -w / 4 - 0.03, bottom + h / 2, 0);
  box(group, w / 2 - 0.06, h, d, cloudBody, w / 4 + 0.03, bottom + h / 2, 0);
  outline(group, w, h, d, 0, bottom + h / 2, 0, 0xb6cbe2, 0.55);
  box(group, w * 1.02, 0.08, d * 1.02, metal, 0, bottom + h + 0.02, 0);
  box(group, w * 1.04, 0.1, d * 1.04, dark, 0, bottom - 0.02, 0);
  for (const x of [-0.85, 0.85]) for (const z of [-0.45, 0.45]) cyl(group, 0.08, 0.09, 0.14, dark, x, 0.1, z, 12);
  // Left: on-prem drives and vent.
  const drives = [2, 3, 4, 5][Math.min(3, Math.max(0, tierIndex))];
  box(group, 0.82, 1.72, 0.05, dark, -0.72, 1.95, d / 2 + 0.06);
  for (let i = 0; i < 6; i += 1) {
    const on = i < drives;
    const y = 1.2 + i * 0.23;
    box(group, 0.68, 0.15, 0.06, on ? metal : std(0x223346), -0.72, y, d / 2 + 0.1);
    led(group, -0.98, y, d / 2 + 0.15, on ? 0x36b37e : 0x34495e, 0.026);
  }
  // Right: cloud blades.
  const blades = [2, 3, 4, 4][Math.min(3, Math.max(0, tierIndex))];
  for (let i = 0; i < 4; i += 1) {
    const on = i < blades;
    const y = 1.25 + i * 0.37;
    box(group, 0.86, 0.29, 0.06, on ? cloudPanel : std(0x2a3f58), 0.69, y, d / 2 + 0.09);
    if (on) {
      for (let s = 0; s < 3; s += 1) box(group, 0.2, 0.035, 0.04, std(0x5b8db8), 0.56 + s * 0.24, y - 0.02, d / 2 + 0.13);
      led(group, 0.95, y + 0.08, d / 2 + 0.14, 0x5bd6ff, 0.028);
    }
  }
  // Glowing bridge between the two halves.
  for (const y of [1.1, 2.2]) {
    tube(group, [new THREE.Vector3(-0.02, y, d / 2 + 0.14), new THREE.Vector3(0.0, y + 0.12, d / 2 + 0.26), new THREE.Vector3(0.02, y, d / 2 + 0.14)], palette.accent, 0.03, 1);
  }
  box(group, 0.09, 1.9, 0.16, std(0x14263b), 0, 2.0, d / 2 + 0.12);
  for (let i = 0; i < 5; i += 1) led(group, 0, 1.25 + i * 0.38, d / 2 + 0.21, palette.accent, 0.026);
  led(group, 0.49, 3.0, d / 2 + 0.1, 0x5bd6ff, 0.035);
  led(group, -0.49, 3.0, d / 2 + 0.1, 0x36b37e, 0.035);
  return { top: 3.05, bayY: 0.86, bayZ: 0.84, bayWidth: 1.78, restWidth: 2.65, dockLegs: false, dockPanel: true, dockColor: 0x31465e, accent: palette.accent, tierLabel };
}

function buildWarehouse(group, tierIndex, palette, tierLabel) {
  const w = 2.35;
  const d = 1.55;
  const bottom = 0.26;
  const blue = std(palette.body, { roughness: 0.45, metalness: 0.35 });
  const steel = std(palette.metal, { roughness: 0.28, metalness: 0.7 });
  const shelf = std(0xdfe9f5, { roughness: 0.6, metalness: 0.2 });
  const dark = std(0x172b45, { roughness: 0.6 });
  const cubeColors = [0x2f8fff, 0x6cb8ff, 0x0c66e4, 0x7fe0ff];
  // Uprights and shelves.
  for (const x of [-w / 2, -w / 6, w / 6, w / 2]) {
    for (const z of [-d / 2, d / 2]) box(group, 0.08, 2.5, 0.08, steel, x, bottom + 1.25, z);
  }
  for (let i = 0; i < 4; i += 1) {
    box(group, w + 0.14, 0.09, d + 0.1, shelf, 0, bottom + i * 0.68 + 0.04, 0);
    outline(group, w + 0.14, 0.09, d + 0.1, 0, bottom + i * 0.68 + 0.04, 0, 0xa8c6e8, 0.5);
  }
  // Neat structured data blocks on each shelf (tier adds rows).
  const rows = [2, 3, 3, 4][Math.min(3, Math.max(0, tierIndex))];
  for (let row = 0; row < rows; row += 1) {
    for (let col = 0; col < 6; col += 1) {
      const x = -0.9 + col * 0.36;
      const y = bottom + 0.26 + row * 0.68;
      for (let k = 0; k < 2; k += 1) {
        box(group, 0.25, 0.22, 0.95, std(cubeColors[(row + col + k) % cubeColors.length], { emissive: cubeColors[(row + col + k) % cubeColors.length], emissiveIntensity: 0.12, roughness: 0.4 }), x, y + k * 0.24, 0.02);
      }
    }
  }
  // Loading dock door and pitched canopy.
  box(group, 0.72, 0.62, 0.05, dark, 0, 0.58, d / 2 + 0.09);
  for (let i = 0; i < 5; i += 1) box(group, 0.66, 0.035, 0.03, std(0x35527a), 0, 0.38 + i * 0.11, d / 2 + 0.12);
  box(group, w + 0.22, 0.07, d * 0.72, blue, 0, 2.86, -0.22);
  const roofL = box(group, w + 0.1, 0.07, d * 0.62, blue, -w * 0.26, 2.95, -0.22);
  roofL.rotation.z = 0.28;
  const roofR = box(group, w + 0.1, 0.07, d * 0.62, blue, w * 0.26, 2.95, -0.22);
  roofR.rotation.z = -0.28;
  box(group, 0.97, 0.09, 0.06, std(0xe9f3ff), 0, 2.53, d / 2 + 0.09);
  led(group, -0.78, 2.53, d / 2 + 0.13, 0x36b37e, 0.032);
  led(group, -0.66, 2.53, d / 2 + 0.13, palette.accent, 0.027);
  return { top: 3.16, bayY: 0.82, bayZ: 0.9, bayWidth: 1.7, restWidth: 2.55, dockLegs: false, dockPanel: false, accent: palette.accent, tierLabel };
}

function buildDataLake(group, tierIndex, palette, tierLabel) {
  const stone = std(0x6f8e9b, { roughness: 0.8, metalness: 0.1 });
  const water = [
    std(0x8fe5e2, { transparent: true, opacity: 0.62, roughness: 0.15, metalness: 0.25, emissive: 0x12b5b0, emissiveIntensity: 0.18 }),
    std(0x39c7c7, { transparent: true, opacity: 0.7, roughness: 0.12, metalness: 0.3, emissive: 0x12b5b0, emissiveIntensity: 0.24 }),
    std(0x0fa5b5, { transparent: true, opacity: 0.78, roughness: 0.12, metalness: 0.35, emissive: 0x0f96b8, emissiveIntensity: 0.3 }),
  ];
  // Organic lake basin with layered water, ripples and inflow pipes.
  cyl(group, 1.48, 1.58, 0.2, stone, 0, 0.22, -0.18, 40);
  torus(group, 1.44, 0.07, std(0xb7d9d9, { roughness: 0.7 }), 0, 0.4, -0.18, Math.PI / 2);
  const layers = [1.3, 1.05, 0.76];
  layers.forEach((radius, index) => {
    const geo = new THREE.CylinderGeometry(radius, radius * 0.94, 0.11, 36);
    const mesh = new THREE.Mesh(geo, water[index]);
    mesh.position.set(0, 0.34 + index * 0.11, -0.18);
    group.add(mesh);
    torus(group, radius * 0.78, 0.014, std(0xc8fbfb, { transparent: true, opacity: 0.55, emissive: 0x8ff0ea, emissiveIntensity: 0.3 }), 0, 0.45 + index * 0.11, -0.18, Math.PI / 2);
  });
  // Data droplets / sensor buoys on the lake.
  const drops = [[-0.62, 0.8, -0.32], [0.34, 0.9, 0.08], [0.68, 0.82, -0.46], [-0.18, 0.97, -0.7], [0.04, 0.86, 0.28]];
  drops.forEach(([x, y, z], index) => {
    sphere(group, 0.09 + (index % 2) * 0.03, std(index % 2 ? 0x9ff7f1 : 0x2e8fd0, { emissive: index % 2 ? 0x7fe0e0 : 0x2f8fff, emissiveIntensity: 0.55, roughness: 0.25 }), x, y, z);
    torus(group, 0.16, 0.012, std(0xd5ffff, { transparent: true, opacity: 0.6 }), x, 0.5, z, Math.PI / 2);
  });
  // Inflow channels from three little sensor towers.
  const towers = [[-1.62, -0.7, 0x12b5b0], [1.6, -0.72, 0x2f8fff], [1.35, 0.55, 0x7b61ff]];
  towers.forEach(([x, z, color], index) => {
    box(group, 0.24, 0.78, 0.24, std(0x244b5c, { roughness: 0.55 }), x, 0.55, z);
    led(group, x, 0.98, z, color, 0.055);
    tube(group, [
      new THREE.Vector3(x, 0.86, z),
      new THREE.Vector3(x * 0.72, 1.16, z * 0.55 + 0.15),
      new THREE.Vector3(x * 0.48, 0.55, -0.12 + index * 0.06),
    ], color, 0.045, 0.78);
  });
  // Small jetty / service dock supports the module rail at the front.
  box(group, 0.5, 0.06, 0.5, std(0x9fc4c8, { roughness: 0.6 }), -1.08, 0.38, 0.9);
  box(group, 0.5, 0.06, 0.5, std(0x9fc4c8, { roughness: 0.6 }), 1.08, 0.38, 0.9);
  return { top: 2.38, bayY: 0.78, bayZ: 1.32, bayWidth: 1.78, restWidth: 2.55, restZ: 1.92, dockLegs: true, dockPanel: false, accent: palette.accent, tierLabel };
}

function buildNoSqlNodes(group, tierIndex, palette, tierLabel) {
  const accent = palette.accent;
  const metal = std(palette.metal, { roughness: 0.3, metalness: 0.65 });
  const dark = std(0x1d2838, { roughness: 0.55, metalness: 0.3 });
  const nodeCount = [3, 4, 4, 5][Math.min(3, Math.max(0, tierIndex))];
  const nodes = [];
  for (let i = 0; i < 5; i += 1) {
    const angle = -Math.PI * 0.86 + (i / 4) * Math.PI * 1.72;
    const x = Math.cos(angle) * 1.02;
    const z = Math.sin(angle) * 0.62 - 0.08;
    const on = i < nodeCount;
    const g = new THREE.Group();
    g.position.set(x, 0.28, z);
    g.rotation.y = -angle + Math.PI / 2;
    box(g, 0.56, 0.8, 0.5, on ? dark : std(0x2b3647, { transparent: true, opacity: 0.45 }), 0, 0.4, 0);
    box(g, 0.46, 0.64, 0.04, on ? std(palette.panel, { roughness: 0.4 }) : std(0x3a4657), 0, 0.42, 0.27);
    for (let s = 0; s < 3; s += 1) {
      box(g, 0.33, 0.1, 0.05, on ? std(0x2c3e56) : std(0x233244), 0, 0.25 + s * 0.2, 0.3);
      if (on) led(g, 0.21, 0.25 + s * 0.2, 0.34, accent, 0.022);
    }
    led(g, 0, 0.87, 0, on ? accent : 0x40526a, 0.045);
    cyl(g, 0.025, 0.025, 0.3, metal, -0.16, 0.95, -0.1, 8);
    group.add(g);
    nodes.push(new THREE.Vector3(x, on ? 0.6 : 0.35, z));
  }
  // Scale-out ring linking the document/sensor nodes.
  const ring = new THREE.Mesh(new THREE.TorusGeometry(1.02, 0.035, 8, 44), std(accent, { emissive: accent, emissiveIntensity: 0.55, roughness: 0.3 }));
  ring.rotation.x = Math.PI / 2;
  ring.scale.y = 0.62;
  ring.position.set(0, 0.42, -0.08);
  group.add(ring);
  for (let i = 0; i < nodeCount; i += 1) {
    const a = nodes[i];
    const b = nodes[(i + 1) % nodeCount];
    if (a.distanceTo(b) > 2.3) continue;
    tube(group, [new THREE.Vector3(a.x, 0.24, a.z), new THREE.Vector3((a.x + b.x) / 2, 0.14, (a.z + b.z) / 2), new THREE.Vector3(b.x, 0.24, b.z)], accent, 0.022, 0.85);
  }
  return { top: 2.35, bayY: 0.76, bayZ: 1.2, bayWidth: 1.7, restWidth: 2.5, restZ: 1.85, dockLegs: true, dockPanel: false, accent, tierLabel };
}

function buildHadoopCluster(group, tierIndex, palette, tierLabel) {
  const amber = palette.accent;
  const gold = std(0xe6b422, { roughness: 0.4, metalness: 0.35, emissive: 0x7a5200, emissiveIntensity: 0.12 });
  const dark = std(0x2e2f26, { roughness: 0.55, metalness: 0.3 });
  const metal = std(palette.metal, { roughness: 0.3, metalness: 0.65 });
  const count = [2, 3, 3, 4][Math.min(3, Math.max(0, tierIndex))];
  const positions = [[-1.0, -0.36], [0.02, -0.55], [1.0, -0.36], [0.02, 0.1]];
  const nodes = [];
  for (let i = 0; i < 4; i += 1) {
    const [x, z] = positions[i];
    const on = i < count;
    const g = new THREE.Group();
    g.position.set(x, 0.24, z);
    box(g, 0.72, 0.92, 0.62, on ? dark : std(0x37413f, { transparent: true, opacity: 0.4 }), 0, 0.46, 0);
    outline(g, 0.72, 0.92, 0.62, 0, 0.46, 0, 0xd6c078, 0.55);
    for (let s = 0; s < 3; s += 1) {
      box(g, 0.56, 0.12, 0.05, on ? std(0x564a28) : std(0x2c352f), 0, 0.2 + s * 0.24, 0.34);
      if (on) led(g, 0.24, 0.2 + s * 0.24, 0.38, amber, 0.024);
    }
    cyl(g, 0.03, 0.03, 0.2, metal, 0, 1.03, 0, 8);
    group.add(g);
    nodes.push(new THREE.Vector3(x, 0.55, z));
  }
  // Mesh of shared compute paths and distributed data blocks.
  for (let i = 0; i < count; i += 1) {
    for (let j = i + 1; j < count; j += 1) {
      tube(group, [nodes[i], new THREE.Vector3((nodes[i].x + nodes[j].x) / 2, 0.32, (nodes[i].z + nodes[j].z) / 2), nodes[j]], amber, 0.018, 0.7);
    }
  }
  for (let i = 0; i < 16; i += 1) {
    const angle = i * 1.7;
    const radius = 0.45 + (i % 4) * 0.22;
    const x = Math.cos(angle) * radius;
    const z = -0.2 + Math.sin(angle) * radius * 0.55;
    const y = 1.35 + (i % 5) * 0.22 + Math.sin(angle * 2) * 0.1;
    const size = 0.09 + (i % 3) * 0.025;
    const cube = box(group, size, size, size, (i % 3 === 0 ? std(0xffd166, { emissive: 0xd6a516, emissiveIntensity: 0.55 }) : i % 3 === 1 ? std(0x9adf7a, { emissive: 0x4f8f3a, emissiveIntensity: 0.4 }) : gold), x, y, z);
    cube.rotation.set(i * 0.5, i * 0.8, i * 0.3);
  }
  return { top: 2.5, bayY: 0.78, bayZ: 1.22, bayWidth: 1.7, restWidth: 2.5, restZ: 1.86, dockLegs: true, dockPanel: false, accent: amber, tierLabel };
}

function buildIntegrationHub(group, tierIndex, palette, tierLabel) {
  const w = 2.9;
  const h = 0.82;
  const bottom = 1.06;
  const d = 1.3;
  const bodyMat = std(0x1f3d4d, { roughness: 0.45, metalness: 0.4 });
  const panelMat = std(0x2d5666, { roughness: 0.4, metalness: 0.35 });
  const metal = std(palette.metal, { roughness: 0.25, metalness: 0.7 });
  const dark = std(0x122530, { roughness: 0.6 });
  // Support pedestal + hub chassis.
  box(group, 0.9, bottom, 0.7, metal, 0, bottom / 2, 0);
  box(group, 1.5, 0.12, 0.9, dark, 0, 0.12, 0);
  baseBody(group, w, h, d, bottom, bodyMat, panelMat, metal, 0x8fc7d6);
  // Multi-coloured port matrix.
  const portColors = [0x36b37e, 0x0c66e4, 0x7b61ff, 0xf08a24];
  const ports = [10, 12, 14, 16][Math.min(3, Math.max(0, tierIndex))];
  for (let i = 0; i < 16; i += 1) {
    const col = i % 8;
    const row = Math.floor(i / 8);
    const x = -1.02 + col * 0.29;
    const y = bottom + 0.56 - row * 0.24;
    box(group, 0.18, 0.14, 0.06, i < ports ? metal : std(0x1a3240), x, y, d / 2 + 0.09);
    if (i < ports) led(group, x - 0.04, y + 0.01, d / 2 + 0.14, portColors[i % portColors.length], 0.026);
  }
  led(group, -1.2, bottom + 0.68, d / 2 + 0.14, 0x36b37e, 0.035);
  // Data ring around the hub.
  torus(group, 1.55, 0.035, std(palette.accent, { emissive: palette.accent, emissiveIntensity: 0.55 }), 0, bottom + 0.48, 0, Math.PI / 2);
  // Arcing cross-connection cables.
  for (let i = 0; i < 4; i += 1) {
    const x = -0.9 + i * 0.58;
    tube(group, [
      new THREE.Vector3(x, bottom + 0.52, d / 2 + 0.15),
      new THREE.Vector3(x - 0.25, bottom + 1.0, d / 2 + 0.38),
      new THREE.Vector3(x + 0.38, bottom + 0.72, d / 2 + 0.24),
    ], portColors[i % portColors.length], 0.025, 0.85);
  }
  return { top: 2.3, bayY: 0.78, bayZ: 1.16, bayWidth: 1.78, restWidth: 2.55, restZ: 1.9, dockLegs: true, dockPanel: false, accent: palette.accent, tierLabel };
}

function buildMdmRegistry(group, tierIndex, palette, tierLabel) {
  const gold = std(0xe2b23a, { roughness: 0.3, metalness: 0.65, emissive: 0xb07a00, emissiveIntensity: 0.2 });
  const slate = std(0x2c3550, { roughness: 0.55, metalness: 0.35 });
  const metal = std(palette.metal, { roughness: 0.3, metalness: 0.65 });
  cyl(group, 1.2, 1.32, 0.28, slate, 0, 0.18, -0.12, 40);
  torus(group, 1.16, 0.055, gold, 0, 0.35, -0.12, Math.PI / 2);
  cyl(group, 0.86, 0.98, 0.45, std(0x232b42), 0, 0.58, -0.12, 36);
  // Golden master-record crystal with orbiting record rings.
  const crystal = new THREE.Mesh(new THREE.OctahedronGeometry(0.42, 0), gold);
  crystal.scale.y = 1.45;
  crystal.position.set(0, 1.82, -0.12);
  group.add(crystal);
  const crystalShell = new THREE.Mesh(new THREE.OctahedronGeometry(0.56, 0), std(0xffe08a, { transparent: true, opacity: 0.22, wireframe: true }));
  crystalShell.scale.y = 1.3;
  crystalShell.position.set(0, 1.82, -0.12);
  group.add(crystalShell);
  const rings = [0.95, 0.72, 0.5];
  const orbits = [Math.PI / 2.4, Math.PI / 2, Math.PI / 1.7];
  rings.forEach((radius, index) => {
    const ring = torus(group, radius, 0.022, std(index === 0 ? gold.color : 0x9f97e8, { emissive: index === 0 ? 0xd9a514 : 0x7b61ff, emissiveIntensity: 0.5, transparent: true, opacity: 0.8 }), 0, 1.82, -0.12, orbits[index]);
    ring.rotation.z = index * 0.45;
    for (let s = 0; s < 3; s += 1) {
      const angle = (s / 3) * Math.PI * 2 + index;
      const x = Math.cos(angle) * radius;
      const z = Math.sin(angle) * radius;
      const record = box(group, 0.14, 0.16, 0.14, std(index === 0 ? 0xffe08a : 0xb8b0ff, { emissive: index === 0 ? 0xd9a514 : 0x7b61ff, emissiveIntensity: 0.35 }), x, 1.84 + (index - 1) * 0.16, z);
      record.rotation.y = angle;
    }
  });
  // Pedestal index dial.
  for (let i = 0; i < 5; i += 1) led(group, -0.6 + i * 0.3, 0.45, 0.88, i < Math.min(5, 2 + tierIndex) ? gold.color : 0x4b5a7a, 0.032);
  cyl(group, 0.05, 0.05, 1.25, metal, 0, 1.05, -0.12, 12);
  return { top: 2.75, bayY: 0.78, bayZ: 1.12, bayWidth: 1.7, restWidth: 2.5, restZ: 1.88, dockLegs: true, dockPanel: false, accent: palette.accent, tierLabel };
}

function buildCollabStation(group, tierIndex, palette, tierLabel) {
  const w = 1.95;
  const h = 2.3;
  const bottom = 0.32;
  const d = 1.3;
  const bodyMat = std(0x2e7ab0, { roughness: 0.45, metalness: 0.25 });
  const panelMat = std(0xf4f9ff, { roughness: 0.5, metalness: 0.1 });
  const metal = std(palette.metal, { roughness: 0.3, metalness: 0.55 });
  const dark = std(0x17324a, { roughness: 0.55 });
  baseBody(group, w, h, d, bottom, bodyMat, panelMat, metal, 0xb6d4ec);
  // Screen with live message bars.
  box(group, 1.18, 0.62, 0.05, dark, 0, 2.02, d / 2 + 0.075);
  for (let i = 0; i < 3; i += 1) {
    box(group, 0.34 + (i % 2) * 0.28, 0.075, 0.04, std(i === 0 ? 0xffb4a2 : i === 1 ? 0x9fd8ff : 0xb7f4dc), -0.36 + (i % 2) * 0.22, 2.18 - i * 0.16, d / 2 + 0.11);
  }
  box(group, 1.2, 0.05, 0.06, metal, 0, 1.68, d / 2 + 0.09);
  led(group, 0.76, 2.3, d / 2 + 0.13, 0x36b37e, 0.035);
  // Floating chat bubbles and envelopes orbiting the appliance.
  const bubbleMat = std(0xf8fdff, { roughness: 0.55, metalness: 0.05, emissive: 0xbfe6ff, emissiveIntensity: 0.12 });
  const bubbleData = [[-1.3, 2.45, 0.25, 0.34], [1.25, 2.35, 0.12, 0.28], [1.18, 2.95, -0.3, 0.22]];
  bubbleData.forEach(([x, y, z, radius], index) => {
    sphere(group, radius, bubbleMat, x, y, z);
    const tail = new THREE.Mesh(new THREE.ConeGeometry(radius * 0.35, radius * 0.7, 12), bubbleMat);
    tail.position.set(x - radius * 0.38, y - radius * 0.72, z);
    tail.rotation.z = 0.35;
    group.add(tail);
    sphere(group, radius * 0.22, std(index === 0 ? 0xff7a59 : index === 1 ? 0x2f9fd6 : 0x7b61ff, { emissive: index === 0 ? 0xff7a59 : 0x2f9fd6, emissiveIntensity: 0.3 }), x, y, z + radius * 0.72);
  });
  // Mail envelopes.
  const envelope = (x, y, z, rot) => {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    g.rotation.z = rot;
    box(g, 0.56, 0.36, 0.06, std(0xffffff, { roughness: 0.55 }), 0, 0, 0);
    const flap = box(g, 0.4, 0.2, 0.015, std(0xffb38c, { roughness: 0.5 }), 0, 0.06, 0.04);
    flap.rotation.z = 0.35;
    box(g, 0.2, 0.03, 0.02, std(0x2f9fd6), 0, -0.04, 0.05);
    group.add(g);
  };
  envelope(-1.22, 1.72, -0.1, -0.22);
  envelope(1.28, 1.68, -0.2, 0.18);
  // Comms mast.
  cyl(group, 0.03, 0.03, 0.7, metal, -0.68, 0.98, 0.42, 8);
  led(group, -0.68, 1.36, 0.42, 0xff7a59, 0.045);
  return { top: 3.2, bayY: 0.78, bayZ: 0.94, bayWidth: 1.5, restWidth: 2.45, dockLegs: false, dockPanel: false, accent: palette.accent, tierLabel };
}

function buildKnowledgeLibrary(group, tierIndex, palette, tierLabel) {
  const w = 2.35;
  const h = 2.55;
  const bottom = 0.28;
  const d = 1.1;
  const wood = std(0x3f356f, { roughness: 0.6, metalness: 0.15 });
  const shelf = std(0x6d5ec4, { roughness: 0.5, metalness: 0.2 });
  const dark = std(0x181b30, { roughness: 0.6 });
  const metal = std(palette.metal, { roughness: 0.35, metalness: 0.55 });
  box(group, w, h, d, wood, 0, bottom + h / 2, 0);
  outline(group, w, h, d, 0, bottom + h / 2, 0, 0xb7aee8, 0.55);
  box(group, w * 0.9, h * 0.92, 0.05, dark, 0, bottom + h / 2, d / 2 + 0.02);
  const spineColors = [0xf4c95d, 0xff8f7a, 0x64d2c3, 0x9b8cff, 0x5aa9ff, 0xf28fb5, 0xa7e07a];
  const rows = [10, 11, 12, 12][Math.min(3, Math.max(0, tierIndex))];
  for (let row = 0; row < 4; row += 1) {
    const y = bottom + 0.38 + row * 0.58;
    box(group, w * 0.94, 0.08, d * 0.86, shelf, 0, y - 0.2, 0.02);
    for (let i = 0; i < rows; i += 1) {
      const x = -0.96 + i * 0.175;
      const height = 0.3 + ((i * 7 + row * 3) % 3) * 0.05;
      const book = box(group, 0.11, height, 0.26, std(spineColors[(i + row) % spineColors.length], { roughness: 0.55, metalness: 0.1 }), x, y + 0.02, d / 2 + 0.02);
      book.rotation.z = ((i + row) % 5 === 0) ? 0.08 : 0;
    }
  }
  // Search lens / index crystal at top.
  torus(group, 0.28, 0.035, std(0xffd166, { emissive: 0xd9a514, emissiveIntensity: 0.45 }), 1.24, 2.48, 0.25, 0, 0.24);
  cyl(group, 0.035, 0.035, 0.3, metal, 1.12, 2.28, 0.25, 10).rotation.z = 0.75;
  const orb = new THREE.Mesh(new THREE.IcosahedronGeometry(0.25, 1), std(0x9b8cff, { roughness: 0.25, metalness: 0.35, emissive: 0x7b61ff, emissiveIntensity: 0.25 }));
  orb.position.set(0, 2.98, 0.12);
  group.add(orb);
  torus(group, 0.42, 0.018, std(0xe7defc, { transparent: true, opacity: 0.7 }), 0, 2.98, 0.12, Math.PI / 2);
  return { top: 3.25, bayY: 0.75, bayZ: 0.9, bayWidth: 1.66, restWidth: 2.5, dockLegs: false, dockPanel: false, accent: palette.accent, tierLabel };
}

function buildEdgeKit(group, tierIndex, palette, tierLabel) {
  const accent = palette.accent;
  const bodyMat = std(0x2b2f33, { roughness: 0.6, metalness: 0.3 });
  const orange = std(accent, { roughness: 0.5, metalness: 0.25, emissive: 0x7a3300, emissiveIntensity: 0.12 });
  const metal = std(palette.metal, { roughness: 0.35, metalness: 0.65 });
  const dark = std(0x15181c, { roughness: 0.7 });
  // Pedestal and rugged edge box.
  box(group, 1.4, 0.78, 0.95, metal, 0, 0.42, -0.05);
  box(group, 1.7, 0.1, 1.2, dark, 0, 0.08, -0.05);
  const w = 1.95;
  const h = 0.95;
  const bottom = 0.9;
  const d = 1.15;
  box(group, w, h, d, bodyMat, 0, bottom + h / 2, -0.05);
  outline(group, w, h, d, 0, bottom + h / 2, -0.05, 0xe2a35f, 0.55);
  // Orange bumpers and heat fins.
  for (const x of [-w / 2 + 0.1, w / 2 - 0.1]) {
    box(group, 0.2, h + 0.1, d + 0.08, orange, x, bottom + h / 2, -0.05);
  }
  for (let i = 0; i < 7; i += 1) box(group, 0.08, 0.18, 0.76, metal, -0.5 + i * 0.16, bottom + h + 0.1, -0.18);
  // Front status panel.
  box(group, 1.15, 0.34, 0.05, dark, 0.04, bottom + 0.5, d / 2 + 0.02);
  for (let i = 0; i < 4; i += 1) led(group, -0.4 + i * 0.26, bottom + 0.55, d / 2 + 0.07, i === 0 ? 0x36b37e : i === 1 ? accent : i === 2 ? 0x0c66e4 : 0x5bd6ff, 0.032);
  // Antennas and sensor pucks on the floor.
  cyl(group, 0.025, 0.025, 0.85, metal, -0.68, bottom + h + 0.42, -0.45, 8);
  cyl(group, 0.025, 0.025, 0.65, metal, 0.72, bottom + h + 0.32, -0.45, 8);
  led(group, -0.68, bottom + h + 0.88, -0.45, accent, 0.04);
  const pucks = [[-1.36, 0.28, 0.82], [1.42, 0.26, 0.2], [-0.92, 0.25, -0.9]];
  pucks.forEach(([x, y, z], index) => {
    cyl(group, 0.18, 0.22, 0.2, bodyMat, x, y, z, 18);
    torus(group, 0.15, 0.025, std(0x12b5b0, { emissive: 0x12b5b0, emissiveIntensity: 0.45 }), x, y + 0.13, z, Math.PI / 2);
    led(group, x, y + 0.18, z, [0x36b37e, 0x0c66e4, 0x7b61ff][index], 0.036);
    tube(group, [
      new THREE.Vector3(x, y + 0.06, z),
      new THREE.Vector3(x * 0.55, 0.3, z * 0.4 + 0.15),
      new THREE.Vector3(x > 0 ? 0.7 : -0.6, 0.52, 0.45),
    ], 0x9fb7c4, 0.016, 0.75);
  });
  return { top: 2.75, bayY: 0.75, bayZ: 1.24, bayWidth: 1.7, restWidth: 2.55, restZ: 1.86, dockLegs: true, dockPanel: false, accent, tierLabel };
}

function buildSupplierExchange(group, tierIndex, palette, tierLabel) {
  const amber = std(0xe2a03f, { roughness: 0.4, metalness: 0.35, emissive: 0x6b3a00, emissiveIntensity: 0.12 });
  const teal = std(0x1f9f9a, { roughness: 0.4, metalness: 0.3, emissive: 0x0b4d4a, emissiveIntensity: 0.15 });
  const dark = std(0x1b2a31, { roughness: 0.6, metalness: 0.25 });
  const metal = std(palette.metal, { roughness: 0.3, metalness: 0.65 });
  box(group, 2.6, 0.16, 1.3, dark, 0, 0.16, -0.05);
  // Twin gateway pylons and exchange bridge.
  for (const [x, material, side] of [[-0.88, amber, -1], [0.88, teal, 1]]) {
    box(group, 0.58, 1.8, 0.9, material, x, 1.12, -0.08);
    outline(group, 0.58, 1.8, 0.9, x, 1.12, -0.08, 0xffe0a6, 0.5);
    box(group, 0.42, 0.55, 0.05, dark, x, 1.5, 0.39);
    for (let i = 0; i < 3; i += 1) led(group, x - 0.12 + i * 0.12, 1.62, 0.43, side < 0 ? 0xffd166 : 0x8ff0e8, 0.03);
    box(group, 0.42, 0.34, 0.05, dark, x, 0.82, 0.39);
    for (let i = 0; i < 3; i += 1) box(group, 0.09, 0.08, 0.05, metal, x - 0.12 + i * 0.12, 0.82, 0.43);
  }
  const arch = new THREE.Mesh(
    new THREE.TorusGeometry(0.88, 0.045, 10, 40, Math.PI),
    std(0xffd166, { emissive: 0xd9a514, emissiveIntensity: 0.34, roughness: 0.35, metalness: 0.4 }),
  );
  arch.position.set(0, 2.02, -0.08);
  group.add(arch);
  // Parcels crossing the exchange.
  const parcels = [[-0.42, 2.45, 0.12, 0.22, 0xffd166], [0.08, 2.68, -0.02, 0.26, 0xe7f6ff], [0.5, 2.36, 0.16, 0.21, 0x8ff0e8]];
  parcels.forEach(([x, y, z, size, color], index) => {
    const parcel = box(group, size, size, size, std(color, { roughness: 0.55, emissive: color, emissiveIntensity: 0.1 }), x, y, z);
    parcel.rotation.set(index * 0.4, index * 0.6, index * 0.2);
    box(group, size + 0.02, 0.025, size * 0.3, std(0x8a6a2a), x, y + 0.02, z);
  });
  // Conveyor rollers under the arch.
  for (let i = 0; i < 7; i += 1) {
    const roller = cyl(group, 0.08, 0.08, 0.7, metal, -0.6 + i * 0.2, 0.34, 0.5, 12);
    roller.rotation.x = Math.PI / 2;
  }
  return { top: 2.95, bayY: 0.78, bayZ: 1.22, bayWidth: 1.75, restWidth: 2.55, restZ: 1.9, dockLegs: true, dockPanel: false, accent: palette.accent, tierLabel };
}

export function buildChassis(option, tierKey, tierLabel) {
  const group = new THREE.Group();
  const tierIndex = Math.max(0, (option?.tiers || []).findIndex((row) => row.key === tierKey));
  const palette = THEME[option?.id] || { accent: 0x5b8def, body: 0x2a3b50, panel: 0x9fb7d4, metal: 0xb6c5d6 };
  let spec;
  if (option?.id === "cloud") spec = buildCloudRack(group, tierIndex, palette, tierLabel);
  else if (option?.id === "onprem") spec = buildOnPremTower(group, tierIndex, palette, tierLabel);
  else if (option?.id === "hybrid_plat") spec = buildHybridRack(group, tierIndex, palette, tierLabel);
  else if (option?.id === "warehouse") spec = buildWarehouse(group, tierIndex, palette, tierLabel);
  else if (option?.id === "lake") spec = buildDataLake(group, tierIndex, palette, tierLabel);
  else if (option?.id === "nosql_store") spec = buildNoSqlNodes(group, tierIndex, palette, tierLabel);
  else if (option?.id === "hadoop_platform") spec = buildHadoopCluster(group, tierIndex, palette, tierLabel);
  else if (option?.id === "integration") spec = buildIntegrationHub(group, tierIndex, palette, tierLabel);
  else if (option?.id === "mdm") spec = buildMdmRegistry(group, tierIndex, palette, tierLabel);
  else if (option?.id === "collab") spec = buildCollabStation(group, tierIndex, palette, tierLabel);
  else if (option?.id === "knowledge") spec = buildKnowledgeLibrary(group, tierIndex, palette, tierLabel);
  else if (option?.id === "edge_kit") spec = buildEdgeKit(group, tierIndex, palette, tierLabel);
  else if (option?.id === "supplier_exchange") spec = buildSupplierExchange(group, tierIndex, palette, tierLabel);
  else spec = buildOnPremTower(group, tierIndex, palette, tierLabel);
  return { group, ...spec, palette };
}

function spread(count, width) {
  if (count <= 1) return [0];
  const step = Math.min(0.42, width / (count - 1));
  return Array.from({ length: count }, (_, i) => (i - (count - 1) / 2) * step);
}

function litCount(level) {
  if (!level || level <= 0) return 0;
  if (level <= 25) return 1;
  if (level <= 50) return 2;
  if (level <= 75) return 3;
  return 4;
}

function buildAddonVisual(key, index, level) {
  const color = ADDON_COLORS[key] || 0x5b8def;
  const group = new THREE.Group();
  const pcb = std(0x16324a, { roughness: 0.45, metalness: 0.25 });
  const metal = std(0xbccad9, { roughness: 0.28, metalness: 0.7 });
  const shroud = std(color, { emissive: color, emissiveIntensity: 0.28, roughness: 0.38, metalness: 0.25 });
  box(group, 0.3, 0.32, 0.42, pcb, 0, 0, 0);
  box(group, 0.26, 0.28, 0.05, shroud, 0, 0, 0.23);
  box(group, 0.05, 0.38, 0.44, metal, -0.165, 0, 0);
  const segments = [];
  const lit = litCount(level);
  for (let i = 0; i < 4; i += 1) {
    const material = new THREE.MeshStandardMaterial({ color: i < lit ? color : 0x253a50, emissive: color, emissiveIntensity: i < lit ? 1.1 : 0.02, roughness: 0.35 });
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.038, 0.14, 0.03), material);
    bar.position.set(-0.09 + i * 0.06, -0.03, 0.27);
    group.add(bar);
    segments.push(material);
  }
  if (key === "integration") {
    box(group, 0.24, 0.09, 0.1, metal, 0, 0.1, 0.24);
    for (let i = 0; i < 2; i += 1) {
      box(group, 0.076, 0.062, 0.03, std(i < Math.ceil(lit / 2) ? 0x0d2b24 : 0x091c18), -0.065 + i * 0.13, 0.1, 0.3);
      led(group, -0.065 + i * 0.13, 0.125, 0.33, i < Math.ceil(lit / 2) ? 0x36b37e : 0x3a4d61, 0.013);
    }
  } else if (key === "analytics") {
    const fan = cyl(group, 0.09, 0.09, 0.06, std(0x181a3a, { roughness: 0.4 }), 0, 0.09, 0.24, 18);
    fan.rotation.x = Math.PI / 2;
    for (let i = 0; i < 4; i += 1) {
      const blade = box(group, 0.025, 0.13, 0.02, std(0xb8b0ff, { emissive: 0x7b61ff, emissiveIntensity: 0.3 }), 0, 0.09, 0.28);
      blade.rotation.z = (Math.PI / 4) * i + 0.4;
    }
  } else if (key === "automation") {
    box(group, 0.24, 0.1, 0.08, std(0x2b3c50), 0, 0.1, 0.24);
    for (let i = 0; i < 4; i += 1) {
      box(group, 0.045, 0.045, 0.06, std(i < lit ? color : 0x0f2233, { emissive: color, emissiveIntensity: i < lit ? 0.6 : 0 }), -0.09 + i * 0.06, 0.12, 0.29);
    }
    for (let i = 0; i < 4; i += 1) box(group, 0.035, 0.035, 0.05, metal, -0.09 + i * 0.06, 0.05, 0.29);
  } else if (key === "security") {
    const shield = new THREE.Mesh(new THREE.OctahedronGeometry(0.11, 0), std(color, { emissive: color, emissiveIntensity: 0.5, metalness: 0.5, roughness: 0.3 }));
    shield.position.set(0, 0.1, 0.27);
    group.add(shield);
    torus(group, 0.15, 0.016, metal, 0, 0.1, 0.26, Math.PI / 2);
  } else if (key === "mobile_portal") {
    cyl(group, 0.014, 0.014, 0.16, metal, 0.07, 0.18, 0.26, 8);
    cyl(group, 0.014, 0.014, 0.12, metal, -0.04, 0.16, 0.26, 8);
    for (let i = 0; i < 3; i += 1) {
      const arc = new THREE.Mesh(new THREE.TorusGeometry(0.11 + i * 0.06, 0.008, 6, 20, Math.PI), std(0xffd166, { emissive: 0xd9a514, emissiveIntensity: i < Math.ceil(lit / 2) ? 0.5 : 0.05 }));
      arc.position.set(0.07, 0.22, 0.25);
      arc.rotation.z = -Math.PI / 2;
      group.add(arc);
    }
  }
  const hit = addHit(group, 0.48, 0.52, 0.64, { addonKey: key }, 0);
  return { group, segments, hit, color, index };
}

export default function PlatformWorkbench3D({
  option,
  tierKey,
  addons,
  lifecycle,
  onToggleAddon,
  onFail,
}) {
  const hostRef = useRef(null);
  const apiRef = useRef(null);
  const latestRef = useRef({});
  latestRef.current = { option, tierKey, addons, lifecycle, onToggleAddon };

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    const stage = createStage(host, {
      target: [0, 1.72, 0.35],
      yaw: 0.4,
      pitch: 1.04,
      radius: 8.25,
      fov: 38,
      minRadius: 4.6,
      maxRadius: 12,
      background: 0x061322,
      environmentIntensity: 0.98,
      toneMappingExposure: 1.3,
      onPick: (data) => {
        if (data?.addonKey) latestRef.current.onToggleAddon?.(data.addonKey);
      },
      onFail,
    });
    if (!stage) return undefined;
    stage.scene.fog = new THREE.FogExp2(0x061322, 0.022);

    // Dark studio bowl: procedural backdrop, glossy tiled floor and tinted key lights.
    const studio = new THREE.Group();
    stage.scene.add(studio);
    const backdropMat = new THREE.MeshBasicMaterial({ map: backdropTexture(), depthWrite: false, fog: false });
    const backdrop = new THREE.Mesh(new THREE.PlaneGeometry(19, 12), backdropMat);
    backdrop.position.set(0, 2.75, -3.6);
    studio.add(backdrop);
    const studioFloor = floorTextures({ repeat: [5, 4], seed: 31 });
    const floorMat = new THREE.MeshStandardMaterial({
      map: studioFloor.map,
      roughnessMap: studioFloor.roughnessMap,
      roughness: 0.48,
      metalness: 0.58,
      envMapIntensity: 1.15,
    });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(22, 16), floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.position.set(0, -0.045, 0.3);
    floor.receiveShadow = true;
    studio.add(floor);
    const backdropGlow = glowSprite(studio, radialGlowTexture(), {
      x: 0, y: 2.15, z: -3.05, color: 0x3c8fff, size: 6.6, opacity: 0.16,
    });
    const rimLight = new THREE.PointLight(0x8fd5ff, 68, 18, 2);
    rimLight.position.set(-3.6, 4.2, 4.2);
    stage.scene.add(rimLight);
    const accentLight = new THREE.PointLight(0x0c66e4, 82, 16, 2);
    accentLight.position.set(3.8, 3.2, 3.6);
    stage.scene.add(accentLight);

    const root = new THREE.Group();
    stage.scene.add(root);
    let builtKey = "";
    let moduleObjects = [];
    let addonSlots = [];
    let cableObjects = [];
    let scanRing = null;
    let accentRing = null;
    let statusLight = null;
    let appTray = null;
    let allTargets = [];
    let titleTop = 3.2;

    function clearRoot() {
      for (const child of [...root.children]) {
        disposeObject(child);
        root.remove(child);
      }
      moduleObjects = [];
      addonSlots = [];
      cableObjects = [];
      scanRing = null;
      accentRing = null;
      statusLight = null;
      appTray = null;
      allTargets = [];
    }

    function build(data) {
      clearRoot();
      const current = data.option;
      const base = addRoundedBox(root, 5.9, 0.11, 4.25, std(0x0d2035, { roughness: 0.36, metalness: 0.62 }), 0, 0.01, 0.35, { radius: 0.08 });
      base.receiveShadow = true;
      const plinth = new THREE.Mesh(
        new THREE.CylinderGeometry(2.62, 2.84, 0.13, 64),
        std(0x10243a, { roughness: 0.26, metalness: 0.68 }),
      );
      plinth.position.set(0, 0.085, 0.3);
      plinth.receiveShadow = true;
      root.add(plinth);
      const innerDeck = new THREE.Mesh(
        new THREE.CylinderGeometry(2.32, 2.46, 0.05, 64),
        std(0x0a1a2c, { roughness: 0.32, metalness: 0.62 }),
      );
      innerDeck.position.set(0, 0.17, 0.3);
      innerDeck.receiveShadow = true;
      root.add(innerDeck);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(2.7, 0.04, 8, 64), std(0x7ca7cf, { roughness: 0.24, metalness: 0.78 }));
      rim.rotation.x = Math.PI / 2;
      rim.position.set(0, 0.16, 0.3);
      root.add(rim);
      accentRing = new THREE.Mesh(new THREE.TorusGeometry(2.45, 0.022, 8, 64), new THREE.MeshBasicMaterial({ color: 0x4b9dff, transparent: true, opacity: 0.85, toneMapped: false }));
      accentRing.rotation.x = Math.PI / 2;
      accentRing.position.set(0, 0.2, 0.3);
      root.add(accentRing);
      const floorGlow = glowSprite(root, radialGlowTexture(), { x: 0, y: 0.21, z: 0.3, color: 0x2b7fff, size: 5.2, opacity: 0.11 });
      floorGlow.renderOrder = 1;
      if (!current) {
        const label = makeLabel("Select a platform to begin", {
          fontSize: 24, color: "#e8f1fb", background: "rgba(6,18,32,.9)", border: "#6f9fd0",
          heightWorld: 0.32, maxWidth: 420,
        });
        label.position.set(0, 1.6, 0.2);
        root.add(label);
        builtKey = "empty";
        return;
      }

      const tierIndex = Math.max(0, (current.tiers || []).findIndex((row) => row.key === data.tierKey));
      const tierLabel = current.tiers?.[tierIndex]?.label || data.tierKey || "";
      const chassis = buildChassis(current, data.tierKey, tierLabel);
      root.add(chassis.group);
      const spec = chassis;
      const accent = LIFECYCLE_COLORS[data.lifecycle] || chassis.accent || 0x5b8def;
      titleTop = Math.max(3.25, spec.top + 0.35);
      if (accentLight) accentLight.color.setHex(chassis.accent || 0x0c66e4);
      if (rimLight) rimLight.color.setHex(chassis.accent || 0x8fd5ff);
      backdropGlow.material.color.setHex(chassis.accent || 0x3c8fff);
      if (accentRing) accentRing.material.color.setHex(chassis.accent || 0x4b9dff);
      chassis.group.traverse((child) => {
        if (child.isMesh) {
          child.castShadow = true;
          child.receiveShadow = true;
        }
      });

      const title = makeLabel(`${current.label}${tierLabel ? ` · ${tierLabel}` : ""}`, {
        fontSize: 26,
        color: "#e8f1fb",
        border: `#${accent.toString(16).padStart(6, "0")}`,
        background: "rgba(6,18,32,.9)",
        maxWidth: 430,
        heightWorld: 0.34,
      });
      title.position.set(0, titleTop + 0.35, 0.15);
      root.add(title);

      const platformLight = led(root, 0, 0, 0, accent, 0.1);
      platformLight.position.set(spec.bayWidth * 0.42, spec.bayY + 0.35, spec.bayZ + 0.08);
      platformLight.material.emissiveIntensity = 1.6;
      statusLight = platformLight;

      const ringRadius = spec.appliance === "storage" || current.id === "lake" ? 2.1 : 1.85;
      scanRing = new THREE.Mesh(
        new THREE.TorusGeometry(ringRadius, 0.028, 8, 48),
        new THREE.MeshBasicMaterial({ color: accent, transparent: true, opacity: 0.55, toneMapped: false }),
      );
      scanRing.rotation.x = Math.PI / 2;
      scanRing.position.set(0, 0.2, 0.35);
      root.add(scanRing);

      // Generic module dock plate at the platform front.
      const dockColor = spec.dockColor || 0x162d45;
      const dockW = spec.bayWidth + 0.34;
      box(root, dockW, 0.46, 0.12, std(dockColor, { roughness: 0.45, metalness: 0.35 }), 0, spec.bayY, spec.bayZ - 0.03);
      outline(root, dockW, 0.46, 0.12, 0, spec.bayY, spec.bayZ - 0.03, 0x9dbde0, 0.55);
      if (spec.dockLegs) {
        for (const x of [-dockW * 0.36, dockW * 0.36]) box(root, 0.1, spec.bayY - 0.24, 0.1, std(0x95aec7, { roughness: 0.35, metalness: 0.6 }), x, (spec.bayY - 0.23) / 2, spec.bayZ - 0.05);
      }
      const restZ = spec.restZ || 1.74;
      box(root, spec.restWidth + 0.28, 0.055, 0.48, std(0x1d3650, { roughness: 0.5, metalness: 0.3 }), 0, 0.115, restZ);
      outline(root, spec.restWidth + 0.28, 0.055, 0.48, 0, 0.115, restZ, 0x6b8cae, 0.45);

      const defs = current.addons || [];
      const xs = spread(defs.length, spec.bayWidth - 0.18);
      addonSlots = defs.map((def, index) => new THREE.Vector3(xs[index], spec.bayY, spec.bayZ + 0.14));
      const restXs = spread(defs.length, spec.restWidth - 0.2);
      const ledRows = [];
      defs.forEach((def, index) => {
        const bay = addonSlots[index];
        const level = Number(data.addons?.[def.key] || 0);
        // Empty bay socket.
        box(root, 0.38, 0.34, 0.07, std(0x0e2033, { roughness: 0.7 }), bay.x, bay.y, bay.z - 0.19);
        outline(root, 0.38, 0.34, 0.07, bay.x, bay.y, bay.z - 0.19, 0x5b7fa3, 0.55);
        for (let s = 0; s < 3; s += 1) {
          const p = led(root, bay.x - 0.1 + s * 0.1, bay.y + 0.13, bay.z - 0.16, s === 0 ? 0x36b37e : 0x35526e, 0.017);
          ledRows.push(p);
        }
        const built = buildAddonVisual(def.key, index, level);
        const start = level > 0 ? bay : new THREE.Vector3(restXs[index], 0.28, restZ);
        built.group.position.copy(start);
        built.group.scale.setScalar(level > 0 ? 1 : 0.86);
        root.add(built.group);
        allTargets.push(built.hit);
        const bayHit = addHit(root, 0.48, 0.54, 0.6, { addonKey: def.key }, 0);
        bayHit.position.set(bay.x, bay.y, bay.z + 0.08);
        allTargets.push(bayHit);
        moduleObjects.push({
          key: def.key,
          def,
          group: built.group,
          segments: built.segments,
          color: built.color,
          bay,
          rest: new THREE.Vector3(restXs[index], 0.28, restZ),
          currentLevel: level,
        });
        if (def.key === "integration") {
          const switchGroup = new THREE.Group();
          box(switchGroup, 0.76, 0.34, 0.48, std(0x21384f, { roughness: 0.45, metalness: 0.4 }), 2.08, 0.5, 0.55);
          outline(switchGroup, 0.76, 0.34, 0.48, 2.08, 0.5, 0.55, 0x7fb6d6, 0.5);
          for (let i = 0; i < 6; i += 1) {
            box(switchGroup, 0.075, 0.075, 0.05, std(0x183048), 1.8 + i * 0.11, 0.5, 0.8);
            led(switchGroup, 1.8 + i * 0.11, 0.56, 0.84, i % 2 ? 0x36b37e : 0x5bd6ff, 0.017);
          }
          root.add(switchGroup);
          for (let i = 0; i < 2; i += 1) {
            const startPoint = new THREE.Vector3(bay.x - 0.06 + i * 0.12, bay.y + 0.1, bay.z + 0.3);
            const endPoint = new THREE.Vector3(1.82 + i * 0.22, 0.56, 0.82);
            const curve = new THREE.QuadraticBezierCurve3(
              startPoint,
              new THREE.Vector3((startPoint.x + endPoint.x) / 2, 0.26, (startPoint.z + endPoint.z) / 2 + 0.38),
              endPoint,
            );
            const cable = new THREE.Mesh(
              new THREE.TubeGeometry(curve, 30, 0.019, 6, false),
              new THREE.MeshStandardMaterial({ color: i ? 0x1f845a : 0x0c66e4, roughness: 0.4, emissive: i ? 0x1f845a : 0x0c66e4, emissiveIntensity: 0.2, transparent: true, opacity: level > 0 ? 0.92 : 0 }),
            );
            root.add(cable);
            cableObjects.push(cable);
          }
        }
      });

      if (current.hosting) {
        appTray = new THREE.Group();
        box(appTray, 0.84, 1.52, 0.7, std(0x203a55, { roughness: 0.45, metalness: 0.35 }), 2.12, 1.15, -0.12);
        outline(appTray, 0.84, 1.52, 0.7, 2.12, 1.15, -0.12, 0x8fb6dc, 0.55);
        for (let i = 0; i < 4; i += 1) {
          box(appTray, 0.56, 0.22, 0.05, std(0x88c9ff, { emissive: 0x0c66e4, emissiveIntensity: 0.35 }), 2.12, 0.62 + i * 0.32, 0.25);
          led(appTray, 1.84, 0.62 + i * 0.32, 0.29, i === 0 ? 0x36b37e : 0x5bd6ff, 0.022);
        }
        const label = makeLabel("Applications", { fontSize: 19, color: "#172B4D", border: "#85B8FF", background: "rgba(245,250,255,.96)", maxWidth: 220, heightWorld: 0.24 });
        label.position.set(2.12, 2.2, -0.12);
        appTray.add(label);
        root.add(appTray);
      }

      builtKey = [current.id, data.tierKey, defs.map((row) => row.key).join(","), current.hosting ? "host" : "shared"].join("|");
    }

    function apply() {
      const data = latestRef.current;
      const current = data.option;
      if (!current) return;
      const lifecycle = data.lifecycle || "available";
      const color = LIFECYCLE_COLORS[lifecycle] || 0x5b8def;
      if (statusLight) {
        statusLight.material.color.setHex(color);
        statusLight.material.emissive.setHex(color);
        statusLight.material.emissiveIntensity = lifecycle === "online" ? 1.2 : 0.9;
      }
      if (scanRing) {
        scanRing.material.color.setHex(color);
        scanRing.material.opacity = lifecycle === "locked" ? 0.22 : lifecycle === "online" ? 0.28 : 0.48;
        scanRing.visible = lifecycle !== "online";
      }
      for (const item of moduleObjects) {
        const level = Math.max(0, Math.min(100, Number(data.addons?.[item.key] || 0)));
        item.currentLevel = level;
        const lit = litCount(level);
        for (let i = 0; i < item.segments.length; i += 1) {
          const material = item.segments[i];
          material.emissiveIntensity = i < lit ? 1.05 : 0.02;
          material.color.setHex(i < lit ? item.color : 0x253a50);
        }
        const integrationLevel = Number(data.addons?.integration || 0);
        for (const cable of cableObjects) {
          if (cable.material) {
            cable.material.opacity = integrationLevel > 0 ? 0.92 : 0;
            cable.visible = integrationLevel > 0;
          }
        }
      }
      if (appTray) {
        appTray.traverse((child) => {
          if (child.isMesh && child.material && child.material.emissive) {
            const online = lifecycle === "online";
            child.material.emissiveIntensity = online ? 0.55 : 0.07;
            child.material.transparent = !online;
            child.material.opacity = online ? 1 : 0.42;
          }
        });
      }
      stage.setTargets(allTargets);
    }

    stage.setFrame((elapsed, delta, reduced) => {
      for (const item of moduleObjects) {
        const target = item.currentLevel > 0 ? item.bay : item.rest;
        const targetScale = item.currentLevel > 0 ? 1 : 0.86;
        if (reduced) {
          item.group.position.copy(target);
          item.group.scale.setScalar(targetScale);
        } else {
          item.group.position.lerp(target, Math.min(1, delta * 7));
          const s = item.group.scale.x + (targetScale - item.group.scale.x) * Math.min(1, delta * 7);
          item.group.scale.setScalar(s);
        }
      }
      if (scanRing && scanRing.visible && !reduced) scanRing.rotation.z += delta * 1.25;
      if (statusLight && !reduced) {
        const pulse = 1.35 + Math.sin(elapsed * 3) * 0.38;
        statusLight.material.emissiveIntensity = latestRef.current.lifecycle === "online" ? 2.1 : pulse;
      }
    });

    apiRef.current = {
      update(next) {
        const current = next.option;
        const key = current
          ? [current.id, next.tierKey, (current.addons || []).map((row) => row.key).join(","), current.hosting ? "host" : "shared"].join("|")
          : "empty";
        if (key !== builtKey) {
          build(next);
          for (const item of moduleObjects) {
            const target = item.currentLevel > 0 ? item.bay : item.rest;
            item.group.position.copy(target);
            item.group.scale.setScalar(item.currentLevel > 0 ? 1 : 0.86);
          }
        }
        apply();
      },
      apply,
    };
    if (latestRef.current) apiRef.current.update(latestRef.current);

    return () => {
      clearRoot();
      disposeObject(studio);
      stage.dispose();
      apiRef.current = null;
    };
    // Mount-only scene lifecycle; updates flow through apiRef.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    apiRef.current?.update({ option, tierKey, addons, lifecycle, hostingApps: [], onToggleAddon });
  }, [option, tierKey, addons, lifecycle, onToggleAddon]);

  return <div className="workbench-stage" ref={hostRef} />;
}
