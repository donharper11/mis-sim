import * as THREE from "three";

// Shared orbit / renderer / picking / label kernel for the 3D living-cutaway
// screens. Screens own their scene content and callbacks; the kernel owns the
// WebGL lifecycle, camera, pointer interactions, resizing and disposal.
//
// Rendering lessons carried over from Drone Pass: an image-based studio
// environment, tone mapping, real shadows on the key light, a capped pixel
// budget, and adaptive resolution when frame pacing slips.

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
  const material = new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, depthTest: false, fog: false });
  const sprite = new THREE.Sprite(material);
  sprite.scale.set(heightWorld * (width / height), heightWorld, 1);
  sprite.renderOrder = 30;
  return sprite;
}

export function disposeObject(object) {
  const geometries = new Set();
  const materials = new Set();
  const textures = new Set();
  object.traverse((child) => {
    if (child.geometry) geometries.add(child.geometry);
    if (child.material) {
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      for (const mat of mats) {
        materials.add(mat);
        for (const value of Object.values(mat)) {
          if (value && value.isTexture) textures.add(value);
        }
        if (mat.uniforms) {
          for (const uniform of Object.values(mat.uniforms)) {
            if (uniform?.value?.isTexture) textures.add(uniform.value);
          }
        }
      }
    }
  });
  for (const texture of textures) texture.dispose();
  for (const material of materials) material.dispose();
  for (const geometry of geometries) geometry.dispose();
}

// A small procedural light-box rendered once through PMREM. Gives metallic
// hardware soft coloured reflections without shipping an HDR file.
function makeStudioEnvironment(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  const room = new THREE.Mesh(
    new THREE.BoxGeometry(16, 11, 16),
    new THREE.MeshBasicMaterial({ color: 0x203a55, side: THREE.BackSide }),
  );
  envScene.add(room);
  const panel = (hex, gain, w, h, d, x, y, z) => {
    const material = new THREE.MeshBasicMaterial();
    material.color.setHex(hex).multiplyScalar(gain);
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
    mesh.position.set(x, y, z);
    envScene.add(mesh);
  };
  panel(0xd9efff, 6.2, 8.5, 0.25, 5.5, 0, 5.25, -1.5);     // cool ceiling softbox
  panel(0x4b9dff, 4.4, 0.25, 4.5, 7, -7.2, 1.8, 0.5);      // blue side wall
  panel(0x48d7c3, 3.0, 0.25, 3.2, 6, 7.2, 1.3, 0.2);       // teal kicker
  panel(0xffc17a, 3.4, 5.2, 0.25, 0.25, 1.2, 1.1, 7.2);    // warm front strip
  panel(0x9fc8ee, 2.1, 6, 0.25, 4, 0, -1.8, -7);           // floor bounce
  const target = pmrem.fromScene(envScene, 0.04);
  disposeObject(envScene);
  pmrem.dispose();
  return target;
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
  background = 0x081627,
  environmentIntensity = 0.92,
  toneMappingExposure = 1.26,
  shadows = true,
  orbit = true,
  zoomable = true,
  ariaLabel = "Interactive 3D model. Click an object to inspect it.",
  onPick,
  onHover,
  onFail,
} = {}) {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ alpha: false, antialias: true, stencil: false, powerPreference: "high-performance" });
  } catch {
    onFail?.();
    return null;
  }
  host.appendChild(renderer.domElement);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = toneMappingExposure;
  renderer.shadowMap.enabled = shadows;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.setClearColor(background, 1);
  const canvas = renderer.domElement;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", ariaLabel);
  canvas.style.display = "block";
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  canvas.style.touchAction = "none";
  canvas.style.cursor = orbit ? "grab" : "default";
  const domLayer = document.createElement("div");
  domLayer.className = "world-dom-layer";
  domLayer.style.cssText = "position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:5";
  host.appendChild(domLayer);
  let domLabels = [];
  const labelVec = new THREE.Vector3();

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(background);
  const camera = new THREE.PerspectiveCamera(fov, 1, 0.1, 120);

  let envTarget = null;
  if (environmentIntensity > 0) {
    try {
      envTarget = makeStudioEnvironment(renderer);
      scene.environment = envTarget.texture;
      scene.environmentIntensity = environmentIntensity;
    } catch {
      /* environment lighting is an enhancement; scenes still light themselves */
    }
  }

  const coarsePointer = (() => {
    try { return window.matchMedia?.("(pointer: coarse)")?.matches || false; } catch { return false; }
  })();
  const pixelBudget = coarsePointer ? 920000 : 2200000;
  let baseRatio = 1;
  let qualityScale = 1;
  let frameMs = 0;
  let frameTimes = [];
  let slowWindows = 0;
  let fastWindows = 0;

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
    baseRatio = Math.min(window.devicePixelRatio || 1, 1.75, Math.sqrt(pixelBudget / Math.max(1, w * h)));
    renderer.setPixelRatio(baseRatio * qualityScale);
    renderer.setSize(w, h, false);
    const aspect = w / h;
    camera.aspect = aspect;
    camera.fov = aspect < 1.7 ? Math.min(58, (fov * 1.7) / aspect) : fov;
    camera.updateProjectionMatrix();
  }
  applyCamera();

  scene.add(new THREE.HemisphereLight(0xcbe7ff, 0x1b3049, 1.18));
  const sun = new THREE.DirectionalLight(0xf4f9ff, 2.85);
  sun.position.set(-5.5, 10, 6.5);
  sun.castShadow = shadows;
  if (shadows) {
    const shadowSize = coarsePointer ? 1024 : 2048;
    sun.shadow.mapSize.set(shadowSize, shadowSize);
    sun.shadow.camera.left = -10;
    sun.shadow.camera.right = 10;
    sun.shadow.camera.top = 10;
    sun.shadow.camera.bottom = -10;
    sun.shadow.camera.near = 1;
    sun.shadow.camera.far = 36;
    sun.shadow.bias = -0.0005;
    sun.shadow.normalBias = 0.025;
  }
  scene.add(sun);
  const fill = new THREE.DirectionalLight(0x74bcff, 1.05);
  fill.position.set(7, 5, -4);
  scene.add(fill);
  scene.add(new THREE.AmbientLight(0x8fb0d2, 0.22));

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
      // Two fingers: pinch to zoom when enabled. Suppress orbit and tap selection.
      pinching = true;
      pointerDown = false;
      dragged = true;
      pinchStartDistance = pointerDistance();
      pinchStartRadius = state.goalRadius;
      canvas.style.cursor = zoomable ? "grabbing" : orbit ? "grabbing" : "default";
      return;
    }
    if (activePointers.size > 2) return;
    pointerDown = true;
    dragged = false;
    lastX = event.clientX;
    lastY = event.clientY;
    if (orbit) canvas.style.cursor = "grabbing";
  }
  function onPointerMove(event) {
    if (activePointers.has(event.pointerId)) {
      activePointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    }
    if (pinching) {
      if (zoomable) {
        const distance = pointerDistance();
        if (pinchStartDistance > 0 && distance > 0) {
          state.goalRadius = Math.max(minRadius, Math.min(maxRadius, pinchStartRadius * (pinchStartDistance / distance)));
          state.radius = state.goalRadius;
          applyCamera();
        }
      }
      return;
    }
    if (pointerDown) {
      const dx = event.clientX - lastX;
      const dy = event.clientY - lastY;
      if (Math.abs(dx) + Math.abs(dy) > 3) dragged = true;
      if (!orbit) return;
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
    canvas.style.cursor = data ? "pointer" : orbit ? "grab" : "default";
  }
  function onPointerUp(event) {
    activePointers.delete(event.pointerId);
    try { canvas.releasePointerCapture(event.pointerId); } catch { /* optional */ }
    if (pinching) {
      // Wait until all fingers are lifted so the ending pinch does not count as a tap.
      if (activePointers.size < 2) pinching = false;
      pointerDown = false;
      dragged = false;
      canvas.style.cursor = hovered ? "pointer" : orbit ? "grab" : "default";
      return;
    }
    if (!pointerDown) return;
    pointerDown = false;
    if (!dragged) {
      const data = pick(event);
      if (data) onPick?.(data);
    }
    canvas.style.cursor = hovered ? "pointer" : orbit ? "grab" : "default";
    dragged = false;
  }
  function onPointerLeave() {
    if (hovered) {
      hovered = null;
      onHover?.(null);
    }
    canvas.style.cursor = orbit ? "grab" : "default";
  }
  function onWheel(event) {
    if (!zoomable) return;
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

  function setDomLabels(items = []) {
    const nodes = [];
    for (const item of items) {
      const el = document.createElement(item.onClick ? "button" : "div");
      if (item.onClick) {
        el.type = "button";
        el.addEventListener("click", item.onClick);
      }
      el.className = `world-dom-label${item.className ? ` ${item.className}` : ""}`;
      el.textContent = item.text || "";
      if (item.title) el.title = item.title;
      if (item.ariaLabel) el.setAttribute("aria-label", item.ariaLabel);
      el.style.cssText = `position:absolute;left:0;top:0;will-change:transform;pointer-events:${item.onClick ? "auto" : "none"};opacity:0;visibility:hidden`;
      nodes.push(el);
      domLabels.push({
        el,
        position: new THREE.Vector3(...(item.position || [0, 0, 0])),
        opacity: item.opacity != null ? String(item.opacity) : "1",
      });
    }
    domLayer.replaceChildren(...nodes);
  }

  function layoutDomLabels() {
    if (!domLabels.length) return;
    const w = host.clientWidth || canvas.clientWidth;
    const h = host.clientHeight || canvas.clientHeight;
    if (!w || !h) return;
    camera.updateMatrixWorld();
    for (const label of domLabels) {
      labelVec.copy(label.position).project(camera);
      const visible = labelVec.z > -1 && labelVec.z < 1 && Math.abs(labelVec.x) < 1.08 && Math.abs(labelVec.y) < 1.08;
      if (!visible) {
        label.el.style.visibility = "hidden";
        label.el.style.opacity = "0";
        continue;
      }
      label.el.style.visibility = "visible";
      label.el.style.opacity = label.opacity;
      const x = (labelVec.x * 0.5 + 0.5) * w;
      const y = (-labelVec.y * 0.5 + 0.5) * h;
      label.el.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) translate(-50%, -50%)`;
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
      if (!reduced && delta > 0) {
        frameMs += delta * 1000;
        frameTimes.push(delta * 1000);
        if (frameMs >= 2000 && frameTimes.length > 4) {
          frameTimes.sort((a, b) => a - b);
          const p95 = frameTimes[Math.ceil(frameTimes.length * 0.95) - 1] || 16;
          if (p95 > 40) {
            slowWindows += 1;
            fastWindows = 0;
          } else if (p95 < 22) {
            fastWindows += 1;
            slowWindows = 0;
          } else {
            slowWindows = 0;
            fastWindows = 0;
          }
          if (slowWindows >= 2 && qualityScale > 0.68) {
            qualityScale = Math.max(0.68, qualityScale * 0.85);
            slowWindows = 0;
            resize(lastW || w, lastH || h);
          } else if (fastWindows >= 6 && qualityScale < 1) {
            qualityScale = 1;
            fastWindows = 0;
            resize(lastW || w, lastH || h);
          }
          frameTimes = [];
          frameMs = 0;
        }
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
      layoutDomLabels();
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
    setDomLabels,
    setPose,
    zoomBy(factor) {
      state.goalRadius = Math.max(minRadius, Math.min(maxRadius, state.goalRadius * factor));
      state.tuning = true;
    },
    getQuality() { return { scale: qualityScale, ratio: baseRatio * qualityScale }; },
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
      if (domLayer.parentElement === host) host.removeChild(domLayer);
      domLabels = [];
      if (envTarget) envTarget.dispose();
      renderer.dispose();
    },
  };
}
