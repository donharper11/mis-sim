// Renders a design-canvas screen (.dc.html) in a shadow root.
// The prototypes are the source of the layout. This runtime evaluates their
// template (sc-for, sc-if, {{bindings}}) and their Component class.

const EVENTS = { onclick: "click", onchange: "change", oninput: "input", onkeydown: "keydown" };

const HREF_TO_PATH = {
  "Dashboard.dc.html": "/",
  "Inbox.dc.html": "/inbox",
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

function bindEvent(el, attrName, raw, scope) {
  const type = EVENTS[String(attrName).toLowerCase()];
  if (!type) return;
  const whole = String(raw).match(/^\{\{([A-Za-z0-9_.]+)\}\}$/);
  if (!whole) return;
  const fn = lookup(scope, whole[1]);
  if (typeof fn !== "function") return;
  el.addEventListener(type, (event) => fn(event));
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
  return { path: focusPath(active, root), start, end };
}

function restoreFocus(root, saved) {
  if (!saved) return;
  const el = findByPath(root, saved.path);
  if (!el || typeof el.focus !== "function") return;
  el.focus();
  try {
    if (saved.start != null && typeof el.setSelectionRange === "function") el.setSelectionRange(saved.start, saved.end);
  } catch {
    /* range inputs have no selection */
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
  if (facts.budget) fillLabeled(kids[3], "IT budget", facts.budget);
  if (facts.lock) fillLabeled(kids[4], "Decisions lock", facts.lock);
  if (facts.round) kids[5].textContent = facts.round;
}

function ensureChrome(root) {
  const nav = root.querySelector("nav.side");
  if (!nav || nav.querySelector(".dc-signout")) return;
  // These prototype screens are not part of the 10-round case. Keep the routes for
  // direct links, but do not advertise them in the navigation.
  nav.querySelectorAll('a[href="People.dc.html"], a[href="Inbox.dc.html"], a[href="Lab.dc.html"], a[href="Powerhouse.dc.html"]').forEach((link) => link.remove());
  nav.querySelectorAll("a.nav .badge").forEach((badge) => badge.remove());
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

export function mountDesignScreen(host, { html, props, facts, onNavigate, onSignOut }) {
  if (typeof host._dcUnmount === "function") host._dcUnmount();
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
  const restoreTimers = trackTimers();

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
    } catch (err) {
      fail(err);
      return;
    }
    mount.replaceChildren();
    try {
      renderNodes([prepared.wrapper], vals, mount);
    } catch (err) {
      fail(err);
      return;
    }
    applyFacts(mount, facts);
    ensureChrome(mount);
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
    shadow.replaceChildren();
  }
  host._dcUnmount = unmount;
  return unmount;
}

export { HREF_TO_PATH };
