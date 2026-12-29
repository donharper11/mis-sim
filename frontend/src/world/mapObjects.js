import * as THREE from "three";
import { machineType } from "./worldModel.js";
import { addRoundedBox, consoleTexture, enableShadows } from "./visualKit.js";

// Shared physical object builders for the 3D living cutaway. Drone Pass lesson:
// readable silhouettes come from layered, bevelled forms and small emissive
// details, not from flat boxes in a single colour.

const UNIT_COLORS = {
  operations: 0xe56910,
  procurement: 0x0c66e4,
  inbound_logistics: 0x1f845a,
  outbound_logistics: 0x1f845a,
  finance: 0x6e5dc6,
  sales_marketing: 0xca3521,
  after_sales_service: 0x0e7c86,
  technology_services: 0x7b61ff,
  human_resources: 0x626f86,
};
const FALLBACK_COLORS = [0x0c66e4, 0xe56910, 0x1f845a, 0x6e5dc6, 0xca3521, 0x0e7c86, 0x7b61ff, 0x626f86, 0x44546f];

export function unitColor(node, index = 0) {
  const key = String(node.key || node.id || "").replace(/^unit:/, "");
  return UNIT_COLORS[key] || FALLBACK_COLORS[index % FALLBACK_COLORS.length];
}

export function mat(color, opts = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.35, envMapIntensity: 1.05, ...opts });
}

function glowMat(color, intensity = 2.2, opts = {}) {
  return new THREE.MeshStandardMaterial({
    color,
    emissive: color,
    emissiveIntensity: intensity,
    roughness: 0.32,
    metalness: 0.12,
    envMapIntensity: 0.8,
    ...opts,
  });
}

export function addBox(group, w, h, d, material, x, y, z) {
  return addRoundedBox(group, w, h, d, material, x, y, z, { radius: Math.min(0.03, Math.min(w, h, d) * 0.22), segments: 1 });
}

export function addCyl(group, rTop, rBottom, h, material, x, y, z, segments = 20) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBottom, h, segments), material);
  mesh.position.set(x, y, z);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

export function addHit(group, w, h, d, data, y = 0) {
  const hit = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, d),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.001, depthWrite: false }),
  );
  hit.position.set(0, y, 0);
  Object.assign(hit.userData, data);
  group.add(hit);
  return hit;
}

function screenPanel(group, w, h, x, y, z, seed, { accent, tilt = 0 } = {}) {
  const frame = addRoundedBox(group, w + 0.06, h + 0.06, 0.055, mat(0x0a1726, { roughness: 0.34, metalness: 0.6 }), x, y, z, { radius: 0.02 });
  if (tilt) frame.rotation.x = tilt;
  const texture = consoleTexture(seed, accent ? { accent } : {});
  const screenMat = new THREE.MeshStandardMaterial({
    map: texture,
    emissiveMap: texture,
    emissive: 0xffffff,
    emissiveIntensity: 0.62,
    roughness: 0.26,
    metalness: 0.2,
    envMapIntensity: 0.5,
  });
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(w, h), screenMat);
  screen.position.set(x, y, z + 0.031);
  if (tilt) screen.rotation.x = tilt;
  group.add(screen);
  return screen;
}

function ledLamp(group, color, x, y, z, radius = 0.024) {
  const lamp = new THREE.Mesh(new THREE.SphereGeometry(radius, 10, 8), glowMat(color, 2.8));
  lamp.position.set(x, y, z);
  group.add(lamp);
  return lamp;
}

export function buildMachine(node) {
  const type = machineType(node);
  const planned = node.status === "planned";
  const inherited = node.status === "inherited";
  const live = node.status === "live";
  const bodyColor = inherited ? 0x8d7f6c : live ? 0x9dbfe6 : 0x6d9bd5;
  const darkColor = inherited ? 0x2d2a26 : 0x13263d;
  const accent = inherited ? 0xe2a03f : live ? 0x46c7ff : 0x6fb8ff;
  const group = new THREE.Group();
  const opts = planned ? { wireframe: true, transparent: true, opacity: 0.62, metalness: 0.2 } : {};
  const mBody = mat(bodyColor, { roughness: inherited ? 0.62 : 0.38, metalness: inherited ? 0.35 : 0.58, ...opts });
  const mDark = mat(darkColor, { roughness: 0.42, metalness: 0.55, ...opts });
  const mAccent = glowMat(accent, planned ? 0.8 : 2.1, opts);
  const mPaper = mat(0xe6dfcf, { roughness: 0.85, metalness: 0.05, ...opts });
  let height = 0.72;
  let screenSeed = Math.abs(String(node.id || node.key || type).split("").reduce((sum, ch) => sum + ch.charCodeAt(0), 1));
  const addSheetStack = (x, y, z, count = 3) => {
    for (let i = 0; i < count; i += 1) {
      const sheet = addBox(group, 0.34, 0.028, 0.26, i % 2 ? mPaper : mBody, x + i * 0.011, y + i * 0.033, z - i * 0.008);
      sheet.rotation.y = (i - 1) * 0.035;
    }
  };
  const plinth = (w = 0.78, d = 0.5) => addRoundedBox(group, w, 0.055, d, mat(0x0a1727, { roughness: 0.5, metalness: 0.5 }), 0, 0.028, 0, { radius: 0.025 });

  if (type === "spreadsheet") {
    plinth();
    addRoundedBox(group, 0.4, 0.27, 0.035, mDark, -0.13, 0.27, -0.06, { radius: 0.018 }).rotation.x = -0.08;
    screenPanel(group, 0.33, 0.2, -0.13, 0.27, -0.02, screenSeed, { accent: "#7fd6ff" });
    addBox(group, 0.05, 0.11, 0.06, mDark, -0.13, 0.13, -0.06);
    addSheetStack(0.24, 0.11, 0.05, 5);
    ledLamp(group, 0x4de0a2, 0.31, 0.08, 0.19);
    height = 0.5;
  } else if (type === "mail") {
    plinth();
    for (let i = 0; i < 3; i += 1) {
      addRoundedBox(group, 0.58, 0.08, 0.38, mBody, 0, 0.11 + i * 0.17, 0, { radius: 0.025 });
      addRoundedBox(group, 0.49, 0.045, 0.29, mPaper, 0.015, 0.155 + i * 0.17, 0.02, { radius: 0.012 });
      addRoundedBox(group, 0.3, 0.02, 0.025, mAccent, 0, 0.17 + i * 0.17, 0.165, { radius: 0.008 });
    }
    for (const x of [-0.3, 0.3]) addRoundedBox(group, 0.055, 0.56, 0.055, mDark, x, 0.31, 0, { radius: 0.018 });
    ledLamp(group, 0x4de0a2, -0.3, 0.59, 0.04, 0.02);
    height = 0.62;
  } else if (type === "erp") {
    plinth();
    addRoundedBox(group, 0.62, 0.82, 0.44, mBody, 0, 0.44, 0, { radius: 0.035 });
    addRoundedBox(group, 0.5, 0.36, 0.03, mDark, 0, 0.66, 0.225, { radius: 0.015 });
    screenPanel(group, 0.43, 0.27, 0, 0.66, 0.24, screenSeed, { accent: "#49c9ff" });
    for (let i = 0; i < 3; i += 1) {
      addRoundedBox(group, 0.5, 0.16, 0.045, mDark, 0, 0.19 + i * 0.18, 0.225, { radius: 0.012 });
      addRoundedBox(group, 0.36, 0.018, 0.02, mGrey(), -0.03, 0.22 + i * 0.18, 0.252, { radius: 0.005 });
      ledLamp(group, i === 0 ? 0x4de0a2 : accent, 0.19, 0.22 + i * 0.18, 0.255, 0.018);
    }
    addRoundedBox(group, 0.56, 0.06, 0.48, mAccent, 0, 0.87, 0, { radius: 0.025 });
    height = 0.93;
  } else if (type === "database") {
    plinth(0.76, 0.52);
    const stack = addCyl(group, 0.3, 0.32, 0.66, mDark, 0, 0.37, 0, 36);
    stack.castShadow = true;
    for (let i = 0; i < 4; i += 1) {
      const disk = addCyl(group, 0.335, 0.335, 0.1, mBody, 0, 0.15 + i * 0.17, 0, 36);
      disk.castShadow = true;
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.342, 0.02, 8, 40), mAccent);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.2 + i * 0.17;
      group.add(ring);
      ledLamp(group, i === 0 ? 0x4de0a2 : accent, 0.24 * Math.cos(i * 1.5), 0.15 + i * 0.17, 0.24 * Math.sin(i * 1.5) + 0.02, 0.018);
    }
    addRoundedBox(group, 0.3, 0.45, 0.045, mDark, -0.43, 0.34, 0.02, { radius: 0.015 });
    screenPanel(group, 0.24, 0.3, -0.43, 0.34, 0.045, screenSeed, { accent: "#67e8f9" });
    height = 0.74;
  } else if (type === "paper") {
    plinth(0.7, 0.48);
    addSheetStack(-0.03, 0.1, 0.01, 5);
    for (let i = 0; i < 3; i += 1) {
      addRoundedBox(group, 0.38, 0.07, 0.29, i === 0 ? mBody : mDark, 0.19, 0.08 + i * 0.075, -0.04, { radius: 0.012 }).rotation.y = 0.1 - i * 0.04;
    }
    addRoundedBox(group, 0.27, 0.07, 0.17, mDark, -0.27, 0.085, -0.13, { radius: 0.022 });
    addRoundedBox(group, 0.24, 0.055, 0.055, mAccent, -0.27, 0.14, -0.18, { radius: 0.02 });
    ledLamp(group, 0xe2a03f, 0.29, 0.09, 0.18);
    height = 0.42;
  } else if (type === "conduit") {
    plinth(0.8, 0.5);
    const t1 = addCyl(group, 0.085, 0.085, 0.76, mAccent, 0, 0.34, -0.1, 20);
    t1.rotation.z = Math.PI / 2;
    const t2 = addCyl(group, 0.07, 0.07, 0.76, mDark, 0, 0.19, 0.04, 20);
    t2.rotation.z = Math.PI / 2;
    addRoundedBox(group, 0.28, 0.44, 0.3, mBody, 0, 0.29, 0.04, { radius: 0.04 });
    for (let i = 0; i < 4; i += 1) {
      const collar = new THREE.Mesh(new THREE.TorusGeometry(0.095, 0.021, 8, 26), mDark);
      collar.position.set(-0.27 + i * 0.18, 0.34, -0.1);
      collar.rotation.y = Math.PI / 2;
      group.add(collar);
    }
    for (let i = 0; i < 3; i += 1) ledLamp(group, i === 1 ? 0x4de0a2 : accent, -0.08 + i * 0.08, 0.4, 0.195, 0.018);
    height = 0.58;
  } else if (type === "registry") {
    plinth(0.74, 0.5);
    addCyl(group, 0.22, 0.27, 0.2, mDark, 0, 0.16, 0, 28);
    addCyl(group, 0.16, 0.2, 0.17, mBody, 0, 0.34, 0, 28);
    const crystal = new THREE.Mesh(new THREE.OctahedronGeometry(0.17, 0), glowMat(0xffd166, 1.8));
    crystal.position.set(0, 0.62, 0);
    crystal.scale.set(0.85, 1.25, 0.85);
    group.add(crystal);
    for (let i = 0; i < 2; i += 1) {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.26 + i * 0.09, 0.017, 8, 42), i ? mAccent : mBody);
      ring.rotation.x = Math.PI / 2 + (i ? 0.45 : 0.15);
      ring.position.y = 0.56 + i * 0.03;
      group.add(ring);
    }
    for (let i = 0; i < 3; i += 1) {
      const small = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.075, 0.075), mAccent);
      const a = i * 2.1;
      small.position.set(Math.cos(a) * 0.29, 0.43 + i * 0.08, Math.sin(a) * 0.29);
      small.rotation.y = a;
      group.add(small);
    }
    height = 0.84;
  } else if (type === "reservoir") {
    plinth(0.84, 0.56);
    const shellMat = mat(0x14324c, { roughness: 0.28, metalness: 0.62, transparent: true, opacity: 0.86, ...opts });
    const tank = addCyl(group, 0.38, 0.42, 0.56, shellMat, 0, 0.36, 0, 40);
    tank.castShadow = true;
    const liquid = addCyl(group, 0.34, 0.34, 0.08, glowMat(0x5de4f2, 1.4), 0, 0.59, 0, 40);
    liquid.receiveShadow = false;
    for (let i = 0; i < 3; i += 1) {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.395 - i * 0.01, 0.018, 8, 42), i === 1 ? mAccent : mBody);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.16 + i * 0.16;
      group.add(ring);
    }
    for (const x of [-0.49, 0.49]) {
      const pipe = addCyl(group, 0.045, 0.045, 0.42, mBody, x, 0.27, 0, 16);
      pipe.rotation.z = Math.PI / 2;
    }
    ledLamp(group, 0x5de4f2, 0.33, 0.62, 0.15, 0.02);
    height = 0.68;
  } else if (type === "platform") {
    plinth(0.82, 0.56);
    addRoundedBox(group, 0.42, 0.56, 0.42, mBody, 0, 0.33, 0, { radius: 0.045 });
    addRoundedBox(group, 0.48, 0.09, 0.48, mDark, 0, 0.065, 0, { radius: 0.035 });
    for (let i = 0; i < 4; i += 1) {
      addRoundedBox(group, 0.33, 0.075, 0.03, i === 1 ? mAccent : mDark, 0, 0.15 + i * 0.11, 0.22, { radius: 0.012 });
      ledLamp(group, i < 2 ? 0x4de0a2 : accent, -0.14, 0.15 + i * 0.11, 0.243, 0.015);
    }
    addCyl(group, 0.075, 0.1, 0.18, mAccent, 0, 0.7, 0, 20);
    addCyl(group, 0.16, 0.19, 0.06, mDark, 0, 0.81, 0, 24);
    height = 0.86;
  } else if (type === "firewall") {
    plinth(0.84, 0.44);
    addRoundedBox(group, 0.74, 0.58, 0.2, mAccent, 0, 0.35, 0, { radius: 0.035 });
    addRoundedBox(group, 0.66, 0.48, 0.21, mDark, 0, 0.35, 0.015, { radius: 0.025 });
    for (let i = 0; i < 4; i += 1) {
      addRoundedBox(group, 0.7, 0.035, 0.23, mBody, 0, 0.17 + i * 0.13, 0.02, { radius: 0.01 });
      ledLamp(group, i === 0 ? 0xe2a03f : accent, -0.27, 0.22 + i * 0.13, 0.145, 0.016);
    }
    height = 0.66;
  } else if (type === "rack") {
    plinth(0.76, 0.54);
    addRoundedBox(group, 0.58, 0.92, 0.48, mDark, 0, 0.5, 0, { radius: 0.035 });
    for (const x of [-0.27, 0.27]) addRoundedBox(group, 0.045, 0.84, 0.52, mBody, x, 0.5, 0, { radius: 0.015 });
    for (let i = 0; i < 5; i += 1) {
      addRoundedBox(group, 0.46, 0.1, 0.03, i === 2 ? mAccent : mBody, 0, 0.16 + i * 0.16, 0.24, { radius: 0.012 });
      for (let s = 0; s < 4; s += 1) addRoundedBox(group, 0.045, 0.028, 0.022, mDark, -0.13 + s * 0.085, 0.16 + i * 0.16, 0.26, { radius: 0.006 });
      ledLamp(group, i % 2 ? 0x4de0a2 : accent, 0.185, 0.19 + i * 0.16, 0.265, 0.016);
    }
    height = 0.98;
  } else if (type === "desktop") {
    plinth(0.84, 0.52);
    addRoundedBox(group, 0.44, 0.29, 0.035, mDark, -0.05, 0.3, -0.04, { radius: 0.02 }).rotation.x = -0.08;
    screenPanel(group, 0.37, 0.22, -0.05, 0.3, 0.0, screenSeed, { accent: "#8fd7ff" });
    addRoundedBox(group, 0.06, 0.12, 0.07, mDark, -0.05, 0.14, -0.05, { radius: 0.015 });
    addRoundedBox(group, 0.36, 0.028, 0.14, mBody, -0.05, 0.085, 0.16, { radius: 0.012 });
    addRoundedBox(group, 0.16, 0.45, 0.25, mDark, 0.36, 0.25, -0.02, { radius: 0.025 });
    ledLamp(group, 0x4de0a2, 0.36, 0.42, 0.11, 0.018);
    height = 0.54;
  } else if (type === "phone") {
    plinth(0.64, 0.48);
    addRoundedBox(group, 0.34, 0.075, 0.27, mDark, 0, 0.085, 0, { radius: 0.02 });
    addRoundedBox(group, 0.2, 0.045, 0.09, mAccent, 0, 0.145, -0.03, { radius: 0.015 });
    addCyl(group, 0.035, 0.045, 0.6, mDark, 0.22, 0.37, 0.02, 18);
    addRoundedBox(group, 0.13, 0.065, 0.23, mAccent, 0.22, 0.69, 0.02, { radius: 0.022 });
    ledLamp(group, 0x4de0a2, -0.1, 0.13, 0.145, 0.018);
    height = 0.74;
  } else if (type === "robot") {
    plinth(0.72, 0.56);
    addCyl(group, 0.2, 0.25, 0.14, mDark, 0, 0.11, 0, 28);
    const pillar = addCyl(group, 0.09, 0.11, 0.44, mAccent, -0.05, 0.39, 0, 22);
    pillar.castShadow = true;
    const upper = addRoundedBox(group, 0.44, 0.1, 0.13, mBody, 0.12, 0.62, 0, { radius: 0.035 });
    upper.rotation.z = -0.38;
    addCyl(group, 0.075, 0.075, 0.15, mDark, 0.34, 0.49, 0, 20);
    const gripperL = addRoundedBox(group, 0.055, 0.18, 0.07, mAccent, 0.37, 0.36, -0.075, { radius: 0.015 });
    const gripperR = addRoundedBox(group, 0.055, 0.18, 0.07, mAccent, 0.37, 0.36, 0.075, { radius: 0.015 });
    gripperL.rotation.x = 0.16;
    gripperR.rotation.x = -0.16;
    ledLamp(group, 0x4de0a2, -0.05, 0.62, 0.13, 0.02);
    height = 0.78;
  } else if (type === "analytics") {
    plinth(0.88, 0.55);
    addRoundedBox(group, 0.6, 0.49, 0.055, mDark, 0, 0.42, -0.09, { radius: 0.025 }).rotation.x = -0.1;
    screenPanel(group, 0.54, 0.39, 0, 0.42, -0.055, screenSeed, { accent: "#b59bff", tilt: -0.1 });
    for (let i = 0; i < 3; i += 1) {
      addRoundedBox(group, 0.11, 0.2 + i * 0.055, 0.03, mAccent, -0.2 + i * 0.2, 0.18 + i * 0.03, 0.12, { radius: 0.012 });
    }
    addRoundedBox(group, 0.36, 0.035, 0.16, mBody, 0, 0.08, 0.14, { radius: 0.012 });
    height = 0.7;
  } else {
    plinth(0.72, 0.5);
    addRoundedBox(group, 0.58, 0.72, 0.43, mBody, 0, 0.41, 0, { radius: 0.04 });
    for (let i = 0; i < 3; i += 1) {
      addRoundedBox(group, 0.47, 0.16, 0.04, mDark, 0, 0.2 + i * 0.21, 0.23, { radius: 0.015 });
      ledLamp(group, i === 0 ? 0x4de0a2 : accent, -0.17, 0.22 + i * 0.21, 0.255, 0.016);
    }
    addRoundedBox(group, 0.26, 0.08, 0.04, mAccent, 0, 0.79, 0.22, { radius: 0.015 });
    height = 0.86;
  }
  enableShadows(group);
  const hidden = group.children.filter((child) => child.material?.transparent && child.material.opacity === 0.001);
  for (const child of hidden) child.castShadow = false;
  return { group, height, type, planned, inherited };
}

function mGrey() {
  return mat(0x7c94ae, { roughness: 0.5, metalness: 0.45 });
}

export function buildGate(node, index) {
  const group = new THREE.Group();
  const accent = index === 0 ? 0x38c998 : index === 1 ? 0x4b9dff : 0xb499ff;
  const mDark = mat(0x102133, { roughness: 0.36, metalness: 0.62 });
  const mMetal = mat(0x6f94b8, { roughness: 0.3, metalness: 0.7 });
  const mAccent = glowMat(accent, 2.2);
  addRoundedBox(group, 0.86, 0.07, 0.34, mDark, 0, 0.035, 0, { radius: 0.03 });
  for (const x of [-0.34, 0.34]) {
    addRoundedBox(group, 0.095, 0.58, 0.11, mDark, x, 0.32, 0, { radius: 0.025 });
    addRoundedBox(group, 0.13, 0.1, 0.16, mMetal, x, 0.08, 0, { radius: 0.025 });
    addRoundedBox(group, 0.032, 0.38, 0.032, mAccent, x, 0.35, 0.072, { radius: 0.01 });
  }
  addRoundedBox(group, 0.87, 0.11, 0.14, mDark, 0, 0.65, 0, { radius: 0.035 });
  addRoundedBox(group, 0.58, 0.035, 0.055, mAccent, 0, 0.65, 0.085, { radius: 0.012 });
  addRoundedBox(group, 0.36, 0.045, 0.09, mAccent, 0, 0.085, 0.11, { radius: 0.015 });
  const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.17, 4), mAccent);
  arrow.rotation.x = Math.PI / 2;
  arrow.position.set(0, 0.37, 0);
  group.add(arrow);
  enableShadows(group);
  return group;
}

export function buildUnit(node, cardIndex) {
  const group = new THREE.Group();
  const color = unitColor(node, cardIndex);
  const mDark = mat(0x0d1d30, { roughness: 0.4, metalness: 0.58 });
  const mBody = mat(0xd9e8f8, { roughness: 0.36, metalness: 0.35 });
  const mColor = mat(color, { roughness: 0.34, metalness: 0.45, emissive: color, emissiveIntensity: 0.65 });
  addCyl(group, 0.43, 0.48, 0.085, mDark, 0, 0.06, 0, 36);
  addCyl(group, 0.35, 0.4, 0.045, mat(0x173250, { roughness: 0.42, metalness: 0.5 }), 0, 0.11, 0, 36);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.43, 0.026, 8, 44), glowMat(color, 2.3));
  ring.rotation.x = Math.PI / 2;
  ring.position.y = 0.105;
  group.add(ring);
  addRoundedBox(group, 0.28, 0.17, 0.22, mBody, 0, 0.21, 0, { radius: 0.035 });
  addRoundedBox(group, 0.33, 0.065, 0.27, mColor, 0, 0.32, 0, { radius: 0.022 });
  addRoundedBox(group, 0.07, 0.36, 0.07, mDark, -0.13, 0.45, -0.07, { radius: 0.02 });
  addRoundedBox(group, 0.07, 0.32, 0.07, mDark, 0.13, 0.43, -0.07, { radius: 0.02 });
  addRoundedBox(group, 0.33, 0.065, 0.025, mDark, 0, 0.6, -0.07, { radius: 0.015 });
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.25, 0.14), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).lerp(new THREE.Color(0xffffff), 0.35), toneMapped: false }));
  screen.position.set(0, 0.6, -0.054);
  group.add(screen);
  enableShadows(group);
  return group;
}

export function buildRoleStation(role) {
  const group = new THREE.Group();
  const active = role.active;
  const accent = active ? 0x43d6a0 : 0xf0b45c;
  const mDark = mat(0x0c1d30, { roughness: 0.38, metalness: 0.58 });
  const mMetal = mat(0x6f90b2, { roughness: 0.3, metalness: 0.68 });
  const mAccent = glowMat(accent, 2.2);
  addRoundedBox(group, 0.72, 0.12, 0.5, mDark, 0, 0.08, 0, { radius: 0.035 });
  addRoundedBox(group, 0.62, 0.09, 0.42, mat(0x173250, { roughness: 0.44, metalness: 0.45 }), 0, 0.17, 0, { radius: 0.025 });
  addRoundedBox(group, 0.18, 0.28, 0.22, mDark, 0, 0.33, -0.06, { radius: 0.04 });
  const bank = new THREE.Group();
  for (let i = 0; i < 3; i += 1) {
    const angle = (i - 1) * 0.28;
    const panel = new THREE.Group();
    panel.rotation.y = angle;
    panel.position.set((i - 1) * 0.22, 0.55, -0.11 - Math.abs(i - 1) * 0.035);
    addRoundedBox(panel, 0.215, 0.2, 0.035, mDark, 0, 0, 0, { radius: 0.02 });
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(0.18, 0.155), new THREE.MeshBasicMaterial({ color: active ? 0x8bf5d2 : 0x6a7f97, toneMapped: false }));
    glow.position.z = 0.019;
    panel.add(glow);
    bank.add(panel);
  }
  bank.rotation.x = -0.16;
  group.add(bank);
  addRoundedBox(group, 0.42, 0.035, 0.17, mMetal, 0, 0.28, 0.17, { radius: 0.012 });
  addRoundedBox(group, 0.24, 0.075, 0.08, mAccent, 0.25, 0.24, 0.13, { radius: 0.02 });
  addRoundedBox(group, 0.34, 0.4, 0.32, mDark, -0.18, 0.39, 0.16, { radius: 0.05 }).rotation.x = -0.08;
  addRoundedBox(group, 0.1, 0.28, 0.12, mAccent, -0.18, 0.54, 0.31, { radius: 0.025 });
  if (!active) {
    const lockRing = new THREE.Mesh(new THREE.TorusGeometry(0.23, 0.025, 8, 30), mAccent);
    lockRing.rotation.x = Math.PI / 2;
    lockRing.position.y = 0.19;
    group.add(lockRing);
  }
  enableShadows(group);
  return group;
}
