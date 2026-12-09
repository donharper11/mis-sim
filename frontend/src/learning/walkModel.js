// Process walk model: turns the walk state into everything the page draws.
// Ported from the design prototype (mockups/p0-layered/project/Research.dc.html, S63–S64).
// Process content lives in ./processes/*.json (copied from design/11-layered-flow/processes).
import p2p from "./processes/p2p.json";
import o2c from "./processes/o2c.json";

export const PROCESSES = { P2P: p2p, O2C: o2c };
export const PROCESS_LIST = [["P2P", "Procure-to-pay"], ["O2C", "Order-to-cash"]];

export const UC = { OP: "#E56910", PR: "#0C66E4", IL: "#1F845A", FI: "#6E5DC6", SM: "#CA3521", OL: "#1F845A", "": "#626F86" };
const UCN = { OP: "orange", PR: "blue", IL: "green", FI: "purple", SM: "red", OL: "green" };
export const SPEED = { slow: 38, medium: 70, fast: 130 };

const ICON = {
  email: ["M3 6h18v12H3z M3 6l9 7 9-7", "#0C66E4", "Email"],
  po: ["M6 3h9l4 4v14H6z M15 3v4h4 M9 12h7 M9 16h7", "#0C66E4", "PO-3312"],
  pdf: ["M6 3h9l4 4v14H6z M15 3v4h4 M9 13h6 M9 17h4", "#C9372C", "PDF confirmation"],
  truck: ["M2 7h12v9H2z M14 10h4l3 3v3h-7z M4 18a2 2 0 1 0 4 0a2 2 0 1 0-4 0 M15 18a2 2 0 1 0 4 0a2 2 0 1 0-4 0", "#1F845A", "3,000 kg"],
  drum: ["M6 5c0-1.5 12-1.5 12 0v14c0 1.5-12 1.5-12 0z M6 5c0 1.5 12 1.5 12 0 M6 10h12 M6 15h12", "#E56910", "Lot L-88"],
  sheet: ["M4 4h16v16H4z M4 9h16 M4 14h16 M10 4v16", "#1F845A", "Stock: 6,400 kg"],
  invoice: ["M6 3h12v18l-3-2-3 2-3-2-3 2z M9 8h6 M9 12h6 M9 16h3", "#6E5DC6", "Invoice $55,200"],
  pay: ["M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M12 7v10 M15 9.5c-.5-1-1.6-1.5-3-1.5-1.6 0-2.7.8-2.7 2s1.1 1.6 2.7 2 2.7.8 2.7 2-1.1 2-2.7 2c-1.4 0-2.5-.5-3-1.5", "#6E5DC6", "$55,200 paid"],
  you: ["M9 6a3 3 0 1 0 6 0a3 3 0 1 0-6 0 M6 21c0-4 2.7-7 6-7s6 3 6 7", "#172B4D", "You are here"],
  pack: ["M3 7h16v10H3z M19 10h2v4h-2 M7 10v4 M11 10v4", "#E56910", "Packs"],
};
export const SICON = {
  email: "M3 6h18v12H3z M3 6l9 7 9-7",
  sheet: "M4 4h16v16H4z M4 9h16 M4 14h16 M10 4v16",
  app: "M3 4h18v14H3z M3 8h18 M8 21h8 M12 18v3",
  db: "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3z M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
  cloud: "M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 9a4.5 4.5 0 0 0 1 9z",
  paper: "M6 3h9l4 4v14H6z M15 3v4h4 M9 12h7 M9 16h5",
};
const BOX = [["input", "1 Input", "#0C66E4", "#E9F2FF", "#CCE0FF"], ["processing", "2 Processing", "#C25100", "#FFF3EB", "#FEDEC8"], ["storage", "3 Storage", "#216E4E", "#DCFFF1", "#BAF3DB"], ["output", "4 Output", "#5E4DB2", "#F3F0FF", "#DFD8FD"]];
const KIND = { email: ["#0C66E4", "Email"], screen: ["#44546F", "Screen"], pdf: ["#C9372C", "PDF"], paper: ["#A54800", "Paper"], form: ["#A54800", "Form"], sheet: ["#1F845A", "Spreadsheet"] };

export const INITIAL_WALK = { proc: "P2P", saved: {}, tab: "units", at: 0, playing: false, stop: 0, flags: {}, checked: {}, speed: "slow", wp: null, dur: 0, ph: null, sg: null, sdur: 0 };

const Yp = (y) => Math.round(y * (44 / 56) * 100) / 100;
const clone = (x) => JSON.parse(JSON.stringify(x));
const dist = (a, b) => { const dx = (a[0] - b[0]) * 10, dy = (a[1] - b[1]) * 4.4; return Math.sqrt(dx * dx + dy * dy); };
const TX = (i) => 20 + i * 162;

function stageOf(D) { return D.stage || { init: { truck: null, doors: 0, lifts: {}, goods: {} }, goods: {}, lifts: {}, travel: {}, acts: {} }; }

function applyOps(S, ops) {
  ops.forEach((o) => {
    if (o.truck) S.truck = o.truck.slice();
    if (o.doors != null) S.doors = o.doors;
    if (o.lift) S.lifts[o.lift] = [o.p[0], o.p[1], S.lifts[o.lift][2]];
    if (o.load) S.lifts[o.load][2] = o.v;
    if (o.goods) S.goods[o.goods] = Math.max(0, o.set != null ? o.set : (S.goods[o.goods] || 0) + o.add);
  });
}

// Stage (vehicles and goods) as it stands once step k is done.
function fold(SG, k) {
  const S = clone(SG.init);
  for (let i = 0; i <= k; i++) {
    const tv = SG.travel[i];
    if (tv && tv.length) S.truck = tv[tv.length - 1].slice();
    (SG.acts[i] || []).forEach((a) => applyOps(S, a.do));
  }
  return S;
}

// The whole playback as frames: { st: walk-state patch, ms: hold, len: travel length }.
export function buildFrames(D) {
  const steps = D.steps, SG = stageOf(D), F = [];
  const S = clone(SG.init);
  let cs = { at: 0, wp: null, ph: null, sg: clone(S), sdur: 0.8 };
  const push = (o, ms, len) => { cs = { ...cs, ...o }; F.push({ st: cs, ms: ms || 0, len: len || 0 }); };
  const runActs = (k) => (SG.acts[k] || []).forEach((a) => { applyOps(S, a.do); push({ sg: clone(S), sdur: a.ms / 1000 }, a.ms); });
  const dataPh = (k) => {
    const n = Math.max(...steps[k].records.map((r) => r.lines.length));
    push({ ph: 0 }, 700); push({ ph: 1 }, 1500); push({ ph: 2 }, 1000 + n * 800); push({ ph: 3 }, 2400);
  };
  runActs(0); dataPh(0);
  for (let k = 1; k < steps.length; k++) {
    let prev = [steps[k - 1].x, steps[k - 1].y];
    const L = (steps[k].via || []).concat([[steps[k].x, steps[k].y]]), tv = SG.travel[k] || [];
    L.forEach((q, j) => {
      const pin = j === L.length - 1;
      if (tv[j]) S.truck = tv[j].slice();
      push({ at: pin ? k : k - 1, wp: pin ? null : q, ph: null, sg: clone(S), sdur: -1 }, 0, dist(prev, q));
      prev = q;
    });
    runActs(k); dataPh(k);
  }
  return F;
}

export function frameTiming(fr, speed) {
  const sp = SPEED[speed] || 38, fct = Math.max(0.45, 38 / sp), dur = fr.len ? fr.len / sp : 0.8;
  return { patch: { ...fr.st, dur, sdur: fr.st.sdur < 0 ? dur : fr.st.sdur * fct }, wait: fr.len ? dur * 1000 : fr.ms * fct };
}

export function walkView(W) {
  const D = PROCESSES[W.proc] || p2p, OUT = D.outside || "Supplier", SG = stageOf(D);
  const steps = D.steps, clampI = (i) => Math.max(0, Math.min(steps.length - 1, i)), cur = clampI(W.at);
  let cum = 0; const cumDays = steps.map((s) => (cum += s.days));
  const spotBy = {}; steps.forEach((s) => s.spots.forEach((p) => { spotBy[p.id] = { step: s.n, ...p }; }));
  const { checked, flags } = W, mode = W.tab;
  const realAll = Object.keys(spotBy).filter((k) => spotBy[k].real);
  const inChecked = (k) => !!checked[spotBy[k].step];
  const found = realAll.filter((k) => inChecked(k) && flags[k]);
  const falseAl = Object.keys(spotBy).filter((k) => !spotBy[k].real && inChecked(k) && flags[k]);
  const missed = realAll.filter((k) => inChecked(k) && !flags[k]);
  const legOf = (i) => { const a = steps[i - 1], b = steps[i]; return [[a.x, a.y]].concat(b.via || [], [[b.x, b.y]]); };
  const segs = [];
  for (let i = 1; i < steps.length; i++) {
    const done = W.at >= i;
    segs.push({ pts: legOf(i).map((q) => q[0] * 10 + "," + Math.round(q[1] * 44) / 10).join(" "), stroke: done ? "#0C66E4" : "#8590A2", w: done ? 3.5 : 2.5 });
  }
  const hand = steps.filter((s, i) => i > 0 && s.handoff).map((s) => {
    const L = legOf(s.n - 1), a = L[Math.floor((L.length - 1) / 2)], b = L[Math.floor(L.length / 2)];
    return { left: `calc(${(a[0] + b[0]) / 2}% - 9px)`, top: `calc(${Yp((a[1] + b[1]) / 2)}% - 9px)`, title: "Hand-off: " + s.handoff };
  });
  const walkStop = clampI(W.stop);
  const pins = steps.map((s, i) => {
    const on = (mode === "walk" ? walkStop : cur) === i, ck = !!checked[s.n];
    return { i, n: s.n, left: `calc(${s.x}% - 15px)`, top: `calc(${Yp(s.y)}% - 15px)`, bg: on ? "#0C66E4" : ck ? "#DCFFF1" : "#fff", fg: on ? "#fff" : "#172B4D", bd: "2px solid " + (UC[s.unit] || "#626F86"), label: s.label };
  });
  const tok = steps[mode === "walk" ? walkStop : cur];
  const ic = ICON[mode === "walk" ? "you" : tok.carrier] || ICON.po;
  const SYS = D.systems, sysBy = {}; SYS.forEach((y) => { sysBy[y.id] = y; });
  const ipOf = (x, hi = []) => ({
    n: x.n, label: x.label,
    boxes: BOX.map((b, bi) => ({ k: b[1], t: x.ipos[b[0]], fg: b[2], bg: b[3], bd: b[4], glow: hi.includes(bi) ? "0 0 0 3px " + b[2] : "none" })),
    sys: SYS.map((y) => {
      const used = x.systems.includes(y.id), st = x.stores === y.id;
      return { id: y.id, name: y.name, pid: y.pid, holds: y.holds, icon: SICON[y.kind], tag: st ? "Data stored here" : used ? "Used at this step" : "Not used here", op: used ? 1 : 0.45, bd: st ? "#1F845A" : used ? "#0C66E4" : "#DCDFE4", bg: st ? "#DCFFF1" : used ? "#E9F2FF" : "#fff", fg: st ? "#164B35" : used ? "#09326C" : "#44546F" };
    }),
  });

  const PL = !!W.playing && mode === "map", ph = PL ? W.ph : 3;
  const at2 = mode === "walk" ? walkStop : cur, st2 = steps[at2];
  const SS = PL && W.sg ? W.sg : fold(SG, at2), sdur = PL ? Math.max(0.2, W.sdur || 0.8) : 1.5;
  const goods = [];
  Object.keys(SG.goods).forEach((g) => {
    const G = SG.goods[g], n = SS.goods[g] || 0;
    G.slots.forEach((p, i) => goods.push({ key: g + i, x: p[0], y: p[1], on: i < n, kind: G.kind }));
  });
  const lifts = Object.keys(SG.lifts).map((id) => { const L = SS.lifts[id]; return { id, x: L[0], y: L[1], carry: L[2] ? SG.lifts[id].carry : null }; });
  const tiles = SYS.map((y, i) => {
    let j = -1, rec = null;
    const pre = PL && ph === null && !W.wp;
    for (let q = pre ? at2 - 1 : at2; q >= 0; q--) { const r = steps[q].records.find((z) => z.sys === y.id); if (r) { j = q; rec = r; break; } }
    const now = j === at2, live = now && PL && ph !== null, lit = now && (!PL || ph !== null), store = st2.stores === y.id;
    const hideTxt = live && (ph === 0 || ph === 1), typing = live && ph === 2;
    const lines = rec ? rec.lines.map((t, li) => {
      const shown = !hideTxt, warn = rec.warn.includes(li) && shown;
      return { t, n: t.length + 1, w: shown ? t.length + 1 + "ch" : "0ch", dur: typing ? (0.5 + t.length * 0.035).toFixed(2) + "s" : "0s", delay: typing ? (li * 0.8).toFixed(2) + "s" : "0s", fg: warn ? "#AE2E24" : "#172B4D", wt: warn ? 700 : 400 };
    }) : [];
    const landing = live && store && ph === 1;
    return { id: y.id, name: y.short, title: y.name + (y.pid ? " (" + y.pid + ")" : "") + ": " + y.holds, icon: SICON[y.kind], lines, left: TX(i) / 10 + "%", top: 470 / 5.6 + "%", w: "15%", h: 78 / 5.6 + "%",
      bd: landing ? "#1F845A" : lit ? "#0C66E4" : "#C7CCD4", bg: lit ? "#fff" : "#F1F2F4", fg: lit ? "#0055CC" : "#626F86", glow: landing ? "0 0 0 4px rgba(31,132,90,.3)" : lit ? "0 0 0 3px rgba(12,102,228,.22)" : "none" };
  });
  const stIdx = SYS.findIndex((y) => y.id === st2.stores);
  const nextPin = steps[Math.min(steps.length - 1, cur + (PL && ph === null && W.wp ? 1 : 0))];
  const flyPt = PL && ph >= 1 ? [(TX(stIdx) + 30) / 10, 488 / 5.6] : [nextPin.x, Yp(nextPin.y)];
  const PHT = PL && ph !== null ? [["Input: " + st2.ipos.input, "#0C66E4"], ["Input: " + st2.ipos.input, "#0C66E4"], ["Processing and storage: " + st2.ipos.processing + " → " + sysBy[st2.stores].short, "#C25100"], ["Output: " + st2.ipos.output, "#5E4DB2"]][ph] : null;

  const s = steps[walkStop], sk = !!checked[s.n];
  const kd = KIND[s.artefact.kind] || KIND.screen;
  const lines = s.artefact.lines.map((l) => {
    const p = spotBy[l.spot], fl = !!flags[l.spot];
    let verdict = "", vFg = "#44546F", vBg = "transparent";
    if (sk) {
      if (p.real && fl) { verdict = "✓ Problem spotted"; vFg = "#216E4E"; vBg = "#DCFFF1"; }
      else if (p.real) { verdict = "Missed"; vFg = "#AE2E24"; vBg = "#FFECEB"; }
      else if (fl) { verdict = "False alarm"; vFg = "#A54800"; vBg = "#FFF7D6"; }
      else verdict = "Fine";
    }
    return { spot: l.spot, t: l.t, flagged: fl, checked: sk, verdict, vFg, vBg, why: sk ? p.why : "", need: sk && p.real ? p.need : "" };
  });
  const byUnit = {};
  found.forEach((k) => { const p = spotBy[k], u = p.need.split(" · ")[0]; (byUnit[u] = byUnit[u] || []).push({ step: p.step, need: p.need.split(" · ")[1], why: p.why }); });
  const linked = (c) => found.includes(c.from) && found.includes(c.to);

  return {
    D, steps, mode, PL,
    name: D.name, summary: D.summary, trigger: D.trigger, outcome: D.outcome,
    units: D.units.map((u) => ({ ...u, color: UC[u.code] })),
    segs, hand, pins,
    tok: { left: `calc(${mode === "map" && W.wp ? W.wp[0] : tok.x}% + 10px)`, top: `calc(${Yp(mode === "map" && W.wp ? W.wp[1] : tok.y)}% + 8px)`, dur: W.playing && mode === "map" ? (W.dur || 0.8).toFixed(2) + "s" : "1.5s", path: ic[0], bg: ic[1], text: mode === "walk" ? ic[2] : (tok.token || ic[2]) + " · day " + cumDays[cur] },
    truck: SS.truck ? { x: SS.truck[0], y: SS.truck[1], r: SS.truck[2], doors: !!SS.doors, dur: sdur.toFixed(2) + "s" } : null,
    goods, lifts, liftDur: sdur.toFixed(2) + "s", tiles,
    fly: { left: `calc(${flyPt[0]}% - 10px)`, top: `calc(${flyPt[1]}% - 10px)`, op: PL && (ph === 0 || ph === 1) ? 1 : 0, label: st2.inDoc },
    out: { left: `calc(${st2.x}% - 20px)`, top: `calc(${Yp(st2.y)}% + 40px)`, op: PL && ph === 3 ? 1 : 0, t: st2.ipos.output },
    phase: PHT ? { text: PHT[0], fg: PHT[1] } : null,
    ip: ipOf(steps[cur], PL && ph !== null ? [[0], [0], [1, 2], [3]][ph] : []),
    badges: steps.map((x) => { const y = sysBy[x.stores]; return { n: x.n, left: `calc(${x.x}% + 7px)`, top: `calc(${Yp(x.y)}% - 27px)`, icon: SICON[y.kind], title: "Step " + x.n + ": data stored in " + y.name }; }),
    caption: W.playing && W.wp ? "On the way to step " + (cur + 2) + ": " + (steps[cur + 1].handoff || "moves on") + "." : steps[cur].caption,
    atN: cur + 1, day: cumDays[cur], total: cum,
    rows: steps.map((x, i) => ({ i, n: x.n, label: x.label, unit: x.unit || OUT, uFg: UC[x.unit], who: x.who, system: x.system, days: x.days, cum: "Day " + cumDays[i], handoff: x.handoff || "—", store: sysBy[x.stores].name, on: i === cur })),
    nHand: steps.filter((x) => x.handoff).length, nSteps: steps.length,
    stop: { i: walkStop, n: s.n, label: s.label, who: s.who, unit: s.unit || OUT, zone: D.zones.find((z) => z.id === s.zone).label, system: s.system, title: s.artefact.title, kindLabel: kd[1], kindBg: kd[0], lines, checked: sk, hasNext: walkStop < steps.length - 1, handoff: s.handoff || "", ip: ipOf(s) },
    score: { checked: Object.keys(checked).length, found: found.length, possible: realAll.filter(inChecked).length, falseAl: falseAl.length, missed: missed.length },
    note: Object.keys(byUnit).sort().map((u) => ({ unit: u, color: UC[u] || "#626F86", items: byUnit[u] })),
    chain: D.chain.map((c) => { const ok = linked(c); return { key: c.from + c.to, from: "Step " + spotBy[c.from].step, to: "Step " + spotBy[c.to].step, text: ok ? c.text : "Spot both ends to connect these two steps.", fg: ok ? "#172B4D" : "#8590A2", bd: ok ? "#0C66E4" : "#DCDFE4", mk: ok ? "→" : "·" }; }),
    nChain: D.chain.filter(linked).length, chainTotal: D.chain.length,
    whoLine: D.units.length + " units and the " + OUT.toLowerCase(),
    legend: D.units.map((u) => u.name + " " + UCN[u.code]).join(" · "),
    sceneLabel: "Floor plan: " + D.zones.map((z) => z.label).join(", ") + ", with the route of the order",
  };
}

// What is saved per student and process (learning_progress item "walk.<proc>").
export const progressItem = (proc) => "walk." + proc.toLowerCase();
export function progressOf(W) { return { flags: W.flags, checked: W.checked, stop: W.stop }; }
