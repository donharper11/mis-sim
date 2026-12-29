// Pure SVG renditions used as data-URI images in the decision list, wizard, modal,
// IT Lab, IT Powerhouse and Marketplace surfaces. Images are illustrative only: they
// never carry the full item name, so long names cannot overflow the picture.

function escapeXml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&apos;",
  }[char]));
}

const FONT = "Inter, system-ui, sans-serif";

function tag(text, x, y, fill = "#eef7ff", size = 7.5) {
  return `<text x="${x}" y="${y}" text-anchor="middle" fill="${fill}" font-size="${size}" font-weight="800" font-family="${FONT}" letter-spacing="0.07em">${escapeXml(text)}</text>`;
}

function led(x, y, tone = "#57d9a3") {
  return `<circle cx="${x}" cy="${y}" r="2.3" fill="${tone}"/>`;
}

function svg(inner, title) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110" role="img" aria-label="${escapeXml(title || "System illustration")}">${inner}</svg>`;
}

function windowFrame(inner, accent = "#0C66E4", label = "APP") {
  return `
    <defs><linearGradient id="g-win" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#1657a8"/><stop offset="100%" stop-color="${accent}"/></linearGradient></defs>
    <rect x="34" y="9" width="112" height="80" rx="8" fill="#21344d"/>
    <rect x="40" y="15" width="100" height="66" rx="4" fill="#f7fbff"/>
    <rect x="40" y="15" width="100" height="15" rx="4" fill="url(#g-win)"/>
    <circle cx="47" cy="22.5" r="2" fill="#ff7a6b"/><circle cx="54" cy="22.5" r="2" fill="#f5c451"/><circle cx="61" cy="22.5" r="2" fill="#57d9a3"/>
    ${tag(label, 132, 26, "#ffffff", 7)}
    ${inner}
    <rect x="76" y="89" width="28" height="7" rx="2" fill="#394b66"/>
    <rect x="58" y="96" width="64" height="5" rx="2.5" fill="#44546f"/>`;
}

function artDesktop() {
  return svg(`
    <defs><linearGradient id="g-desk" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#28527f"/><stop offset="100%" stop-color="#3c78bd"/></linearGradient></defs>
    <rect x="30" y="10" width="100" height="68" rx="7" fill="#26364d"/>
    <rect x="36" y="16" width="88" height="54" rx="3" fill="#0e223d"/>
    <rect x="39" y="19" width="82" height="48" rx="2" fill="url(#g-desk)"/>
    <rect x="45" y="26" width="24" height="15" rx="2" fill="#d9edff" opacity=".78"/>
    <rect x="73" y="26" width="41" height="6" rx="2" fill="#d9edff" opacity=".5"/>
    <rect x="73" y="35" width="28" height="5" rx="2" fill="#d9edff" opacity=".36"/>
    <rect x="45" y="47" width="69" height="5" rx="2" fill="#d9edff" opacity=".3"/>
    <rect x="45" y="56" width="44" height="5" rx="2" fill="#d9edff" opacity=".24"/>
    ${tag("PC", 80, 37, "#ffffff", 7)}
    <rect x="136" y="20" width="26" height="62" rx="5" fill="#24344a"/>
    <rect x="140" y="27" width="18" height="7" rx="2" fill="#3d5270"/>
    <rect x="140" y="38" width="18" height="7" rx="2" fill="#3d5270"/>
    <circle cx="149" cy="66" r="4.5" fill="#1a293f" stroke="#4d6585" stroke-width="1.4"/>
    ${led(157, 64)}
    <rect x="26" y="85" width="124" height="10" rx="4" fill="#dbe5f1"/>
    ${Array.from({ length: 10 }, (_, i) => `<rect x="${32 + i * 11}" y="88" width="7" height="4" rx="1.2" fill="#9db1cb"/>`).join("")}
    <rect x="44" y="97" width="88" height="4" rx="2" fill="#c9d6e8"/>
  `, "Desktop workstation");
}

function artLaptop() {
  return svg(`
    <defs><linearGradient id="g-lap" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#1657a8"/><stop offset="100%" stop-color="#2c8fe8"/></linearGradient></defs>
    <rect x="40" y="18" width="100" height="60" rx="6" fill="#26364d"/>
    <rect x="46" y="24" width="88" height="48" rx="2" fill="url(#g-lap)"/>
    <rect x="53" y="31" width="34" height="5" rx="2" fill="#e6f3ff" opacity=".75"/>
    <rect x="53" y="41" width="56" height="4" rx="2" fill="#e6f3ff" opacity=".42"/>
    <rect x="53" y="50" width="44" height="4" rx="2" fill="#e6f3ff" opacity=".3"/>
    ${tag("LAPTOP", 91, 65, "#ffffff", 7)}
    <path d="M28 82 H152 L142 96 H38 Z" fill="#dbe5f1"/>
    <path d="M44 86 H136 L132 92 H48 Z" fill="#b8c8dd"/>
  `, "Laptop");
}

function artPhone() {
  return svg(`
    <rect x="66" y="10" width="48" height="88" rx="9" fill="#1f3047"/>
    <rect x="71" y="18" width="38" height="70" rx="4" fill="#eaf4ff"/>
    <rect x="78" y="22" width="24" height="4" rx="2" fill="#c3d6ec"/>
    ${[0, 1, 2].map((row) => [0, 1, 2].map((col) => `<rect x="${76 + col * 11}" y="${32 + row * 13}" width="8" height="8" rx="2" fill="${["#0C66E4", "#007A78", "#5E4DB2"][(row + col) % 3]}" opacity="${row === 1 && col === 1 ? 1 : 0.7}"/>`).join("")).join("")}
    <rect x="80" y="74" width="20" height="4" rx="2" fill="#c3d6ec"/>
    <circle cx="90" cy="93" r="3" fill="#4b6485"/>
    ${led(43, 38, "#57d9a3")}${led(138, 58, "#57c2ff")}
    <path d="M51 38 C62 38 62 42 66 42" fill="none" stroke="#57d9a3" stroke-width="1.5" stroke-dasharray="3 3" opacity=".7"/>
    <path d="M129 58 C124 58 122 58 118 62" fill="none" stroke="#57c2ff" stroke-width="1.5" stroke-dasharray="3 3" opacity=".7"/>
  `, "Company mobile phone");
}

function artPlant() {
  return svg(`
    <rect x="18" y="78" width="144" height="9" rx="4.5" fill="#41566f"/>
    ${[36, 64, 92, 120].map((x) => `<circle cx="${x}" cy="93" r="6" fill="#26364d" stroke="#8fa4c2" stroke-width="1.5"/><circle cx="${x}" cy="93" r="2" fill="#8fa4c2"/>`).join("")}
    <rect x="30" y="68" width="30" height="12" rx="2" fill="#c48b39"/>
    <rect x="66" y="68" width="30" height="12" rx="2" fill="#d6a64a"/>
    <rect x="102" y="68" width="30" height="12" rx="2" fill="#b97a2a"/>
    <path d="M56 66 V32 H74 V54" fill="none" stroke="#f2a33a" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="56" cy="30" r="7" fill="#f2a33a"/>
    <circle cx="74" cy="55" r="4.5" fill="#ffd27a"/>
    <path d="M118 66 V36 H136 V56" fill="none" stroke="#e58a1f" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="118" cy="34" r="7" fill="#e58a1f"/>
    <circle cx="136" cy="57" r="4.5" fill="#ffd27a"/>
    <rect x="36" y="36" width="20" height="24" rx="3" fill="#26364d" stroke="#7e97b8" stroke-width="1.3"/>
    ${led(42, 44)}${led(50, 44, "#f5c451")}${led(42, 52, "#57c2ff")}
    <path d="M96 48 H105" stroke="#7e97b8" stroke-width="2" stroke-dasharray="3 3"/>
  `, "Automated manufacturing line with robot cells");
}

function artServer() {
  return svg(`
    <rect x="58" y="6" width="64" height="98" rx="8" fill="#1c2d44"/>
    <rect x="64" y="12" width="52" height="86" rx="4" fill="#0c1c30"/>
    ${[19, 34, 49, 64, 79].map((y, i) => `
      <rect x="69" y="${y}" width="42" height="10" rx="2" fill="${i === 1 ? "#233f5e" : "#1a324d"}" stroke="#365578" stroke-width="0.9"/>
      <rect x="73" y="${y + 3.5}" width="17" height="3" rx="1.5" fill="#48698c"/>
      ${led(101, y + 5, i % 2 ? "#57d9a3" : "#4bce97")}${led(107, y + 5, i % 2 ? "#57c2ff" : "#57d9a3")}`).join("")}
    <rect x="54" y="102" width="72" height="5" rx="2.5" fill="#607896"/>
    <path d="M48 24 C36 24 36 80 48 80" fill="none" stroke="#9fb7d5" stroke-width="2" stroke-dasharray="3 4" opacity=".7"/>
    <circle cx="48" cy="24" r="3" fill="#4bce97"/><circle cx="48" cy="80" r="3" fill="#57d9a3"/>
    ${tag("SRV", 90, 58, "#b9d7f7", 6.5)}
  `, "Server rack");
}

function artNetwork() {
  return svg(`
    <path d="M42 64 H138 V86 H42 Z" fill="#d9e3ef" stroke="#9fb2ca" stroke-width="1.4"/>
    ${[55, 72, 89, 106, 123].map((x) => `<line x1="${x}" y1="64" x2="${x}" y2="86" stroke="#a9bbd2" stroke-width="1"/><line x1="${x - 8}" y1="75" x2="${x + 8}" y2="75" stroke="#a9bbd2" stroke-width="1"/>`).join("")}
    <path d="M90 18 L124 30 V54 C124 70 108 82 90 88 C72 82 56 70 56 54 V30 Z" fill="#1c3552" stroke="#57c2ff" stroke-width="2"/>
    <path d="M78 52 L87 61 L104 42" fill="none" stroke="#57d9a3" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M38 42 H62" stroke="#6f8caf" stroke-width="2.5" stroke-linecap="round"/>
    <rect x="22" y="35" width="20" height="14" rx="3" fill="#243b57" stroke="#6f8caf" stroke-width="1"/>
    ${led(28, 42, "#f5c451")}${led(34, 42, "#57d9a3")}
    <path d="M118 42 H142" stroke="#6f8caf" stroke-width="2.5" stroke-linecap="round"/>
    <rect x="138" y="35" width="20" height="14" rx="3" fill="#243b57" stroke="#6f8caf" stroke-width="1"/>
    ${led(144, 42, "#57c2ff")}${led(150, 42, "#57d9a3")}
  `, "Network firewall and router");
}

function artEmail() {
  return svg(`
    <rect x="40" y="34" width="100" height="56" rx="6" fill="#eef6ff" stroke="#8fb6de" stroke-width="1.5"/>
    <path d="M42 38 L90 70 L138 38" fill="none" stroke="#0C66E4" stroke-width="3" stroke-linejoin="round"/>
    <path d="M42 86 L76 62 M138 86 L104 62" stroke="#8fb6de" stroke-width="2" stroke-linecap="round"/>
    <circle cx="140" cy="26" r="11" fill="#0C66E4"/>
    <path d="M135 26 H145 M140 21 V31" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M24 54 C24 46 32 42 39 44 C44 34 59 36 61 47 C70 47 73 55 69 60 H30 C25 60 23 57 24 54 Z" fill="#cfe6ff" stroke="#6ea8dc" stroke-width="1.2"/>
    <path d="M22 78 H66" stroke="#bdd3ea" stroke-width="2" stroke-dasharray="3 4" stroke-linecap="round"/>
    ${tag("MAIL", 90, 82, "#0C66E4", 6.5)}
  `, "Email and collaboration");
}

function artCloud() {
  return svg(`
    <defs><linearGradient id="g-cl" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#e5f3ff"/><stop offset="100%" stop-color="#8bc8ff"/></linearGradient></defs>
    <path d="M54 52 C48 45 52 34 63 33 C67 21 85 18 94 28 C105 20 121 26 122 38 C134 38 140 48 134 56 C131 61 124 62 117 62 H62 C55 62 50 58 54 52 Z" fill="url(#g-cl)" stroke="#6ea8dc" stroke-width="1.2"/>
    <ellipse cx="92" cy="45" rx="28" ry="12" fill="#ffffff" opacity=".32"/>
    ${[53, 79, 105].map((x, i) => `<line x1="${x}" y1="63" x2="${x}" y2="84" stroke="#57a7e8" stroke-width="2" stroke-dasharray="3 3"/><rect x="${x - 12}" y="84" width="24" height="15" rx="3" fill="#1b3654" stroke="#4d76a3" stroke-width="1"/>${led(x - 6, 91, i % 2 ? "#57c2ff" : "#57d9a3")}${led(x + 1, 91, "#57d9a3")}<rect x="${x - 4}" y="91" width="8" height="2" rx="1" fill="#4f77a1"/>`).join("")}
    <path d="M32 103 H148" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
  `, "Cloud platform");
}

function artDatabase() {
  return svg(`
    ${[78, 54, 30].map((y, i) => `
      <path d="M58 ${y + 14} V${y + 26} C58 ${y + 34} 122 ${y + 34} 122 ${y + 26} V${y + 14} Z" fill="${i === 0 ? "#1e5f86" : i === 1 ? "#1e6c93" : "#1d78a6"}" stroke="#55a9cf" stroke-width="1"/>
      <ellipse cx="90" cy="${y + 14}" rx="32" ry="10" fill="#2e89b6" stroke="#66bde0" stroke-width="1"/>
      <ellipse cx="90" cy="${y + 14}" rx="19" ry="6" fill="#154866" opacity=".65"/>
      ${led(113, y + 25, i % 2 ? "#57d9a3" : "#4bce97")}${led(106, y + 25, "#57d9a3")}`).join("")}
    <path d="M72 29 C72 22 108 22 108 29" fill="none" stroke="#8be4ff" stroke-width="2" opacity=".8"/>
    <path d="M42 103 H138" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
    ${tag("SQL", 90, 63, "#dff5ff", 6.5)}
  `, "Database");
}

function artWarehouse() {
  return svg(`
    <path d="M24 54 L90 22 L156 54 V96 H24 Z" fill="#eef5fc" stroke="#8ea9c7" stroke-width="1.5"/>
    <path d="M24 54 L90 22 L156 54" fill="none" stroke="#0C66E4" stroke-width="3" stroke-linejoin="round"/>
    <rect x="62" y="64" width="56" height="32" rx="2" fill="#dce8f5" stroke="#9db3cc" stroke-width="1.2"/>
    ${[0, 1, 2].map((i) => `<rect x="${68 + i * 16}" y="70" width="12" height="9" rx="1.5" fill="#c48b39"/><rect x="${72 + i * 16}" y="82" width="12" height="9" rx="1.5" fill="#d6a64a"/>`).join("")}
    <circle cx="44" cy="86" r="13" fill="#263e59"/><path d="M44 74 A12 12 0 0 1 56 86 H44 Z" fill="#4bce97"/><circle cx="44" cy="86" r="3" fill="#fff"/>
    ${tag("DWH", 90, 46, "#0C66E4", 6.5)}
  `, "Cloud data warehouse");
}

function artLake() {
  return svg(`
    <path d="M24 78 C42 68 58 88 76 78 C94 68 110 88 128 78 C140 72 148 74 156 78 V94 H24 Z" fill="#bfe6f5" stroke="#5ea9c9" stroke-width="1.2"/>
    <path d="M32 86 C48 80 60 92 76 86 C92 80 106 92 122 86 C134 82 142 84 150 86" fill="none" stroke="#7cc5df" stroke-width="2" stroke-linecap="round"/>
    ${[50, 90, 130].map((x) => `<circle cx="${x}" cy="38" r="11" fill="#f4faff" stroke="#5ea9c9" stroke-width="1.4"/><path d="M${x - 5} 38 H${x + 5} M${x} 33 V43" stroke="#0C66E4" stroke-width="1.8" stroke-linecap="round"/><line x1="${x}" y1="49" x2="${x}" y2="70" stroke="#5ea9c9" stroke-width="1.6" stroke-dasharray="3 3"/>`).join("")}
    <path d="M40 30 C58 16 122 16 140 30" fill="none" stroke="#a8d8e9" stroke-width="2" stroke-dasharray="4 4"/>
    ${tag("LAKE", 90, 104, "#176787", 6.5)}
  `, "Data lake");
}

function artMart() {
  return svg(`
    <rect x="36" y="42" width="108" height="54" rx="4" fill="#f2f7fc" stroke="#8ea9c7" stroke-width="1.4"/>
    <path d="M30 42 L44 24 H136 L150 42 Z" fill="#5E4DB2"/>
    <rect x="50" y="52" width="42" height="34" rx="2" fill="#dce8f5" stroke="#9db3cc" stroke-width="1.1"/>
    ${[56, 70, 84].map((x) => `<rect x="${x}" y="58" width="10" height="10" rx="1.5" fill="#5E4DB2" opacity=".7"/><rect x="${x}" y="72" width="10" height="8" rx="1.5" fill="#9c8de0"/>`).join("")}
    <rect x="104" y="52" width="29" height="44" rx="2" fill="#fff" stroke="#8ea9c7" stroke-width="1.1"/>
    <circle cx="109" cy="60" r="2.5" fill="#5E4DB2"/><circle cx="109" cy="69" r="2.5" fill="#5E4DB2"/><circle cx="109" cy="78" r="2.5" fill="#5E4DB2"/>
    ${tag("MART", 125, 90, "#5E4DB2", 5.8)}
  `, "Department data mart");
}

function artNoSql() {
  return svg(`
    <rect x="36" y="20" width="46" height="66" rx="4" fill="#eef6fc" stroke="#7da5c4" stroke-width="1.4"/>
    <path d="M45 20 H73 L82 29 V86 H45 Z" fill="#f7fbff" stroke="#7da5c4" stroke-width="1.3"/>
    <path d="M73 20 V29 H82" fill="#c9e0f1" stroke="#7da5c4" stroke-width="1.1"/>
    ${[42, 52, 62, 72].map((y) => `<rect x="51" y="${y}" width="22" height="4" rx="1.5" fill="#6b9ec4" opacity=".75"/>`).join("")}
    <rect x="96" y="28" width="50" height="26" rx="4" fill="#1d3550" stroke="#55799f" stroke-width="1.2"/>
    <rect x="102" y="34" width="22" height="4" rx="2" fill="#86c9ff"/>
    ${led(132, 42, "#57d9a3")}${led(140, 42, "#57c2ff")}
    <rect x="96" y="62" width="50" height="26" rx="4" fill="#1d3550" stroke="#55799f" stroke-width="1.2"/>
    <rect x="102" y="68" width="22" height="4" rx="2" fill="#86c9ff"/>
    ${led(132, 76, "#57d9a3")}${led(140, 76, "#57c2ff")}
    <path d="M82 52 H96 M82 74 H96" stroke="#6d95b8" stroke-width="2" stroke-dasharray="3 3"/>
    ${tag("NOSQL", 121, 54, "#0C66E4", 6)}
  `, "NoSQL document and sensor store");
}

function artHadoop() {
  return svg(`
    ${[[48, 34], [90, 24], [132, 34], [68, 62], [112, 62]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="13" fill="${i === 1 ? "#0C66E4" : "#245581"}" stroke="#6fb4e8" stroke-width="1.3"/>${led(x - 5, y, "#57d9a3")}${led(x + 1, y, "#57c2ff")}<rect x="${x - 5}" y="${y + 6}" width="10" height="3" rx="1.5" fill="#a6d6ff"/>`).join("")}
    <path d="M61 34 L77 26 M103 26 L119 34 M58 44 L62 52 M122 44 L118 52 M81 62 H99 M61 52 L56 44 M119 52 L124 44" stroke="#7da5c4" stroke-width="1.8" opacity=".8"/>
    <path d="M28 88 H152" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
    ${tag("BIG DATA", 90, 100, "#4b84b8", 6.5)}
  `, "Big-data processing platform");
}

function artIntegration() {
  return svg(`
    <rect x="24" y="40" width="48" height="34" rx="6" fill="#e8f2fb" stroke="#7da3c5" stroke-width="1.4"/>
    <rect x="108" y="40" width="48" height="34" rx="6" fill="#e8f2fb" stroke="#7da3c5" stroke-width="1.4"/>
    ${[34, 44, 54].map((y, i) => `<rect x="32" y="${y}" width="30" height="4" rx="2" fill="${i === 0 ? "#0C66E4" : "#93b6d4"}"/>`).join("")}
    ${[46, 56, 66].map((y, i) => `<rect x="118" y="${y}" width="28" height="4" rx="2" fill="${i === 0 ? "#007A78" : "#93b6d4"}"/>`).join("")}
    <path d="M72 57 H84 M96 57 H108" stroke="#31a36f" stroke-width="4" stroke-linecap="round"/>
    <rect x="80" y="50" width="18" height="14" rx="4" fill="#31a36f"/>
    <path d="M86 57 H92" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M38 26 C38 18 68 18 68 26 M38 88 C38 96 68 96 68 88 M112 26 C112 18 142 18 142 26 M112 88 C112 96 142 96 142 88" fill="none" stroke="#7da3c5" stroke-width="1.8" stroke-dasharray="3 3"/>
    ${tag("API", 90, 34, "#0C66E4", 6.5)}
  `, "Integration platform");
}

function artMdm() {
  return svg(`
    <rect x="64" y="24" width="52" height="62" rx="6" fill="#fff" stroke="#5E4DB2" stroke-width="1.8"/>
    <rect x="70" y="30" width="40" height="50" rx="3" fill="#f5f2ff"/>
    <circle cx="90" cy="46" r="10" fill="#d9d0fa"/><circle cx="90" cy="43" r="4" fill="#5E4DB2"/><path d="M82 53 C84 48 96 48 98 53" fill="#5E4DB2"/>
    ${[62, 68].map((y) => `<rect x="78" y="${y}" width="24" height="3" rx="1.5" fill="#9b8fd0"/>`).join("")}
    ${[[32, 36], [32, 74], [148, 36], [148, 74]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="7" fill="#e9e3fb" stroke="#7c67c9" stroke-width="1.4"/>`).join("")}
    <path d="M39 38 L68 40 M39 72 L68 70 M141 38 L112 40 M141 72 L112 70" stroke="#8f7ed2" stroke-width="1.7" stroke-dasharray="3 3"/>
    ${tag("MDM", 90, 100, "#5E4DB2", 6.5)}
  `, "Master data management");
}

function artKnowledge() {
  return svg(`
    <path d="M34 24 C48 18 62 20 74 28 V86 C62 78 48 76 34 82 Z" fill="#eef7ff" stroke="#5f8fb8" stroke-width="1.5"/>
    <path d="M146 24 C132 18 118 20 106 28 V86 C118 78 132 76 146 82 Z" fill="#eef7ff" stroke="#5f8fb8" stroke-width="1.5"/>
    <path d="M90 28 V86" stroke="#5f8fb8" stroke-width="2"/>
    ${[40, 50, 60].map((y, i) => `<path d="M44 ${y} H64 M44 ${y + 6} H58" stroke="#79a4c7" stroke-width="2" stroke-linecap="round" opacity="${1 - i * 0.18}"/>`).join("")}
    ${[40, 50, 60].map((y, i) => `<path d="M116 ${y} H136 M122 ${y + 6} H136" stroke="#79a4c7" stroke-width="2" stroke-linecap="round" opacity="${1 - i * 0.18}"/>`).join("")}
    <circle cx="90" cy="16" r="7" fill="#0C66E4"/><path d="M84 16 H96 M90 10 V22" stroke="#fff" stroke-width="2" stroke-linecap="round"/>
    ${tag("KMS", 90, 103, "#4f7fa8", 6.5)}
  `, "Knowledge and content management");
}

function artEdge() {
  return svg(`
    <rect x="42" y="52" width="96" height="38" rx="7" fill="#243b57" stroke="#5e84ab" stroke-width="1.4"/>
    <rect x="50" y="60" width="46" height="22" rx="3" fill="#0d1f34"/>
    ${[5, 12, 19].map((x) => `<path d="M${58 + x} 78 L${64 + x} 70 L${70 + x} 75 L${76 + x} 66" fill="none" stroke="#57c2ff" stroke-width="1.6" opacity=".8"/>`).join("")}
    ${led(110, 68, "#57d9a3")}${led(118, 68, "#57c2ff")}${led(126, 68, "#57d9a3")}
    <rect x="108" y="76" width="22" height="4" rx="2" fill="#4d6f94"/>
    <path d="M90 52 V28" stroke="#7f9fc2" stroke-width="2.4"/>
    <circle cx="90" cy="24" r="4" fill="#57c2ff"/>
    <path d="M80 34 C68 34 68 46 68 52 M100 34 C112 34 112 46 112 52" fill="none" stroke="#57c2ff" stroke-width="1.6" opacity=".65"/>
    <path d="M26 98 H154" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
    ${tag("EDGE", 90, 46, "#4f7fa8", 6)}
  `, "Edge box and sensor kit");
}

function artAi() {
  const pins = [64, 76, 88, 100, 112].map((x) => `
    <line x1="${x}" y1="28" x2="${x}" y2="14" stroke="#8c9db6" stroke-width="2" stroke-linecap="round"/>
    <line x1="${x}" y1="82" x2="${x}" y2="96" stroke="#8c9db6" stroke-width="2" stroke-linecap="round"/>
    <line x1="48" y1="${x - 40}" x2="34" y2="${x - 40}" stroke="#8c9db6" stroke-width="2" stroke-linecap="round"/>
    <line x1="132" y1="${x - 40}" x2="146" y2="${x - 40}" stroke="#8c9db6" stroke-width="2" stroke-linecap="round"/>`).join("");
  return svg(`
    <defs><radialGradient id="g-ai"><stop offset="0%" stop-color="#d5c8ff"/><stop offset="55%" stop-color="#7b61ff"/><stop offset="100%" stop-color="#4d36bd"/></radialGradient></defs>
    ${pins}
    <rect x="54" y="28" width="72" height="54" rx="9" fill="#263550" stroke="#7d8fff" stroke-width="1.5"/>
    <rect x="63" y="37" width="54" height="36" rx="6" fill="#121f34"/>
    <circle cx="90" cy="55" r="15" fill="url(#g-ai)"/>
    <circle cx="90" cy="55" r="19" fill="none" stroke="#a18cff" stroke-width="2" opacity=".55"/>
    <path d="M78 55 H102 M90 43 V67 M81 46 L99 64 M99 46 L81 64" stroke="#f1edff" stroke-width="1.3" opacity=".75"/>
    ${led(68, 42)}${led(112, 42, "#57c2ff")}${led(68, 68, "#57d9a3")}${led(112, 68)}
    <path d="M44 100 H136" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
  `, "AI capability");
}

function artVision() {
  return svg(`
    <rect x="48" y="34" width="86" height="46" rx="8" fill="#22364f" stroke="#6f93b8" stroke-width="1.4"/>
    <circle cx="90" cy="57" r="17" fill="#0e2138" stroke="#57c2ff" stroke-width="2.5"/>
    <circle cx="90" cy="57" r="9" fill="#57c2ff" opacity=".85"/>
    <circle cx="85" cy="52" r="3" fill="#eaf8ff"/>
    <rect x="58" y="24" width="28" height="12" rx="4" fill="#2b7db6"/>
    <circle cx="116" cy="44" r="3.5" fill="#f5c451"/>
    <path d="M34 36 H44 M34 52 H44 M34 68 H44 M136 36 H146 M136 52 H146 M136 68 H146" stroke="#57c2ff" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M34 90 H146" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
    ${tag("CV", 116, 70, "#9fd8ff", 7)}
  `, "Computer vision inspection");
}

function artInvoice() {
  return svg(`
    <path d="M58 14 H114 L126 26 V92 H58 Z" fill="#f7fbff" stroke="#7da3c5" stroke-width="1.5"/>
    <path d="M114 14 V26 H126" fill="#cfe4f5" stroke="#7da3c5" stroke-width="1.2"/>
    ${[36, 46, 56].map((y) => `<rect x="68" y="${y}" width="38" height="4" rx="2" fill="#7da3c5" opacity=".7"/>`).join("")}
    <path d="M68 70 L78 80 L98 58" fill="none" stroke="#22A06B" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="132" cy="38" r="12" fill="#7b61ff"/>
    <path d="M126 38 H138 M132 32 V44" stroke="#fff" stroke-width="2" stroke-linecap="round"/>
    <path d="M40 46 C40 38 48 34 55 36 C60 26 75 28 77 39 C86 39 89 47 85 52 H46 C41 52 39 49 40 46 Z" fill="#e1d9ff" stroke="#9b8be0" stroke-width="1.1"/>
    ${tag("AI", 92, 89, "#5E4DB2", 7)}
  `, "AI invoice matching");
}

function artChurn() {
  return svg(`
    <rect x="38" y="16" width="104" height="74" rx="6" fill="#f5f9fe" stroke="#88a9c9" stroke-width="1.4"/>
    <circle cx="62" cy="40" r="10" fill="#0C66E4"/><circle cx="62" cy="37" r="4" fill="#fff"/><path d="M54 46 C56 41 68 41 70 46" fill="#fff"/>
    <rect x="80" y="32" width="42" height="5" rx="2.5" fill="#8fb1d1"/>
    <rect x="80" y="42" width="28" height="4" rx="2" fill="#b9cde2"/>
    <path d="M54 72 L70 64 L84 69 L102 56 L124 50" fill="none" stroke="#C9372C" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="124" cy="50" r="4" fill="#C9372C"/>
    <path d="M114 48 L124 50 L120 58" fill="none" stroke="#C9372C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="134" cy="26" r="10" fill="#fff1ee" stroke="#C9372C" stroke-width="1.4"/>
    <path d="M130 30 L138 22 M134 22 V30" stroke="#C9372C" stroke-width="1.8" stroke-linecap="round"/>
    ${tag("AI", 118, 82, "#C9372C", 7)}
  `, "AI churn prediction");
}

function artForecast() {
  return svg(`
    <rect x="34" y="18" width="112" height="72" rx="6" fill="#f8fbff" stroke="#8aabc9" stroke-width="1.4"/>
    <path d="M48 78 H134 M48 78 V28" stroke="#9db6cf" stroke-width="1.6" stroke-linecap="round"/>
    ${[0, 1, 2, 3].map((i) => `<line x1="48" y1="${40 + i * 11}" x2="134" y2="${40 + i * 11}" stroke="#e1eaf3" stroke-width="1"/>`).join("")}
    <path d="M54 72 L72 62 L88 66 L104 48 L126 34" fill="none" stroke="#0C66E4" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M118 34 H126 V42" fill="none" stroke="#0C66E4" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M54 72 L72 62 L88 66 L104 48 L126 34 V78 H54 Z" fill="#0C66E4" opacity=".08"/>
    <circle cx="104" cy="48" r="3.2" fill="#fff" stroke="#0C66E4" stroke-width="2"/>
    <circle cx="72" cy="62" r="3.2" fill="#fff" stroke="#0C66E4" stroke-width="2"/>
    ${tag("MIS", 118, 26, "#0C66E4", 6.2)}
  `, "Forecasting");
}

function artBi() {
  return svg(`
    <rect x="32" y="16" width="116" height="76" rx="6" fill="#f8fbff" stroke="#8aabc9" stroke-width="1.4"/>
    <rect x="32" y="16" width="116" height="14" rx="6" fill="#0C66E4"/>
    <circle cx="40" cy="23" r="2" fill="#ff7a6b"/><circle cx="47" cy="23" r="2" fill="#f5c451"/>
    ${[46, 56, 70, 94, 112].map((x, i) => `<rect x="${x}" y="${78 - [14, 28, 20, 44, 34][i]}" width="12" height="${[14, 28, 20, 44, 34][i]}" rx="2" fill="${["#7cc4ff", "#0C66E4", "#7cc4ff", "#007A78", "#0C66E4"][i]}"/>`).join("")}
    <path d="M44 70 L66 56 L84 63 L104 42 L126 48" fill="none" stroke="#5E4DB2" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="126" cy="48" r="3.5" fill="#5E4DB2"/>
    ${tag("BI", 128, 27, "#fff", 6.4)}
  `, "Business intelligence dashboard");
}

function artSpreadsheet() {
  return svg(`
    <rect x="36" y="16" width="108" height="78" rx="6" fill="#f4fbf7" stroke="#79b79d" stroke-width="1.4"/>
    <rect x="36" y="16" width="108" height="14" rx="6" fill="#1F845A"/>
    <rect x="46" y="36" width="88" height="8" rx="2" fill="#bfe4d1"/>
    ${[48, 62, 76].map((y) => `<rect x="46" y="${y}" width="88" height="9" rx="2" fill="#fff" stroke="#c7e2d4" stroke-width="1"/>${[56, 78, 100, 122].map((x) => `<line x1="${x}" y1="${y}" x2="${x}" y2="${y + 9}" stroke="#d8ede2" stroke-width="1"/>`).join("")}`).join("")}
    <rect x="88" y="58" width="14" height="17" rx="1.5" fill="#8fd4b0" opacity=".8"/>
    <rect x="110" y="50" width="14" height="25" rx="1.5" fill="#39a978" opacity=".75"/>
    ${tag("SHEETS", 90, 27, "#fff", 6)}
  `, "Spreadsheet and database tools");
}

function artErp() {
  return svg(windowFrame(`
    <rect x="46" y="35" width="18" height="38" rx="2" fill="#1f4f8c"/>
    ${[40, 47, 54, 61].map((y) => `<rect x="50" y="${y}" width="10" height="3" rx="1.5" fill="#b7d8ff"/>`).join("")}
    <rect x="70" y="35" width="64" height="10" rx="2" fill="#e3f0ff"/>
    <rect x="70" y="50" width="28" height="10" rx="2" fill="#cfe6ff"/>
    <rect x="102" y="50" width="32" height="10" rx="2" fill="#cfe6ff"/>
    <rect x="70" y="64" width="64" height="9" rx="2" fill="#dbeaff"/>
    ${[77, 89, 101, 113, 125].map((x) => `<rect x="${x}" y="43" width="5" height="5" rx="1" fill="#5a9be0"/>`).join("")}
  `, "#1d63b8", "ERP"), "Enterprise resource planning");
}

function artMes() {
  return svg(windowFrame(`
    <path d="M64 72 V52 H76 V64 H86 V46 H98 V64 H108 V52 H120 V72 Z" fill="#36506e"/>
    <path d="M70 46 A8 8 0 1 1 80 40" fill="none" stroke="#f2a33a" stroke-width="3" stroke-linecap="round"/>
    <circle cx="70" cy="46" r="4" fill="#f2a33a"/>
    <rect x="96" y="34" width="26" height="18" rx="3" fill="#1d3550"/>
    ${led(102, 41, "#57d9a3")}${led(109, 41, "#57c2ff")}${led(102, 47, "#57d9a3")}
    <path d="M104 52 V60 M112 52 V60" stroke="#8fa8c4" stroke-width="2"/>
  `, "#0b5b74", "MES"), "Manufacturing execution system");
}

function artScm() {
  return svg(`
    <rect x="84" y="46" width="46" height="26" rx="3" fill="#0C66E4"/>
    <path d="M130 54 H144 L154 66 V72 H130 Z" fill="#2b8fe8"/>
    <rect x="134" y="58" width="11" height="8" rx="1.5" fill="#d8eeff"/>
    <rect x="58" y="54" width="34" height="18" rx="3" fill="#dceafa" stroke="#7fa3c8" stroke-width="1.2"/>
    <circle cx="76" cy="79" r="8" fill="#22364f" stroke="#8fa8c4" stroke-width="2"/>
    <circle cx="142" cy="79" r="8" fill="#22364f" stroke="#8fa8c4" stroke-width="2"/>
    <circle cx="104" cy="79" r="8" fill="#22364f" stroke="#8fa8c4" stroke-width="2"/>
    <circle cx="104" cy="79" r="3" fill="#8fa8c4"/><circle cx="142" cy="79" r="3" fill="#8fa8c4"/><circle cx="76" cy="79" r="3" fill="#8fa8c4"/>
    <path d="M22 34 C26 22 44 20 51 30 C60 28 66 36 62 42 H28 C23 42 21 38 22 34 Z" fill="#e1f1ff" stroke="#7da3c5" stroke-width="1.1"/>
    <path d="M54 36 H70 M66 32 L70 36 L66 40" fill="none" stroke="#0C66E4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M132 30 C136 20 150 19 156 27 C165 26 169 34 165 38 H136 C132 38 130 34 132 30 Z" fill="#dff6ef" stroke="#62ad99" stroke-width="1.1"/>
    ${tag("SCM", 109, 64, "#fff", 6.4)}
  `, "Supply chain management");
}

function artCrm() {
  return svg(`
    <path d="M38 36 H142 V76 C142 82 136 86 130 86 H50 C44 86 38 82 38 76 Z" fill="#f0f8ff" stroke="#7da3c5" stroke-width="1.4"/>
    <path d="M38 36 L90 64 L142 36" fill="none" stroke="#0C66E4" stroke-width="2.6" stroke-linejoin="round"/>
    ${[[58, 46], [72, 46], [86, 46]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="9" fill="${["#0C66E4", "#5E4DB2", "#007A78"][i]}"/><circle cx="${x}" cy="${y - 2}" r="3.2" fill="#fff"/><path d="M${x - 5} ${y + 5} C${x - 4} ${y + 1} ${x + 4} ${y + 1} ${x + 5} ${y + 5}" fill="#fff"/>`).join("")}
    <circle cx="126" cy="62" r="13" fill="#ffe7e2" stroke="#C9372C" stroke-width="1.5"/>
    <path d="M126 70 C118 64 121 57 126 61 C131 57 134 64 126 70 Z" fill="#C9372C"/>
    <path d="M48 30 C48 22 72 22 72 30" fill="none" stroke="#7da3c5" stroke-width="1.8" stroke-dasharray="3 3"/>
    ${tag("CRM", 90, 83, "#0C66E4", 6.4)}
  `, "Customer relationship management");
}

function artHcm() {
  return svg(`
    <rect x="42" y="20" width="96" height="68" rx="6" fill="#f5f9fd" stroke="#88a9c9" stroke-width="1.4"/>
    <rect x="42" y="20" width="30" height="68" rx="6" fill="#0C66E4"/>
    <circle cx="57" cy="42" r="9" fill="#d9ebff"/><circle cx="57" cy="40" r="3.5" fill="#0C66E4"/><path d="M50 48 C52 43 62 43 64 48" fill="#0C66E4"/>
    ${[60, 68, 76].map((y) => `<rect x="50" y="${y}" width="14" height="3" rx="1.5" fill="#a8d0ff"/>`).join("")}
    <rect x="82" y="34" width="44" height="6" rx="3" fill="#8fb1d1"/>
    <rect x="82" y="46" width="32" height="4" rx="2" fill="#b9cde2"/>
    ${[[92, 66], [112, 66], [132, 66]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="8" fill="${i === 1 ? "#007A78" : "#d9eaf7"}"/><circle cx="${x}" cy="${y - 2}" r="2.8" fill="${i === 1 ? "#fff" : "#5c86ad"}"/><path d="M${x - 4} ${y + 4} C${x - 3} ${y + 1} ${x + 3} ${y + 1} ${x + 4} ${y + 4}" fill="${i === 1 ? "#fff" : "#5c86ad"}"/>`).join("")}
    ${tag("HR", 57, 84, "#fff", 7)}
  `, "Human capital management");
}

function artAutomation() {
  return svg(`
    <circle cx="68" cy="52" r="22" fill="none" stroke="#0C66E4" stroke-width="8" stroke-dasharray="10 5"/>
    <circle cx="68" cy="52" r="8" fill="#dbeaff" stroke="#0C66E4" stroke-width="3"/>
    <circle cx="112" cy="62" r="16" fill="none" stroke="#22A06B" stroke-width="6.5" stroke-dasharray="8 4"/>
    <circle cx="112" cy="62" r="5.5" fill="#dcf7eb" stroke="#22A06B" stroke-width="2.4"/>
    <path d="M30 90 H150" stroke="#8ca7c4" stroke-width="2" stroke-linecap="round"/>
    <path d="M44 32 C58 20 86 18 104 26" fill="none" stroke="#7da3c5" stroke-width="2" stroke-dasharray="4 3"/>
    <path d="M98 22 L106 27 L98 32" fill="none" stroke="#5c86ad" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="126" y="26" width="26" height="18" rx="4" fill="#e6f3ff" stroke="#7da3c5" stroke-width="1.2"/>
    ${led(134, 35, "#57d9a3")}${led(141, 35, "#57c2ff")}
    ${tag("AUTO", 90, 104, "#0C66E4", 6)}
  `, "Process automation");
}

function artQuality() {
  return svg(`
    <path d="M90 14 L130 28 V54 C130 74 112 88 90 96 C68 88 50 74 50 54 V28 Z" fill="#e9f8f2" stroke="#1F845A" stroke-width="2"/>
    <path d="M72 54 L85 67 L110 40" fill="none" stroke="#1F845A" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="126" cy="66" r="14" fill="#fff" stroke="#0C66E4" stroke-width="2.5"/>
    <path d="M136 76 L150 90" stroke="#0C66E4" stroke-width="4" stroke-linecap="round"/>
    <path d="M120 66 H132 M126 60 V72" stroke="#0C66E4" stroke-width="2" stroke-linecap="round"/>
    ${tag("QA", 90, 36, "#1F845A", 6.4)}
  `, "Quality control");
}

function artInnovation() {
  return svg(`
    <path d="M90 18 C72 18 60 31 60 47 C60 59 68 68 76 75 V84 H104 V75 C112 68 120 59 120 47 C120 31 108 18 90 18 Z" fill="#fff7d6" stroke="#c48b39" stroke-width="1.8"/>
    <path d="M82 84 H98 V92 H82 Z" fill="#b9c8d8"/>
    <path d="M88 34 C82 38 80 46 82 54" fill="none" stroke="#c48b39" stroke-width="2.2" stroke-linecap="round"/>
    <circle cx="90" cy="47" r="10" fill="#f5c451" opacity=".55"/>
    <path d="M90 24 V14 M64 32 L57 25 M116 32 L123 25 M50 52 H40 M130 52 H140" stroke="#e0a43b" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M48 88 C54 82 60 82 64 86 M112 88 C118 82 124 82 128 86" fill="none" stroke="#7da3c5" stroke-width="2" stroke-linecap="round"/>
    ${tag("LAB", 90, 103, "#c48b39", 6.4)}
  `, "Innovation lab and digital twin");
}

function artServitization() {
  return svg(`
    <path d="M56 36 L90 18 L124 36 V74 L90 92 L56 74 Z" fill="#eef7ff" stroke="#0C66E4" stroke-width="1.8"/>
    <path d="M56 36 L90 54 L124 36 M90 54 V92" fill="none" stroke="#7fb4ea" stroke-width="1.5"/>
    <path d="M72 72 A22 22 0 0 1 108 72" fill="none" stroke="#007A78" stroke-width="3.5" stroke-linecap="round"/>
    <path d="M104 64 L110 74 L100 74" fill="none" stroke="#007A78" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="90" cy="54" r="6" fill="#007A78"/>
    <path d="M28 54 H46 M134 54 H152" stroke="#7da3c5" stroke-width="2" stroke-dasharray="3 3"/>
    ${tag("PSS", 90, 104, "#007A78", 6.4)}
  `, "Product-service platform");
}

function artCustomer() {
  return svg(`
    <circle cx="90" cy="54" r="30" fill="#f7fbff" stroke="#0C66E4" stroke-width="1.3" stroke-dasharray="4 4"/>
    <circle cx="90" cy="54" r="12" fill="#0C66E4"/>
    <path d="M84 54 H96 M90 48 V60" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>
    ${[[46, 32, "#007A78"], [134, 32, "#5E4DB2"], [46, 78, "#5E4DB2"], [134, 78, "#007A78"]].map(([x, y, c]) => `<circle cx="${x}" cy="${y}" r="11" fill="#fff" stroke="${c}" stroke-width="1.5"/><circle cx="${x}" cy="${y - 2}" r="3.5" fill="${c}"/><path d="M${x - 5} ${y + 5} C${x - 4} ${y + 1} ${x + 4} ${y + 1} ${x + 5} ${y + 5}" fill="${c}"/>`).join("")}
    <path d="M57 39 L70 46 M123 39 L110 46 M57 71 L70 64 M123 71 L110 64" stroke="#8fb2d3" stroke-width="1.8"/>
    ${tag("CVC", 90, 102, "#0C66E4", 6.4)}
  `, "Customer value and co-creation");
}

function artDss() {
  return svg(`
    <rect x="34" y="16" width="112" height="74" rx="6" fill="#f8fbff" stroke="#8aabc9" stroke-width="1.4"/>
    <path d="M90 26 V44 M90 44 L60 64 M90 44 L120 64 M60 64 L44 78 M60 64 L76 78 M120 64 L104 78 M120 64 L136 78" fill="none" stroke="#5E4DB2" stroke-width="2" stroke-linecap="round"/>
    <circle cx="90" cy="26" r="7" fill="#5E4DB2"/>
    ${[[60, 64], [120, 64]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="6" fill="#a18cff"/>`).join("")}
    ${[[44, 78], [76, 78], [104, 78], [136, 78]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="5" fill="${i % 2 ? "#c8bdf5" : "#7b61ff"}"/>`).join("")}
    ${tag("DSS", 90, 86, "#5E4DB2", 7)}
  `, "Decision support system");
}

function artEss() {
  return svg(`
    <rect x="30" y="18" width="120" height="74" rx="6" fill="#f8fbff" stroke="#8aabc9" stroke-width="1.4"/>
    <path d="M44 82 H136 M44 82 V28" stroke="#9db6cf" stroke-width="1.6" stroke-linecap="round"/>
    ${[0, 1, 2].map((i) => `<line x1="44" y1="${42 + i * 13}" x2="136" y2="${42 + i * 13}" stroke="#e1eaf3" stroke-width="1"/>`).join("")}
    <path d="M50 74 L72 62 L90 68 L112 46 L130 36" fill="none" stroke="#5E4DB2" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="112" cy="46" r="3.6" fill="#fff" stroke="#5E4DB2" stroke-width="2"/>
    <circle cx="130" cy="36" r="3.6" fill="#fff" stroke="#5E4DB2" stroke-width="2"/>
    <path d="M80 28 L86 20 L92 28 L98 20 L104 28 Z" fill="#c48b39"/>
    ${tag("ESS", 82, 88, "#5E4DB2", 7)}
  `, "Executive support system");
}

function artDataMining() {
  return svg(`
    <rect x="38" y="22" width="104" height="62" rx="6" fill="#f8fbff" stroke="#8aabc9" stroke-width="1.4"/>
    ${Array.from({ length: 4 }, (_, row) => Array.from({ length: 6 }, (_, col) => `<circle cx="${52 + col * 15}" cy="${36 + row * 12}" r="3" fill="${(row + col) % 3 === 0 ? "#5E4DB2" : "#b9cfe4"}"/>`).join("")).join("")}
    <circle cx="104" cy="60" r="16" fill="#fff" stroke="#0C66E4" stroke-width="2.6"/>
    <path d="M116 72 L130 86" stroke="#0C66E4" stroke-width="4" stroke-linecap="round"/>
    <path d="M96 60 H112 M104 52 V68" stroke="#0C66E4" stroke-width="2" stroke-linecap="round"/>
    ${tag("DM", 68, 84, "#5E4DB2", 6.4)}
  `, "Data-mining workbench");
}

function artApp() {
  return svg(windowFrame(`
    ${[54, 84, 114].map((x, i) => `<rect x="${x}" y="38" width="22" height="16" rx="3" fill="${["#8fc4ff", "#5aa6f0", "#2b8be8"][i]}" opacity="${0.85 - i * 0.1}"/>`).join("")}
    ${[54, 84, 114].map((x) => `<rect x="${x}" y="59" width="22" height="4" rx="2" fill="#a9d1f8" opacity=".7"/>`).join("")}
    ${[54, 84, 114].map((x) => `<rect x="${x}" y="67" width="16" height="4" rx="2" fill="#a9d1f8" opacity=".45"/>`).join("")}
    <circle cx="121" cy="58" r="9" fill="#0C66E4" opacity=".9"/>
    <path d="M117 58 L120 61 L126 55" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  `, "#1557aa", "APP"), "Application");
}

function artTraining() {
  return svg(`
    <path d="M54 44 L90 26 L126 44 L90 62 Z" fill="#17324d"/>
    <path d="M54 44 V58 L90 76 L126 58 V44" fill="#2b4f73"/>
    <path d="M90 62 V76" stroke="#f5c451" stroke-width="2"/>
    <path d="M126 44 V64" stroke="#f5c451" stroke-width="2.2"/><circle cx="126" cy="68" r="4" fill="#f5c451"/>
    <path d="M66 66 C72 72 80 76 90 76 C100 76 108 72 114 66" fill="none" stroke="#7fb4ea" stroke-width="1.6" stroke-dasharray="3 3"/>
    <circle cx="46" cy="36" r="12" fill="#e9f2ff" stroke="#7fb4ea" stroke-width="1.3"/>
    ${led(42, 34, "#57d9a3")}${led(50, 34, "#57c2ff")}
    ${tag("LEARN", 90, 92, "#17324d", 6.4)}
  `, "Training and learning");
}

function artRollout() {
  return svg(`
    <path d="M84 18 C106 26 118 48 116 74 L96 64 V84 H72 V64 L52 74 C50 48 62 26 84 18 Z" fill="#e9f2ff" stroke="#0C66E4" stroke-width="1.8"/>
    <path d="M84 24 C100 31 110 48 110 68" fill="none" stroke="#7fb4ea" stroke-width="2"/>
    <circle cx="84" cy="44" r="11" fill="#0C66E4"/><circle cx="84" cy="44" r="5" fill="#dcecff"/>
    <path d="M62 68 L48 86 L72 80 M106 68 L120 86 L96 80" fill="#a8c9ee" stroke="#5c8fc4" stroke-width="1.4"/>
    <path d="M82 86 C80 94 84 100 90 104 C96 100 100 94 98 86 Z" fill="#f5a623"/>
    <path d="M122 26 L132 18 M126 38 H140 M30 42 H42 M36 58 L24 66" stroke="#57c2ff" stroke-width="2.2" stroke-linecap="round"/>
    ${tag("GO", 84, 48, "#fff", 6.5)}
  `, "Rollout plan");
}

function artLabVirtualization() {
  return svg(`
    <rect x="34" y="26" width="46" height="66" rx="6" fill="#1c2d44"/>
    <rect x="39" y="32" width="36" height="54" rx="3" fill="#0c1c30"/>
    ${[38, 48, 58, 68].map((y, i) => `<rect x="43" y="${y}" width="28" height="7" rx="1.6" fill="${i === 1 ? "#24405f" : "#1a324d"}" stroke="#365578" stroke-width=".7"/>${led(64, y + 3.5, i % 2 ? "#57d9a3" : "#57c2ff")}`).join("")}
    <rect x="92" y="20" width="56" height="18" rx="4" fill="#e9f2ff" stroke="#0C66E4" stroke-width="1.3"/>
    <rect x="98" y="25" width="22" height="4" rx="2" fill="#0C66E4"/><rect x="98" y="31" width="34" height="3" rx="1.5" fill="#8fb6de"/>
    <rect x="92" y="44" width="56" height="18" rx="4" fill="#e7f8f2" stroke="#1F845A" stroke-width="1.3"/>
    <rect x="98" y="49" width="22" height="4" rx="2" fill="#1F845A"/><rect x="98" y="55" width="34" height="3" rx="1.5" fill="#8ecdb7"/>
    <rect x="92" y="68" width="56" height="18" rx="4" fill="#f3f0ff" stroke="#5E4DB2" stroke-width="1.3"/>
    <rect x="98" y="73" width="22" height="4" rx="2" fill="#5E4DB2"/><rect x="98" y="79" width="34" height="3" rx="1.5" fill="#b7a9e8"/>
    <path d="M80 40 H92 M80 53 H92 M80 68 H92" stroke="#7da3c5" stroke-width="1.6" stroke-dasharray="3 3"/>
  `, "Server virtualization lab");
}

function artLabEdge() {
  return svg(`
    <rect x="46" y="54" width="88" height="34" rx="6" fill="#243b57" stroke="#5e84ab" stroke-width="1.4"/>
    <rect x="54" y="62" width="32" height="18" rx="3" fill="#0d1f34"/>
    ${[0, 1, 2].map((i) => `<polyline points="${58 + i * 8},76 ${62 + i * 8},68 ${67 + i * 8},73 ${71 + i * 8},65" fill="none" stroke="#57c2ff" stroke-width="1.5" opacity=".8"/>`).join("")}
    ${led(100, 68, "#57d9a3")}${led(108, 68, "#57c2ff")}${led(116, 68, "#57d9a3")}
    <rect x="98" y="75" width="22" height="4" rx="2" fill="#4d6f94"/>
    <path d="M90 54 V30" stroke="#7f9fc2" stroke-width="2.2"/><circle cx="90" cy="26" r="4" fill="#57c2ff"/>
    <path d="M40 44 C40 34 58 32 64 40 C74 38 80 48 75 54 H46 C41 54 38 50 40 44 Z" fill="#e6f4ff" stroke="#7da3c5" stroke-width="1.1"/>
    <path d="M112 44 C112 34 130 32 136 40 C146 38 152 48 147 54 H118 C113 54 110 50 112 44 Z" fill="#e7f8f2" stroke="#62ad99" stroke-width="1.1"/>
    <path d="M26 98 H154" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
  `, "Edge box on Line 2 lab");
}

function artLabVision() {
  return svg(`
    <rect x="38" y="22" width="104" height="64" rx="6" fill="#14263d"/>
    <rect x="46" y="30" width="36" height="48" rx="3" fill="#e9f2ff"/>
    <path d="M54 48 C60 40 68 40 74 48 C68 56 60 56 54 48 Z" fill="none" stroke="#C9372C" stroke-width="2.4"/>
    <circle cx="64" cy="48" r="4" fill="#C9372C"/>
    <rect x="92" y="34" width="40" height="24" rx="3" fill="#0c1f35" stroke="#57c2ff" stroke-width="1.3"/>
    <path d="M98 52 L108 42 L116 48 L126 38" fill="none" stroke="#57d9a3" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="92" y="64" width="40" height="5" rx="2" fill="#3f6488"/><rect x="92" y="72" width="26" height="5" rx="2" fill="#3f6488"/>
    <circle cx="148" cy="30" r="4" fill="#C9372C"/><path d="M146 30 H150" stroke="#fff" stroke-width="1.5"/>
    <path d="M26 94 H154" stroke="#314d6e" stroke-width="2" stroke-linecap="round"/>
  `, "Edge vision inspection lab");
}

function artLabQuantum() {
  return svg(`
    <circle cx="90" cy="54" r="10" fill="#7b61ff"/>
    <ellipse cx="90" cy="54" rx="42" ry="16" fill="none" stroke="#57c2ff" stroke-width="2.2" transform="rotate(24 90 54)"/>
    <ellipse cx="90" cy="54" rx="42" ry="16" fill="none" stroke="#b59cff" stroke-width="2.2" transform="rotate(-24 90 54)"/>
    <ellipse cx="90" cy="54" rx="42" ry="16" fill="none" stroke="#7fb4ea" stroke-width="1.6" transform="rotate(90 90 54)"/>
    <circle cx="128" cy="37" r="4.5" fill="#57c2ff"/><circle cx="52" cy="41" r="4.5" fill="#b59cff"/><circle cx="90" cy="86" r="4.5" fill="#57d9a3"/>
    <rect x="74" y="74" width="32" height="16" rx="3" fill="#1d3550" stroke="#7d8fff" stroke-width="1.2"/>
    ${[0, 1, 2].map((i) => `<line x1="${80 + i * 7}" y1="74" x2="${80 + i * 7}" y2="66" stroke="#8fa8c4" stroke-width="1.8"/>`).join("")}
    ${tag("QUANTUM", 90, 102, "#5E4DB2", 6.2)}
  `, "Quantum chemistry lab");
}

function artProgramProcess() {
  return svg(`
    <path d="M38 40 H78 M62 30 L78 40 L62 50" fill="none" stroke="#0C66E4" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="84" y="24" width="56" height="32" rx="5" fill="#eaf3ff" stroke="#0C66E4" stroke-width="1.5"/>
    ${[92, 102, 112].map((x, i) => `<rect x="${x}" y="33" width="8" height="8" rx="2" fill="${i === 1 ? "#0C66E4" : "#8fc0f5"}"/>`).join("")}
    <path d="M44 78 C58 68 74 86 90 78 C106 70 120 84 136 76" fill="none" stroke="#57c2ff" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="5 4"/>
    <circle cx="46" cy="78" r="5" fill="#0C66E4"/><circle cx="90" cy="78" r="5" fill="#22A06B"/><circle cx="136" cy="76" r="5" fill="#5E4DB2"/>
  `, "Process redesign sprint program");
}

function artProgramDecision() {
  return svg(`
    <rect x="58" y="16" width="64" height="20" rx="4" fill="#0f3f7a"/>
    ${[70, 90, 110].map((x) => `<rect x="${x - 8}" y="22" width="16" height="8" rx="2" fill="#cfe6ff"/>`).join("")}
    <path d="M90 36 V54 M60 54 V72 M90 54 V84 M120 54 V72" fill="none" stroke="#7c95b3" stroke-width="2" stroke-linecap="round"/>
    <rect x="42" y="54" width="38" height="30" rx="4" fill="#eaf3ff" stroke="#0C66E4" stroke-width="1.4"/>
    <rect x="102" y="54" width="38" height="30" rx="4" fill="#eaf3ff" stroke="#0C66E4" stroke-width="1.4"/>
    <rect x="70" y="72" width="42" height="26" rx="4" fill="#eaf3ff" stroke="#0C66E4" stroke-width="1.4"/>
    ${led(52, 64, "#57d9a3")}${led(112, 64, "#57d9a3")}${led(80, 82, "#57c2ff")}
    <path d="M48 70 H64 M108 70 H124 M76 88 H100" stroke="#7da3c5" stroke-width="2" stroke-linecap="round"/>
  `, "Decision-rights workshop program");
}

function artProgramRoadshow() {
  return svg(`
    <rect x="34" y="22" width="112" height="54" rx="5" fill="#eef7ff" stroke="#5E4DB2" stroke-width="1.5"/>
    <path d="M90 34 L110 44 V58 H70 V44 Z" fill="#5E4DB2"/>
    <circle cx="90" cy="44" r="6" fill="#fff"/><path d="M82 53 C84 48 96 48 98 53" fill="#fff"/>
    <path d="M54 92 H126 M78 78 V92 M102 78 V92" stroke="#7da3c5" stroke-width="3" stroke-linecap="round"/>
    <path d="M28 36 L38 42 L28 48 M152 36 L142 42 L152 48" fill="none" stroke="#57c2ff" stroke-width="2" stroke-linecap="round"/>
    <path d="M128 30 L138 24 M124 40 H138" stroke="#5E4DB2" stroke-width="2" stroke-linecap="round"/>
  `, "Executive roadshow program");
}

function artProgramBootcamp() {
  return svg(`
    <path d="M54 42 L90 24 L126 42 L90 60 Z" fill="#17324d"/>
    <path d="M54 42 V56 L90 74 L126 56 V42" fill="#2b4f73"/>
    <path d="M90 60 V74" stroke="#57c2ff" stroke-width="2"/>
    <path d="M126 42 V62" stroke="#f5c451" stroke-width="2.2"/><circle cx="126" cy="66" r="4" fill="#f5c451"/>
    <path d="M46 78 H134" stroke="#8fb0cf" stroke-width="2" stroke-linecap="round" stroke-dasharray="4 4"/>
    ${[[60, 88], [90, 92], [120, 88]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="7" fill="#eaf3ff" stroke="#7da3c5" stroke-width="1.2"/><circle cx="${x}" cy="${y - 1}" r="2.4" fill="#5c86ad"/>`).join("")}
  `, "Power-user bootcamp program");
}

function artProgramInnovation() {
  return svg(`
    <path d="M90 16 C74 16 64 27 64 42 C64 53 71 60 78 67 V76 H102 V67 C109 60 116 53 116 42 C116 27 106 16 90 16 Z" fill="#fff7d6" stroke="#c48b39" stroke-width="1.7"/>
    <path d="M84 76 H96 V86 H84 Z" fill="#b9c8d8"/>
    <circle cx="90" cy="42" r="10" fill="#f5c451" opacity=".6"/>
    <path d="M90 22 V12 M66 28 L59 21 M114 28 L121 21 M50 44 H40 M130 44 H140" stroke="#e0a43b" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M50 94 L90 82 L130 94" fill="none" stroke="#57c2ff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
  `, "Innovation challenge program");
}

function artProgramEducation() {
  return svg(`
    <path d="M44 46 L90 22 L136 46 Z" fill="#1F845A"/>
    <rect x="50" y="46" width="80" height="42" rx="3" fill="#e7f8f2" stroke="#1F845A" stroke-width="1.5"/>
    <rect x="82" y="60" width="16" height="28" rx="2" fill="#1F845A"/>
    <rect x="58" y="54" width="16" height="14" rx="2" fill="#bfe6d7"/><rect x="106" y="54" width="16" height="14" rx="2" fill="#bfe6d7"/>
    <path d="M64 54 V68 M110 54 V68" stroke="#fff" stroke-width="1.5"/>
    <path d="M40 92 H140" stroke="#8fb0cf" stroke-width="2" stroke-linecap="round"/>
    <circle cx="90" cy="34" r="5" fill="#fff"/><path d="M84 38 H96" stroke="#fff" stroke-width="2"/>
  `, "Technical college partnership program");
}

function artProgramPartner() {
  return svg(`
    <path d="M28 56 L52 42 L74 54 L64 70 L42 76 Z" fill="#e6f3ff" stroke="#0C66E4" stroke-width="1.5"/>
    <path d="M152 56 L128 42 L106 54 L116 70 L138 76 Z" fill="#e7f8f2" stroke="#1F845A" stroke-width="1.5"/>
    <path d="M68 58 L82 50 L90 58 L98 50 L112 58 L104 70 L90 64 L76 70 Z" fill="#f5c451" stroke="#c48b39" stroke-width="1.4"/>
    <path d="M42 30 C42 22 62 22 62 30 M118 30 C118 22 138 22 138 30" fill="none" stroke="#7da3c5" stroke-width="1.8" stroke-dasharray="3 3"/>
    <circle cx="90" cy="34" r="8" fill="#0C66E4"/><path d="M85 34 L89 38 L96 30" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  `, "Vendor implementation partner program");
}

function artProgramStandards() {
  return svg(`
    <rect x="48" y="16" width="84" height="76" rx="5" fill="#f8fbff" stroke="#5E4DB2" stroke-width="1.5"/>
    <path d="M60 28 H120" stroke="#5E4DB2" stroke-width="3" stroke-linecap="round"/>
    ${[40, 50, 60].map((y, i) => `<path d="M60 ${y} H${112 - i * 12}" stroke="#9ca7ba" stroke-width="2.4" stroke-linecap="round"/>`).join("")}
    <circle cx="90" cy="74" r="11" fill="none" stroke="#5E4DB2" stroke-width="1.5"/>
    <path d="M79 74 H101 M90 63 C82 68 82 80 90 85 C98 80 98 68 90 63 Z M90 63 V85" fill="none" stroke="#5E4DB2" stroke-width="1.2"/>
    <path d="M30 36 H42 M30 54 H42 M138 36 H150 M138 54 H150" stroke="#7da3c5" stroke-width="2" stroke-linecap="round"/>
  `, "Industry standards group program");
}

function artProgramChange() {
  return svg(`
    <path d="M58 36 A36 36 0 0 1 124 36" fill="none" stroke="#0C66E4" stroke-width="5" stroke-linecap="round"/>
    <path d="M118 26 L126 38 L112 40" fill="none" stroke="#0C66E4" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M122 70 A36 36 0 0 1 56 70" fill="none" stroke="#22A06B" stroke-width="5" stroke-linecap="round"/>
    <path d="M62 80 L54 68 L68 66" fill="none" stroke="#22A06B" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="90" cy="53" r="9" fill="#17324d"/>
    ${[[70, 46], [110, 46], [70, 62], [110, 62]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="6" fill="${i % 2 ? "#8fc4ff" : "#7fd6b8"}"/>`).join("")}
  `, "Change sprint program");
}

const ART = {
  desktop: artDesktop,
  laptop: artLaptop,
  phone: artPhone,
  tablet: artPhone,
  plant: artPlant,
  server: artServer,
  network: artNetwork,
  email: artEmail,
  cloud: artCloud,
  database: artDatabase,
  warehouse: artWarehouse,
  lake: artLake,
  mart: artMart,
  nosql: artNoSql,
  hadoop: artHadoop,
  integration: artIntegration,
  mdm: artMdm,
  knowledge: artKnowledge,
  edge: artEdge,
  ai: artAi,
  vision: artVision,
  invoice: artInvoice,
  churn: artChurn,
  forecast: artForecast,
  bi: artBi,
  spreadsheet: artSpreadsheet,
  erp: artErp,
  mes: artMes,
  scm: artScm,
  crm: artCrm,
  hcm: artHcm,
  automation: artAutomation,
  quality: artQuality,
  innovation: artInnovation,
  servitization: artServitization,
  customer: artCustomer,
  dss: artDss,
  ess: artEss,
  datamining: artDataMining,
  app: artApp,
  training: artTraining,
  rollout: artRollout,
  lab_virtualization: artLabVirtualization,
  lab_edge: artLabEdge,
  lab_vision: artLabVision,
  lab_quantum: artLabQuantum,
  program_process: artProgramProcess,
  program_decision: artProgramDecision,
  program_roadshow: artProgramRoadshow,
  program_training: artProgramBootcamp,
  program_innovation: artProgramInnovation,
  program_education: artProgramEducation,
  program_partner: artProgramPartner,
  program_standards: artProgramStandards,
  program_change: artProgramChange,
};

// A vendor or cloud brand can span several application types.
const applicationGlyphs = {
  sap: "erp", netsuite: "erp", kingdee: "erp", custom_erp: "erp", hybrid_erp: "erp",
  siemens_mes: "mes", hybrid_mes: "mes", scm_suite: "scm", extranet: "scm", edi: "scm",
  salesforce: "crm", hubspot: "crm", workday: "hcm", bi_olap: "bi", ml_forecast: "forecast",
  ai_vision: "vision", ai_invoice: "invoice", ai_churn: "churn", data_mart: "mart",
  process_automation_kit: "automation", quality_control_tower: "quality", innovation_lab: "innovation",
  servitization_platform: "servitization", customer_value_platform: "customer",
  decision_modeler: "dss", executive_cockpit: "ess", data_mining_workbench: "datamining",
  power_bi: "bi", tableau: "bi",
};

export function glyphKindFor(item = {}) {
  const key = String(item.key || item.id || item.code || "").toLowerCase();
  if (Object.hasOwn(applicationGlyphs, key)) return applicationGlyphs[key];
  const text = [item.key, item.id, item.code, item.name, item.label, item.category, item.cat,
    item.needName, item.type, item.tagline, item.table_item, item.complement_label,
    item.assetClass, item.vendor, item.used_for].filter(Boolean).join(" ").toLowerCase();

  // IT Lab modules.
  if (/lb01|virtualiz/.test(key) || /server virtualization/.test(text)) return "lab_virtualization";
  if (/lb02|edge_box/.test(key) || /edge box on line 2/.test(text)) return "lab_edge";
  if (/lb03|edge_vision/.test(key) || /defect detection at the edge/.test(text)) return "lab_vision";
  if (/lb04|quantum/.test(key) || /quantum chemistry/.test(text)) return "lab_quantum";

  // IT Powerhouse programs.
  if (/process_redesign|pb-01/.test(key) || /process redesign sprint/.test(text)) return "program_process";
  if (/decision_rights|pb-02/.test(key) || /decision-rights workshop/.test(text)) return "program_decision";
  if (/executive_roadshow|pb-03/.test(key) || /executive roadshow/.test(text)) return "program_roadshow";
  if (/power_user_bootcamp|pb-04/.test(key) || /power-user bootcamp/.test(text)) return "program_training";
  if (/innovation_challenge|pb-05/.test(key) || /innovation challenge/.test(text)) return "program_innovation";
  if (/technical_college|pb-06/.test(key) || /technical college partnership/.test(text)) return "program_education";
  if (/vendor_implementation|pb-07/.test(key) || /vendor implementation partner/.test(text)) return "program_partner";
  if (/industry_standards|pb-08/.test(key) || /industry standards group/.test(text)) return "program_standards";
  if (/change_sprint|pb-09/.test(key) || /change sprint/.test(text)) return "program_change";

  // Inherited estate and specific named systems.
  if (/plant_equipment/.test(text) || /assembly line|robot cell|robot cells/.test(text)) return "plant";
  if (/\bphones\b|company android|android phone/.test(text)) return "phone";
  if (/desktops?\b|elitedesk|desktop pcs?/.test(text)) return "desktop";
  if (/laptop|notebook|thinkpad/.test(text)) return "laptop";
  if (/tablet/.test(text)) return "tablet";
  if (/spreadsheets?\b|excel and access|microsoft excel|microsoft access/.test(text)) return "spreadsheet";
  if (/exchange email|microsoft exchange|email and collaboration|collaboration and email|microsoft 365|google workspace/.test(text)) return "email";
  if (/perimeter firewall|firewall|\bnetwork\b|router|wi-?fi|wireless|\bvpn\b/.test(text)) return "network";
  if (/stock.database|sql server|\bsql\b|relational database/.test(text)) return "database";
  if (/poweredge|server room|server_os|windows server|operating system|on.?prem|hyper-?v|rack server|\bserver\b/.test(text)) return "server";
  if (/sage 300|sage\b/.test(text)) return "erp";
  if (/project management|project portfolio/.test(text)) return "app";

  // Chapter 1 / training / lab generic context.
  if (/\btraining\b|on-the-job|learning program/.test(text)) return "training";
  if (/\brollout\b|cut-over/.test(text)) return "rollout";

  // Data, cloud and platform services.
  if (/cloud warehouse|data warehouse/.test(text)) return "warehouse";
  if (/data lake|\blake\b/.test(text)) return "lake";
  if (/data mart|\bmart\b/.test(text)) return "mart";
  if (/nosql|document store/.test(text)) return "nosql";
  if (/hadoop|big-data|big data/.test(text)) return "hadoop";
  if (/master data|\bmdm\b/.test(text)) return "mdm";
  if (/integration platform|\bintegration\b|\bapi\b|middleware/.test(text)) return "integration";
  if (/public cloud|hybrid platform|cloud platform|cloud service|private cloud|cloud\b/.test(text)) return "cloud";
  if (/edge box|edge kit|edge and iot|edge_kit|\bedge\b/.test(text)) return "edge";
  if (/knowledge|content management|expert directory|document management|\bwiki\b/.test(text)) return "knowledge";
  if (/collaboration|teamwork|workflow collaboration/.test(text)) return "email";

  // Applications and specialised systems.
  if (/process automation|workflow automation|automation kit/.test(text)) return "automation";
  if (/quality control|quality assurance|\bquality\b/.test(text)) return "quality";
  if (/innovation lab|digital twin|innovation/.test(text)) return "innovation";
  if (/product-service|servitization/.test(text)) return "servitization";
  if (/customer value|co-creation/.test(text)) return "customer";
  if (/decision model|decision modelling|decision support|\bdss\b/.test(text)) return "dss";
  if (/executive strategy|executive cockpit|\bess\b|executive reporting/.test(text)) return "ess";
  if (/data-mining|data mining/.test(text)) return "datamining";
  if (/power bi|tableau|\bbi\b|olap|business intelligence|analytics and bi|reporting/.test(text)) return "bi";
  if (/forecast/.test(text)) return "forecast";
  if (/vision inspection|computer vision|machine vision/.test(text)) return "vision";
  if (/invoice matching/.test(text)) return "invoice";
  if (/churn/.test(text)) return "churn";
  if (/\bai\b|artificial intelligence|machine learning/.test(text)) return "ai";
  if (/siemens|opcenter|\bmes\b|manufacturing execution/.test(text)) return "mes";
  if (/supply chain|\bscm\b|supplier extranet|supplier exchange|supplier collaboration|\bedi\b|logistics/.test(text)) return "scm";
  if (/salesforce|hubspot|\bcrm\b/.test(text)) return "crm";
  if (/workday|human capital|\bhcm\b|human resources|\bhr\b|payroll/.test(text)) return "hcm";
  if (/\bsap\b|netsuite|kingdee|\berp\b/.test(text)) return "erp";
  if (/project portfolio|application console|system console/.test(text)) return "app";

  return "app";
}

export function deviceGlyphSvg({ model = "app", kind = "", name = "" } = {}) {
  const art = kind || model || "app";
  const draw = ART[art] || ART.app;
  return draw(name);
}

export function deviceGlyphDataUri({ model, kind, name } = {}) {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(deviceGlyphSvg({ model, kind, name }))}`;
}

export function glyphSrcFor(item = {}) {
  const kind = item?.glyphKind || glyphKindFor(item);
  return deviceGlyphDataUri({ model: kind, kind, name: item?.name || "" });
}
