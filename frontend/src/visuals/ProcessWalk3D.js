import * as THREE from "three";

const UNIT_COLORS = {
  OP: 0xe56910,
  PR: 0x0c66e4,
  FI: 0x6e5dc6,
  IL: 0x1f845a,
  SM: 0xca3521,
  OL: 0x1f845a,
  TC: 0x0e7c86,
  SV: 0x7b61ff,
  HR: 0x626f86,
};
const KIND_COLORS = {
  email: 0x0c66e4,
  sheet: 0x1f845a,
  app: 0x6e5dc6,
  db: 0x0e7c86,
  cloud: 0x5e4db2,
  paper: 0x7a869a,
};
const CARRIER_COLORS = {
  email: 0x0c66e4,
  po: 0x0c66e4,
  pdf: 0xc9372c,
  truck: 0x1f845a,
  drum: 0xe56910,
  sheet: 0x1f845a,
  invoice: 0x6e5dc6,
  pay: 0x6e5dc6,
  you: 0x172b4d,
};

function floorToWorld(px, py) {
  return [(px - 500) / 100, (py - 280) / 100];
}

function gridPointToWorld(x, y) {
  return floorToWorld(x * 10, y * 4.4);
}

function makeTextSprite(text, {
  fontSize = 24,
  color = "#172B4D",
  background = "rgba(255,255,255,.94)",
  border = "#CBD8E8",
  padX = 14,
  padY = 8,
  maxWidth = 300,
  heightWorld = 0.25,
  circle = false,
} = {}) {
  const canvas = document.createElement("canvas");
  const scale = 2;
  const measure = canvas.getContext("2d");
  measure.font = `700 ${fontSize}px Inter, Segoe UI, sans-serif`;
  const clean = String(text || "");
  const words = clean.split(/\s+/);
  const lines = [];
  let current = "";
  for (const word of words) {
    const next = current ? `${current} ${word}` : word;
    if (!circle && measure.measureText(next).width > maxWidth && current) {
      lines.push(current);
      current = word;
    } else {
      current = next;
    }
  }
  if (current) lines.push(current);
  const lineHeight = Math.ceil(fontSize * 1.16);
  const textWidth = Math.max(20, ...lines.map((line) => measure.measureText(line).width));
  const width = circle ? Math.max(fontSize * 1.65, 42) : Math.min(460, Math.ceil(textWidth + padX * 2));
  const height = circle ? width : Math.ceil(lines.length * lineHeight + padY * 2);
  canvas.width = width * scale;
  canvas.height = height * scale;
  const c = canvas.getContext("2d");
  c.scale(scale, scale);
  c.font = `700 ${fontSize}px Inter, Segoe UI, sans-serif`;
  c.textBaseline = "middle";
  c.textAlign = "center";
  c.fillStyle = background;
  c.strokeStyle = border;
  c.lineWidth = 2;
  if (circle) {
    c.beginPath();
    c.arc(width / 2, height / 2, width / 2 - 1.5, 0, Math.PI * 2);
    c.fill();
    c.stroke();
    c.fillStyle = color;
    c.fillText(clean, width / 2, height / 2 + 1);
  } else {
    const radius = 10;
    c.beginPath();
    c.moveTo(radius, 1);
    c.lineTo(width - radius, 1);
    c.quadraticCurveTo(width - 1, 1, width - 1, radius);
    c.lineTo(width - 1, height - radius);
    c.quadraticCurveTo(width - 1, height - 1, width - radius, height - 1);
    c.lineTo(radius, height - 1);
    c.quadraticCurveTo(1, height - 1, 1, height - radius);
    c.lineTo(1, radius);
    c.quadraticCurveTo(1, 1, radius, 1);
    c.closePath();
    c.fill();
    c.stroke();
    c.fillStyle = color;
    lines.forEach((line, index) => {
      c.fillText(line, width / 2, padY + lineHeight * (index + 0.5));
    });
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.minFilter = THREE.LinearFilter;
  const material = new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, depthTest: false });
  const sprite = new THREE.Sprite(material);
  const aspect = width / height;
  sprite.scale.set(heightWorld * aspect, heightWorld, 1);
  sprite.renderOrder = 30;
  return sprite;
}

function disposeObject(object) {
  object.traverse((child) => {
    if (child.geometry) child.geometry.dispose();
    if (child.material) {
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      for (const mat of mats) {
        if (mat.map) mat.map.dispose();
        mat.dispose();
      }
    }
  });
}

export function createProcessWalk3D() {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ alpha: false, antialias: true, powerPreference: "high-performance" });
  } catch {
    return null;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0xeef4fb, 1);
  const canvas = renderer.domElement;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", "Interactive 3D process floor. Drag to orbit; use the step list or click a numbered stop.");
  canvas.style.display = "block";
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  canvas.style.touchAction = "none";
  canvas.style.cursor = "grab";

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xeef4fb);
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
  const target = new THREE.Vector3(0, 0.18, 0.15);
  let yaw = 0;
  let pitch = 0.9;
  let radius = 14.8;
  let active = true;
  let reduced = false;
  try { reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches; } catch { /* optional */ }

  function updateCamera() {
    const cosPitch = Math.cos(pitch);
    const sinPitch = Math.sin(pitch);
    camera.position.set(
      Math.sin(yaw) * sinPitch * radius,
      target.y + cosPitch * radius,
      Math.cos(yaw) * sinPitch * radius,
    );
    camera.lookAt(target);
  }
  updateCamera();

  scene.add(new THREE.HemisphereLight(0xffffff, 0xdfe9f5, 1.3));
  const sun = new THREE.DirectionalLight(0xffffff, 1.15);
  sun.position.set(6, 12, 7);
  scene.add(sun);
  scene.add(new THREE.AmbientLight(0xffffff, 0.38));

  const floorBase = new THREE.Group();
  scene.add(floorBase);
  const slab = new THREE.Mesh(
    new THREE.BoxGeometry(10.9, 0.14, 6.25),
    new THREE.MeshStandardMaterial({ color: 0xf7fafc, roughness: 0.92, metalness: 0 }),
  );
  slab.position.y = -0.12;
  floorBase.add(slab);
  const grid = new THREE.GridHelper(10, 20, 0xcfdbeb, 0xdfe8f2);
  grid.position.y = -0.04;
  grid.material.transparent = true;
  grid.material.opacity = 0.6;
  floorBase.add(grid);
  const edge = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(10.9, 0.14, 6.25)),
    new THREE.LineBasicMaterial({ color: 0xc7d6e8, transparent: true, opacity: 0.75 }),
  );
  edge.position.y = -0.12;
  floorBase.add(edge);

  const worldGroup = new THREE.Group();
  scene.add(worldGroup);
  const labelGroup = new THREE.Group();
  scene.add(labelGroup);

  let currentWorld = null;
  let builtKey = "";
  let stepEntries = [];
  let pickTargets = [];
  let routeCurve = null;
  let routeBeads = [];
  let truck = null;
  let truckTarget = null;
  let liftObjects = [];
  let goodsObjects = [];
  let token = null;
  let tokenLabel = null;
  let tokenLabelStep = -1;
  let selectionHalo = null;
  let selectedStep = 0;
  let hoverStep = null;

  const stepPoints = new Map();

  function clearWorld() {
    stepEntries = [];
    pickTargets = [];
    routeCurve = null;
    routeBeads = [];
    truck = null;
    truckTarget = null;
    liftObjects = [];
    goodsObjects = [];
    token = null;
    tokenLabel = null;
    tokenLabelStep = -1;
    selectionHalo = null;
    stepPoints.clear();
    for (const child of [...worldGroup.children]) {
      disposeObject(child);
      worldGroup.remove(child);
    }
    for (const child of [...labelGroup.children]) {
      disposeObject(child);
      labelGroup.remove(child);
    }
  }

  function buildWorld(world) {
    clearWorld();
    const zones = world.zones || [];
    for (const zone of zones) {
      const width = Math.max(0.4, (zone.w * 10) / 100);
      const depth = Math.max(0.3, (zone.h * 4.4) / 100);
      const cx = (zone.x + zone.w / 2) * 10;
      const cy = (zone.y + zone.h / 2) * 4.4;
      const [x, z] = floorToWorld(cx, cy);
      const color = UNIT_COLORS[zone.unit] || 0x8993a4;
      const slabMesh = new THREE.Mesh(
        new THREE.BoxGeometry(width, 0.035, depth),
        new THREE.MeshStandardMaterial({ color, transparent: true, opacity: zone.outside ? 0.10 : 0.16, roughness: 0.85 }),
      );
      slabMesh.position.set(x, 0.02, z);
      worldGroup.add(slabMesh);
      const border = new THREE.LineSegments(
        new THREE.EdgesGeometry(new THREE.BoxGeometry(width, 0.04, depth)),
        new THREE.LineBasicMaterial({ color, transparent: true, opacity: zone.outside ? 0.55 : 0.8 }),
      );
      border.position.set(x, 0.04, z);
      worldGroup.add(border);
      const label = makeTextSprite(zone.label, {
        fontSize: 20,
        color: "#172B4D",
        border: zone.outside ? "#B9C4D2" : "#D5DEEA",
        maxWidth: 210,
        heightWorld: 0.21,
      });
      label.position.set(x, 0.28, z);
      labelGroup.add(label);
    }

    const systems = world.systems || [];
    systems.forEach((system, index) => {
      const x = -4.2 + index * 1.68;
      const z = 2.26;
      const color = KIND_COLORS[system.kind] || 0x0c66e4;
      const pedestal = new THREE.Mesh(
        new THREE.BoxGeometry(0.58, 0.07, 0.34),
        new THREE.MeshStandardMaterial({ color: 0xe2eaf4, roughness: 0.7 }),
      );
      pedestal.position.set(x, 0.06, z);
      worldGroup.add(pedestal);
      const column = new THREE.Mesh(
        new THREE.BoxGeometry(0.3, 0.36, 0.2),
        new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.72, roughness: 0.45, metalness: 0.15, emissive: color, emissiveIntensity: 0.12 }),
      );
      column.position.set(x, 0.27, z);
      worldGroup.add(column);
      const label = makeTextSprite(system.short || system.name, {
        fontSize: 19,
        color: "#172B4D",
        maxWidth: 130,
        heightWorld: 0.19,
      });
      label.position.set(x, 0.58, z);
      labelGroup.add(label);
    });

    const steps = world.steps || [];
    steps.forEach((step, index) => {
      const [x, z] = gridPointToWorld(step.x, step.y);
      stepPoints.set(index, new THREE.Vector3(x, 0.07, z));
      const color = UNIT_COLORS[step.unit] || 0x626f86;
      const group = new THREE.Group();
      group.position.set(x, 0, z);
      const base = new THREE.Mesh(
        new THREE.CylinderGeometry(0.19, 0.22, 0.09, 20),
        new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.22, roughness: 0.45, metalness: 0.15 }),
      );
      base.position.y = 0.08;
      group.add(base);
      const stem = new THREE.Mesh(
        new THREE.CylinderGeometry(0.012, 0.012, 0.36, 8),
        new THREE.MeshBasicMaterial({ color: 0x9fb1c7, transparent: true, opacity: 0.75 }),
      );
      stem.position.y = 0.28;
      group.add(stem);
      const badge = makeTextSprite(String(step.n), {
        fontSize: 26,
        color: "#FFFFFF",
        background: `#${color.toString(16).padStart(6, "0")}`,
        border: "#FFFFFF",
        circle: true,
        heightWorld: 0.34,
      });
      badge.position.y = 0.6;
      group.add(badge);
      const hit = new THREE.Mesh(
        new THREE.CylinderGeometry(0.34, 0.34, 0.7, 12),
        new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.001, depthWrite: false }),
      );
      hit.position.y = 0.35;
      hit.userData.stepIndex = index;
      group.add(hit);
      pickTargets.push(hit);
      worldGroup.add(group);
      stepEntries.push({ group, base, badge, index, x, z, color });
    });

    const routePoints = [];
    if (steps.length) {
      const [x0, z0] = gridPointToWorld(steps[0].x, steps[0].y);
      routePoints.push(new THREE.Vector3(x0, 0.075, z0));
      for (let i = 1; i < steps.length; i += 1) {
        for (const via of steps[i].via || []) {
          const [vx, vz] = gridPointToWorld(via[0], via[1]);
          routePoints.push(new THREE.Vector3(vx, 0.075, vz));
        }
        const [sx, sz] = gridPointToWorld(steps[i].x, steps[i].y);
        routePoints.push(new THREE.Vector3(sx, 0.075, sz));
      }
    }
    if (routePoints.length > 1) {
      routeCurve = new THREE.CatmullRomCurve3(routePoints, false, "catmullrom", 0.12);
      const tube = new THREE.Mesh(
        new THREE.TubeGeometry(routeCurve, 140, 0.022, 5, false),
        new THREE.MeshBasicMaterial({ color: 0x7a9cc9, transparent: true, opacity: 0.58, depthWrite: false }),
      );
      tube.renderOrder = 2;
      worldGroup.add(tube);
      for (let i = 0; i < 7; i += 1) {
        const bead = new THREE.Mesh(
          new THREE.SphereGeometry(0.045, 10, 10),
          new THREE.MeshBasicMaterial({ color: 0x0c66e4, transparent: true, opacity: 0.9, depthWrite: false }),
        );
        bead.renderOrder = 5;
        worldGroup.add(bead);
        routeBeads.push(bead);
      }
    }

    selectionHalo = new THREE.Mesh(
      new THREE.TorusGeometry(0.3, 0.03, 8, 36),
      new THREE.MeshBasicMaterial({ color: 0x0c66e4, transparent: true, opacity: 0.95, depthWrite: false }),
    );
    selectionHalo.rotation.x = -Math.PI / 2;
    selectionHalo.position.y = 0.12;
    selectionHalo.visible = false;
    worldGroup.add(selectionHalo);

    // Delivery truck
    truck = new THREE.Group();
    const trailer = new THREE.Mesh(
      new THREE.BoxGeometry(0.72, 0.27, 0.34),
      new THREE.MeshStandardMaterial({ color: 0xf4f8ff, roughness: 0.5, metalness: 0.1 }),
    );
    trailer.position.set(-0.08, 0.27, 0);
    truck.add(trailer);
    const stripe = new THREE.Mesh(
      new THREE.BoxGeometry(0.72, 0.06, 0.35),
      new THREE.MeshStandardMaterial({ color: 0x1f845a, roughness: 0.6 }),
    );
    stripe.position.set(-0.08, 0.2, 0);
    truck.add(stripe);
    const cab = new THREE.Mesh(
      new THREE.BoxGeometry(0.28, 0.24, 0.32),
      new THREE.MeshStandardMaterial({ color: 0x0c66e4, roughness: 0.45, metalness: 0.2 }),
    );
    cab.position.set(0.46, 0.24, 0);
    truck.add(cab);
    for (const wx of [-0.28, 0.42]) {
      for (const wz of [-0.18, 0.18]) {
        const wheel = new THREE.Mesh(
          new THREE.CylinderGeometry(0.08, 0.08, 0.06, 12),
          new THREE.MeshStandardMaterial({ color: 0x172b4d, roughness: 0.8 }),
        );
        wheel.rotation.x = Math.PI / 2;
        wheel.position.set(wx, 0.1, wz);
        truck.add(wheel);
      }
    }
    worldGroup.add(truck);

    // Lifts / trolleys
    const stage = world.stage || {};
    Object.keys(stage.lifts || {}).forEach((id) => {
      const group = new THREE.Group();
      const platform = new THREE.Mesh(
        new THREE.BoxGeometry(0.34, 0.055, 0.26),
        new THREE.MeshStandardMaterial({ color: 0x9fb1c7, roughness: 0.55, metalness: 0.25 }),
      );
      platform.position.y = 0.1;
      group.add(platform);
      const mast = new THREE.Mesh(
        new THREE.BoxGeometry(0.04, 0.36, 0.04),
        new THREE.MeshStandardMaterial({ color: 0x626f86, roughness: 0.6 }),
      );
      mast.position.set(-0.15, 0.26, 0);
      group.add(mast);
      const carryKind = stage.lifts[id]?.carry || "drum";
      const carried = carryKind === "crate"
        ? new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.2, 0.2), new THREE.MeshStandardMaterial({ color: 0xc79a5b, roughness: 0.75 }))
        : new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.22, 12), new THREE.MeshStandardMaterial({ color: 0xd58a36, roughness: 0.65 }));
      carried.position.y = carryKind === "crate" ? 0.24 : 0.24;
      group.add(carried);
      worldGroup.add(group);
      liftObjects.push({ id, group, carried, carryKind });
    });

    // Goods / drums
    Object.keys(stage.goods || {}).forEach((key) => {
      const meta = stage.goods[key];
      (meta.slots || []).forEach((slot, index) => {
        const [x, z] = floorToWorld(slot[0], slot[1]);
        let mesh;
        if (meta.kind === "crate") {
          mesh = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.17, 0.17), new THREE.MeshStandardMaterial({ color: 0xc79a5b, roughness: 0.75 }));
        } else if (meta.kind === "bad") {
          mesh = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.18, 0.16), new THREE.MeshStandardMaterial({ color: 0xca3521, roughness: 0.7 }));
        } else {
          mesh = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 0.19, 12), new THREE.MeshStandardMaterial({ color: 0xd58a36, roughness: 0.65 }));
        }
        mesh.position.set(x, 0.11, z);
        mesh.visible = false;
        worldGroup.add(mesh);
        goodsObjects.push({ key, index, mesh });
      });
    });

    // Moving order marker / token
    token = new THREE.Group();
    const orb = new THREE.Mesh(
      new THREE.SphereGeometry(0.15, 18, 18),
      new THREE.MeshStandardMaterial({ color: 0x0c66e4, emissive: 0x0c66e4, emissiveIntensity: 0.55, roughness: 0.35, metalness: 0.2 }),
    );
    orb.position.y = 0.48;
    token.add(orb);
    const tokenRing = new THREE.Mesh(
      new THREE.TorusGeometry(0.24, 0.025, 8, 32),
      new THREE.MeshBasicMaterial({ color: 0x0c66e4, transparent: true, opacity: 0.85, depthWrite: false }),
    );
    tokenRing.rotation.x = -Math.PI / 2;
    tokenRing.position.y = 0.1;
    token.add(tokenRing);
    worldGroup.add(token);
    tokenLabel = makeTextSprite("", { fontSize: 21, color: "#172B4D", border: "#B9D4FF", maxWidth: 260, heightWorld: 0.22 });
    tokenLabel.position.y = 0.92;
    token.add(tokenLabel);
    tokenLabelStep = -1;
  }

  function update(w) {
    if (!w) return;
    currentWorld = w;
    if (w.id !== builtKey) {
      builtKey = w.id;
      buildWorld(w);
    }
    const steps = w.steps || [];
    selectedStep = Math.max(0, Math.min(steps.length - 1, w.mode === "walk" ? (w.stop ?? 0) : (w.at ?? 0)));

    stepEntries.forEach((entry) => {
      const isSelected = entry.index === selectedStep;
      const isHover = entry.index === hoverStep;
      entry.group.scale.setScalar(isSelected ? 1.18 : isHover ? 1.08 : 1);
      entry.badge.material.opacity = 1;
      entry.base.material.emissiveIntensity = isSelected ? 0.55 : 0.22;
    });
    if (selectionHalo) {
      const point = stepPoints.get(selectedStep);
      if (point) {
        selectionHalo.visible = true;
        selectionHalo.position.set(point.x, 0.12, point.z);
      }
    }

    const snapshot = w.snapshot || {};
    const truckState = snapshot.truck;
    if (truck) {
      if (truckState) {
        const [x, z] = floorToWorld(truckState[0], truckState[1]);
        truckTarget = { x, z, rotation: -(Number(truckState[2]) || 0) * (Math.PI / 180) };
        truck.visible = true;
      } else {
        truck.visible = false;
      }
    }
    const liftState = snapshot.lifts || {};
    for (const obj of liftObjects) {
      const state = liftState[obj.id];
      if (state) {
        const [x, z] = floorToWorld(state[0], state[1]);
        obj.target = { x, z };
        obj.carried.visible = Boolean(state[2]);
        obj.group.visible = true;
      } else {
        obj.group.visible = false;
      }
    }
    const goodsState = snapshot.goods || {};
    for (const obj of goodsObjects) {
      obj.mesh.visible = (goodsState[obj.key] || 0) > obj.index;
    }

    if (token) {
      let px = null;
      let py = null;
      if (w.wp && w.playing) {
        px = w.wp[0] * 10;
        py = w.wp[1] * 4.4;
      } else {
        const step = steps[selectedStep];
        if (step) {
          px = step.x * 10;
          py = step.y * 4.4;
        }
      }
      if (px != null && py != null) {
        const [x, z] = floorToWorld(px, py);
        token.position.set(x, 0, z);
        const step = steps[selectedStep];
        const color = CARRIER_COLORS[step?.carrier] || 0x0c66e4;
        const orb = token.children[0];
        if (orb?.material) {
          orb.material.color.setHex(color);
          orb.material.emissive.setHex(color);
        }
        if (tokenLabelStep !== selectedStep && step && tokenLabel) {
          const options = {
            fontSize: 21,
            color: "#172B4D",
            border: `#${color.toString(16).padStart(6, "0")}`,
            maxWidth: 270,
            heightWorld: 0.23,
          };
          const parent = tokenLabel.parent;
          const pos = tokenLabel.position.clone();
          const replacement = makeTextSprite(`${step.n} · ${step.label}`, options);
          if (parent) {
            parent.remove(tokenLabel);
            if (tokenLabel.material?.map) tokenLabel.material.map.dispose();
            tokenLabel.material?.dispose();
            replacement.position.copy(pos);
            parent.add(replacement);
            tokenLabel = replacement;
          }
          tokenLabelStep = selectedStep;
        }
      }
    }
  }

  // Pointer interaction: drag to orbit, click a step marker to select it.
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  let pointerDown = false;
  let dragged = false;
  let lastX = 0;
  let lastY = 0;

  function resizeTo(w, h) {
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  function pick(event) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    scene.updateMatrixWorld();
    const hits = raycaster.intersectObjects(pickTargets, false);
    return hits.length ? hits[0].object.userData.stepIndex : null;
  }

  function onPointerDown(event) {
    pointerDown = true;
    dragged = false;
    lastX = event.clientX;
    lastY = event.clientY;
    try { canvas.setPointerCapture(event.pointerId); } catch { /* optional */ }
    canvas.style.cursor = "grabbing";
  }
  function onPointerMove(event) {
    if (pointerDown) {
      const dx = event.clientX - lastX;
      const dy = event.clientY - lastY;
      if (Math.abs(dx) + Math.abs(dy) > 3) dragged = true;
      if (dragged) {
        yaw -= dx * 0.0045;
        pitch = Math.max(0.38, Math.min(1.3, pitch + dy * 0.0035));
        updateCamera();
        lastX = event.clientX;
        lastY = event.clientY;
      }
      return;
    }
    const index = pick(event);
    if (index !== hoverStep) {
      hoverStep = index;
      if (currentWorld) update(currentWorld);
    }
    canvas.style.cursor = index != null ? "pointer" : "grab";
  }
  function onPointerUp(event) {
    if (!pointerDown) return;
    pointerDown = false;
    try { canvas.releasePointerCapture(event.pointerId); } catch { /* optional */ }
    if (!dragged) {
      const index = pick(event);
      if (index != null) {
        hoverStep = index;
        currentWorld?.onPickStep?.(index);
      }
    }
    canvas.style.cursor = hoverStep != null ? "pointer" : "grab";
    dragged = false;
  }
  function onPointerLeave() {
    if (hoverStep != null) {
      hoverStep = null;
      if (currentWorld) update(currentWorld);
    }
  }
  function onWheel(event) {
    event.preventDefault();
    radius = Math.max(8, Math.min(19, radius + event.deltaY * 0.006));
    updateCamera();
  }
  canvas.addEventListener("pointerdown", onPointerDown);
  canvas.addEventListener("pointermove", onPointerMove);
  canvas.addEventListener("pointerup", onPointerUp);
  canvas.addEventListener("pointercancel", onPointerUp);
  canvas.addEventListener("pointerleave", onPointerLeave);
  canvas.addEventListener("wheel", onWheel, { passive: false });

  let raf = 0;
  let last = performance.now();
  let elapsed = 0;
  let lastW = 0;
  let lastH = 0;
  function frame(now) {
    const delta = Math.max(0, Math.min(0.05, (now - last) / 1000 || 0));
    last = now;
    elapsed += delta;
    if (active && canvas.isConnected) {
      const w = canvas.clientWidth;
      const h = canvas.clientHeight;
      if (w && h && (w !== lastW || h !== lastH)) {
        lastW = w;
        lastH = h;
        resizeTo(w, h);
      }
      if (routeCurve && routeBeads.length) {
        const speed = currentWorld?.playing ? 0.085 : 0.022;
        routeBeads.forEach((bead, index) => {
          const raw = reduced ? (index + 0.5) / routeBeads.length : ((elapsed * speed) + index / routeBeads.length) % 1;
          const t = raw < 0 ? raw + 1 : Math.min(0.999, raw);
          bead.position.copy(routeCurve.getPoint(t));
          bead.position.y = 0.18 + Math.sin(elapsed * 2.2 + index) * 0.02;
        });
      }
      if (truck && truckTarget) {
        const rate = currentWorld?.playing ? 0.14 : 0.12;
        truck.position.x += (truckTarget.x - truck.position.x) * rate;
        truck.position.z += (truckTarget.z - truck.position.z) * rate;
        let rotDiff = truckTarget.rotation - truck.rotation.y;
        while (rotDiff > Math.PI) rotDiff -= Math.PI * 2;
        while (rotDiff < -Math.PI) rotDiff += Math.PI * 2;
        truck.rotation.y += rotDiff * rate;
        truck.position.y = 0.02;
      }
      for (const obj of liftObjects) {
        if (!obj.target) continue;
        obj.group.position.x += (obj.target.x - obj.group.position.x) * 0.16;
        obj.group.position.z += (obj.target.z - obj.group.position.z) * 0.16;
      }
      if (selectionHalo && selectionHalo.visible) {
        const s = reduced ? 1 : 1 + Math.sin(elapsed * 3.2) * 0.05;
        selectionHalo.scale.setScalar(s);
      }
      if (token && !reduced) {
        token.position.y = Math.sin(elapsed * 2.5) * 0.035;
      }
      renderer.render(scene, camera);
    }
    raf = requestAnimationFrame(frame);
  }
  raf = requestAnimationFrame(frame);

  function setActive(value) {
    active = Boolean(value);
  }

  function dispose() {
    cancelAnimationFrame(raf);
    canvas.removeEventListener("pointerdown", onPointerDown);
    canvas.removeEventListener("pointermove", onPointerMove);
    canvas.removeEventListener("pointerup", onPointerUp);
    canvas.removeEventListener("pointercancel", onPointerUp);
    canvas.removeEventListener("pointerleave", onPointerLeave);
    canvas.removeEventListener("wheel", onWheel);
    clearWorld();
    disposeObject(floorBase);
    renderer.dispose();
    if (canvas.parentElement) canvas.parentElement.removeChild(canvas);
  }

  return { canvas, update, dispose, setActive };
}
