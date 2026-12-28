import * as THREE from "three";
import { machineType } from "./worldModel.js";

// Shared physical object builders for the 3D living cutaway.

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
  return new THREE.MeshStandardMaterial({ color, roughness: 0.58, metalness: 0.1, ...opts });
}

export function addBox(group, w, h, d, material, x, y, z) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
  mesh.position.set(x, y, z);
  group.add(mesh);
  return mesh;
}

export function addCyl(group, rTop, rBottom, h, material, x, y, z, segments = 16) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBottom, h, segments), material);
  mesh.position.set(x, y, z);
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

export function buildMachine(node) {
  const type = machineType(node);
  const planned = node.status === "planned";
  const inherited = node.status === "inherited";
  const live = node.status === "live";
  const body = inherited ? 0xb8a78f : live ? 0xe4edfa : 0xdbe8ff;
  const dark = inherited ? 0x6f6252 : live ? 0x314563 : 0x42628f;
  const accent = inherited ? 0xe2a03f : 0x0c66e4;
  const group = new THREE.Group();
  const opts = planned ? { wireframe: true, transparent: true, opacity: 0.6 } : {};
  const mBody = mat(body, opts);
  const mDark = mat(dark, opts);
  const mAccent = mat(accent, opts);
  const mPaper = mat(0xf7f2e7, opts);
  let height = 0.72;
  const addSheetStack = (x, y, z, count = 3) => {
    for (let i = 0; i < count; i += 1) {
      addBox(group, 0.34, 0.03, 0.26, i % 2 ? mPaper : mBody, x + i * 0.012, y + i * 0.034, z - i * 0.008);
    }
  };

  if (type === "spreadsheet") {
    addBox(group, 0.72, 0.06, 0.44, mDark, 0, 0.07, 0);
    addBox(group, 0.38, 0.24, 0.03, mDark, -0.12, 0.25, -0.08);
    addBox(group, 0.33, 0.19, 0.035, mat(0xd7efff, opts), -0.12, 0.25, -0.06);
    addSheetStack(0.25, 0.12, 0.02, 4);
    height = 0.48;
  } else if (type === "mail") {
    for (let i = 0; i < 3; i += 1) {
      addBox(group, 0.58, 0.07, 0.38, mBody, 0, 0.08 + i * 0.17, 0);
      addBox(group, 0.5, 0.05, 0.3, mPaper, 0.02, 0.13 + i * 0.17, 0.02);
    }
    addBox(group, 0.06, 0.52, 0.06, mDark, -0.3, 0.3, 0);
    addBox(group, 0.06, 0.52, 0.06, mDark, 0.3, 0.3, 0);
    height = 0.56;
  } else if (type === "erp") {
    addBox(group, 0.58, 0.78, 0.42, mBody, 0, 0.39, 0);
    for (let i = 0; i < 3; i += 1) addBox(group, 0.46, 0.16, 0.05, mDark, 0, 0.18 + i * 0.2, 0.22);
    addBox(group, 0.26, 0.14, 0.05, mAccent, 0, 0.68, 0.22);
    height = 0.8;
  } else if (type === "database") {
    addCyl(group, 0.3, 0.3, 0.7, mDark, 0, 0.35, 0, 20);
    for (let i = 0; i < 3; i += 1) {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.31, 0.022, 8, 24), mAccent);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.15 + i * 0.2;
      group.add(ring);
    }
    height = 0.72;
  } else if (type === "paper") {
    addBox(group, 0.56, 0.06, 0.42, mDark, 0, 0.05, 0);
    addSheetStack(0, 0.1, 0, 4);
    addBox(group, 0.3, 0.05, 0.06, mAccent, 0, 0.23, -0.18);
    height = 0.34;
  } else if (type === "conduit") {
    const t1 = addCyl(group, 0.09, 0.09, 0.72, mAccent, 0, 0.28, 0, 12);
    t1.rotation.z = Math.PI / 2;
    const t2 = addCyl(group, 0.07, 0.07, 0.72, mDark, 0, 0.14, 0.1, 12);
    t2.rotation.z = Math.PI / 2;
    addBox(group, 0.24, 0.4, 0.24, mBody, 0, 0.25, 0);
    height = 0.5;
  } else if (type === "registry") {
    addBox(group, 0.44, 0.42, 0.32, mBody, 0, 0.25, 0);
    addBox(group, 0.34, 0.1, 0.36, mAccent, 0, 0.47, 0);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.26, 0.025, 8, 24), mDark);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.12;
    group.add(ring);
    height = 0.56;
  } else if (type === "reservoir") {
    addCyl(group, 0.42, 0.44, 0.42, mDark, 0, 0.22, 0, 24);
    addCyl(group, 0.39, 0.39, 0.05, mat(0x8fd6ff, opts), 0, 0.45, 0, 24);
    height = 0.5;
  } else if (type === "platform") {
    addBox(group, 0.72, 0.08, 0.48, mDark, 0, 0.06, 0);
    addCyl(group, 0.24, 0.3, 0.26, mBody, 0, 0.24, 0, 20);
    addCyl(group, 0.12, 0.16, 0.22, mAccent, 0, 0.48, 0, 20);
    height = 0.64;
  } else if (type === "firewall") {
    addBox(group, 0.72, 0.48, 0.18, mAccent, 0, 0.28, 0);
    for (let i = 0; i < 3; i += 1) addBox(group, 0.74, 0.03, 0.2, mDark, 0, 0.16 + i * 0.13, 0);
    height = 0.54;
  } else if (type === "rack") {
    addBox(group, 0.56, 0.86, 0.44, mDark, 0, 0.43, 0);
    for (let i = 0; i < 4; i += 1) {
      addBox(group, 0.46, 0.1, 0.04, mBody, 0, 0.18 + i * 0.18, 0.23);
      addBox(group, 0.05, 0.03, 0.05, mAccent, -0.15, 0.18 + i * 0.18, 0.26);
    }
    height = 0.88;
  } else if (type === "desktop") {
    addBox(group, 0.68, 0.06, 0.4, mDark, 0, 0.07, 0);
    addBox(group, 0.38, 0.26, 0.04, mDark, 0, 0.28, -0.04);
    addBox(group, 0.33, 0.21, 0.045, mat(0xd7efff, opts), 0, 0.28, -0.02);
    addBox(group, 0.32, 0.03, 0.12, mBody, 0, 0.1, 0.16);
    height = 0.46;
  } else if (type === "phone") {
    addBox(group, 0.34, 0.08, 0.28, mDark, 0, 0.06, 0);
    addBox(group, 0.24, 0.06, 0.1, mAccent, 0, 0.16, -0.03);
    addBox(group, 0.08, 0.5, 0.08, mAccent, 0.22, 0.29, 0.02);
    addBox(group, 0.14, 0.07, 0.24, mDark, 0.22, 0.56, 0.02);
    height = 0.62;
  } else if (type === "robot") {
    addBox(group, 0.52, 0.16, 0.42, mDark, 0, 0.1, 0);
    addBox(group, 0.12, 0.42, 0.12, mAccent, -0.12, 0.36, 0);
    const arm = addBox(group, 0.38, 0.1, 0.12, mAccent, 0.04, 0.58, 0);
    arm.rotation.z = -0.35;
    addBox(group, 0.12, 0.2, 0.12, mDark, 0.24, 0.46, 0);
    height = 0.7;
  } else if (type === "analytics") {
    addBox(group, 0.72, 0.08, 0.44, mDark, 0, 0.06, 0);
    addBox(group, 0.64, 0.44, 0.06, mBody, 0, 0.34, -0.1);
    for (let i = 0; i < 3; i += 1) addBox(group, 0.11, 0.14 + i * 0.09, 0.04, mAccent, -0.2 + i * 0.2, 0.18 + i * 0.045, 0.02);
    height = 0.6;
  } else {
    addBox(group, 0.52, 0.68, 0.4, mBody, 0, 0.34, 0);
    addBox(group, 0.42, 0.16, 0.05, mDark, 0, 0.2, 0.21);
    addBox(group, 0.42, 0.16, 0.05, mDark, 0, 0.44, 0.21);
    addBox(group, 0.2, 0.08, 0.05, mAccent, 0, 0.62, 0.21);
    height = 0.7;
  }
  return { group, height, type, planned, inherited };
}

export function buildGate(node, index) {
  const group = new THREE.Group();
  const mDark = mat(0x44546f, { roughness: 0.5 });
  const mAccent = mat(index === 0 ? 0x1f845a : index === 1 ? 0x0c66e4 : 0x6e5dc6);
  addBox(group, 0.08, 0.52, 0.08, mDark, -0.34, 0.26, 0);
  addBox(group, 0.08, 0.52, 0.08, mDark, 0.34, 0.26, 0);
  addBox(group, 0.8, 0.1, 0.12, mAccent, 0, 0.56, 0);
  addBox(group, 0.5, 0.04, 0.16, mAccent, 0, 0.07, 0.06);
  return group;
}

export function buildUnit(node, cardIndex) {
  const group = new THREE.Group();
  const color = unitColor(node, cardIndex);
  addCyl(group, 0.42, 0.46, 0.09, mat(color, { roughness: 0.45, metalness: 0.2, emissive: color, emissiveIntensity: 0.14 }), 0, 0.06, 0, 24);
  addBox(group, 0.22, 0.24, 0.22, mat(0xffffff, { roughness: 0.4 }), 0, 0.23, 0);
  const tile = new THREE.Mesh(
    new THREE.BoxGeometry(0.26, 0.08, 0.26),
    mat(color, { emissive: color, emissiveIntensity: 0.3 }),
  );
  tile.position.y = 0.38;
  group.add(tile);
  return group;
}

export function buildRoleStation(role) {
  const group = new THREE.Group();
  const active = role.active;
  const accent = active ? 0x36b37e : 0xe2a03f;
  addBox(group, 0.62, 0.16, 0.44, mat(0xe2eaf4), 0, 0.1, 0);
  const panel = addBox(group, 0.66, 0.44, 0.06, mat(0x243b5a), 0, 0.42, -0.12);
  panel.rotation.x = -0.16;
  addBox(group, 0.5, 0.3, 0.025, mat(active ? 0xd8f5e8 : 0x3b4b61), 0, 0.42, -0.08).rotation.x = -0.16;
  addCyl(group, 0.055, 0.055, 0.1, mat(accent, { emissive: accent, emissiveIntensity: 0.45 }), 0.25, 0.21, 0.12, 12);
  if (!active) {
    const lockRing = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.025, 8, 24), mat(0xe2a03f));
    lockRing.rotation.x = Math.PI / 2;
    lockRing.position.y = 0.19;
    group.add(lockRing);
  }
  return group;
}
