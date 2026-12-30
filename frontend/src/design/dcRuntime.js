import { planVals } from "./planModel.js";
import { LIVE_PLAN_MARKUP } from "./livePlanMarkup.js";
// Renders a design-canvas screen (.dc.html) in a shadow root.
// The prototypes are the source of the layout. This runtime evaluates their
// template (sc-for, sc-if, {{bindings}}) and their Component class.

const EVENTS = { onclick: "click", onchange: "change", oninput: "input", onkeydown: "keydown" };
const PLAN_KINDS = new Set(["applications", "training", "rollout", "infrastructure"]);

const HREF_TO_PATH = {
  "Dashboard.dc.html": "/",
  "Workspace.dc.html": "/workspace",
  "Operations.dc.html": "/operations",
  "Map.dc.html": "/map",
  "Debrief.dc.html": "/debrief",
  "Inbox.dc.html": "/inbox",
  "Coach.dc.html": "/coach",
  "Research.dc.html": "/research",
  "Strategy.dc.html": "/strategy",
  "Platform.dc.html": "/infrastructure",
  "Lab.dc.html": "/lab",
  "Applications.dc.html": "/applications",
  "Training.dc.html": "/training",
  "Rollout.dc.html": "/rollout",
  "Powerhouse.dc.html": "/powerhouse",
  "Market.dc.html": "/market",
  "Data.dc.html": "/data",
};

class DCLogic {
  constructor(props) {
    this.props = props || {};
    this.state = {};
  }

  setState(partial) {
    const next = typeof partial === "function" ? partial(this.state, this.props) : partial;
    this.state = Object.assign({}, this.state, next || {});
    if (this._schedule) this._schedule();
  }
}

DCLogic.prototype.planVals = function planValsFor(kind, opts) {
  return planVals(this, kind, opts);
};

function lookup(scope, path) {
  const parts = String(path).split(".");
  let cur = scope == null ? undefined : scope[parts[0]];
  for (let i = 1; i < parts.length && cur != null; i += 1) cur = cur[parts[i]];
  return cur;
}

function interpolate(value, scope) {
  return String(value ?? "").replace(/\{\{([A-Za-z0-9_.]+)\}\}/g, (_, path) => {
    const found = lookup(scope, path);
    if (found == null || typeof found === "function") return "";
    return String(found);
  });
}

function evalBinding(raw, scope) {
  if (raw == null) return undefined;
  const whole = String(raw).match(/^\{\{([A-Za-z0-9_.]+)\}\}$/);
  if (whole) return lookup(scope, whole[1]);
  return interpolate(raw, scope);
}

function ensureStableListener(el, type) {
  if (!el.__dcListeners) el.__dcListeners = {};
  if (el.__dcListeners[type]) return;
  el.__dcListeners[type] = true;
  el.addEventListener(type, (event) => {
    const handlers = el.__dcHandlers || {};
    const fn = handlers[type];
    if (typeof fn === "function") fn(event);
  });
}

function bindEvent(el, attrName, raw, scope) {
  const type = EVENTS[String(attrName).toLowerCase()];
  if (!type) return;
  const whole = String(raw).match(/^\{\{([A-Za-z0-9_.]+)\}\}$/);
  if (!whole) return;
  const fn = lookup(scope, whole[1]);
  if (typeof fn !== "function") return;
  if (!el.__dcHandlers) el.__dcHandlers = {};
  el.__dcHandlers[type] = fn;
  ensureStableListener(el, type);
}

function renderNodes(nodeList, scope, parent) {
  for (const node of nodeList) {
    if (node.nodeType === Node.TEXT_NODE) {
      const text = interpolate(node.textContent, scope);
      if (text) parent.appendChild(document.createTextNode(text));
      continue;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) continue;
    if (node.tagName === "TEMPLATE" && node.dataset.dc === "if") {
      if (evalBinding(node.getAttribute("value"), scope)) renderNodes(node.content.childNodes, scope, parent);
      continue;
    }
    if (node.tagName === "TEMPLATE" && node.dataset.dc === "for") {
      const list = evalBinding(node.getAttribute("list"), scope);
      const as = node.getAttribute("as") || "item";
      if (Array.isArray(list)) {
        for (const item of list) {
          const child = Object.create(scope);
          child[as] = item;
          renderNodes(node.content.childNodes, child, parent);
        }
      }
      continue;
    }
    if (node.tagName === "HELMET" || node.tagName === "SCRIPT" || node.tagName === "STYLE") continue;
    const el = node.cloneNode(false);
    for (const attr of [...el.attributes]) {
      if (attr.name.startsWith("on") || attr.name.startsWith("hint-")) el.removeAttribute(attr.name);
    }
    for (const attr of node.attributes) {
      if (attr.name.startsWith("hint-") || attr.name.startsWith("on")) {
        if (attr.name.startsWith("on")) bindEvent(el, attr.name, attr.value, scope);
        continue;
      }
      if (!attr.value.includes("{{")) continue;
      const whole = attr.value.match(/^\{\{([A-Za-z0-9_.]+)\}\}$/);
      if (whole && typeof lookup(scope, whole[1]) === "function") {
        bindEvent(el, attr.name, attr.value, scope);
        continue;
      }
      el.setAttribute(attr.name, interpolate(attr.value, scope));
    }
    const inner = node.tagName === "TEMPLATE" ? node.content.childNodes : node.childNodes;
    renderNodes(inner, scope, el);
    if ((el.localName === "input" || el.localName === "textarea" || el.localName === "select") && el.hasAttribute("value")) {
      el.value = el.getAttribute("value");
    }
    parent.appendChild(el);
  }
}

function prepare(html) {
  const start = html.indexOf("<x-dc>");
  const end = html.lastIndexOf("</x-dc>");
  if (start < 0 || end < 0) throw new Error("This screen has no design canvas.");
  let body = html.slice(start, end + "</x-dc>".length);
  body = body.replace(/<sc-live-plan\s*><\/sc-live-plan>/gi, LIVE_PLAN_MARKUP);
  body = body.replace(/<sc-for\b([^>]*)>/gi, (_, attrs) => `<template data-dc="for"${attrs}>`);
  body = body.replace(/<\/sc-for>/gi, "</template>");
  body = body.replace(/<sc-if\b([^>]*)>/gi, (_, attrs) => `<template data-dc="if"${attrs}>`);
  body = body.replace(/<\/sc-if>/gi, "</template>");
  const scriptMatch = html.match(/<script type="text\/x-dc"[^>]*>([\s\S]*?)<\/script>/);
  if (!scriptMatch) throw new Error("This screen has no component script.");
  const doc = new DOMParser().parseFromString(body, "text/html");
  const canvas = doc.querySelector("x-dc");
  if (!canvas) throw new Error("This screen could not be read.");
  const style = canvas.querySelector("style");
  const wrapper = [...canvas.children].find((el) => el.tagName !== "HELMET" && el.tagName !== "STYLE");
  if (!wrapper) throw new Error("This screen has no layout.");
  const Component = new Function("DCLogic", `${scriptMatch[1]}\nreturn Component;`)(DCLogic);
  let css = style ? style.textContent : "";
  css = css.replace("body{", ":host{");
  css += "\n:host{display:block;min-height:100vh;background:#fff}";
  css += "\nbutton.dc-signout{margin-top:8px;border:0;border-top:1px solid #DCDFE4;background:none;width:100%;text-align:left;cursor:pointer;font:inherit;color:#2C3E5D}";
  css += `
.dc-livebar{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;padding:9px 13px;border-radius:7px;background:linear-gradient(90deg,#F1F7FF 0%,#F2FBF7 55%,#FFFAF0 100%);border:1px solid #DCDFE4;font-size:12px;color:#44546F}
.dc-livebadge{display:inline-flex;align-items:center;gap:7px;font-weight:800;font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:#216E4E;background:#DCFFF1;border:1px solid #B5E3CF;border-radius:999px;padding:4px 10px;white-space:nowrap}
.dc-dot{width:8px;height:8px;border-radius:50%;display:inline-block;background:#22A06B;box-shadow:0 0 0 3px rgba(34,160,107,.16);flex:none}
.dc-dot.blue{background:#0C66E4;box-shadow:0 0 0 3px rgba(12,102,228,.14)}
.dc-dot.amber{background:#E2B203;box-shadow:0 0 0 3px rgba(226,178,3,.18)}
.dc-dot.red{background:#C9372C;box-shadow:0 0 0 3px rgba(201,55,44,.15)}
.dc-dot.slate{background:#8590A2;box-shadow:0 0 0 3px rgba(133,144,162,.16)}
.dc-card{background:#fff;border:1px solid #DCDFE4;border-radius:7px;box-shadow:0 1px 2px rgba(9,30,66,.08);padding:16px;display:flex;flex-direction:column;gap:8px;box-sizing:border-box}
.dc-tile{width:38px;height:38px;border-radius:8px;display:inline-flex;align-items:center;justify-content:center;flex:none;font-weight:800;font-size:12px;letter-spacing:.02em}
.dc-meter{height:7px;border-radius:99px;background:#EBECF0;overflow:hidden}
.dc-meter>span{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#0C66E4,#22A06B);transition:width .4s ease}
.dc-chip{display:inline-flex;align-items:center;gap:5px;border-radius:999px;padding:2px 8px;font-size:11px;font-weight:700}
.dc-scan{position:relative;overflow:hidden}
.dc-scan::after{content:"";position:absolute;inset:0;background:linear-gradient(110deg,transparent 25%,rgba(255,255,255,.5) 42%,transparent 60%);transform:translateX(-120%);pointer-events:none}
.dc-live-chip{display:inline-flex;align-items:center}
.dc-live-chip::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:#22A06B;margin-right:6px;flex:none}
.dc-addon-table,.dc-slider-table{border:1px solid #DCDFE4;border-radius:8px;overflow:hidden;background:#fff}
.dc-addon-head,.dc-addon-row{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1.25fr) minmax(0,1.55fr) minmax(108px,.85fr);gap:12px;align-items:center;padding:9px 12px}
.dc-addon-head,.dc-slider-head{background:#F7F8FA;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:#5E6B81}
.dc-addon-row{border-top:1px solid #EBECF0;min-height:64px}
.dc-addon-name,.dc-slider-label{font-size:13px;font-weight:700;color:#172B4D;line-height:1.35}
.dc-addon-sub,.dc-slider-desc{font-size:11px;color:#5E6B81;line-height:1.35;margin-top:2px}
.dc-addon-slider{display:flex;flex-direction:column;gap:4px;min-width:0}
.dc-addon-level{font-size:11px;font-weight:700;color:#0055CC;white-space:nowrap}
.dc-addon-offer,.dc-slider-offer{font-size:12px;color:#44546F;line-height:1.4;min-height:2.8em}
.dc-addon-cost,.dc-slider-cost{text-align:right;font-size:12px;font-weight:700;color:#172B4D;line-height:1.4;white-space:nowrap}
.dc-slider-head,.dc-slider-row{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1.35fr) minmax(0,1.6fr) minmax(106px,.8fr);gap:12px;align-items:center;padding:9px 12px}
.dc-slider-head.dc-three,.dc-slider-row.dc-three{grid-template-columns:minmax(0,1.1fr) minmax(0,1.4fr) minmax(0,1.8fr)}
.dc-slider-row{border-top:1px solid #EBECF0;min-height:60px}
.dc-cost-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px 24px;border:1px solid #DCDFE4;border-radius:8px;padding:16px 18px;background:#F7F8FA}
.dc-cost-item{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#172B4D;line-height:1.45;min-width:0}
.dc-cost-label{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81}
.dc-cost-sub{font-size:12.5px;font-weight:400;color:#5E6B81;line-height:1.5}
.dc-cost-note{grid-column:1/-1;display:flex;flex-direction:column;gap:5px;border-top:1px solid #DFE3E8;padding-top:11px;font-size:12.5px;color:#5E6B81;line-height:1.55}
.dc-plan-notes{border:1px solid #EBECF0;border-radius:8px;padding:13px 16px;background:#F7F8FA;display:flex;flex-direction:column;gap:7px}
.dc-plan-notes p{margin:0;font-size:13px;color:#44546F;line-height:1.55}
input[type="range"].dc-range{-webkit-appearance:none;appearance:none;width:100%;min-width:0;height:22px;margin:0;padding:0;background:transparent;cursor:pointer;touch-action:none}
input[type="range"].dc-range::-webkit-slider-runnable-track{height:6px;border-radius:99px;background:#DCDFE4}
input[type="range"].dc-range::-webkit-slider-thumb{-webkit-appearance:none;appearance:none;width:18px;height:18px;margin-top:-6px;border-radius:50%;background:#0C66E4;border:2px solid #fff;box-shadow:0 1px 3px rgba(9,30,66,.35)}
input[type="range"].dc-range::-moz-range-track{height:6px;border-radius:99px;background:#DCDFE4}
input[type="range"].dc-range::-moz-range-thumb{width:18px;height:18px;border-radius:50%;background:#0C66E4;border:2px solid #fff;box-shadow:0 1px 3px rgba(9,30,66,.35)}
input[type="range"].dc-range:focus-visible{outline:2px solid #85B8FF;outline-offset:3px;border-radius:4px}
@media (max-width: 760px){
  .dc-addon-head,.dc-slider-head{display:none}
  .dc-addon-row,.dc-slider-row,.dc-slider-row.dc-three{grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:6px 12px;padding:10px 12px}
  .dc-addon-row .dc-addon-offer,.dc-slider-row .dc-slider-offer{grid-column:1/-1}
  .dc-addon-row .dc-addon-cost,.dc-slider-row .dc-slider-cost{text-align:left}
}
@media (max-width: 640px){
  .dc-wizard-overlay{padding:8px!important}
  .dc-wizard-modal{width:calc(100vw - 16px)!important;max-height:calc(100vh - 16px)!important}
  .dc-wizard-header{padding:14px 16px 12px!important;gap:10px!important}
  .dc-wizard-header h2{font-size:19px!important}
  .dc-wizard-body{padding:14px 16px!important;gap:12px!important}
  .dc-wizard-footer{padding:12px 16px!important;gap:8px!important}
  .dc-wizard-footer .btn{flex:1 1 auto}
  .dc-wizard-selection{flex-wrap:wrap!important;align-items:flex-start!important;gap:10px!important;padding:10px 12px!important}
  .dc-wizard-selection__media{width:72px!important;height:56px!important}
  .dc-wizard-selection__tile{width:36px!important;height:36px!important}
  .dc-wizard-selection__main{flex:1 1 130px!important;min-width:0!important}
  .dc-wizard-selection__cost{flex:1 1 100%!important;text-align:left!important;white-space:normal!important}
  .dc-addon-row,.dc-slider-row,.dc-slider-row.dc-three{grid-template-columns:minmax(0,1fr)!important;gap:7px!important;padding:11px 12px!important}
  .dc-addon-row .dc-addon-offer,.dc-slider-row .dc-slider-offer{grid-column:auto!important;min-height:0!important}
  .dc-addon-row .dc-addon-cost,.dc-slider-row .dc-slider-cost{text-align:left!important;white-space:normal!important}
  .dc-cost-strip{padding:12px!important;gap:12px!important}
  .dc-wizard-body select{width:100%;min-width:0;box-sizing:border-box}
}
@media (prefers-reduced-motion: no-preference){
  .dc-pulse{animation:dcPulse 1.9s ease-in-out infinite}
  .dc-blink{animation:dcBlink 2.4s ease-in-out infinite}
  .dc-scan::after{animation:dcScan 4.8s ease-in-out infinite}
  .dc-drift{animation:dcDrift 7s ease-in-out infinite}
  .dc-live-chip::before{animation:dcPulse 1.9s ease-in-out infinite}
}
@keyframes dcPulse{0%,100%{opacity:1}50%{opacity:.4}}
@keyframes dcBlink{0%,100%{opacity:1}50%{opacity:.55}}
@keyframes dcScan{0%{transform:translateX(-120%)}55%,100%{transform:translateX(120%)}}
@keyframes dcDrift{0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}
select,input:not([type=checkbox]):not([type=radio]):not([type=range]),textarea{transition:border-color .16s ease,box-shadow .16s ease,background-color .16s ease}
select:hover,input:not([type=checkbox]):not([type=radio]):not([type=range]):hover,textarea:hover{border-color:#85B8FF}
select:focus-visible,input:not([type=checkbox]):not([type=radio]):not([type=range]):focus-visible,textarea:focus-visible{outline:2px solid #85B8FF;outline-offset:1px}
input[type="range"]{accent-color:#0C66E4}
input[type="range"].dc-range::-webkit-slider-thumb{transition:transform .14s ease,box-shadow .14s ease}
input[type="range"].dc-range:hover::-webkit-slider-thumb{transform:scale(1.12);box-shadow:0 2px 8px rgba(12,102,228,.42)}
input[type="range"].dc-range:active::-webkit-slider-thumb{transform:scale(1.04)}
input[type="range"].dc-range::-moz-range-thumb{transition:transform .14s ease,box-shadow .14s ease}
input[type="range"].dc-range:hover::-moz-range-thumb{transform:scale(1.12);box-shadow:0 2px 8px rgba(12,102,228,.42)}
.btn,.chipq,.tier,.lnk{transition:transform .12s ease,box-shadow .14s ease,border-color .16s ease,background-color .16s ease,color .16s ease}
.btn:not([aria-disabled="true"]):not(:disabled):hover,.chipq:hover,.tier:hover{box-shadow:0 3px 8px rgba(9,30,66,.12)}
.btn:not([aria-disabled="true"]):not(:disabled):active,.chipq:active,.tier:active{transform:translateY(1px)}
.opt,.mod,.big{transition:transform .16s ease,box-shadow .18s ease,border-color .18s ease,background-color .18s ease}
@media (prefers-reduced-motion: no-preference){
  .opt:hover,.mod:hover,.big:hover{transform:translateY(-2px);box-shadow:0 7px 18px rgba(9,30,66,.12)}
}
@media (prefers-reduced-motion: reduce){
  select,input,textarea,.btn,.chipq,.tier,.lnk,.opt,.mod,.big,input[type="range"].dc-range::-webkit-slider-thumb,input[type="range"].dc-range::-moz-range-thumb{transition:none}
}
`;
  return { wrapper, css, Component };
}

function focusPath(el, root) {
  const parts = [];
  let cur = el;
  while (cur && cur !== root) {
    const parent = cur.parentElement;
    if (!parent) break;
    parts.push(`${cur.tagName}:${Array.prototype.indexOf.call(parent.children, cur)}`);
    cur = parent;
  }
  return parts.reverse().join("/");
}

function findByPath(root, path) {
  let cur = root;
  for (const part of path.split("/")) {
    if (!part) continue;
    const [tag, index] = part.split(":");
    const next = cur.children[Number(index)];
    if (!next || next.tagName !== tag) return null;
    cur = next;
  }
  return cur;
}

function captureFocus(root) {
  const active = root.getRootNode() instanceof ShadowRoot ? root.getRootNode().activeElement : document.activeElement;
  if (!active || active === root || !root.contains(active)) return null;
  let start = null;
  let end = null;
  try {
    if (typeof active.selectionStart === "number") {
      start = active.selectionStart;
      end = active.selectionEnd;
    }
  } catch {
    start = null;
  }
  return { el: active, path: focusPath(active, root), start, end };
}

function restoreFocus(root, saved) {
  if (!saved) return;
  if (saved.el && saved.el.isConnected && root.contains(saved.el)) return;
  const el = findByPath(root, saved.path);
  if (!el || typeof el.focus !== "function") return;
  try {
    el.focus({ preventScroll: true });
  } catch {
    el.focus();
  }
  try {
    if (saved.start != null && typeof el.setSelectionRange === "function") el.setSelectionRange(saved.start, saved.end);
  } catch {
    /* range inputs have no selection */
  }
}

function morphNode(oldNode, newNode) {
  if (oldNode.nodeType !== newNode.nodeType || oldNode.nodeName !== newNode.nodeName) {
    if (oldNode.parentNode) oldNode.parentNode.replaceChild(newNode, oldNode);
    return newNode;
  }
  if (oldNode.nodeType === Node.TEXT_NODE) {
    if (oldNode.textContent !== newNode.textContent) oldNode.textContent = newNode.textContent;
    return oldNode;
  }
  if (oldNode.nodeType !== Node.ELEMENT_NODE) return oldNode;

  const formControl = oldNode.localName === "input" || oldNode.localName === "textarea" || oldNode.localName === "select";
  for (const attr of [...oldNode.attributes]) {
    if (formControl && attr.name === "value") continue;
    if (!newNode.hasAttribute(attr.name)) oldNode.removeAttribute(attr.name);
  }
  for (const attr of newNode.attributes) {
    if (formControl && attr.name === "value") continue;
    if (oldNode.getAttribute(attr.name) !== attr.value) oldNode.setAttribute(attr.name, attr.value);
  }

  // Keep the same element and event listener, swapping in the freshly captured handlers.
  oldNode.__dcHandlers = newNode.__dcHandlers ? { ...newNode.__dcHandlers } : {};
  for (const type of Object.keys(oldNode.__dcHandlers)) ensureStableListener(oldNode, type);

  const oldChildren = [...oldNode.childNodes];
  const newChildren = [...newNode.childNodes];
  const length = Math.max(oldChildren.length, newChildren.length);
  for (let i = 0; i < length; i += 1) {
    const oldChild = oldChildren[i];
    const newChild = newChildren[i];
    if (oldChild && newChild) morphNode(oldChild, newChild);
    else if (newChild) oldNode.appendChild(newChild);
    else if (oldChild) oldNode.removeChild(oldChild);
  }

  if (oldNode.localName === "input") {
    const active = oldNode.getRootNode()?.activeElement || document.activeElement;
    if (oldNode.type === "checkbox" || oldNode.type === "radio") {
      oldNode.checked = newNode.checked;
    } else if (!(oldNode === active && oldNode.type === "range") && oldNode.value !== newNode.value) {
      oldNode.value = newNode.value;
    }
  } else if (oldNode.localName === "select") {
    oldNode.value = newNode.value;
  } else if (oldNode.localName === "textarea" && oldNode.value !== newNode.value) {
    oldNode.value = newNode.value;
  }
  return oldNode;
}

function morphChildren(parent, source) {
  const oldChildren = [...parent.childNodes];
  const newChildren = [...source.childNodes];
  const length = Math.max(oldChildren.length, newChildren.length);
  for (let i = 0; i < length; i += 1) {
    const oldChild = oldChildren[i];
    const newChild = newChildren[i];
    if (oldChild && newChild) morphNode(oldChild, newChild);
    else if (newChild) parent.appendChild(newChild);
    else if (oldChild) parent.removeChild(oldChild);
  }
}

function fillLabeled(span, label, value) {
  span.replaceChildren(document.createTextNode(`${label} `));
  const strong = document.createElement("strong");
  strong.textContent = value;
  span.append(strong);
}

function applyFacts(root, facts) {
  if (!facts) return;
  const bar = root.querySelector(".topbar");
  if (!bar || bar.children.length < 6) return;
  const kids = bar.children;
  if (facts.caseLabel) {
    const icon = kids[0].querySelector("svg");
    kids[0].replaceChildren(...(icon ? [icon] : []), document.createTextNode(facts.caseLabel));
  }
  if (facts.team) kids[1].textContent = facts.team;
  if (facts.budget) {
    fillLabeled(kids[3], "IT budget", facts.budget);
    kids[3].setAttribute("title", "IT budget remaining this round after saved choices");
  }
  if (facts.lock) fillLabeled(kids[4], "Decisions lock", facts.lock);
  if (facts.round) {
    kids[5].textContent = facts.round;
    kids[5].classList.add("dc-live-chip");
  }
}

function ensureChrome(root, props = {}) {
  const nav = root.querySelector("nav.side");
  if (!nav || nav.querySelector(".dc-signout")) return;
  const liveInbox = props?.live?.inbox || null;
  const inboxData = liveInbox || props?.inboxChrome || null;
  const inboxEnabled = Boolean(inboxData);
  const programsEnabled = Boolean(props?.live?.programs || props?.programsChrome);
  const labEnabled = Boolean(props?.live?.lab || props?.labChrome);
  const relabel = (link, label) => {
    const icon = link.querySelector("svg");
    link.replaceChildren(...(icon ? [icon] : []), document.createTextNode(label));
  };
  // Prototype-only destinations and the standalone Debrief stay hidden. Inbox, IT Powerhouse and IT Lab are restored for pack 0.8.0.
  const hidden = ['a[href="People.dc.html"]', 'a[href="Debrief.dc.html"]'];
  if (!inboxEnabled) hidden.push('a[href="Inbox.dc.html"]');
  if (!programsEnabled) hidden.push('a[href="Powerhouse.dc.html"]');
  if (!labEnabled) hidden.push('a[href="Lab.dc.html"]');
  nav.querySelectorAll(hidden.join(", ")).forEach((link) => link.remove());
  const inboxLink = nav.querySelector('a[href="Inbox.dc.html"]');
  if (inboxEnabled && inboxLink) {
    relabel(inboxLink, inboxData?.requests_hidden ? "Ethics & challenges" : "Inbox");
    inboxLink.querySelectorAll(".badge").forEach((badge) => badge.remove());
  }
  nav.querySelectorAll("a.nav .badge").forEach((badge) => badge.remove());
  if (!nav.querySelector('a[href="Coach.dc.html"]')) {
    const coachLink = document.createElement("a");
    coachLink.className = "nav";
    coachLink.setAttribute("href", "Coach.dc.html");
    const coachLabel = inboxData?.requests_hidden ? "AI coach" : "AI coach & interviews";
    coachLink.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path><path d="M8 9h8"></path><path d="M8 13h5"></path></svg>' + coachLabel;
    const mapLink = nav.querySelector('a[href="Map.dc.html"]');
    const decisionsBlock = nav.querySelector("details");
    if (mapLink) mapLink.after(coachLink);
    else if (decisionsBlock) decisionsBlock.before(coachLink);
    else nav.prepend(coachLink);
  }
  const researchLink = nav.querySelector('a[href="Research.dc.html"]');
  if (researchLink) {
    relabel(researchLink, "Business Units");
    const svg = researchLink.querySelector("svg");
    if (svg) {
      svg.innerHTML = '<path d="M3 21h18"></path><path d="M5 21V7l7-4 7 4v14"></path><path d="M9 21v-6h6v6"></path><path d="M9 10h.01M15 10h.01"></path>';
    }
    const marketLink = nav.querySelector('a[href="Market.dc.html"]');
    if (marketLink) marketLink.after(researchLink);
  }
  const decisions = nav.querySelector("details");
  const dataLink = nav.querySelector('a[href="Data.dc.html"]');
  if (dataLink && decisions) {
    relabel(dataLink, "Data quality & governance");
    dataLink.querySelector("svg")?.remove();
    dataLink.classList.add("sub");
    decisions.append(dataLink);
  }
  if (decisions) {
    const desiredOrder = [
      "Strategy.dc.html", "Platform.dc.html", "Applications.dc.html", "Data.dc.html",
      "Training.dc.html", "Rollout.dc.html", "Powerhouse.dc.html", "Lab.dc.html",
    ];
    for (const href of desiredOrder) {
      const link = decisions.querySelector(`a[href="${href}"]`);
      if (link) decisions.append(link);
    }
  }
  const inboxAfterDetails = nav.querySelector('a[href="Inbox.dc.html"]');
  if (decisions && inboxAfterDetails) decisions.after(inboxAfterDetails);
  if (decisions && props.companyChrome) {
    const operations = document.createElement("a");
    operations.className = "nav sub";
    operations.href = "Operations.dc.html";
    operations.textContent = "Operations";
    const apps = decisions.querySelector('a[href="Applications.dc.html"]');
    if (apps) apps.after(operations);
    else decisions.append(operations);
    const workspace = document.createElement("a");
    workspace.className = "nav";
    workspace.href = "Workspace.dc.html";
    workspace.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 4 18 4 18 0V5M3 12c0 4 18 4 18 0"/></svg>Workspace';
    decisions.after(workspace);
  }
  const button = document.createElement("button");
  button.type = "button";
  button.className = "nav dc-signout";
  button.textContent = "Sign out";
  nav.append(button);
}

function trackTimers() {
  const tracked = new Set();
  const origSet = window.setInterval.bind(window);
  const origClear = window.clearInterval.bind(window);
  window.setInterval = (fn, ms, ...args) => {
    const id = origSet(fn, ms, ...args);
    tracked.add(id);
    return id;
  };
  window.clearInterval = (id) => {
    tracked.delete(id);
    origClear(id);
  };
  return function restore() {
    window.setInterval = origSet;
    window.clearInterval = origClear;
    for (const id of tracked) origClear(id);
    tracked.clear();
  };
}

export function mountDesignScreen(host, { html, props, facts, inboxChrome = null, programsChrome = null, labChrome = null, onNavigate, onSignOut }) {
  if (typeof host._dcUnmount === "function") host._dcUnmount();
  if (props) {
    props.inboxChrome = inboxChrome;
    props.programsChrome = programsChrome;
    props.labChrome = labChrome;
  }
  const prepared = prepare(html);
  const shadow = host.shadowRoot || host.attachShadow({ mode: "open" });
  shadow.replaceChildren();
  const style = document.createElement("style");
  style.textContent = prepared.css;
  const mount = document.createElement("div");
  mount.className = "dc-root";
  const error = document.createElement("div");
  error.setAttribute("role", "alert");
  error.hidden = true;
  shadow.append(style, error, mount);

  const instance = new prepared.Component(props || {});
  let alive = true;
  let mounted = false;
  let queued = false;
  let rangeDragging = null;
  let walk3d = null;
  let walk3dLoader = null;
  let walk3dPending = null;
  const restoreTimers = trackTimers();

  function syncWalk3D(mountEl, vals) {
    const host = mountEl.querySelector("[data-walk3d]");
    const world = vals && vals.pw && vals.pw.world;
    if (!host || !world) {
      if (walk3d) walk3d.setActive(false);
      return;
    }
    walk3dPending = world;
    const attach = (instance) => {
      const currentHost = mount.querySelector("[data-walk3d]");
      if (!currentHost || !walk3dPending) return;
      currentHost.appendChild(instance.canvas);
      const stage = currentHost.closest(".walk-floor-stage");
      if (stage) stage.classList.add("is-3d");
      instance.setActive(true);
      instance.update(walk3dPending);
    };
    if (walk3d) {
      attach(walk3d);
      return;
    }
    if (!walk3dLoader) {
      walk3dLoader = import("../visuals/ProcessWalk3D.js").then((mod) => {
        if (!alive) return;
        let instance = null;
        try {
          instance = mod.createProcessWalk3D();
        } catch (err) {
          console.warn("Process Walk 3D unavailable", err);
        }
        if (!instance) return;
        walk3d = instance;
        attach(walk3d);
      }).catch((err) => {
        console.warn("Process Walk 3D failed to load", err);
      });
    }
  }

  function fail(err) {
    error.hidden = false;
    error.textContent = "This screen could not be drawn.";
    console.error(err);
  }

  function paint() {
    if (!alive) return;
    const saved = captureFocus(mount);
    let vals;
    try {
      vals = instance.renderVals();
      if (props.planKind && PLAN_KINDS.has(props.planKind)) {
        vals = Object.assign({}, vals, instance.planVals(props.planKind));
      }
    } catch (err) {
      fail(err);
      return;
    }
    const shadowActive = shadow.activeElement;
    const activeRange = shadowActive && shadowActive.localName === "input" && shadowActive.type === "range" && mount.contains(shadowActive);
    try {
      if ((rangeDragging && rangeDragging.isConnected) || activeRange) {
        // While a range slider is being dragged (or focused for keyboard changes) keep the
        // live DOM node and scroll position instead of replacing the tree under the pointer.
        const next = document.createElement("div");
        renderNodes([prepared.wrapper], vals, next);
        morphChildren(mount, next);
      } else {
        mount.replaceChildren();
        renderNodes([prepared.wrapper], vals, mount);
      }
    } catch (err) {
      fail(err);
      return;
    }
    applyFacts(mount, facts);
    ensureChrome(mount, props);
    syncWalk3D(mount, vals);
    restoreFocus(mount, saved);
    error.hidden = true;
  }

  instance._schedule = () => {
    if (!alive || queued) return;
    queued = true;
    queueMicrotask(() => {
      queued = false;
      paint();
    });
  };

  const onRangeDown = (event) => {
    const target = event.target;
    if (target && target.localName === "input" && target.type === "range") rangeDragging = target;
  };
  const onRangeUp = () => { rangeDragging = null; };
  shadow.addEventListener("pointerdown", onRangeDown, true);
  window.addEventListener("pointerup", onRangeUp, true);
  window.addEventListener("pointercancel", onRangeUp, true);

  shadow.addEventListener("click", (event) => {
    const signOut = event.target.closest && event.target.closest(".dc-signout");
    if (signOut && shadow.contains(signOut)) {
      event.preventDefault();
      if (onSignOut) onSignOut();
      return;
    }
    const link = event.target.closest && event.target.closest("a[href]");
    if (!link || !shadow.contains(link)) return;
    const href = link.getAttribute("href") || "";
    if (!href.endsWith(".dc.html")) return;
    event.preventDefault();
    const path = HREF_TO_PATH[href];
    if (path && onNavigate) onNavigate(path);
  });

  try {
    paint();
  } catch (err) {
    fail(err);
  }
  if (alive && !mounted) {
    mounted = true;
    try {
      instance.componentDidMount?.();
    } catch (err) {
      fail(err);
    }
  }

  function unmount() {
    if (!alive) return;
    alive = false;
    if (host._dcUnmount === unmount) host._dcUnmount = null;
    try {
      instance.componentWillUnmount?.();
    } catch {
      /* the screen is already leaving */
    }
    for (const key of ["timer", "timers", "mapTimer", "p2pTimer", "iv"]) {
      if (instance[key]) {
        try { clearInterval(instance[key]); } catch { /* already cleared */ }
      }
    }
    restoreTimers();
    if (walk3d) {
      try { walk3d.dispose(); } catch { /* already disposed */ }
      walk3d = null;
    }
    shadow.removeEventListener("pointerdown", onRangeDown, true);
    window.removeEventListener("pointerup", onRangeUp, true);
    window.removeEventListener("pointercancel", onRangeUp, true);
    shadow.replaceChildren();
  }
  host._dcUnmount = unmount;
  return unmount;
}

export { HREF_TO_PATH };
