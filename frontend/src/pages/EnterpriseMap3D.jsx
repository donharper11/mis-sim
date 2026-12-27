/* eslint-disable react/prop-types */
import { useEffect, useRef } from "react";
import * as THREE from "three";

const BOARD_W = 1040;
const BOARD_H = 620;
const WORLD_W = 12;
const WORLD_D = 7.15;

const STATUS_COLOR = {
  live: 0x36b37e,
  planned: 0x0c66e4,
  inherited: 0x8993a4,
  locked: 0xe2a03f,
  blocked: 0xe2a03f,
  available: 0xb3bac5,
};

const LENS_COLOR = {
  material: 0xf5a623,
  data: 0x0c66e4,
  master: 0x0c66e4,
  decisions: 0x7b61ff,
  platform: 0x7a869a,
  blocked: 0xe2a03f,
  legacy: 0x8e9aaf,
};

function boardToWorld(x, y) {
  return [((x / BOARD_W) - 0.5) * WORLD_W, ((y / BOARD_H) - 0.5) * WORLD_D];
}

function hexColor(value, fallback = "#0c66e4") {
  const parsed = Number.parseInt(String(value || "").replace("#", ""), 16);
  return Number.isFinite(parsed) ? parsed : Number.parseInt(fallback.replace("#", ""), 16);
}

function nodeAccent(node) {
  if (node.cluster === "decision") return 0x7b61ff;
  return STATUS_COLOR[node.status] || STATUS_COLOR.available;
}

function nodeHeight(node) {
  if (node.cluster === "decision") return 0.95;
  if (node.cluster === "data_core") return 0.58;
  if (node.cluster === "analytics") return 0.46;
  if (node.cluster === "platform") return 0.34;
  if (node.cluster === "external") return 0.30;
  if (node.cluster === "unit") return 0.28;
  if (node.cluster === "inherited") return 0.12;
  return 0.22;
}

function nodeWidth(node) {
  if (node.cluster === "decision") return 1.25;
  if (node.cluster === "data_core") return 1.05;
  if (node.cluster === "unit") return 0.9;
  if (node.cluster === "external") return 1.15;
  if (node.cluster === "inherited") return 0.85;
  return 0.95;
}

function makeTextSprite(text, {
  fontSize = 25,
  color = "#172B4D",
  background = "rgba(255,255,255,.94)",
  border = "#CBD8E8",
  padX = 18,
  padY = 9,
  maxWidth = 360,
  heightWorld = 0.28,
} = {}) {
  const canvas = document.createElement("canvas");
  const scale = 2;
  const ctx = canvas.getContext("2d");
  ctx.font = `700 ${fontSize}px Inter, Segoe UI, sans-serif`;
  const clean = String(text || "").trim();
  const words = clean.split(/\s+/);
  const lines = [];
  let current = "";
  for (const word of words) {
    const next = current ? `${current} ${word}` : word;
    if (ctx.measureText(next).width > maxWidth && current) {
      lines.push(current);
      current = word;
    } else {
      current = next;
    }
  }
  if (current) lines.push(current);
  const lineHeight = Math.ceil(fontSize * 1.18);
  const textWidth = Math.max(24, ...lines.map((line) => ctx.measureText(line).width));
  const width = Math.min(520, Math.ceil(textWidth + padX * 2));
  const height = Math.ceil(lines.length * lineHeight + padY * 2);
  canvas.width = width * scale;
  canvas.height = height * scale;
  const c = canvas.getContext("2d");
  c.scale(scale, scale);
  c.font = `700 ${fontSize}px Inter, Segoe UI, sans-serif`;
  c.textBaseline = "middle";
  c.fillStyle = background;
  c.strokeStyle = border;
  c.lineWidth = 1.5;
  const radius = 12;
  c.beginPath();
  c.moveTo(radius, 0.75);
  c.lineTo(width - radius, 0.75);
  c.quadraticCurveTo(width - 0.75, 0.75, width - 0.75, radius);
  c.lineTo(width - 0.75, height - radius);
  c.quadraticCurveTo(width - 0.75, height - 0.75, width - radius, height - 0.75);
  c.lineTo(radius, height - 0.75);
  c.quadraticCurveTo(0.75, height - 0.75, 0.75, height - radius);
  c.lineTo(0.75, radius);
  c.quadraticCurveTo(0.75, 0.75, radius, 0.75);
  c.closePath();
  c.fill();
  c.stroke();
  c.fillStyle = color;
  c.textAlign = "center";
  lines.forEach((line, index) => {
    c.fillText(line, width / 2, padY + lineHeight * (index + 0.5));
  });
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.minFilter = THREE.LinearFilter;
  const material = new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, depthTest: false });
  const sprite = new THREE.Sprite(material);
  sprite.scale.set(heightWorld * (width / height), heightWorld, 1);
  sprite.renderOrder = 20;
  return sprite;
}

function disposeObject(object) {
  object.traverse((child) => {
    if (child.geometry) child.geometry.dispose();
    if (child.material) {
      const materials = Array.isArray(child.material) ? child.material : [child.material];
      for (const material of materials) {
        if (material.map) material.map.dispose();
        material.dispose();
      }
    }
  });
}

export default function EnterpriseMap3D({
  nodes,
  edges,
  positions,
  visibleLabels,
  lens,
  lensNodes,
  selectedId,
  neighborIds,
  running,
  onSelect,
  onFail,
}) {
  const hostRef = useRef(null);
  const apiRef = useRef(null);
  const latestRef = useRef({});
  latestRef.current = { nodes, edges, positions, visibleLabels, lens, lensNodes, selectedId, neighborIds, running, onSelect };

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: false, antialias: true, powerPreference: "high-performance" });
    } catch {
      onFail?.();
      return undefined;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0xeef4fb, 1);
    const canvas = renderer.domElement;
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Interactive 3D enterprise map. Drag to orbit; click a node to inspect it.");
    canvas.style.display = "block";
    canvas.style.width = "100%";
    canvas.style.height = "100%";
    canvas.style.touchAction = "none";
    canvas.style.cursor = "grab";
    host.appendChild(canvas);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xeef4fb);
    const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 100);
    const target = new THREE.Vector3(0, 0.16, 0.05);
    let yaw = 0;
    let pitch = 0.86;
    let radius = 13.5;
    let paused = false;
    let reduced = false;
    try { reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches; } catch { /* optional */ }

    scene.add(new THREE.HemisphereLight(0xffffff, 0xdfe9f5, 1.35));
    const sun = new THREE.DirectionalLight(0xffffff, 1.15);
    sun.position.set(6, 12, 8);
    scene.add(sun);
    scene.add(new THREE.AmbientLight(0xffffff, 0.35));

    const floor = new THREE.Mesh(
      new THREE.BoxGeometry(WORLD_W + 0.7, 0.12, WORLD_D + 0.6),
      new THREE.MeshStandardMaterial({ color: 0xf7fafc, roughness: 0.9, metalness: 0 }),
    );
    floor.position.y = -0.11;
    scene.add(floor);
    const grid = new THREE.GridHelper(WORLD_W, 20, 0xcfdbeb, 0xdfe8f2);
    grid.position.y = -0.04;
    grid.material.transparent = true;
    grid.material.opacity = 0.55;
    scene.add(grid);
    const glowDisc = new THREE.Mesh(
      new THREE.CircleGeometry(6.4, 64),
      new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.26, depthWrite: false }),
    );
    glowDisc.rotation.x = -Math.PI / 2;
    glowDisc.position.y = -0.035;
    scene.add(glowDisc);

    const content = new THREE.Group();
    scene.add(content);
    const labelGroup = new THREE.Group();
    scene.add(labelGroup);

    let nodeObjects = new Map();
    let edgeObjects = [];
    let hitTargets = [];
    let builtKey = "";
    let hoverId = null;
    let labelSignature = "";
    let selectedObj = null;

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

    function resize() {
      const width = Math.max(240, host.clientWidth || 900);
      const height = Math.max(240, host.clientHeight || 560);
      renderer.setSize(width, height, false);
      const aspect = width / height;
      camera.aspect = aspect;
      camera.fov = aspect < 1.95
        ? Math.min(58, THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(19)) * (1.95 / aspect))))
        : 38;
      camera.updateProjectionMatrix();
    }
    updateCamera();
    resize();
    const resizeObserver = typeof ResizeObserver !== "undefined" ? new ResizeObserver(resize) : null;
    resizeObserver?.observe(host);
    window.addEventListener("resize", resize);

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let pointerDown = false;
    let dragged = false;
    let lastX = 0;
    let lastY = 0;

    function pick(event) {
      const rect = canvas.getBoundingClientRect();
      pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      scene.updateMatrixWorld();
      const hits = raycaster.intersectObjects(hitTargets, false);
      return hits.length ? hits[0].object.userData.nodeId : null;
    }

    function applyStyles() {
      const data = latestRef.current;
      const lensSet = data.lensNodes;
      selectedObj = nodeObjects.get(data.selectedId) || null;
      for (const [id, obj] of nodeObjects) {
        const isSelected = id === data.selectedId;
        const isNeighbor = data.neighborIds?.has?.(id);
        const inLens = !lensSet || lensSet.has(id);
        const dim = (data.selectedId && !isSelected && !isNeighbor) || !inLens;
        const isHover = hoverId === id;
        const scale = isSelected ? 1.16 : isHover ? 1.09 : isNeighbor ? 1.04 : 1;
        obj.group.scale.setScalar(scale);
        obj.group.position.y = isSelected ? 0.08 : isHover ? 0.04 : 0;
        obj.base.material.opacity = dim ? 0.22 : 1;
        obj.base.material.transparent = dim;
        obj.stem.material.opacity = dim ? 0.16 : 0.8;
        obj.stem.material.transparent = dim;
        obj.card.material.opacity = dim ? 0.28 : 1;
        obj.card.material.transparent = dim;
        obj.label.material.opacity = dim ? 0.16 : 1;
        obj.ring.visible = isSelected;
        if (obj.ring.material) {
          obj.ring.material.opacity = isSelected ? 0.95 : 0;
        }
      }
      for (const obj of edgeObjects) {
        const lensOk = data.lens === "all" || obj.lens === data.lens;
        const connected = data.selectedId && (obj.from === data.selectedId || obj.to === data.selectedId);
        const dimmed = !lensOk || (data.selectedId && !connected);
        obj.mesh.material.opacity = dimmed ? (lensOk ? 0.07 : 0.02) : connected ? 0.95 : 0.38;
        const animated = data.running && !dimmed && obj.state !== "blocked";
        for (const particle of obj.particles) {
          particle.visible = animated && !reduced;
        }
      }
    }

    function rebuildLabels() {
      const labels = latestRef.current.visibleLabels || [];
      const signature = labels.map((edge) => `${edge.id}:${edge.labelText}`).join("|");
      if (signature === labelSignature) return;
      labelSignature = signature;
      for (const child of [...labelGroup.children]) {
        if (child.material?.map) child.material.map.dispose();
        child.material?.dispose();
        labelGroup.remove(child);
      }
      for (const edge of labels) {
        const [x, z] = boardToWorld(edge.mx, edge.my);
        const sprite = makeTextSprite(edge.labelText, {
          fontSize: 21,
          color: edge.state === "legacy" ? "#5E6B81" : edge.lens === "material" ? "#7F5F01" : "#0055CC",
          background: "rgba(255,255,255,.94)",
          border: edge.lens === "material" ? "#F0D491" : "#B9D4FF",
          maxWidth: 300,
          heightWorld: 0.22,
        });
        sprite.position.set(x, 0.62, z);
        sprite.renderOrder = 21;
        labelGroup.add(sprite);
      }
    }

    function rebuild(data) {
      const staticKey = [
        data.nodes.map((n) => n.id).join(","),
        data.edges.map((e) => `${e.id}:${e.from}:${e.to}:${e.color || ""}`).join(","),
      ].join("|");
      if (staticKey === builtKey) return;
      builtKey = staticKey;
      labelSignature = "";
      for (const child of [...content.children]) {
        disposeObject(child);
        content.remove(child);
      }
      nodeObjects = new Map();
      edgeObjects = [];
      hitTargets = [];
      selectedObj = null;

      for (const node of data.nodes) {
        const position = data.positions?.[node.id];
        if (!position) continue;
        const [x, z] = boardToWorld(position.x, position.y);
        const h = nodeHeight(node);
        const accent = nodeAccent(node);
        const group = new THREE.Group();
        group.position.set(x, 0, z);

        const base = new THREE.Mesh(
          new THREE.CylinderGeometry(0.21, 0.25, 0.07, 20),
          new THREE.MeshStandardMaterial({ color: accent, emissive: accent, emissiveIntensity: 0.25, roughness: 0.45, metalness: 0.2 }),
        );
        base.position.y = 0.06;
        group.add(base);

        const stem = new THREE.Mesh(
          new THREE.CylinderGeometry(0.012, 0.016, h, 8),
          new THREE.MeshBasicMaterial({ color: 0xa9b9cc, transparent: true, opacity: 0.8 }),
        );
        stem.position.y = h / 2 + 0.08;
        group.add(stem);

        const width = nodeWidth(node);
        const card = new THREE.Mesh(
          new THREE.BoxGeometry(width, 0.24, 0.14),
          new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.35, metalness: 0.15, emissive: accent, emissiveIntensity: 0.06 }),
        );
        card.position.y = h + 0.17;
        group.add(card);

        const ring = new THREE.Mesh(
          new THREE.TorusGeometry(0.3, 0.026, 8, 36),
          new THREE.MeshBasicMaterial({ color: 0x0c66e4, transparent: true, opacity: 0.95, depthWrite: false }),
        );
        ring.rotation.x = -Math.PI / 2;
        ring.position.y = 0.11;
        ring.visible = false;
        group.add(ring);

        const label = makeTextSprite(node.short_label || node.label, {
          fontSize: 24,
          color: "#172B4D",
          background: "rgba(255,255,255,.94)",
          border: node.cluster === "decision" ? "#C7B8FF" : node.status === "planned" ? "#85B8FF" : "#D5DEEA",
          heightWorld: 0.26,
        });
        label.position.y = h + 0.47;
        group.add(label);

        const hit = new THREE.Mesh(
          new THREE.CylinderGeometry(0.34, 0.34, h + 0.7, 12),
          new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.001, depthWrite: false }),
        );
        hit.position.y = (h + 0.7) / 2;
        hit.userData.nodeId = node.id;
        group.add(hit);
        hitTargets.push(hit);

        content.add(group);
        nodeObjects.set(node.id, { group, base, stem, card, label, ring, hit, node });
      }

      const sharedParticleGeo = new THREE.SphereGeometry(0.05, 10, 10);
      for (const edge of data.edges) {
        const [sx, sz] = boardToWorld(edge.sx, edge.sy);
        const [cx, cz] = boardToWorld(edge.cx, edge.cy);
        const [tx, tz] = boardToWorld(edge.tx, edge.ty);
        const start = new THREE.Vector3(sx, 0.13, sz);
        const control = new THREE.Vector3(cx, 0.54, cz);
        const end = new THREE.Vector3(tx, 0.13, tz);
        const curve = new THREE.QuadraticBezierCurve3(start, control, end);
        const color = edge.color || LENS_COLOR[edge.state] || LENS_COLOR[edge.lens] || LENS_COLOR.data;
        const mesh = new THREE.Mesh(
          new THREE.TubeGeometry(curve, 22, edge.state === "blocked" ? 0.011 : 0.017, 5, false),
          new THREE.MeshBasicMaterial({
            color: hexColor(color),
            transparent: true,
            opacity: 0.38,
            depthWrite: false,
          }),
        );
        mesh.renderOrder = 2;
        content.add(mesh);
        const particles = [];
        for (let p = 0; p < 2; p += 1) {
          const particle = new THREE.Mesh(
            sharedParticleGeo,
            new THREE.MeshBasicMaterial({ color: hexColor(color), transparent: true, opacity: 0.95, depthWrite: false }),
          );
          particle.visible = false;
          particle.renderOrder = 4;
          content.add(particle);
          particles.push(particle);
        }
        edgeObjects.push({
          mesh, curve, particles, lens: edge.lens, state: edge.state, from: edge.from, to: edge.to, index: edge.index || 0,
        });
      }
      applyStyles();
      rebuildLabels();
    }

    function update(data) {
      paused = !data.running;
      rebuild(data);
      rebuildLabels();
      applyStyles();
    }
    apiRef.current = { update };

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
          pitch = Math.max(0.35, Math.min(1.28, pitch + dy * 0.0035));
          updateCamera();
          lastX = event.clientX;
          lastY = event.clientY;
        }
        return;
      }
      const id = pick(event);
      if (id !== hoverId) {
        hoverId = id;
        applyStyles();
      }
      canvas.style.cursor = id ? "pointer" : "grab";
    }
    function onPointerUp(event) {
      if (!pointerDown) return;
      pointerDown = false;
      try { canvas.releasePointerCapture(event.pointerId); } catch { /* optional */ }
      if (!dragged) {
        const id = pick(event);
        if (id) latestRef.current.onSelect?.(id);
      }
      canvas.style.cursor = hoverId ? "pointer" : "grab";
      dragged = false;
    }
    function onPointerLeave() {
      if (hoverId) {
        hoverId = null;
        applyStyles();
      }
    }
    function onWheel(event) {
      event.preventDefault();
      radius = Math.max(8, Math.min(18, radius + event.deltaY * 0.006));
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
    function frame(now) {
      const delta = Math.min(0.05, (now - last) / 1000 || 0);
      last = now;
      elapsed += delta;
      const connected = canvas.isConnected;
      if (connected) {
        if (!paused && !reduced) {
          for (const obj of edgeObjects) {
            for (let i = 0; i < obj.particles.length; i += 1) {
              const particle = obj.particles[i];
              if (!particle.visible) continue;
              const duration = obj.lens === "material" ? 4.2 : obj.state === "legacy" ? 6.0 : 3.6;
              const t = ((elapsed / duration) + obj.index * 0.13 + i * 0.5) % 1;
              particle.position.copy(obj.curve.getPoint(t));
            }
          }
        }
        if (selectedObj && !reduced) {
          const pulseScale = 1 + Math.sin(elapsed * 3.4) * 0.04;
          if (selectedObj.ring.visible) selectedObj.ring.scale.setScalar(pulseScale);
        }
        renderer.render(scene, camera);
      }
      raf = requestAnimationFrame(frame);
    }
    raf = requestAnimationFrame(frame);

    function dispose() {
      cancelAnimationFrame(raf);
      resizeObserver?.disconnect();
      window.removeEventListener("resize", resize);
      canvas.removeEventListener("pointerdown", onPointerDown);
      canvas.removeEventListener("pointermove", onPointerMove);
      canvas.removeEventListener("pointerup", onPointerUp);
      canvas.removeEventListener("pointercancel", onPointerUp);
      canvas.removeEventListener("pointerleave", onPointerLeave);
      canvas.removeEventListener("wheel", onWheel);
      disposeObject(scene);
      renderer.dispose();
      if (canvas.parentElement === host) host.removeChild(canvas);
      if (apiRef.current) apiRef.current = null;
    }

    // Initial data
    if (latestRef.current.nodes) {
      apiRef.current?.update(latestRef.current);
    }

    const onContextLost = (event) => {
      event.preventDefault();
      onFail?.();
    };
    canvas.addEventListener("webglcontextlost", onContextLost);

    return () => {
      canvas.removeEventListener("webglcontextlost", onContextLost);
      dispose();
    };
    // Scene lifecycle is intentionally mount-only; prop updates flow through apiRef.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    apiRef.current?.update({ nodes, edges, positions, visibleLabels, lens, lensNodes, selectedId, neighborIds, running });
  }, [nodes, edges, positions, visibleLabels, lens, lensNodes, selectedId, neighborIds, running]);

  return <div className="em-map3d" ref={hostRef} />;
}
