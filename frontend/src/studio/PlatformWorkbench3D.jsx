/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { createStage, disposeObject, makeLabel } from "../world/worldKernel.js";
import { addBox, addCyl, addHit, mat } from "../world/mapObjects.js";

const ADDON_COLORS = {
  integration: 0x36b37e,
  analytics: 0x7b61ff,
  automation: 0xe56910,
  security: 0x0c66e4,
  mobile_portal: 0xd946a8,
};
const ADDON_FALLBACK = 0x5b8def;
const LIFECYCLE_COLORS = {
  available: 0x5b8def,
  draft: 0x0c66e4,
  provisioning: 0xe2a03f,
  online: 0x36b37e,
  locked: 0xc9372c,
};

const CHASSIS = {
  server: { w: 2.2, h: 2.9, bottom: 0.25, d: 1.5, bayY: 0.78, bayZ: 0.78 },
  storage: { w: 2.4, h: 2.8, bottom: 0.25, d: 1.5, bayY: 0.78, bayZ: 0.78 },
  hub: { w: 2.8, h: 1.45, bottom: 1.0, d: 1.4, bayY: 1.34, bayZ: 0.73 },
  appliance: { w: 2.0, h: 2.55, bottom: 0.3, d: 1.45, bayY: 0.82, bayZ: 0.76 },
  edge: { w: 2.2, h: 1.25, bottom: 0.95, d: 1.35, bayY: 1.32, bayZ: 0.7 },
  gateway: { w: 2.6, h: 1.5, bottom: 0.85, d: 1.4, bayY: 1.23, bayZ: 0.73 },
};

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

function segmentMaterial(color, lit) {
  return new THREE.MeshStandardMaterial({
    color: 0x2a3d55,
    emissive: color,
    emissiveIntensity: lit ? 1.1 : 0.03,
    roughness: 0.4,
    metalness: 0.15,
  });
}

function buildChassis(option, tierKey, tierLabel) {
  const kind = option?.appliance || "server";
  const spec = CHASSIS[kind] || CHASSIS.server;
  const group = new THREE.Group();
  const tierIndex = Math.max(0, (option?.tiers || []).findIndex((row) => row.key === tierKey));
  const accent = [0x5b8def, 0x0c66e4, 0x1f845a, 0x6e5dc6][Math.min(3, Math.max(0, tierIndex))];
  const body = mat(kind === "appliance" ? 0xdbe7f5 : 0x243a56, { roughness: 0.48, metalness: 0.28 });
  const panel = mat(kind === "appliance" ? 0x9fb7d4 : 0x334d6e, { roughness: 0.55, metalness: 0.2 });
  const dark = mat(0x14263b, { roughness: 0.7 });
  const metal = mat(0xaebfd4, { roughness: 0.35, metalness: 0.55 });
  const centerY = spec.bottom + spec.h / 2;

  if (kind === "hub" || kind === "edge" || kind === "gateway") {
    addBox(group, spec.w * 0.72, spec.bottom, spec.d * 0.72, metal, 0, spec.bottom / 2, 0);
    addBox(group, spec.w * 0.9, 0.1, spec.d * 0.9, dark, 0, spec.bottom + 0.05, 0);
  }
  addBox(group, spec.w, spec.h, spec.d, body, 0, centerY, 0);
  const top = spec.bottom + spec.h;
  addBox(group, spec.w * 0.92, spec.h * 0.86, 0.08, panel, 0, centerY, spec.d / 2 + 0.02);
  addBox(group, spec.w * 1.02, 0.08, spec.d * 1.02, dark, 0, top + 0.02, 0);
  addBox(group, spec.w * 0.86, 0.06, spec.d * 0.86, mat(accent, { emissive: accent, emissiveIntensity: 0.25 }), 0, spec.bottom + 0.16, 0);
  addCyl(group, 0.06, 0.06, 0.12, mat(accent, { emissive: accent, emissiveIntensity: 0.45 }), 0, top + 0.12, 0, 14);

  if (kind === "server") {
    // Drive caddies scale with the selected tier.
    const driveCount = [3, 5, 7, 8][Math.min(3, Math.max(0, tierIndex))];
    const driveX = -spec.w * 0.28;
    for (let i = 0; i < 8; i += 1) {
      const on = i < driveCount;
      const y = spec.bottom + 0.9 + i * 0.2;
      addBox(group, 0.62, 0.13, 0.05, on ? metal : dark, driveX, y, spec.d / 2 + 0.075);
      addBox(group, 0.08, 0.04, 0.06, mat(on ? 0x36b37e : 0x44546f, { emissive: on ? 0x36b37e : 0x000000, emissiveIntensity: on ? 0.7 : 0 }), driveX - 0.24, y, spec.d / 2 + 0.1);
    }
    // CPU / RAM window.
    const winX = 0.2;
    addBox(group, 0.86, 0.62, 0.06, dark, winX, top - 0.55, spec.d / 2 + 0.075);
    const cpus = [1, 2, 2, 2][Math.min(3, Math.max(0, tierIndex))];
    for (let i = 0; i < 2; i += 1) {
      addBox(group, 0.18, 0.18, 0.07, i < cpus ? metal : mat(0x2e4763), winX - 0.24 + i * 0.26, top - 0.45, spec.d / 2 + 0.12);
    }
    const sticks = [2, 4, 6, 8][Math.min(3, Math.max(0, tierIndex))];
    for (let i = 0; i < 8; i += 1) {
      addBox(group, 0.04, 0.18, 0.07, i < sticks ? mat(accent, { emissive: accent, emissiveIntensity: 0.35 }) : mat(0x2e4763), winX - 0.28 + i * 0.08, top - 0.7, spec.d / 2 + 0.12);
    }
    const psus = tierIndex >= 2 ? 2 : 1;
    for (let i = 0; i < psus; i += 1) {
      addBox(group, 0.42, 0.25, 0.06, metal, -0.36 + i * 0.72, top - 0.18, spec.d / 2 + 0.075);
    }
  } else if (kind === "storage") {
    const drives = [6, 8, 10, 12][Math.min(3, Math.max(0, tierIndex))];
    for (let i = 0; i < 12; i += 1) {
      const col = i % 4;
      const row = Math.floor(i / 4);
      const on = i < drives;
      const x = -0.72 + col * 0.48;
      const y = spec.bottom + 1.2 + row * 0.36;
      addBox(group, 0.38, 0.27, 0.05, on ? metal : dark, x, y, spec.d / 2 + 0.075);
      addBox(group, 0.06, 0.05, 0.06, mat(on ? 0x36b37e : 0x44546f, { emissive: on ? 0x36b37e : 0x000000, emissiveIntensity: on ? 0.7 : 0 }), x - 0.13, y, spec.d / 2 + 0.1);
    }
  } else if (kind === "hub") {
    for (let i = 0; i < 12; i += 1) {
      addBox(group, 0.12, 0.1, 0.05, metal, -0.95 + (i % 6) * 0.38, top - 0.32 - Math.floor(i / 6) * 0.22, spec.d / 2 + 0.075);
    }
  } else if (kind === "edge") {
    addCyl(group, 0.025, 0.025, 0.55, metal, -0.72, top + 0.3, 0, 8);
    addCyl(group, 0.02, 0.02, 0.42, metal, 0.72, top + 0.23, 0, 8);
    for (let i = 0; i < 4; i += 1) {
      addBox(group, 0.36, 0.12, 0.05, dark, -0.6 + i * 0.4, spec.bottom + 0.35, spec.d / 2 + 0.075);
    }
  } else if (kind === "gateway") {
    addBox(group, spec.w * 0.6, 0.1, 0.1, mat(accent, { emissive: accent, emissiveIntensity: 0.3 }), 0, top - 0.25, spec.d / 2 + 0.1);
    for (let i = 0; i < 4; i += 1) {
      addBox(group, 0.14, 0.14, 0.05, metal, -0.75 + i * 0.5, spec.bottom + 0.36, spec.d / 2 + 0.075);
    }
  } else {
    for (let i = 0; i < 3; i += 1) {
      addBox(group, spec.w * 0.7, 0.08, 0.05, dark, 0, spec.bottom + 0.45 + i * 0.18, spec.d / 2 + 0.075);
    }
  }

  return { group, spec, top, centerY, accent, tierLabel };
}

function buildAddonVisual(key, index, level) {
  const color = ADDON_COLORS[key] || ADDON_FALLBACK;
  const group = new THREE.Group();
  const card = mat(0x1b3048, { roughness: 0.45, metalness: 0.25 });
  const front = mat(color, { emissive: color, emissiveIntensity: 0.35, roughness: 0.35 });
  addBox(group, 0.3, 0.32, 0.42, card, 0, 0, 0);
  addBox(group, 0.28, 0.3, 0.05, front, 0, 0, 0.23);
  const segments = [];
  const lit = litCount(level);
  for (let i = 0; i < 4; i += 1) {
    const x = -0.09 + i * 0.06;
    const material = segmentMaterial(color, i < lit);
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.042, 0.16, 0.03), material);
    bar.position.set(x, -0.04, 0.27);
    group.add(bar);
    segments.push(material);
  }
  if (key === "integration") {
    for (let i = 0; i < 4; i += 1) {
      addBox(group, 0.05, 0.05, 0.06, mat(i < lit ? 0x36b37e : 0x14263b), -0.09 + i * 0.06, 0.11, 0.27);
    }
  } else if (key === "analytics") {
    const fan = addCyl(group, 0.1, 0.1, 0.05, mat(0x6e5dc6, { emissive: color, emissiveIntensity: 0.35 }), 0, 0.1, 0.26, 18);
    fan.rotation.x = Math.PI / 2;
  } else if (key === "automation") {
    for (let i = 0; i < 4; i += 1) {
      addBox(group, 0.045, 0.045, 0.06, mat(i < lit ? color : 0x14263b, { emissive: color, emissiveIntensity: i < lit ? 0.6 : 0 }), -0.09 + i * 0.06, 0.11, 0.27);
    }
  } else if (key === "security") {
    const shield = new THREE.Mesh(new THREE.OctahedronGeometry(0.09, 0), mat(color, { emissive: color, emissiveIntensity: 0.45 }));
    shield.position.set(0, 0.11, 0.27);
    group.add(shield);
  } else if (key === "mobile_portal") {
    addCyl(group, 0.015, 0.015, 0.16, mat(0xdbe7f5), 0.08, 0.18, 0.26, 8);
    addCyl(group, 0.015, 0.015, 0.11, mat(0xdbe7f5), -0.04, 0.16, 0.26, 8);
  }
  const hit = addHit(group, 0.44, 0.5, 0.62, { addonKey: key }, 0);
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
      target: [0, 1.68, 0.35],
      yaw: 0.4,
      pitch: 1.05,
      radius: 7.8,
      fov: 38,
      minRadius: 4.6,
      maxRadius: 12,
      background: 0xeaf2fc,
      onPick: (data) => {
        if (data?.addonKey) latestRef.current.onToggleAddon?.(data.addonKey);
      },
      onFail,
    });
    if (!stage) return undefined;

    const root = new THREE.Group();
    stage.scene.add(root);
    let builtKey = "";
    let moduleObjects = [];
    let addonSlots = [];
    let cableObjects = [];
    let scanRing = null;
    let statusLight = null;
    let topY = 3.2;
    let appTray = null;
    let allTargets = [];

    function clearRoot() {
      for (const child of [...root.children]) {
        disposeObject(child);
        root.remove(child);
      }
      moduleObjects = [];
      addonSlots = [];
      cableObjects = [];
      scanRing = null;
      statusLight = null;
      appTray = null;
      allTargets = [];
    }

    function build(data) {
      clearRoot();
      const current = data.option;
      const baseY = 0.05;
      addCyl(root, 2.35, 2.5, 0.1, mat(0xdfeaf7, { roughness: 0.85 }), 0, baseY, 0.35, 48);
      const floor = new THREE.Mesh(new THREE.RingGeometry(2.5, 2.62, 48), new THREE.MeshBasicMaterial({ color: 0xc6d8eb, transparent: true, opacity: 0.7, side: THREE.DoubleSide }));
      floor.rotation.x = -Math.PI / 2;
      floor.position.set(0, 0.02, 0.35);
      root.add(floor);
      if (!current) {
        const label = makeLabel("Select a platform to begin", { fontSize: 24, color: "#172B4D", heightWorld: 0.32, maxWidth: 420 });
        label.position.set(0, 1.6, 0.2);
        root.add(label);
        builtKey = "empty";
        return;
      }

      const tierIndex = Math.max(0, (current.tiers || []).findIndex((row) => row.key === data.tierKey));
      const tierLabel = current.tiers?.[tierIndex]?.label || data.tierKey || "";
      const chassis = buildChassis(current, data.tierKey, tierLabel);
      root.add(chassis.group);
      topY = chassis.top;
      const spec = chassis.spec;
      const accent = LIFECYCLE_COLORS[data.lifecycle] || 0x5b8def;

      const title = makeLabel(`${current.label}${tierLabel ? ` · ${tierLabel}` : ""}`, {
        fontSize: 26,
        color: "#172B4D",
        border: `#${accent.toString(16).padStart(6, "0")}`,
        background: "rgba(255,255,255,.96)",
        maxWidth: 430,
        heightWorld: 0.34,
      });
      title.position.set(0, topY + 0.55, 0.2);
      root.add(title);

      const platformLight = new THREE.Mesh(new THREE.SphereGeometry(0.11, 16, 16), new THREE.MeshStandardMaterial({ color: accent, emissive: accent, emissiveIntensity: 0.8 }));
      platformLight.position.set(spec.w * 0.36, topY + 0.16, spec.d / 2 + 0.06);
      root.add(platformLight);
      statusLight = platformLight;

      scanRing = new THREE.Mesh(
        new THREE.TorusGeometry(Math.max(spec.w, 2.1) * 0.72, 0.025, 8, 44),
        new THREE.MeshBasicMaterial({ color: accent, transparent: true, opacity: 0.55 }),
      );
      scanRing.rotation.x = Math.PI / 2;
      scanRing.position.set(0, 0.14, 0.4);
      root.add(scanRing);

      const defs = current.addons || [];
      const xs = spread(defs.length, spec.w * 0.72);
      addonSlots = defs.map((def, index) => new THREE.Vector3(xs[index], spec.bayY, spec.bayZ + 0.12));
      const restXs = spread(defs.length, 2.5);
      defs.forEach((def, index) => {
        const level = Number(data.addons?.[def.key] || 0);
        const built = buildAddonVisual(def.key, index, level);
        const bay = addonSlots[index];
        const rest = new THREE.Vector3(restXs[index], 0.27, 1.72);
        const start = level > 0 ? bay : rest;
        built.group.position.copy(start);
        built.group.scale.setScalar(level > 0 ? 1 : 0.82);
        root.add(built.group);
        allTargets.push(built.hit);
        const bayHit = addHit(root, 0.44, 0.5, 0.56, { addonKey: def.key }, 0);
        bayHit.position.set(bay.x, bay.y, bay.z + 0.1);
        allTargets.push(bayHit);
        moduleObjects.push({
          key: def.key,
          def,
          group: built.group,
          segments: built.segments,
          color: built.color,
          bay,
          rest,
          currentLevel: level,
        });
        if (def.key === "integration") {
          const switchGroup = new THREE.Group();
          addBox(switchGroup, 0.62, 0.3, 0.42, mat(0x334d6e), 2.65, 0.42, 0.5);
          for (let i = 0; i < 4; i += 1) {
            addBox(switchGroup, 0.07, 0.07, 0.05, mat(0x36b37e, { emissive: 0x36b37e, emissiveIntensity: 0.6 }), 2.46 + i * 0.13, 0.42, 0.72);
          }
          root.add(switchGroup);
          for (let i = 0; i < 2; i += 1) {
            const startPoint = new THREE.Vector3(bay.x - 0.04 + i * 0.08, bay.y + 0.09, bay.z + 0.28);
            const endPoint = new THREE.Vector3(2.52 + i * 0.16, 0.5, 0.72);
            const curve = new THREE.QuadraticBezierCurve3(
              startPoint,
              new THREE.Vector3((startPoint.x + endPoint.x) / 2, 0.32, (startPoint.z + endPoint.z) / 2 + 0.3),
              endPoint,
            );
            const cable = new THREE.Mesh(
              new THREE.TubeGeometry(curve, 28, 0.018, 6, false),
              new THREE.MeshBasicMaterial({ color: 0x1f845a, transparent: true, opacity: level > 0 ? 0.9 : 0 }),
            );
            root.add(cable);
            cableObjects.push(cable);
          }
        }
      });

      if (current.hosting) {
        appTray = new THREE.Group();
        addBox(appTray, 0.78, 1.5, 0.66, mat(0x243a56, { roughness: 0.5 }), 2.56, 1.15, -0.1);
        for (let i = 0; i < 4; i += 1) {
          addBox(appTray, 0.52, 0.2, 0.05, mat(0x88c9ff, { emissive: 0x0c66e4, emissiveIntensity: 0.38 }), 2.56, 0.62 + i * 0.32, 0.24);
        }
        const label = makeLabel("Applications", {
          fontSize: 20,
          color: "#172B4D",
          border: "#85B8FF",
          background: "rgba(245,250,255,.95)",
          maxWidth: 220,
          heightWorld: 0.24,
        });
        label.position.set(2.56, 2.18, -0.1);
        appTray.add(label);
        root.add(appTray);
      }

      builtKey = [current.id, current.appliance, data.tierKey, (current.addons || []).map((row) => row.key).join(",")].join("|");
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
        statusLight.material.emissiveIntensity = lifecycle === "online" ? 1.1 : 0.65;
      }
      if (scanRing) {
        scanRing.material.color.setHex(color);
        scanRing.material.opacity = lifecycle === "locked" ? 0.25 : lifecycle === "online" ? 0.3 : 0.55;
        scanRing.visible = lifecycle !== "online";
      }
      for (const item of moduleObjects) {
        const level = Math.max(0, Math.min(100, Number(data.addons?.[item.key] || 0)));
        item.currentLevel = level;
        const lit = litCount(level);
        for (let i = 0; i < item.segments.length; i += 1) {
          const material = item.segments[i];
          material.emissiveIntensity = i < lit ? 1.0 : 0.02;
          material.color.setHex(i < lit ? item.color : 0x2a3d55);
        }
        for (const cable of cableObjects) {
          const integrationLevel = Number(data.addons?.integration || 0);
          if (cable.material) {
            cable.material.opacity = integrationLevel > 0 ? 0.9 : 0;
            cable.visible = integrationLevel > 0;
          }
        }
      }
      if (appTray) {
        appTray.visible = true;
        appTray.traverse((child) => {
          if (child.isMesh && child.material && child.material.emissive) {
            const online = lifecycle === "online";
            child.material.emissiveIntensity = online ? 0.55 : 0.08;
            child.material.opacity = online ? 1 : 0.45;
            child.material.transparent = !online;
          }
        });
      }
      stage.setTargets(allTargets);
    }

    stage.setFrame((elapsed, delta, reduced) => {
      for (const item of moduleObjects) {
        const target = item.currentLevel > 0 ? item.bay : item.rest;
        const targetScale = item.currentLevel > 0 ? 1 : 0.82;
        if (reduced) {
          item.group.position.copy(target);
          item.group.scale.setScalar(targetScale);
        } else {
          item.group.position.lerp(target, Math.min(1, delta * 7));
          const s = item.group.scale.x + (targetScale - item.group.scale.x) * Math.min(1, delta * 7);
          item.group.scale.setScalar(s);
        }
      }
      if (scanRing && scanRing.visible && !reduced) scanRing.rotation.z += delta * 1.3;
      if (statusLight && !reduced) {
        const pulse = 0.75 + Math.sin(elapsed * 3) * 0.2;
        statusLight.material.emissiveIntensity = latestRef.current.lifecycle === "online" ? 1.1 : pulse;
      }
    });

    apiRef.current = {
      update(next) {
        const current = next.option;
        const key = current
          ? [current.id, current.appliance, next.tierKey, (current.addons || []).map((row) => row.key).join(",")].join("|")
          : "empty";
        if (key !== builtKey) {
          build(next);
          for (const item of moduleObjects) {
            const target = item.currentLevel > 0 ? item.bay : item.rest;
            item.group.position.copy(target);
            item.group.scale.setScalar(item.currentLevel > 0 ? 1 : 0.82);
          }
        }
        apply();
      },
      apply,
    };
    if (latestRef.current) apiRef.current.update(latestRef.current);

    return () => {
      clearRoot();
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
