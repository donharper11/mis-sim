/* eslint-disable react/prop-types */
import { useId } from "react";

// Lightweight SVG "rendition" shown on each visual studio card. It has no external
// assets and dims its lights/screen when the local power preview is switched off.
export default function DeviceGlyph({ model = "app", powered = true, name = "" }) {
  const uid = useId().replace(/:/g, "");
  const led = (cx, cy, index = 0) => (
    <circle
      cx={cx}
      cy={cy}
      r="2.4"
      fill={powered ? (index % 2 ? "#4bce97" : "#57d9a3") : "#5e6b81"}
      className={powered ? "vis-led-on" : "vis-led-off"}
      style={{ animationDelay: `${index * 0.35}s` }}
    />
  );

  if (model === "desktop") {
    return (
      <svg className={`vis-glyph is-${powered ? "on" : "off"}`} viewBox="0 0 180 110" aria-hidden="true">
        <defs>
          <linearGradient id={`desk-screen-${uid}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#0d5bb5" />
            <stop offset="100%" stopColor="#1f8fff" />
          </linearGradient>
        </defs>
        <rect x="30" y="8" width="96" height="66" rx="7" fill="#26364d" />
        <rect x="36" y="14" width="84" height="50" rx="3" fill="#0e223d" />
        {powered ? <rect className="vis-screen-glow" x="38" y="16" width="80" height="46" rx="2" fill={`url(#desk-screen-${uid})`} /> : null}
        <text x="78" y="37" textAnchor="middle" className="vis-monitor-text" fill="#eef7ff" fontSize="8" fontWeight="700" letterSpacing="0.08em">HP ELITEDESK</text>
        <text x="78" y="51" textAnchor="middle" className="vis-monitor-text" fill="#d7eaff" fontSize="7" fontWeight="600">{powered ? "ONLINE · READY" : "POWER OFF"}</text>
        <rect x="68" y="74" width="20" height="9" rx="2" fill="#394b66" />
        <rect x="54" y="83" width="48" height="5" rx="2.5" fill="#44546f" />
        {powered ? <rect className="vis-screen-glow" x="38" y="16" width="80" height="46" rx="2" fill="#69b8ff" opacity="0.18" /> : null}
        <rect x="134" y="14" width="32" height="80" rx="5" fill="#24344a" />
        <rect x="139" y="20" width="22" height="8" rx="2" fill="#3d5270" />
        <rect x="139" y="33" width="22" height="8" rx="2" fill="#3d5270" />
        <rect x="139" y="46" width="16" height="4" rx="2" fill="#3d5270" />
        <circle cx="150" cy="72" r="5" fill="#1a293f" stroke="#4d6585" strokeWidth="1.5" />
        {led(158, 71, 0)}
        <rect x="24" y="95" width="126" height="6" rx="3" fill="#c9d6e8" />
        <rect x="44" y="98" width="32" height="2" rx="1" fill="#8fa4c2" />
      </svg>
    );
  }

  if (model === "rack") {
    return (
      <svg className={`vis-glyph is-${powered ? "on" : "off"}`} viewBox="0 0 180 110" aria-hidden="true">
        <rect x="55" y="5" width="70" height="100" rx="8" fill="#1c2d44" />
        <rect x="61" y="11" width="58" height="88" rx="4" fill="#0c1c30" />
        {[18, 34, 50, 66, 82].map((y, index) => (
          <g key={y}>
            <rect x="66" y={y} width="48" height="11" rx="2.5" fill={index === 1 ? "#24405f" : "#1c344f"} stroke="#365578" strokeWidth="0.9" />
            <rect x="70" y={y + 4} width="21" height="3" rx="1.5" fill="#48698c" />
            {led(103, y + 5.5, index)}
            {led(109, y + 5.5, index + 1)}
          </g>
        ))}
        {powered ? <rect className="vis-screen-glow" x="66" y="18" width="48" height="11" rx="2.5" fill="#3fa9ff" opacity="0.16" /> : null}
        <rect x="51" y="102" width="78" height="5" rx="2.5" fill="#607896" />
        <path d="M45 25 C32 25 32 78 45 78" fill="none" stroke="#9fb7d5" strokeWidth="2" strokeDasharray="3 4" opacity="0.7" />
        <circle cx="45" cy="25" r="3" fill={powered ? "#4bce97" : "#5e6b81"} />
        <circle cx="45" cy="78" r="3" fill={powered ? "#57d9a3" : "#5e6b81"} />
      </svg>
    );
  }

  if (model === "cloud") {
    return (
      <svg className={`vis-glyph is-${powered ? "on" : "off"}`} viewBox="0 0 180 110" aria-hidden="true">
        <defs>
          <linearGradient id={`cloud-${uid}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#e5f3ff" />
            <stop offset="100%" stopColor="#8bc8ff" />
          </linearGradient>
        </defs>
        <path d="M54 49 C48 42 52 31 63 30 C67 18 85 15 94 25 C105 17 121 23 122 35 C134 35 140 45 134 53 C131 58 124 59 117 59 H62 C55 59 50 55 54 49 Z" fill={powered ? `url(#cloud-${uid})` : "#576a83"} />
        {powered ? <ellipse cx="92" cy="42" rx="28" ry="12" fill="#ffffff" opacity="0.32" /> : null}
        {[53, 79, 105].map((x, index) => (
          <g key={x}>
            {powered ? <line x1={x} y1="60" x2={x} y2="82" stroke="#57c2ff" strokeWidth="2" strokeDasharray="3 3" className="vis-led-on" style={{ animationDelay: `${index * 0.4}s` }} /> : <line x1={x} y1="60" x2={x} y2="82" stroke="#50647d" strokeWidth="2" strokeDasharray="3 4" />}
            <rect x={x - 12} y="82" width="24" height="16" rx="3" fill="#1b3654" stroke="#4d76a3" strokeWidth="1" />
            {led(x - 6, 90, index)}
            {led(x + 1, 90, index + 1)}
            <rect x={x - 4} y="90" width="8" height="2" rx="1" fill="#4f77a1" />
          </g>
        ))}
        <path d="M32 101 H148" stroke="#314d6e" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }

  if (model === "database") {
    return (
      <svg className={`vis-glyph is-${powered ? "on" : "off"}`} viewBox="0 0 180 110" aria-hidden="true">
        {[78, 54, 30].map((y, index) => (
          <g key={y}>
            <path d={`M58 ${y + 14} V${y + 30} C58 ${y + 38} 122 ${y + 38} 122 ${y + 30} V${y + 14} Z`} fill={index === 0 ? "#1e5f86" : index === 1 ? "#1e6c93" : "#1d78a6"} stroke="#55a9cf" strokeWidth="1" />
            <ellipse cx="90" cy={y + 14} rx="32" ry="10" fill="#2e89b6" stroke="#66bde0" strokeWidth="1" />
            <ellipse cx="90" cy={y + 14} rx="19" ry="6" fill="#154866" opacity="0.65" />
            {led(113, y + 27, index)}
            {led(106, y + 27, index + 1)}
          </g>
        ))}
        {powered ? <path d="M72 29 C72 22 108 22 108 29" fill="none" stroke="#8be4ff" strokeWidth="2" opacity="0.8" /> : null}
        <path d="M42 104 H138" stroke="#314d6e" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }

  if (model === "network") {
    return (
      <svg className={`vis-glyph is-${powered ? "on" : "off"}`} viewBox="0 0 180 110" aria-hidden="true">
        <line x1="66" y1="54" x2="58" y2="24" stroke="#405b7d" strokeWidth="3" strokeLinecap="round" />
        <line x1="114" y1="54" x2="122" y2="24" stroke="#405b7d" strokeWidth="3" strokeLinecap="round" />
        <circle cx="58" cy="22" r="4" fill={powered ? "#4bce97" : "#72839a"} />
        <circle cx="122" cy="22" r="4" fill={powered ? "#57c2ff" : "#72839a"} />
        <rect x="38" y="54" width="104" height="36" rx="10" fill="#22364f" stroke="#51749a" strokeWidth="1.4" />
        <rect x="48" y="64" width="50" height="5" rx="2.5" fill="#47658a" />
        {led(58, 79, 0)}
        {led(67, 79, 1)}
        {led(76, 79, 2)}
        {led(85, 79, 3)}
        {powered ? <path d="M132 66 C140 71 140 81 132 86" fill="none" stroke="#57c2ff" strokeWidth="2" strokeLinecap="round" opacity="0.85" /> : null}
        {powered ? <path d="M138 61 C150 70 150 82 138 91" fill="none" stroke="#57c2ff" strokeWidth="1.5" strokeLinecap="round" opacity="0.5" /> : null}
        <path d="M50 98 H130" stroke="#314d6e" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }

  if (model === "ai") {
    return (
      <svg className={`vis-glyph is-${powered ? "on" : "off"}`} viewBox="0 0 180 110" aria-hidden="true">
        <defs>
          <radialGradient id={`ai-${uid}`} cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#d5c8ff" />
            <stop offset="55%" stopColor="#7b61ff" />
            <stop offset="100%" stopColor="#4d36bd" />
          </radialGradient>
        </defs>
        {[64, 76, 88, 100, 112].map((x) => (
          <g key={x}>
            <line x1={x} y1="28" x2={x} y2="14" stroke="#7d8fa8" strokeWidth="2" strokeLinecap="round" />
            <line x1={x} y1="82" x2={x} y2="96" stroke="#7d8fa8" strokeWidth="2" strokeLinecap="round" />
            <line x1="48" y1={x - 40} x2="34" y2={x - 40} stroke="#7d8fa8" strokeWidth="2" strokeLinecap="round" />
            <line x1="132" y1={x - 40} x2="146" y2={x - 40} stroke="#7d8fa8" strokeWidth="2" strokeLinecap="round" />
          </g>
        ))}
        <rect x="54" y="28" width="72" height="54" rx="9" fill="#263550" stroke="#7d8fff" strokeWidth="1.5" />
        <rect x="63" y="37" width="54" height="36" rx="6" fill="#121f34" />
        <circle cx="90" cy="55" r={powered ? "15" : "11"} fill={powered ? `url(#ai-${uid})` : "#44546f"} />
        {powered ? <circle className="vis-screen-glow" cx="90" cy="55" r="19" fill="none" stroke="#a18cff" strokeWidth="2" opacity="0.55" /> : null}
        {powered ? <path d="M78 55 H102 M90 43 V67 M81 46 L99 64 M99 46 L81 64" stroke="#f1edff" strokeWidth="1.3" opacity="0.75" /> : null}
        {led(68, 42, 0)}
        {led(112, 42, 1)}
        {led(68, 68, 2)}
        {led(112, 68, 3)}
        <path d="M44 100 H136" stroke="#314d6e" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }

  if (model === "database") return null;

  return (
    <svg className={`vis-glyph is-${powered ? "on" : "off"}`} viewBox="0 0 180 110" aria-hidden="true">
      <defs>
        <linearGradient id={`app-${uid}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#1557aa" />
          <stop offset="100%" stopColor="#2b9aff" />
        </linearGradient>
      </defs>
      <rect x="38" y="8" width="104" height="78" rx="8" fill="#21344d" />
      <rect x="44" y="14" width="92" height="62" rx="4" fill="#0b1d34" />
      {powered ? <rect className="vis-screen-glow" x="46" y="16" width="88" height="58" rx="3" fill={`url(#app-${uid})`} /> : null}
      <text x="90" y="33" textAnchor="middle" className="vis-monitor-text" fill="#eef7ff" fontSize="7" fontWeight="800" letterSpacing="0.06em">{name ? name.slice(0, 22).toUpperCase() : "APPLICATION"}</text>
      {[28, 58, 88, 118].map((x, index) => (
        <rect key={x} x={x} y="44" width="22" height="13" rx="2.5" fill={powered ? "#d5ebff" : "#4f637d"} opacity={powered ? 0.72 - index * 0.08 : 0.6} />
      ))}
      {[28, 58, 88, 118].map((x) => (
        <rect key={`${x}-bar`} x={x} y="63" width="22" height="3" rx="1.5" fill={powered ? "#8fcaff" : "#4f637d"} opacity="0.65" />
      ))}
      <text x="90" y="78" textAnchor="middle" className="vis-monitor-text" fill="#d8ebff" fontSize="6.5" fontWeight="700">{powered ? "ONLINE · RUNNING" : "POWER OFF"}</text>
      <rect x="78" y="86" width="24" height="9" rx="2" fill="#394b66" />
      <rect x="60" y="95" width="60" height="5" rx="2.5" fill="#44546f" />
    </svg>
  );
}
