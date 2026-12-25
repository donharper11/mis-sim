/* eslint-disable react/prop-types */
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

const STATUS_COLORS = {
  live: 0x36b37e,
  planned: 0x0c66e4,
  inherited: 0x8993a4,
  available: 0x7a869a,
  locked: 0xe2a03f,
  blocked: 0xe2a03f,
};
const EDGE_COLORS = {
  material: 0xf5a623,
  data: 0x0c66e4,
  master: 0x0c66e4,
  decisions: 0x7b61ff,
  platform: 0x7a869a,
  blocked: 0xe2a03f,
  legacy: 0x8e9aaf,
};
const CLUSTER_Y = {
  external: 0.9, unit: 0.35, operations: 0.45, data_core: 1.35,
  analytics: 1.15, platform: 0.55, inherited: 0.25, decision: 2.0,
};
const CLUSTER_Z = {
  external: -3.8, unit: -3.0, operations: -2.2, data_core: -0.9,
  analytics: 0.2, platform: 1.5, inherited: 2.6, decision: -0.4,
};

function nodeSize(kind) {
  if (kind === "decision") return [1.35, 0.72, 0.86];
  if (kind === "unit") return [1.05, 0.5, 0.62];
  if (kind === "inherited") return [0.94, 0.42, 0.54];
  if (kind === "external") return [0.92, 0.38, 0.46];
  return [1.06, 0.58, 0.7];
}

function statusColor(status) {
  if (status === "blocked") return STATUS_COLORS.blocked;
  if (status === "live") return STATUS_COLORS.live;
  if (status === "planned") return STATUS_COLORS.planned;
  if (status === "inherited") return STATUS_COLORS.inherited;
  if (status === "locked") return STATUS_COLORS.locked;
  return STATUS_COLORS.available;
}

function edgeColor(edge) {
  if (edge.state === "blocked") return EDGE_COLORS.blocked;
  if (edge.state === "legacy") return EDGE_COLORS.legacy;
  return EDGE_COLORS[edge.lens] || EDGE_COLORS.data;
}

function layout3D(node, position) {
  const [w, h, d] = nodeSize(node.kind);
  const x = ((Number(position?.x) || 520) - 520) / 62;
  const z = ((Number(position?.y) || 310) - 310) / 62 + (CLUSTER_Z[node.cluster] || 0) * 0.35;
  const y = (CLUSTER_Y[node.cluster] || 0.7) + 0.35;
  return { x, y, z, w, h, d };
}

function makeNodeLabel(node, selected = false) {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 132;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, 512, 132);
  ctx.fillStyle = "rgba(7, 21, 39, 0.9)";
  ctx.beginPath();
  ctx.moveTo(28, 8);
  ctx.lineTo(484, 8);
  ctx.quadraticCurveTo(510, 8, 510, 34);
  ctx.lineTo(510, 98);
  ctx.quadraticCurveTo(510, 124, 484, 124);
  ctx.lineTo(28, 124);
  ctx.quadraticCurveTo(2, 124, 2, 98);
  ctx.lineTo(2, 34);
  ctx.quadraticCurveTo(2, 8, 28, 8);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = selected ? "#79c1ff" : "rgba(122, 172, 226, 0.52)";
  ctx.lineWidth = selected ? 6 : 3;
  ctx.stroke();
  ctx.fillStyle = selected ? "#9bd3ff" : "#74b7f0";
  ctx.font = "800 24px Inter, system-ui, sans-serif";
  ctx.fillText(String(node.tile || "NODE").toUpperCase(), 28, 48);
  ctx.fillStyle = "#eef7ff";
  ctx.font = "700 30px Inter, system-ui, sans-serif";
  const label = String(node.short_label || node.label || node.id || "");
  const clipped = label.length > 27 ? `${label.slice(0, 26)}…` : label;
  ctx.fillText(clipped, 28, 89);
  ctx.fillStyle = "#9cb5d2";
  ctx.font = "600 20px Inter, system-ui, sans-serif";
  ctx.fillText(String(node.status_label || node.status || "").toUpperCase(), 28, 114);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

export default function EnterpriseMap3D({ nodes, edges, positions, selectedId, lens = "all", running = true, onSelect }) {
  const containerRef = useRef(null);
  const onSelectRef = useRef(onSelect);
  const stateRef = useRef({ selectedId, lens, running });
  const [failed, setFailed] = useState(false);
  onSelectRef.current = onSelect;
  stateRef.current = { selectedId, lens, running };

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !nodes.length) return undefined;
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
    setFailed(false);
    const reducedMotion = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x061829, 0.028);
    const camera = new THREE.PerspectiveCamera(43, 1, 0.1, 160);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.1;
    const canvas = renderer.domElement;
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Enterprise map 3D view. Drag to orbit, scroll to zoom, and click a node to inspect it.");
    container.appendChild(canvas);

    scene.add(new THREE.HemisphereLight(0xc4e3ff, 0x0a1b2b, 1.25));
    const key = new THREE.DirectionalLight(0xffffff, 2.0);
    key.position.set(6, 12, 8);
    scene.add(key);
    const fill = new THREE.PointLight(0x3fa6ff, 26, 40, 2);
    fill.position.set(-8, 7, 6);
    scene.add(fill);
    const back = new THREE.PointLight(0x7b61ff, 16, 34, 2);
    back.position.set(7, 4, -9);
    scene.add(back);

    const group = new THREE.Group();
    scene.add(group);
    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(14, 64),
      new THREE.MeshStandardMaterial({ color: 0x0c2945, metalness: 0.45, roughness: 0.62, transparent: true, opacity: 0.72 }),
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.35;
    group.add(floor);
    const grid = new THREE.GridHelper(30, 28, 0x3d7cb8, 0x1a4268);
    grid.position.y = -0.31;
    if (grid.material) {
      grid.material.transparent = true;
      grid.material.opacity = 0.3;
    }
    group.add(grid);

    const nodeMap = new Map();
    const nodeMeshes = [];
    for (const node of nodes) {
      const pos = layout3D(node, positions[node.id]);
      const color = statusColor(node.status);
      const geometry = new THREE.BoxGeometry(pos.w, pos.h, pos.d);
      const material = new THREE.MeshStandardMaterial({
        color: 0x152e4b,
        metalness: 0.55,
        roughness: 0.3,
        emissive: color,
        emissiveIntensity: node.status === "live" || node.status === "planned" ? 0.55 : 0.22,
        transparent: true,
        opacity: 1,
      });
      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(pos.x, pos.y, pos.z);
      mesh.userData.nodeId = node.id;
      group.add(mesh);
      const edgesGeo = new THREE.EdgesGeometry(geometry);
      const edgesLine = new THREE.LineSegments(edgesGeo, new THREE.LineBasicMaterial({ color: 0xa9d8ff, transparent: true, opacity: 0.32 }));
      edgesLine.position.copy(mesh.position);
      group.add(edgesLine);
      const labelTexture = makeNodeLabel(node, false);
      const labelMaterial = new THREE.SpriteMaterial({ map: labelTexture, transparent: true, depthWrite: false, opacity: 0.94 });
      const label = new THREE.Sprite(labelMaterial);
      label.position.set(pos.x, pos.y + 0.72, pos.z);
      label.scale.set(2.45, 0.63, 1);
      group.add(label);
      const nodeEntry = {
        node, mesh, edgesLine, label, labelTexture, labelMaterial,
        baseEmissive: node.status === "live" || node.status === "planned" ? 0.55 : 0.22,
      };
      nodeMap.set(node.id, nodeEntry);
      nodeMeshes.push(mesh);
    }

    const edgeEntries = [];
    edges.forEach((edge, index) => {
      const source = nodeMap.get(edge.from);
      const target = nodeMap.get(edge.to);
      if (!source || !target) return;
      const start = source.mesh.position.clone();
      const end = target.mesh.position.clone();
      const mid = start.clone().add(end).multiplyScalar(0.5);
      mid.y += 0.55 + (index % 4) * 0.12;
      const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
      const geometry = new THREE.BufferGeometry().setFromPoints(curve.getPoints(12));
      const color = edgeColor(edge);
      const material = new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.45 });
      const line = new THREE.Line(geometry, material);
      group.add(line);
      const pulse = new THREE.Mesh(
        new THREE.SphereGeometry(edge.state === "blocked" ? 0.055 : 0.075, 10, 8),
        new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.95, toneMapped: false }),
      );
      pulse.position.copy(curve.getPoint(0));
      group.add(pulse);
      edgeEntries.push({ edge, curve, line, pulse, index, material, pulseMaterial: pulse.material });
    });

    const neighborSetFor = (selected) => {
      const set = new Set();
      if (!selected) return set;
      for (const edge of edges) {
        if (edge.from === selected) set.add(edge.to);
        if (edge.to === selected) set.add(edge.from);
      }
      return set;
    };
    const lensNodeSet = (currentLens) => {
      if (!currentLens || currentLens === "all") return null;
      const set = new Set();
      for (const edge of edges) {
        if (edge.lens === currentLens) { set.add(edge.from); set.add(edge.to); }
      }
      return set;
    };

    let alive = true;
    let raf = 0;
    let yaw = 0.42;
    let pitch = 0.52;
    let distance = 21;
    let dragging = false;
    let moved = 0;
    let lastX = 0;
    let lastY = 0;
    let downX = 0;
    let downY = 0;
    const target = new THREE.Vector3(0, 1.1, 0);
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const clock = new THREE.Clock();

    const setCamera = () => {
      const cosPitch = Math.cos(pitch);
      camera.position.set(
        target.x + Math.sin(yaw) * Math.cos(pitch) * distance,
        target.y + Math.sin(pitch) * distance,
        target.z + Math.cos(yaw) * cosPitch * distance,
      );
      camera.lookAt(target);
    };

    const resize = () => {
      const width = Math.max(container.clientWidth, 1);
      const height = Math.max(container.clientHeight, 1);
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    };

    const hitNode = (clientX, clientY) => {
      const rect = canvas.getBoundingClientRect();
      pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(nodeMeshes, false);
      return hits.length ? hits[0].object.userData.nodeId : null;
    };

    const applyState = (t) => {
      const { selectedId: selected, lens: currentLens, running: pulseOn } = stateRef.current;
      const neighbors = neighborSetFor(selected);
      const lensNodes = lensNodeSet(currentLens);
      for (const entry of nodeMap.values()) {
        const { node, mesh, edgesLine, label, labelMaterial, baseEmissive } = entry;
        const isSelected = selected === node.id;
        const isNeighbor = neighbors.has(node.id);
        const isDim = Boolean(selected && !isSelected && !isNeighbor) || Boolean(lensNodes && !lensNodes.has(node.id));
        const scale = isSelected ? 1.24 : (isNeighbor ? 1.07 : 1);
        mesh.scale.setScalar(scale);
        edgesLine.scale.setScalar(scale);
        mesh.material.opacity = isDim ? 0.2 : 1;
        edgesLine.material.opacity = isDim ? 0.08 : (isSelected ? 0.92 : 0.34);
        mesh.material.emissiveIntensity = isDim ? 0.04 : (isSelected ? 1.5 : (isNeighbor ? baseEmissive + 0.45 : baseEmissive));
        if (!reducedMotion && pulseOn && !isDim) {
          mesh.material.emissiveIntensity += Math.sin(t * 2.3 + (mesh.position.x + mesh.position.z) * 0.22) * 0.09;
        }
        if (isSelected) mesh.position.y = entry.nodeY ?? mesh.position.y;
        labelMaterial.opacity = isDim ? 0.16 : (isSelected ? 1 : 0.9);
        const labelScale = isSelected ? 1.14 : (isNeighbor ? 1.03 : 1);
        label.scale.set(2.45 * labelScale, 0.63 * labelScale, 1);
      }
      for (const entry of edgeEntries) {
        const { edge, material, pulse, pulseMaterial, curve, index } = entry;
        const lensOk = currentLens === "all" || edge.lens === currentLens;
        const connected = Boolean(selected && (edge.from === selected || edge.to === selected));
        const dimmed = !lensOk || Boolean(selected && !connected);
        material.opacity = dimmed ? (lensOk ? 0.1 : 0.025) : connected ? 0.98 : 0.48;
        pulseMaterial.opacity = dimmed ? 0 : (edge.state === "legacy" ? 0.65 : 0.95);
        pulse.visible = pulseOn && !dimmed && edge.state !== "blocked";
        if (pulse.visible) {
          const travel = reducedMotion ? 0.5 : ((t * (edge.lens === "material" ? 0.2 : 0.17) + index * 0.13) % 1);
          pulse.position.copy(curve.getPoint(travel));
          const s = connected ? 1.45 : 1;
          pulse.scale.setScalar(s);
        }
      }
      // Keep floor ring slowly alive as a subtle navigational cue.
      if (!reducedMotion) {
        floor.material.emissiveIntensity = 0.4 + Math.sin(t * 1.4) * 0.1;
      }
    };

    const renderFrame = () => {
      if (!alive) return;
      const t = clock.getElapsedTime();
      if (!reducedMotion && !dragging) yaw += 0.0007;
      setCamera();
      applyState(t);
      renderer.render(scene, camera);
    };
    const animate = () => {
      renderFrame();
      raf = requestAnimationFrame(animate);
    };

    const onPointerDown = (event) => {
      dragging = true;
      moved = 0;
      downX = event.clientX;
      downY = event.clientY;
      lastX = event.clientX;
      lastY = event.clientY;
      canvas.style.cursor = "grabbing";
      try { canvas.setPointerCapture(event.pointerId); } catch { /* optional */ }
    };
    const onPointerMove = (event) => {
      if (!dragging) {
        const hit = hitNode(event.clientX, event.clientY);
        canvas.style.cursor = hit ? "pointer" : "grab";
        return;
      }
      const dx = event.clientX - lastX;
      const dy = event.clientY - lastY;
      moved += Math.abs(dx) + Math.abs(dy);
      yaw -= dx * 0.006;
      pitch = Math.max(0.16, Math.min(1.12, pitch + dy * 0.004));
      lastX = event.clientX;
      lastY = event.clientY;
      if (reducedMotion) renderFrame();
    };
    const onPointerUp = (event) => {
      if (!dragging) return;
      dragging = false;
      canvas.style.cursor = "grab";
      try { canvas.releasePointerCapture(event.pointerId); } catch { /* optional */ }
      if (moved < 6 && Math.abs(event.clientX - downX) < 6 && Math.abs(event.clientY - downY) < 6) {
        const id = hitNode(event.clientX, event.clientY);
        if (id) onSelectRef.current?.(id);
      }
    };
    const onWheel = (event) => {
      event.preventDefault();
      distance = Math.max(10, Math.min(38, distance + event.deltaY * 0.012));
      if (reducedMotion) renderFrame();
    };
    const onPointerLeave = () => {
      if (!dragging) canvas.style.cursor = "grab";
    };

    canvas.style.cursor = "grab";
    canvas.addEventListener("pointerdown", onPointerDown);
    canvas.addEventListener("pointermove", onPointerMove);
    canvas.addEventListener("pointerup", onPointerUp);
    canvas.addEventListener("pointercancel", onPointerUp);
    canvas.addEventListener("pointerleave", onPointerLeave);
    canvas.addEventListener("wheel", onWheel, { passive: false });
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(resize);
    if (observer) observer.observe(container);
    window.addEventListener("resize", resize);
    resize();
    setCamera();

    if (reducedMotion) renderFrame();
    raf = requestAnimationFrame(animate);

    return () => {
      alive = false;
      cancelAnimationFrame(raf);
      observer?.disconnect();
      window.removeEventListener("resize", resize);
      canvas.removeEventListener("pointerdown", onPointerDown);
      canvas.removeEventListener("pointermove", onPointerMove);
      canvas.removeEventListener("pointerup", onPointerUp);
      canvas.removeEventListener("pointercancel", onPointerUp);
      canvas.removeEventListener("pointerleave", onPointerLeave);
      canvas.removeEventListener("wheel", onWheel);
      if (canvas.parentElement === container) container.removeChild(canvas);
      for (const entry of nodeMap.values()) entry.labelTexture.dispose();
      scene.traverse((object) => {
        if (object.geometry) object.geometry.dispose();
        const materials = Array.isArray(object.material) ? object.material : (object.material ? [object.material] : []);
        materials.forEach((material) => material.dispose());
      });
      renderer.dispose();
    };
  }, [nodes, edges, positions]);

  if (failed) {
    return (
      <div className="em-3d-fallback">
        <strong>3D view is unavailable in this browser</strong>
        <span>Switch back to the 2D map to inspect every node and flow.</span>
      </div>
    );
  }
  return (
    <div className="em-3d-wrap" ref={containerRef}>
      <span className="em-3d-hint-pill">Drag to orbit · scroll to zoom · click a node</span>
    </div>
  );
}
