/* eslint-disable react/prop-types */
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import DeviceGlyph from "./DeviceGlyph.jsx";

function roundedRect(ctx, x, y, width, height, radius) {
  const r = Math.min(radius, width / 2, height / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + width, y, x + width, y + height, r);
  ctx.arcTo(x + width, y + height, x, y + height, r);
  ctx.arcTo(x, y + height, x, y, r);
  ctx.arcTo(x, y, x + width, y, r);
  ctx.closePath();
}

function wrapText(ctx, text, maxWidth, maxLines = 2) {
  const words = String(text || "").split(/\s+/);
  const lines = [];
  let current = "";
  for (const word of words) {
    const trial = current ? `${current} ${word}` : word;
    if (ctx.measureText(trial).width <= maxWidth || !current) {
      current = trial;
    } else {
      lines.push(current);
      current = word;
      if (lines.length >= maxLines - 1) break;
    }
  }
  if (current && lines.length < maxLines) lines.push(current);
  return lines;
}

function makeLabelTexture(text, accent = "#57c2ff") {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 128;
  const ctx = canvas.getContext("2d");
  const gradient = ctx.createLinearGradient(0, 0, 512, 0);
  gradient.addColorStop(0, "#0c223a");
  gradient.addColorStop(1, "#163b60");
  ctx.fillStyle = gradient;
  roundedRect(ctx, 0, 0, 512, 128, 20);
  ctx.fill();
  ctx.strokeStyle = accent;
  ctx.lineWidth = 3;
  roundedRect(ctx, 4, 4, 504, 120, 18);
  ctx.stroke();
  ctx.fillStyle = "#9fd4ff";
  ctx.font = "700 22px Inter, system-ui, sans-serif";
  ctx.fillText("QUENTIS ESTATE", 28, 38);
  ctx.fillStyle = "#ffffff";
  ctx.font = "700 34px Inter, system-ui, sans-serif";
  const lines = wrapText(ctx, text, 456, 2);
  lines.forEach((line, index) => ctx.fillText(line, 28, 80 + index * 34));
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

function makeScreenTexture(item, powered) {
  const canvas = document.createElement("canvas");
  canvas.width = 640;
  canvas.height = 400;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#07182b";
  ctx.fillRect(0, 0, 640, 400);
  if (powered) {
    const gradient = ctx.createLinearGradient(0, 0, 640, 400);
    gradient.addColorStop(0, "#0c3e78");
    gradient.addColorStop(0.55, "#1169b8");
    gradient.addColorStop(1, "#0b2a4c");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 640, 400);
    ctx.fillStyle = "rgba(255,255,255,0.09)";
    for (let y = 0; y < 400; y += 34) ctx.fillRect(0, y, 640, 16);
  } else {
    ctx.fillStyle = "#0a1624";
    ctx.fillRect(0, 0, 640, 400);
  }
  ctx.fillStyle = powered ? "#d9efff" : "#6e8198";
  ctx.font = "700 22px Inter, system-ui, sans-serif";
  ctx.fillText(powered ? "SYSTEM STATUS · ONLINE" : "SYSTEM STATUS · POWER OFF", 32, 46);
  ctx.fillStyle = "#ffffff";
  ctx.font = "800 44px Inter, system-ui, sans-serif";
  const nameLines = wrapText(ctx, item?.name || "System", 570, 2);
  nameLines.forEach((line, index) => ctx.fillText(line, 32, 108 + index * 50));
  ctx.font = "600 25px Inter, system-ui, sans-serif";
  ctx.fillStyle = powered ? "#a9e8cf" : "#96a5b8";
  ctx.fillText(`${(item?.modelLabel || "Device").toUpperCase()} · ${(item?.statusLabel || "READY").toUpperCase()}`, 32, 236);
  ctx.fillStyle = powered ? "#8cc8ff" : "#64758a";
  ctx.font = "500 22px Inter, system-ui, sans-serif";
  ctx.fillText(item?.eyebrow || (powered ? "Connected and reporting" : "No power"), 32, 280);
  if (powered) {
    ctx.fillStyle = "rgba(126,226,184,0.92)";
    roundedRect(ctx, 32, 314, 294, 48, 24);
    ctx.fill();
    ctx.fillStyle = "#073a2a";
    ctx.font = "800 20px Inter, system-ui, sans-serif";
    ctx.fillText("●  TELEMETRY HEALTHY", 56, 346);
  } else {
    ctx.strokeStyle = "#52657c";
    ctx.lineWidth = 3;
    roundedRect(ctx, 32, 314, 252, 48, 24);
    ctx.stroke();
    ctx.fillStyle = "#8c9db2";
    ctx.font = "700 20px Inter, system-ui, sans-serif";
    ctx.fillText("STANDBY · NO TELEMETRY", 56, 346);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

function disposeObject(root) {
  if (!root) return;
  root.traverse((node) => {
    if (node.geometry) node.geometry.dispose();
    const materials = Array.isArray(node.material) ? node.material : (node.material ? [node.material] : []);
    for (const material of materials) {
      for (const key of ["map", "emissiveMap", "alphaMap"]) {
        if (material[key] && typeof material[key].dispose === "function") material[key].dispose();
      }
      material.dispose();
    }
  });
}

function addMesh(parent, geometry, material, position = [0, 0, 0], rotation = [0, 0, 0]) {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(...position);
  mesh.rotation.set(...rotation);
  parent.add(mesh);
  return mesh;
}

function makeMaterial(color, { metalness = 0.45, roughness = 0.42, emissive = 0x000000, emissiveIntensity = 0, transparent = false, opacity = 1 } = {}) {
  return new THREE.MeshStandardMaterial({
    color,
    metalness,
    roughness,
    emissive,
    emissiveIntensity,
    transparent,
    opacity,
  });
}

function buildDevice(item, powered, scene, state) {
  const group = new THREE.Group();
  const model = item?.model || "app";
  const screenTexture = makeScreenTexture(item, powered);
  const screenMaterial = new THREE.MeshBasicMaterial({ map: screenTexture, toneMapped: false });
  const dim = (material, lightColor = 0x3b6b98) => {
    material.emissive.setHex(powered ? lightColor : 0x000000);
    material.emissiveIntensity = powered ? 2.4 : 0;
    return material;
  };
  const ledMaterial = (index, warm = false) => {
    const color = warm ? 0xffb454 : 0x4bce97;
    return dim(makeMaterial(0x10202e, { metalness: 0.2, roughness: 0.5, emissive: color }), color);
  };
  const addLed = (x, y, z, index = 0, warm = false) => {
    const led = addMesh(group, new THREE.BoxGeometry(0.075, 0.075, 0.04), ledMaterial(index, warm), [x, y, z]);
    led.userData.blink = { offset: index * 0.8, base: led.material.emissiveIntensity };
    state.leds.push(led);
    return led;
  };
  const addLabel = (text, width, height, position, rotation = [0, 0, 0]) => {
    const texture = makeLabelTexture(text);
    const material = new THREE.MeshBasicMaterial({ map: texture, transparent: true, toneMapped: false });
    const plane = addMesh(group, new THREE.PlaneGeometry(width, height), material, position, rotation);
    state.labels.push(plane);
    return plane;
  };
  const addStatusScreen = (width, height, position, rotation = [0, 0, 0]) => {
    const bezel = addMesh(group, new THREE.BoxGeometry(width + 0.12, height + 0.12, 0.08), makeMaterial(0x162a42, { metalness: 0.65, roughness: 0.3 }), position, rotation);
    const screen = addMesh(group, new THREE.PlaneGeometry(width, height), screenMaterial, [position[0], position[1], position[2] + 0.045], rotation);
    state.screens.push(screen);
    return { bezel, screen };
  };

  if (model === "desktop") {
    const desk = addMesh(group, new THREE.BoxGeometry(3.35, 0.12, 1.95), makeMaterial(0x172a40, { metalness: 0.35, roughness: 0.65 }), [0, 0.34, 0.12]);
    desk.receiveShadow = true;
    // Monitor
    addMesh(group, new THREE.BoxGeometry(1.95, 1.25, 0.13), makeMaterial(0x1c2e45, { metalness: 0.7, roughness: 0.28 }), [-0.38, 1.55, 0.02]);
    addMesh(group, new THREE.PlaneGeometry(1.78, 1.08), screenMaterial, [-0.38, 1.55, 0.095]);
    state.screens.push(group.children[group.children.length - 1]);
    addMesh(group, new THREE.BoxGeometry(0.16, 0.48, 0.14), makeMaterial(0x334963, { metalness: 0.6, roughness: 0.35 }), [-0.38, 0.81, 0.0]);
    addMesh(group, new THREE.BoxGeometry(0.72, 0.07, 0.48), makeMaterial(0x273b54, { metalness: 0.55, roughness: 0.4 }), [-0.38, 0.54, 0.03]);
    // Tower
    addMesh(group, new THREE.BoxGeometry(0.64, 1.65, 1.05), makeMaterial(0x182a40, { metalness: 0.72, roughness: 0.28 }), [1.2, 1.03, 0.04]);
    addMesh(group, new THREE.PlaneGeometry(0.46, 0.86), makeMaterial(0x0e1d30, { metalness: 0.35, roughness: 0.55 }), [1.2, 1.12, 0.57]);
    for (let i = 0; i < 4; i += 1) {
      addMesh(group, new THREE.BoxGeometry(0.36, 0.055, 0.03), makeMaterial(0x2e4765, { metalness: 0.4, roughness: 0.4 }), [1.2, 0.86 + i * 0.16, 0.585]);
    }
    addMesh(group, new THREE.CylinderGeometry(0.095, 0.095, 0.05, 24), makeMaterial(0x2f8fff, { metalness: 0.4, roughness: 0.3, emissive: 0x2f8fff }), [1.2, 0.55, 0.59], [Math.PI / 2, 0, 0]);
    addLed(1.2, 1.55, 0.59, 0, true);
    addLabel(item.name, 0.92, 0.23, [1.2, 1.42, 0.595]);
    // Keyboard and mouse
    addMesh(group, new THREE.BoxGeometry(1.3, 0.06, 0.44), makeMaterial(0x1c3048, { metalness: 0.35, roughness: 0.55 }), [-0.38, 0.43, 1.05]);
    addMesh(group, new THREE.SphereGeometry(0.11, 16, 12), makeMaterial(0x233a56, { metalness: 0.2, roughness: 0.5 }), [0.56, 0.45, 1.08]);
    // Screen glow
    if (powered) {
      const glow = new THREE.PointLight(0x5db9ff, 16, 7, 2);
      glow.position.set(-0.38, 1.55, 0.65);
      group.add(glow);
      state.lights.push(glow);
    }
  } else if (model === "cloud") {
    addMesh(group, new THREE.CylinderGeometry(1.9, 2.05, 0.13, 48), makeMaterial(0x172c45, { metalness: 0.45, roughness: 0.55 }), [0, 0.07, 0]);
    const nodes = [-1.15, 0, 1.15];
    nodes.forEach((x, index) => {
      addMesh(group, new THREE.BoxGeometry(0.72, 1.2, 0.78), makeMaterial(0x172a41, { metalness: 0.65, roughness: 0.3 }), [x, 0.78, 0]);
      addMesh(group, new THREE.PlaneGeometry(0.58, 0.82), makeMaterial(0x0b1a2c, { metalness: 0.25, roughness: 0.5 }), [x, 0.8, 0.4]);
      for (let j = 0; j < 3; j += 1) addLed(x - 0.18 + j * 0.18, 1.16 - j * 0.16, 0.415, index + j);
      if (powered) {
        const beam = addMesh(
          group,
          new THREE.CylinderGeometry(0.028, 0.028, 1.2, 8),
          makeMaterial(0x58c2ff, { metalness: 0.1, roughness: 0.3, emissive: 0x58c2ff, transparent: true, opacity: 0.65 }),
          [x, 1.95, 0],
        );
        beam.userData.blink = { offset: index * 0.6, beam: true };
        state.beams.push(beam);
      }
    });
    const cloud = new THREE.Group();
    const cloudMat = makeMaterial(powered ? 0xd9efff : 0x526984, {
      metalness: 0.05, roughness: 0.5, emissive: powered ? 0x4aa9ff : 0x000000,
      emissiveIntensity: powered ? 0.75 : 0, transparent: true, opacity: powered ? 0.92 : 0.5,
    });
    [[0, 2.78, 0, 0.72], [-0.78, 2.62, 0.02, 0.54], [0.8, 2.66, -0.02, 0.6], [-0.35, 3.08, 0.02, 0.46], [0.36, 3.04, 0, 0.42]].forEach(([x, y, z, r]) => {
      addMesh(cloud, new THREE.SphereGeometry(r, 24, 18), cloudMat, [x, y, z]);
    });
    group.add(cloud);
    state.pulse.push(cloud);
    addStatusScreen(0.86, 0.54, [0, 1.86, 0.5]);
    addLabel(item.name, 0.9, 0.22, [0, 0.27, 0.96]);
  } else if (model === "database") {
    addMesh(group, new THREE.CylinderGeometry(1.55, 1.7, 0.12, 48), makeMaterial(0x172c45, { metalness: 0.45, roughness: 0.55 }), [0, 0.06, 0]);
    [0.62, 1.32, 2.02].forEach((y, index) => {
      addMesh(group, new THREE.CylinderGeometry(0.82, 0.86, 0.58, 36), makeMaterial(index === 0 ? 0x1b5d84 : 0x1d6c99, { metalness: 0.45, roughness: 0.36 }), [0, y, 0]);
      addMesh(group, new THREE.TorusGeometry(0.86, 0.035, 10, 42), dim(makeMaterial(0x1b334d, { metalness: 0.5, roughness: 0.35, emissive: 0x4dc3ee }), 0x4dc3ee), [0, y + 0.29, 0], [Math.PI / 2, 0, 0]);
      addLed(-0.48, y + 0.07, 0.82, index);
      addLed(0.48, y + 0.07, 0.82, index + 1, true);
    });
    addStatusScreen(0.82, 0.5, [-0.92, 1.72, 0.62], [0, 0.42, 0]);
    addLabel(item.name, 1.1, 0.26, [0, 0.38, 0.9], [-0.15, 0, 0]);
  } else if (model === "network") {
    addMesh(group, new THREE.BoxGeometry(2.4, 0.16, 1.25), makeMaterial(0x172b42, { metalness: 0.45, roughness: 0.55 }), [0, 0.2, 0]);
    addMesh(group, new THREE.BoxGeometry(2.15, 0.42, 1.05), makeMaterial(0x1e344d, { metalness: 0.65, roughness: 0.28 }), [0, 0.52, 0]);
    [-0.62, 0.62].forEach((x, index) => {
      addMesh(group, new THREE.CylinderGeometry(0.035, 0.035, 1.2, 12), makeMaterial(0x4c6585, { metalness: 0.6, roughness: 0.3 }), [x, 1.3, 0], [0, 0, index ? -0.18 : 0.18]);
      addMesh(group, new THREE.SphereGeometry(0.07, 16, 12), ledMaterial(index), [x + (index ? -0.1 : 0.1), 1.91, 0]);
    });
    for (let i = 0; i < 5; i += 1) addLed(-0.62 + i * 0.31, 0.5, 0.54, i, i === 3);
    addStatusScreen(0.8, 0.47, [0, 1.05, 0.38], [-0.3, 0, 0]);
    addLabel(item.name, 1.1, 0.24, [0, 0.16, 0.63]);
    if (powered) {
      for (let i = 0; i < 3; i += 1) {
        const ring = addMesh(
          group,
          new THREE.TorusGeometry(0.8 + i * 0.34, 0.014, 8, 48, Math.PI * 1.3),
          makeMaterial(0x57c2ff, { metalness: 0.1, roughness: 0.3, emissive: 0x57c2ff, transparent: true, opacity: 0.55 - i * 0.12 }),
          [0, 0.62, 0],
          [Math.PI / 2, 0, i * 0.8],
        );
        ring.userData.blink = { offset: i * 0.7, beam: true };
        state.beams.push(ring);
      }
    }
  } else if (model === "ai") {
    addMesh(group, new THREE.BoxGeometry(2.25, 0.16, 2.25), makeMaterial(0x162a41, { metalness: 0.45, roughness: 0.55 }), [0, 0.23, 0]);
    addMesh(group, new THREE.BoxGeometry(1.52, 0.26, 1.52), makeMaterial(0x223a58, { metalness: 0.55, roughness: 0.3 }), [0, 0.48, 0]);
    addMesh(group, new THREE.BoxGeometry(1.16, 0.1, 1.16), makeMaterial(0x0b1b2f, { metalness: 0.3, roughness: 0.45 }), [0, 0.64, 0]);
    const coreMaterial = dim(makeMaterial(0x4d36bd, { metalness: 0.4, roughness: 0.25, emissive: 0x8f7cff }), 0x8f7cff);
    const core = addMesh(group, new THREE.SphereGeometry(0.35, 30, 22), coreMaterial, [0, 1.14, 0]);
    state.pulse.push(core);
    if (powered) {
      const halo = new THREE.PointLight(0x8f7cff, 22, 7, 2);
      halo.position.set(0, 1.25, 0.6);
      group.add(halo);
      state.lights.push(halo);
      const orbit = addMesh(group, new THREE.TorusGeometry(0.55, 0.018, 8, 72), makeMaterial(0xaa9cff, { metalness: 0.1, roughness: 0.3, emissive: 0xaa9cff, transparent: true, opacity: 0.85 }), [0, 1.14, 0], [0.9, 0.25, 0]);
      state.spinners.push(orbit);
      const orbit2 = addMesh(group, new THREE.TorusGeometry(0.72, 0.013, 8, 72), makeMaterial(0x57c2ff, { metalness: 0.1, roughness: 0.3, emissive: 0x57c2ff, transparent: true, opacity: 0.55 }), [0, 1.14, 0], [-0.7, 0.5, 0.3]);
      state.spinners.push(orbit2);
    }
    for (let i = 0; i < 7; i += 1) {
      const offset = -0.68 + i * 0.226;
      addMesh(group, new THREE.BoxGeometry(0.07, 0.1, 0.35), ledMaterial(i, i % 2 === 0).clone(), [offset, 0.65, 0.72]);
      addMesh(group, new THREE.BoxGeometry(0.07, 0.1, 0.35), ledMaterial(i + 1, i % 2 !== 0).clone(), [offset, 0.65, -0.72]);
    }
    addStatusScreen(0.9, 0.55, [0, 0.95, 0.94], [-0.15, 0, 0]);
    addLabel(item.name, 1.15, 0.25, [0, 0.16, 0.94]);
  } else if (model === "rack") {
    addMesh(group, new THREE.BoxGeometry(2.15, 0.15, 1.55), makeMaterial(0x172c45, { metalness: 0.45, roughness: 0.55 }), [0, 0.1, 0]);
    addMesh(group, new THREE.BoxGeometry(1.66, 2.58, 1.24), makeMaterial(0x1a2c44, { metalness: 0.72, roughness: 0.28 }), [0, 1.42, 0]);
    addMesh(group, new THREE.PlaneGeometry(1.34, 2.1), makeMaterial(0x0a192b, { metalness: 0.35, roughness: 0.5 }), [0, 1.42, 0.626]);
    for (let i = 0; i < 5; i += 1) {
      const y = 0.62 + i * 0.42;
      addMesh(group, new THREE.BoxGeometry(1.12, 0.31, 0.07), makeMaterial(i === 2 ? 0x274665 : 0x1a314d, { metalness: 0.45, roughness: 0.35 }), [0, y, 0.665]);
      addMesh(group, new THREE.BoxGeometry(0.54, 0.07, 0.03), makeMaterial(0x47698f, { metalness: 0.2, roughness: 0.5 }), [-0.23, y, 0.705]);
      addLed(0.26, y, 0.705, i);
      addLed(0.43, y, 0.705, i + 1, i === 1);
    }
    addMesh(group, new THREE.BoxGeometry(1.84, 0.08, 1.38), makeMaterial(0x506b8a, { metalness: 0.55, roughness: 0.4 }), [0, 0.03, 0]);
    addLabel(item.name, 1.2, 0.27, [0, 2.57, 0.63]);
    addStatusScreen(0.92, 0.56, [0.94, 1.78, 0.35], [0, 0.54, 0]);
    if (powered) {
      const glow = new THREE.PointLight(0x43b7ff, 18, 7, 2);
      glow.position.set(0, 1.5, 1.2);
      group.add(glow);
      state.lights.push(glow);
    }
  } else {
    // Application console / kiosk screen (used for ERP, MES, BI and other apps).
    addMesh(group, new THREE.BoxGeometry(2.8, 0.14, 1.9), makeMaterial(0x172b42, { metalness: 0.45, roughness: 0.55 }), [0, 0.14, 0]);
    addMesh(group, new THREE.CylinderGeometry(0.22, 0.34, 0.62, 24), makeMaterial(0x2a405b, { metalness: 0.55, roughness: 0.35 }), [0, 0.54, 0]);
    addMesh(group, new THREE.BoxGeometry(2.3, 1.42, 0.16), makeMaterial(0x1c2e45, { metalness: 0.72, roughness: 0.28 }), [0, 1.63, 0]);
    addMesh(group, new THREE.PlaneGeometry(2.08, 1.2), screenMaterial, [0, 1.63, 0.095]);
    state.screens.push(group.children[group.children.length - 1]);
    addMesh(group, new THREE.BoxGeometry(0.36, 0.58, 0.12), makeMaterial(0x2a405b, { metalness: 0.55, roughness: 0.35 }), [0, 0.97, 0]);
    addMesh(group, new THREE.BoxGeometry(1.45, 0.08, 0.4), makeMaterial(0x1c3048, { metalness: 0.35, roughness: 0.55 }), [0, 0.26, 0.88]);
    addLabel(item.name, 1.12, 0.25, [0, 2.54, 0.02], [0, 0, 0]);
    addLed(-1.06, 2.26, 0.11, 0, true);
    addLed(-0.88, 2.26, 0.11, 1);
    if (powered) {
      const glow = new THREE.PointLight(0x5dbaff, 18, 7, 2);
      glow.position.set(0, 1.63, 0.8);
      group.add(glow);
      state.lights.push(glow);
    }
  }

  if (!powered) {
    // Keep a faint stand-by rim light so a powered-down device is still legible in the scene.
    const rim = new THREE.PointLight(0x4d6f96, 5, 8, 2);
    rim.position.set(-1.7, 2.1, 2.4);
    group.add(rim);
  }
  group.position.y = 0.05;
  scene.add(group);
  return { group, screenTexture };
}

export default function DeviceStage3D({ item, powered = true, onTogglePower }) {
  const containerRef = useRef(null);
  const toggleRef = useRef(onTogglePower);
  const [failed, setFailed] = useState(false);
  toggleRef.current = onTogglePower;

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !item) return undefined;
    setFailed(false);
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "high-performance" });
    } catch {
      setFailed(true);
      return undefined;
    }
    if (!renderer || !renderer.getContext()) {
      setFailed(true);
      return undefined;
    }
    const reducedMotion = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x081b2f, 0.032);
    const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 100);
    camera.position.set(4.9, 3.45, 6.25);
    camera.lookAt(0, 1.25, 0);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
    const canvas = renderer.domElement;
    canvas.setAttribute("aria-label", `${item.name} interactive 3D preview. Drag to rotate; click to turn power ${powered ? "off" : "on"}.`);
    canvas.setAttribute("role", "img");
    container.appendChild(canvas);

    const hemi = new THREE.HemisphereLight(0xc7e7ff, 0x091b2d, 1.05);
    scene.add(hemi);
    const key = new THREE.DirectionalLight(0xffffff, 2.2);
    key.position.set(4.5, 7, 5.5);
    scene.add(key);
    const rimLight = new THREE.PointLight(powered ? 0x3d9bff : 0x3a5677, powered ? 34 : 8, 16, 2);
    rimLight.position.set(-2.8, 2.9, 1.7);
    scene.add(rimLight);
    const frontLight = new THREE.PointLight(powered ? 0x58c7ff : 0x35516f, powered ? 16 : 4, 11, 2);
    frontLight.position.set(2.6, 1.5, 3.4);
    scene.add(frontLight);

    const floor = addMesh(scene, new THREE.CylinderGeometry(3.0, 3.2, 0.12, 56), makeMaterial(0x17324f, { metalness: 0.45, roughness: 0.6 }), [0, -0.06, 0]);
    floor.receiveShadow = true;
    const grid = new THREE.GridHelper(8, 16, 0x3a77b0, 0x1b4167);
    grid.position.y = 0.012;
    if (grid.material) {
      grid.material.transparent = true;
      grid.material.opacity = 0.28;
    }
    scene.add(grid);
    const ring = addMesh(
      scene,
      new THREE.TorusGeometry(2.25, 0.018, 8, 64),
      makeMaterial(powered ? 0x3fbcff : 0x35506d, {
        metalness: 0.1, roughness: 0.35, emissive: powered ? 0x3fbcff : 0x000000,
        emissiveIntensity: powered ? 1.2 : 0, transparent: true, opacity: powered ? 0.65 : 0.25,
      }),
      [0, 0.03, 0],
      [Math.PI / 2, 0, 0],
    );
    ring.userData.blink = { beam: true };

    const state = { leds: [], beams: [ring], pulse: [], spinners: [], screens: [], labels: [], lights: [] };
    const { group: device, screenTexture } = buildDevice(item, powered, scene, state);

    let alive = true;
    let raf = 0;
    let dragging = false;
    let moved = 0;
    let lastX = 0;
    let lastY = 0;
    let downX = 0;
    let downY = 0;
    let yaw = 0;
    let pitch = 0;
    const clock = new THREE.Clock();

    const resize = () => {
      const width = Math.max(container.clientWidth, 1);
      const height = Math.max(container.clientHeight, 1);
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.render(scene, camera);
    };

    const renderScene = (t = 0) => {
      if (reducedMotion) {
        device.rotation.y = yaw;
        device.rotation.x = pitch;
      } else {
        device.rotation.y = yaw + Math.sin(t * 0.3) * 0.2;
        device.rotation.x = pitch + Math.sin(t * 0.2) * 0.025;
      }
      if (powered && !reducedMotion) {
        for (const led of state.leds) {
          const blink = 0.5 + 0.5 * Math.sin(t * 3.2 + (led.userData.blink?.offset || 0));
          led.material.emissiveIntensity = 1.0 + blink * 2.2;
        }
        for (const beam of state.beams) {
          const pulse = 0.5 + 0.5 * Math.sin(t * 2.2 + (beam.userData.blink?.offset || 0));
          if (beam.material) beam.material.opacity = Math.max(0.18, (beam.material.userData.baseOpacity ?? beam.material.opacity) * (0.65 + pulse * 0.35));
        }
        for (const spinner of state.spinners) {
          spinner.rotation.z = t * 0.55;
          spinner.rotation.y = t * 0.42;
        }
        for (const itemToPulse of state.pulse) {
          const scale = 1 + Math.sin(t * 1.9) * 0.035;
          itemToPulse.scale.setScalar(scale);
        }
      }
      renderer.render(scene, camera);
    };

    const animate = () => {
      if (!alive) return;
      renderScene(clock.getElapsedTime());
      raf = requestAnimationFrame(animate);
    };

    const onPointerDown = (event) => {
      dragging = true;
      moved = 0;
      downX = event.clientX;
      downY = event.clientY;
      lastX = event.clientX;
      lastY = event.clientY;
      try { canvas.setPointerCapture(event.pointerId); } catch { /* optional */ }
    };
    const onPointerMove = (event) => {
      if (!dragging) return;
      const dx = event.clientX - lastX;
      const dy = event.clientY - lastY;
      moved += Math.abs(dx) + Math.abs(dy);
      yaw += dx * 0.009;
      pitch = Math.max(-0.22, Math.min(0.22, pitch + dy * 0.004));
      lastX = event.clientX;
      lastY = event.clientY;
      if (reducedMotion) renderScene(0);
    };
    const onPointerUp = (event) => {
      if (!dragging) return;
      dragging = false;
      try { canvas.releasePointerCapture(event.pointerId); } catch { /* optional */ }
      if (moved < 6 && Math.abs(event.clientX - downX) < 6 && Math.abs(event.clientY - downY) < 6) {
        toggleRef.current?.();
      }
    };
    canvas.addEventListener("pointerdown", onPointerDown);
    canvas.addEventListener("pointermove", onPointerMove);
    canvas.addEventListener("pointerup", onPointerUp);
    canvas.addEventListener("pointercancel", onPointerUp);

    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(() => resize());
    if (observer) observer.observe(container);
    window.addEventListener("resize", resize);
    resize();
    // Record base opacities once, before opacity animation starts.
    for (const beam of state.beams) {
      if (beam.material) beam.material.userData.baseOpacity = beam.material.opacity;
    }
    if (reducedMotion) renderScene(0);
    else raf = requestAnimationFrame(animate);

    return () => {
      alive = false;
      cancelAnimationFrame(raf);
      observer?.disconnect();
      window.removeEventListener("resize", resize);
      canvas.removeEventListener("pointerdown", onPointerDown);
      canvas.removeEventListener("pointermove", onPointerMove);
      canvas.removeEventListener("pointerup", onPointerUp);
      canvas.removeEventListener("pointercancel", onPointerUp);
      if (canvas.parentElement === container) container.removeChild(canvas);
      disposeObject(scene);
      screenTexture?.dispose();
      renderer.dispose();
    };
  }, [item, powered]);

  if (!item) {
    return <div className="vis-stage-fallback">Choose a system to see it in the visual studio.</div>;
  }
  if (failed) {
    return (
      <div className="vis-stage-fallback">
        <DeviceGlyph model={item.model} powered={powered} name={item.name} />
        <span>3D view is unavailable in this browser. The illustrated device cards still work.</span>
      </div>
    );
  }
  return <div ref={containerRef} style={{ position: "absolute", inset: 0 }} />;
}
