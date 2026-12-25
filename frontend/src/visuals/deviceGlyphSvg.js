// Pure SVG renditions used as data-URI images in the existing decision list, wizard
// and detail surfaces. DeviceStage3D provides the interactive Three.js view.

import { deviceModelFor } from "./deviceModels.js";

function escapeXml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&apos;",
  }[char]));
}

function shortName(name) {
  const text = String(name || "").trim();
  return text.length > 24 ? `${text.slice(0, 23)}…` : text;
}

function led(cx, cy, index = 0) {
  return `<circle cx="${cx}" cy="${cy}" r="2.4" fill="${index % 2 ? "#4bce97" : "#57d9a3"}"/>`;
}

export function deviceGlyphSvg({ model = "app", name = "" } = {}) {
  const title = escapeXml(shortName(name));

  if (model === "desktop") {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${title}">
  <defs><linearGradient id="dg-desk" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#0d5bb5"/><stop offset="100%" stop-color="#1f8fff"/></linearGradient></defs>
  <rect x="30" y="8" width="96" height="66" rx="7" fill="#26364d"/>
  <rect x="36" y="14" width="84" height="50" rx="3" fill="#0e223d"/>
  <rect x="38" y="16" width="80" height="46" rx="2" fill="url(#dg-desk)"/>
  <text x="78" y="37" text-anchor="middle" fill="#eef7ff" font-size="8" font-weight="700" font-family="Inter, system-ui, sans-serif" letter-spacing="0.08em">HP ELITEDESK</text>
  <text x="78" y="51" text-anchor="middle" fill="#d7eaff" font-size="7" font-weight="600" font-family="Inter, system-ui, sans-serif">ONLINE · READY</text>
  <rect x="68" y="74" width="20" height="9" rx="2" fill="#394b66"/>
  <rect x="54" y="83" width="48" height="5" rx="2.5" fill="#44546f"/>
  <rect x="134" y="14" width="32" height="80" rx="5" fill="#24344a"/>
  <rect x="139" y="20" width="22" height="8" rx="2" fill="#3d5270"/>
  <rect x="139" y="33" width="22" height="8" rx="2" fill="#3d5270"/>
  <rect x="139" y="46" width="16" height="4" rx="2" fill="#3d5270"/>
  <circle cx="150" cy="72" r="5" fill="#1a293f" stroke="#4d6585" stroke-width="1.5"/>
  ${led(158, 71, 0)}
  <rect x="24" y="95" width="126" height="6" rx="3" fill="#c9d6e8"/>
  <rect x="44" y="98" width="32" height="2" rx="1" fill="#8fa4c2"/>
</svg>`;
  }

  if (model === "rack") {
    const slots = [18, 34, 50, 66, 82].map((y, index) => `
    <rect x="66" y="${y}" width="48" height="11" rx="2.5" fill="${index === 1 ? "#24405f" : "#1c344f"}" stroke="#365578" stroke-width="0.9"/>
    <rect x="70" y="${y + 4}" width="21" height="3" rx="1.5" fill="#48698c"/>
    ${led(103, y + 5.5, index)}${led(109, y + 5.5, index + 1)}`).join("");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${title}">
  <rect x="55" y="5" width="70" height="100" rx="8" fill="#1c2d44"/>
  <rect x="61" y="11" width="58" height="88" rx="4" fill="#0c1c30"/>
  ${slots}
  <rect x="51" y="102" width="78" height="5" rx="2.5" fill="#607896"/>
  <path d="M45 25 C32 25 32 78 45 78" fill="none" stroke="#9fb7d5" stroke-width="2" stroke-dasharray="3 4" opacity="0.7"/>
  <circle cx="45" cy="25" r="3" fill="#4bce97"/><circle cx="45" cy="78" r="3" fill="#57d9a3"/>
</svg>`;
  }

  if (model === "cloud") {
    const nodes = [53, 79, 105].map((x, index) => `
    <line x1="${x}" y1="60" x2="${x}" y2="82" stroke="#57c2ff" stroke-width="2" stroke-dasharray="3 3"/>
    <rect x="${x - 12}" y="82" width="24" height="16" rx="3" fill="#1b3654" stroke="#4d76a3" stroke-width="1"/>
    ${led(x - 6, 90, index)}${led(x + 1, 90, index + 1)}
    <rect x="${x - 4}" y="90" width="8" height="2" rx="1" fill="#4f77a1"/>`).join("");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${title}">
  <defs><linearGradient id="dg-cloud" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#e5f3ff"/><stop offset="100%" stop-color="#8bc8ff"/></linearGradient></defs>
  <path d="M54 49 C48 42 52 31 63 30 C67 18 85 15 94 25 C105 17 121 23 122 35 C134 35 140 45 134 53 C131 58 124 59 117 59 H62 C55 59 50 55 54 49 Z" fill="url(#dg-cloud)"/>
  <ellipse cx="92" cy="42" rx="28" ry="12" fill="#ffffff" opacity="0.32"/>
  ${nodes}
  <path d="M32 101 H148" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
</svg>`;
  }

  if (model === "database") {
    const layers = [78, 54, 30].map((y, index) => `
    <path d="M58 ${y + 14} V${y + 30} C58 ${y + 38} 122 ${y + 38} 122 ${y + 30} V${y + 14} Z" fill="${index === 0 ? "#1e5f86" : index === 1 ? "#1e6c93" : "#1d78a6"}" stroke="#55a9cf" stroke-width="1"/>
    <ellipse cx="90" cy="${y + 14}" rx="32" ry="10" fill="#2e89b6" stroke="#66bde0" stroke-width="1"/>
    <ellipse cx="90" cy="${y + 14}" rx="19" ry="6" fill="#154866" opacity="0.65"/>
    ${led(113, y + 27, index)}${led(106, y + 27, index + 1)}`).join("");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${title}">
  ${layers}
  <path d="M72 29 C72 22 108 22 108 29" fill="none" stroke="#8be4ff" stroke-width="2" opacity="0.8"/>
  <path d="M42 104 H138" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
</svg>`;
  }

  if (model === "network") {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${title}">
  <line x1="66" y1="54" x2="58" y2="24" stroke="#405b7d" stroke-width="3" stroke-linecap="round"/>
  <line x1="114" y1="54" x2="122" y2="24" stroke="#405b7d" stroke-width="3" stroke-linecap="round"/>
  <circle cx="58" cy="22" r="4" fill="#4bce97"/><circle cx="122" cy="22" r="4" fill="#57c2ff"/>
  <rect x="38" y="54" width="104" height="36" rx="10" fill="#22364f" stroke="#51749a" stroke-width="1.4"/>
  <rect x="48" y="64" width="50" height="5" rx="2.5" fill="#47658a"/>
  ${led(58, 79, 0)}${led(67, 79, 1)}${led(76, 79, 2)}${led(85, 79, 3)}
  <path d="M132 66 C140 71 140 81 132 86" fill="none" stroke="#57c2ff" stroke-width="2" stroke-linecap="round" opacity="0.85"/>
  <path d="M138 61 C150 70 150 82 138 91" fill="none" stroke="#57c2ff" stroke-width="1.5" stroke-linecap="round" opacity="0.5"/>
  <path d="M50 98 H130" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
</svg>`;
  }

  if (model === "ai") {
    const pins = [64, 76, 88, 100, 112].map((x) => `
    <line x1="${x}" y1="28" x2="${x}" y2="14" stroke="#7d8fa8" stroke-width="2" stroke-linecap="round"/>
    <line x1="${x}" y1="82" x2="${x}" y2="96" stroke="#7d8fa8" stroke-width="2" stroke-linecap="round"/>
    <line x1="48" y1="${x - 40}" x2="34" y2="${x - 40}" stroke="#7d8fa8" stroke-width="2" stroke-linecap="round"/>
    <line x1="132" y1="${x - 40}" x2="146" y2="${x - 40}" stroke="#7d8fa8" stroke-width="2" stroke-linecap="round"/>`).join("");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${title}">
  <defs><radialGradient id="dg-ai"><stop offset="0%" stop-color="#d5c8ff"/><stop offset="55%" stop-color="#7b61ff"/><stop offset="100%" stop-color="#4d36bd"/></radialGradient></defs>
  ${pins}
  <rect x="54" y="28" width="72" height="54" rx="9" fill="#263550" stroke="#7d8fff" stroke-width="1.5"/>
  <rect x="63" y="37" width="54" height="36" rx="6" fill="#121f34"/>
  <circle cx="90" cy="55" r="15" fill="url(#dg-ai)"/>
  <circle cx="90" cy="55" r="19" fill="none" stroke="#a18cff" stroke-width="2" opacity="0.55"/>
  <path d="M78 55 H102 M90 43 V67 M81 46 L99 64 M99 46 L81 64" stroke="#f1edff" stroke-width="1.3" opacity="0.75"/>
  ${led(68, 42, 0)}${led(112, 42, 1)}${led(68, 68, 2)}${led(112, 68, 3)}
  <path d="M44 100 H136" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
</svg>`;
  }

  const label = escapeXml(shortName(name || "Application").toUpperCase());
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${title}">
  <defs><linearGradient id="dg-app" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#1557aa"/><stop offset="100%" stop-color="#2b9aff"/></linearGradient></defs>
  <rect x="38" y="8" width="104" height="78" rx="8" fill="#21344d"/>
  <rect x="44" y="14" width="92" height="62" rx="4" fill="#0b1d34"/>
  <rect x="46" y="16" width="88" height="58" rx="3" fill="url(#dg-app)"/>
  <text x="90" y="33" text-anchor="middle" fill="#eef7ff" font-size="7" font-weight="800" font-family="Inter, system-ui, sans-serif" letter-spacing="0.06em">${label}</text>
  ${[28, 58, 88, 118].map((x, index) => `<rect x="${x}" y="44" width="22" height="13" rx="2.5" fill="#d5ebff" opacity="${0.72 - index * 0.08}"/>`).join("")}
  ${[28, 58, 88, 118].map((x) => `<rect x="${x}" y="63" width="22" height="3" rx="1.5" fill="#8fcaff" opacity="0.65"/>`).join("")}
  <text x="90" y="78" text-anchor="middle" fill="#d8ebff" font-size="6.5" font-weight="700" font-family="Inter, system-ui, sans-serif">ONLINE · RUNNING</text>
  <rect x="78" y="86" width="24" height="9" rx="2" fill="#394b66"/>
  <rect x="60" y="95" width="60" height="5" rx="2.5" fill="#44546f"/>
</svg>`;
}

export function deviceGlyphDataUri({ model, name } = {}) {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(deviceGlyphSvg({ model, name }))}`;
}

export function glyphSrcFor(item) {
  const model = deviceModelFor(item);
  return deviceGlyphDataUri({ model, name: item?.name || "" });
}
