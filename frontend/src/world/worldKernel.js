import * as THREE from "three";

// Shared orbit / renderer / picking / label kernel for the 3D living-cutaway
// screens. Screens own their scene content and callbacks; the kernel owns the
// WebGL lifecycle, camera, pointer interactions, resizing and disposal.

export function makeLabel(text, {
  fontSize = 22,
  color = "#172B4D",
  background = "rgba(255,255,255,.94)",
  border = "#CBD8E8",
  padX = 14,
  padY = 8,
  maxWidth = 320,
  heightWorld = 0.25,
  circle = false,
} = {}) {
  const canvas = document.createElement("canvas");
  const scale = 2;
  const measure = canvas.getContext("2d");
  measure.font = `700 ${fontSize}px Inter, Segoe UI, sans-serif`;
  const clean = String(text || "").trim();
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
  const width = circle ? Math.max(fontSize * 1.65, 42) : Math.min(480, Math.ceil(textWidth + padX * 2));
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
  sprite.scale.set(heightWorld * (width / height), heightWorld, 1);
  sprite.renderOrder = 30;
  return sprite;
}

export function disposeObject(object) {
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

export function createStage(host, {
  target = [0, 2, 0],
  fov = 40,
  yaw = 0,
  pitch = 0.9,
  radius = 15,
  minRadius = 6,
  maxRadius = 24,
  maxPolar = 1.38,
  minPolar = 0.28,
  background = 0xeef4fb,
  onPick,
  onHover,
  onFail,
} = {}) {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ alpha: false, antialias: true, powerPreference: "high-performance" });
  } catch {
    onFail?.();
    return null;
  }
  host.appendChild(renderer.domElement);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(background, 1);
  const canvas = renderer.domElement;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", "Interactive 3D living cutaway of the firm. Drag to orbit, scroll to zoom, click an object to inspect it.");
  canvas.style.display = "block";
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  canvas.style.touchAction = "none";
  canvas.style.cursor = "grab";

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(background);
  const camera = new THREE.PerspectiveCamera(fov, 1, 0.1, 120);

  const state = {
    target: new THREE.Vector3(...target),
    yaw,
    pitch,
    radius,
    goalTarget: new THREE.Vector3(...target),
    goalYaw: yaw,
    goalPitch: pitch,
    goalRadius: radius,
    tuning: false,
  };
  let reduced = false;
  try { reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches; } catch { /* optional */ }
  let targets = [];
  let hovered = null;
  let frameFn = null;
  let raf = 0;
  let alive = true;
  let last = performance.now();
  let elapsed = 0;
  let lastW = 0;
  let lastH = 0;
  let pointerDown = false;
  let dragged = false;
  let lastX = 0;
  let lastY = 0;
  const activePointers = new Map();
  let pinching = false;
  let pinchStartDistance = 0;
  let pinchStartRadius = radius;

  function applyCamera() {
    const cp = Math.cos(state.pitch);
    const sp = Math.sin(state.pitch);
    camera.position.set(
      state.target.x + Math.sin(state.yaw) * sp * state.radius,
      state.target.y + cp * state.radius,
      state.target.z + Math.cos(state.yaw) * sp * state.radius,
    );
    camera.lookAt(state.target);
  }
  function resize(w, h) {
    renderer.setSize(w, h, false);
    const aspect = w / h;
    camera.aspect = aspect;
    camera.fov = aspect < 1.7 ? Math.min(58, (fov * 1.7) / aspect) : fov;
    camera.updateProjectionMatrix();
  }
  applyCamera();

  scene.add(new THREE.HemisphereLight(0xffffff, 0xdfe9f5, 1.35));
  const sun = new THREE.DirectionalLight(0xffffff, 1.1);
  sun.position.set(6, 12, 8);
  scene.add(sun);
  scene.add(new THREE.AmbientLight(0xffffff, 0.38));

  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  function pick(event) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height || !targets.length) return null;
    pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    scene.updateMatrixWorld();
    const hits = raycaster.intersectObjects(targets, false);
    return hits.length ? hits[0].object.userData : null;
  }

  function pointerDistance() {
    const points = [...activePointers.values()];
    if (points.length < 2) return 0;
    return Math.hypot(points[0].x - points[1].x, points[0].y - points[1].y);
  }
  function onPointerDown(event) {
    activePointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    try { canvas.setPointerCapture(event.pointerId); } catch { /* optional */ }
    if (activePointers.size === 2) {
      // Two fingers: pinch to zoom. Suppress orbit and tap selection for this gesture.
      pinching = true;
      pointerDown = false;
      dragged = true;
      pinchStartDistance = pointerDistance();
      pinchStartRadius = state.goalRadius;
      canvas.style.cursor = "grabbing";
      return;
    }
    if (activePointers.size > 2) return;
    pointerDown = true;
    dragged = false;
    lastX = event.clientX;
    lastY = event.clientY;
    canvas.style.cursor = "grabbing";
  }
  function onPointerMove(event) {
    if (activePointers.has(event.pointerId)) {
      activePointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    }
    if (pinching) {
      const distance = pointerDistance();
      if (pinchStartDistance > 0 && distance > 0) {
        state.goalRadius = Math.max(minRadius, Math.min(maxRadius, pinchStartRadius * (pinchStartDistance / distance)));
        state.radius = state.goalRadius;
        applyCamera();
      }
      return;
    }
    if (pointerDown) {
      const dx = event.clientX - lastX;
      const dy = event.clientY - lastY;
      if (Math.abs(dx) + Math.abs(dy) > 3) dragged = true;
      if (dragged) {
        state.yaw -= dx * 0.0045;
        state.pitch = Math.max(minPolar, Math.min(maxPolar, state.pitch + dy * 0.0035));
        state.goalYaw = state.yaw;
        state.goalPitch = state.pitch;
        state.tuning = true;
        lastX = event.clientX;
        lastY = event.clientY;
        applyCamera();
      }
      return;
    }
    const data = pick(event);
    if (data !== hovered) {
      hovered = data;
      onHover?.(data);
    }
    canvas.style.cursor = data ? "pointer" : "grab";
  }
  function onPointerUp(event) {
    activePointers.delete(event.pointerId);
    try { canvas.releasePointerCapture(event.pointerId); } catch { /* optional */ }
    if (pinching) {
      // Wait until all fingers are lifted so the ending pinch does not count as a tap.
      if (activePointers.size < 2) pinching = false;
      pointerDown = false;
      dragged = false;
      canvas.style.cursor = hovered ? "pointer" : "grab";
      return;
    }
    if (!pointerDown) return;
    pointerDown = false;
    if (!dragged) {
      const data = pick(event);
      if (data) onPick?.(data);
    }
    canvas.style.cursor = hovered ? "pointer" : "grab";
    dragged = false;
  }
  function onPointerLeave() {
    if (hovered) {
      hovered = null;
      onHover?.(null);
    }
  }
  function onWheel(event) {
    event.preventDefault();
    state.goalRadius = Math.max(minRadius, Math.min(maxRadius, state.goalRadius + event.deltaY * 0.007));
    state.radius = state.goalRadius;
    applyCamera();
  }
  canvas.addEventListener("pointerdown", onPointerDown);
  canvas.addEventListener("pointermove", onPointerMove);
  canvas.addEventListener("pointerup", onPointerUp);
  canvas.addEventListener("pointercancel", onPointerUp);
  canvas.addEventListener("pointerleave", onPointerLeave);
  canvas.addEventListener("wheel", onWheel, { passive: false });

  function setPose(pose, immediate = false) {
    if (pose.target) state.goalTarget.set(...pose.target);
    if (pose.yaw != null) state.goalYaw = pose.yaw;
    if (pose.pitch != null) state.goalPitch = pose.pitch;
    if (pose.radius != null) state.goalRadius = pose.radius;
    state.tuning = true;
    if (immediate) {
      if (pose.target) state.target.set(...pose.target);
      state.yaw = state.goalYaw;
      state.pitch = state.goalPitch;
      state.radius = state.goalRadius;
      applyCamera();
    }
  }

  function frame(now) {
    if (!alive) return;
    const delta = Math.max(0, Math.min(0.05, (now - last) / 1000 || 0));
    last = now;
    elapsed += delta;
    if (canvas.isConnected) {
      const w = canvas.clientWidth;
      const h = canvas.clientHeight;
      if (w && h && (w !== lastW || h !== lastH)) {
        lastW = w;
        lastH = h;
        resize(w, h);
      }
      if (state.tuning) {
        const k = reduced ? 1 : 0.12;
        state.target.lerp(state.goalTarget, k);
        state.yaw += (state.goalYaw - state.yaw) * k;
        state.pitch += (state.goalPitch - state.pitch) * k;
        state.radius += (state.goalRadius - state.radius) * k;
        if (
          state.target.distanceTo(state.goalTarget) < 0.005
          && Math.abs(state.yaw - state.goalYaw) < 0.002
          && Math.abs(state.pitch - state.goalPitch) < 0.002
          && Math.abs(state.radius - state.goalRadius) < 0.01
        ) {
          state.target.copy(state.goalTarget);
          state.yaw = state.goalYaw;
          state.pitch = state.goalPitch;
          state.radius = state.goalRadius;
          state.tuning = false;
        }
        applyCamera();
      }
      frameFn?.(elapsed, delta, reduced);
      renderer.render(scene, camera);
    }
    raf = requestAnimationFrame(frame);
  }
  raf = requestAnimationFrame(frame);

  const onContextLost = (event) => {
    event.preventDefault();
    onFail?.();
  };
  canvas.addEventListener("webglcontextlost", onContextLost);

  return {
    scene,
    camera,
    canvas,
    renderer,
    state,
    reduced,
    setTargets(next) { targets = Array.isArray(next) ? next : []; },
    setFrame(fn) { frameFn = fn; },
    setPose,
    dispose() {
      alive = false;
      cancelAnimationFrame(raf);
      canvas.removeEventListener("pointerdown", onPointerDown);
      canvas.removeEventListener("pointermove", onPointerMove);
      canvas.removeEventListener("pointerup", onPointerUp);
      canvas.removeEventListener("pointercancel", onPointerUp);
      canvas.removeEventListener("pointerleave", onPointerLeave);
      canvas.removeEventListener("wheel", onWheel);
      canvas.removeEventListener("webglcontextlost", onContextLost);
      if (canvas.parentElement === host) host.removeChild(canvas);
      renderer.dispose();
    },
  };
}
