import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

// Shared procedural art kit for the firm's 3D scenes. The aim is the Drone Pass
// approach: rich silhouettes, bevels, procedural maps and emissive detail instead
// of flat default primitives, while keeping every scene disposal-safe.

function seeded(seed) {
  let state = (Math.abs(Number(seed) || 1) * 9301 + 49297) % 233280;
  return () => {
    state = (state * 9301 + 49297) % 233280;
    return state / 233280;
  };
}

export function canvasTexture(width, height, draw, { repeat = [1, 1], anisotropy = 8, srgb = true } = {}) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  draw(ctx, width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(repeat[0], repeat[1]);
  texture.anisotropy = anisotropy;
  texture.needsUpdate = true;
  return texture;
}

export function floorTextures({
  base = "#12243a",
  grout = "#060f1b",
  accent = "#2f81d8",
  repeat = [6, 4],
  seed = 17,
} = {}) {
  const rand = seeded(seed);
  const map = canvasTexture(512, 512, (ctx, w, h) => {
    const grad = ctx.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, base);
    grad.addColorStop(1, "#0a1727");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);
    const tile = 64;
    for (let ty = 0; ty < 8; ty += 1) {
      for (let tx = 0; tx < 8; tx += 1) {
        const x = tx * tile;
        const y = ty * tile;
        const shade = (rand() - 0.5) * 22;
        ctx.fillStyle = shade > 0 ? `rgba(120,170,230,${shade / 300})` : `rgba(0,0,0,${-shade / 180})`;
        ctx.fillRect(x + 1, y + 1, tile - 2, tile - 2);
        ctx.fillStyle = "rgba(170,210,255,.075)";
        ctx.fillRect(x + 2, y + 2, tile - 4, 1);
        ctx.fillRect(x + 2, y + 2, 1, tile - 4);
        ctx.fillStyle = "rgba(0,0,0,.34)";
        ctx.fillRect(x + 2, y + tile - 3, tile - 4, 1);
        ctx.fillRect(x + tile - 3, y + 2, 1, tile - 4);
        ctx.fillStyle = grout;
        ctx.fillRect(x, y, tile, 1);
        ctx.fillRect(x, y, 1, tile);
        for (const [sx, sy] of [[8, 8], [tile - 8, 8], [8, tile - 8], [tile - 8, tile - 8]]) {
          ctx.beginPath();
          ctx.arc(x + sx, y + sy, 1.35, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(130,160,195,.5)";
          ctx.fill();
        }
        if ((tx * 7 + ty * 11) % 13 === 0) {
          ctx.fillStyle = "rgba(4,12,22,.72)";
          for (let dx = 14; dx < tile - 12; dx += 7) {
            for (let dy = 14; dy < tile - 12; dy += 7) {
              ctx.beginPath();
              ctx.arc(x + dx, y + dy, 1.15, 0, Math.PI * 2);
              ctx.fill();
            }
          }
        }
      }
    }
    for (let i = 0; i < 900; i += 1) {
      ctx.fillStyle = rand() > 0.5 ? "rgba(190,220,255,.035)" : "rgba(0,0,0,.08)";
      ctx.fillRect(rand() * w, rand() * h, 1 + rand() * 4, 1);
    }
    ctx.strokeStyle = "rgba(60,130,215,.22)";
    ctx.lineWidth = 2;
    ctx.strokeRect(1, 1, w - 2, h - 2);
  }, { repeat });
  const roughnessMap = canvasTexture(256, 256, (ctx, w, h) => {
    const rnd = seeded(seed + 5);
    ctx.fillStyle = "#a6a6a6";
    ctx.fillRect(0, 0, w, h);
    for (let ty = 0; ty < 4; ty += 1) {
      for (let tx = 0; tx < 4; tx += 1) {
        const x = tx * 64;
        const y = ty * 64;
        const value = Math.round(128 + (rnd() - 0.5) * 40);
        ctx.fillStyle = `rgb(${value},${value},${value})`;
        ctx.fillRect(x + 2, y + 2, 60, 60);
      }
    }
    ctx.fillStyle = "#4a4a4a";
    for (let i = 0; i < 64; i += 1) ctx.fillRect(i * 4, 0, 1, h);
  }, { repeat, srgb: false });
  return { map, roughnessMap, accent };
}

export function wallPanelTexture({
  base = "#162a41",
  seam = "rgba(4,10,18,.78)",
  highlight = "rgba(130,180,235,.11)",
  repeat = [4, 1],
  seed = 8,
} = {}) {
  const rand = seeded(seed);
  return canvasTexture(512, 256, (ctx, w, h) => {
    const grad = ctx.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, "#1d3654");
    grad.addColorStop(0.38, base);
    grad.addColorStop(1, "#0b1828");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 64) {
      ctx.fillStyle = seam;
      ctx.fillRect(x, 0, 2, h);
      ctx.fillStyle = highlight;
      ctx.fillRect(x + 2, 0, 1, h);
      ctx.fillStyle = "rgba(0,0,0,.18)";
      ctx.fillRect(x + 63, 0, 1, h);
    }
    for (let i = 0; i < 360; i += 1) {
      ctx.fillStyle = rand() > 0.5 ? "rgba(170,205,245,.04)" : "rgba(0,0,0,.07)";
      ctx.fillRect(rand() * w, rand() * h, 2 + rand() * 12, 1);
    }
    ctx.fillStyle = "rgba(5,12,22,.52)";
    ctx.fillRect(0, h - 34, w, 34);
    ctx.fillStyle = "rgba(85,145,220,.35)";
    ctx.fillRect(0, h - 34, w, 2);
  }, { repeat });
}

export function perforatedTexture({ base = "#0c1a2b", dot = "rgba(1,6,12,.9)", repeat = [1, 1] } = {}) {
  return canvasTexture(128, 128, (ctx, w, h) => {
    ctx.fillStyle = base;
    ctx.fillRect(0, 0, w, h);
    for (let y = 6; y < h; y += 9) {
      for (let x = 6; x < w; x += 9) {
        ctx.beginPath();
        ctx.arc(x, y, 2, 0, Math.PI * 2);
        ctx.fillStyle = dot;
        ctx.fill();
        ctx.beginPath();
        ctx.arc(x - 0.6, y - 0.6, 0.7, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(130,175,225,.22)";
        ctx.fill();
      }
    }
  }, { repeat });
}

export function consoleTexture(seed = 1, { accent = "#4ca7ff", accent2 = "#43d7a6", warm = "#f0b45c" } = {}) {
  const rand = seeded(seed);
  return canvasTexture(512, 288, (ctx, w, h) => {
    const bg = ctx.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, "#06182b");
    bg.addColorStop(0.55, "#0a2138");
    bg.addColorStop(1, "#040f1d");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(90,160,240,.14)";
    ctx.lineWidth = 1;
    for (let x = 0; x <= w; x += 32) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y <= h; y += 32) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
    ctx.fillStyle = "rgba(8,28,48,.94)";
    ctx.fillRect(0, 0, w, 28);
    ctx.fillStyle = accent;
    ctx.fillRect(14, 10, 74, 8);
    ctx.fillStyle = "rgba(180,215,255,.55)";
    ctx.fillRect(104, 11, 48, 6);
    ctx.fillStyle = accent2;
    ctx.fillRect(w - 52, 9, 38, 10);
    ctx.fillStyle = "rgba(9,29,50,.85)";
    ctx.fillRect(0, 28, 84, h - 28);
    for (let i = 0; i < 8; i += 1) {
      ctx.fillStyle = i === 2 ? accent : "rgba(120,160,205,.34)";
      ctx.fillRect(12, 48 + i * 24, i === 2 ? 58 : 44 + rand() * 14, 5);
    }
    const panel = (x, y, pw, ph) => {
      ctx.fillStyle = "rgba(9,29,50,.72)";
      ctx.strokeStyle = "rgba(95,155,220,.24)";
      ctx.lineWidth = 1;
      ctx.fillRect(x, y, pw, ph);
      ctx.strokeRect(x + 0.5, y + 0.5, pw - 1, ph - 1);
    };
    panel(98, 44, 190, 104);
    panel(302, 44, 196, 104);
    panel(98, 160, 190, 106);
    panel(302, 160, 196, 106);
    // Bars
    for (let i = 0; i < 10; i += 1) {
      const bh = 16 + rand() * 62;
      ctx.fillStyle = i % 4 === 0 ? accent2 : accent;
      ctx.globalAlpha = 0.55 + rand() * 0.4;
      ctx.fillRect(112 + i * 16, 134 - bh, 9, bh);
    }
    ctx.globalAlpha = 1;
    // Line plot
    ctx.strokeStyle = accent2;
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let i = 0; i <= 26; i += 1) {
      const x = 312 + i * 6.8;
      const y = 118 - (Math.sin(i * 0.55 + seed) * 0.5 + 0.5) * 48 - rand() * 8;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
    // Progress rows
    for (let i = 0; i < 4; i += 1) {
      const y = 178 + i * 21;
      ctx.fillStyle = "rgba(130,170,220,.26)";
      ctx.fillRect(112, y, 62, 5);
      ctx.fillStyle = i === 1 ? warm : accent;
      ctx.fillRect(180, y, 30 + rand() * 62, 5);
    }
    // Ring gauge
    ctx.strokeStyle = "rgba(110,160,220,.22)";
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.arc(400, 212, 34, 0, Math.PI * 2);
    ctx.stroke();
    ctx.strokeStyle = accent;
    ctx.beginPath();
    ctx.arc(400, 212, 34, -Math.PI * 0.55, Math.PI * 0.55);
    ctx.stroke();
    ctx.fillStyle = "rgba(145,190,245,.5)";
    ctx.fillRect(370, 210, 60, 4);
    ctx.fillStyle = warm;
    for (let i = 0; i < 5; i += 1) ctx.fillRect(310 + i * 16, 236, 10, 6);
    // Scanline sheen
    const sheen = ctx.createLinearGradient(0, 0, w, h);
    sheen.addColorStop(0, "rgba(255,255,255,.06)");
    sheen.addColorStop(0.35, "rgba(255,255,255,0)");
    sheen.addColorStop(1, "rgba(0,0,0,.22)");
    ctx.fillStyle = sheen;
    ctx.fillRect(0, 0, w, h);
  }, { repeat: [1, 1] });
}

export function radialGlowTexture() {
  return canvasTexture(128, 128, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
    g.addColorStop(0, "rgba(255,255,255,1)");
    g.addColorStop(0.28, "rgba(255,255,255,.6)");
    g.addColorStop(0.62, "rgba(255,255,255,.18)");
    g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  });
}

export function backdropTexture({
  top = "#061322",
  mid = "#0b2137",
  bottom = "#030a13",
  glow = "#1e63b0",
} = {}) {
  return canvasTexture(512, 512, (ctx, w, h) => {
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, top);
    g.addColorStop(0.5, mid);
    g.addColorStop(1, bottom);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
    const glowGrad = ctx.createRadialGradient(w * 0.5, h * 0.42, 8, w * 0.5, h * 0.42, w * 0.55);
    glowGrad.addColorStop(0, glow);
    glowGrad.addColorStop(0.32, "rgba(26,84,150,.35)");
    glowGrad.addColorStop(1, "rgba(0,0,0,0)");
    ctx.globalAlpha = 0.55;
    ctx.fillStyle = glowGrad;
    ctx.fillRect(0, 0, w, h);
    ctx.globalAlpha = 1;
    const vignette = ctx.createRadialGradient(w / 2, h / 2, h * 0.25, w / 2, h / 2, w * 0.78);
    vignette.addColorStop(0, "rgba(0,0,0,0)");
    vignette.addColorStop(1, "rgba(0,4,10,.72)");
    ctx.fillStyle = vignette;
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(85,150,225,.10)";
    ctx.lineWidth = 1;
    for (let y = h * 0.68; y < h; y += 16) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
    for (let x = -w; x < w * 2; x += 64) {
      ctx.beginPath();
      ctx.moveTo(w / 2, h * 0.64);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
  }, { repeat: [1, 1] });
}

export function addRoundedBox(parent, w, h, d, material, x = 0, y = 0, z = 0, options = {}) {
  const maxRadius = Math.min(Math.abs(w), Math.abs(h), Math.abs(d)) * 0.28;
  const radius = Math.max(0, Math.min(options.radius ?? 0.035, maxRadius));
  const geometry = radius > 0.002
    ? new RoundedBoxGeometry(w, h, d, options.segments ?? 2, radius)
    : new THREE.BoxGeometry(w, h, d);
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(x, y, z);
  if (options.castShadow !== false) mesh.castShadow = true;
  if (options.receiveShadow !== false) mesh.receiveShadow = true;
  parent.add(mesh);
  return mesh;
}

export function enableShadows(object, { cast = true, receive = true } = {}) {
  object.traverse((child) => {
    if (child.isMesh) {
      if (cast) child.castShadow = true;
      if (receive) child.receiveShadow = true;
    }
  });
  return object;
}

export function glowSprite(parent, texture, { x = 0, y = 0, z = 0, color = 0x8fd8ff, size = 2, opacity = 0.35 } = {}) {
  const material = new THREE.SpriteMaterial({
    map: texture,
    color,
    transparent: true,
    opacity,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    toneMapped: false,
  });
  const sprite = new THREE.Sprite(material);
  sprite.position.set(x, y, z);
  sprite.scale.set(size, size, 1);
  sprite.renderOrder = 8;
  parent.add(sprite);
  return sprite;
}
