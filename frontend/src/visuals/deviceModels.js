// Shared helpers for the visual decision studio on IT infrastructure and Applications.

export const FEATURED_PRODUCTS = {
  infrastructure: [
    "cloud", "onprem", "hybrid_plat", "warehouse", "lake", "integration", "collab", "knowledge",
    "mdm", "edge_kit", "nosql_store", "hadoop_platform", "supplier_exchange",
  ],
  applications: [
    "sap", "netsuite", "siemens_mes", "salesforce", "workday", "bi_olap", "ml_forecast",
    "ai_vision", "ai_invoice", "power_bi", "tableau", "customer_value_platform",
    "process_automation_kit", "executive_cockpit", "data_mining_workbench",
  ],
};

export const BASELINE_FEATURED = {
  infrastructure: ["server_room", "desktops", "firewall", "stock_database", "plant_equipment", "server_os", "email", "phones"],
  applications: ["erp", "spreadsheets"],
};

export function deviceModelFor(item) {
  const text = `${item?.id || ""} ${item?.name || ""} ${item?.type || ""} ${item?.category || ""} ${item?.cat || ""}`.toLowerCase();
  if (/desktop|elitedesk|thinkpad|laptop|workstation|end-user|pc\b|client/.test(text)) return "desktop";
  if (/cloud/.test(text)) return "cloud";
  if (/database|sql|warehouse|data lake|\blake\b|nosql|hadoop|data mart/.test(text)) return "database";
  if (/firewall|network|router|wifi|wireless|\bedi\b|integration|extranet/.test(text)) return "network";
  if (/\bai\b|ai_|vision|invoice matching|churn|forecast|machine learning/.test(text)) return "ai";
  if (/server|rack|poweredge|on.?prem|hybrid platform|operating system|edge/.test(text)) return "rack";
  return "app";
}

function modelLabel(model) {
  return {
    rack: "Server rack",
    desktop: "Desktop fleet",
    cloud: "Cloud platform",
    database: "Data platform",
    network: "Network device",
    ai: "AI appliance",
    app: "Application console",
  }[model] || "System";
}

export function buildShowcaseItems(kind, live) {
  const expectedClass = kind === "infrastructure" ? "infrastructure" : "application";
  const base = live?.baseline || {};
  const products = Array.isArray(live?.products) ? live.products : [];
  const buys = Array.isArray(live?.buys) ? live.buys : [];
  const ownedRows = Array.isArray(live?.owned) ? live.owned : [];
  const byId = new Map(products.map((product) => [product.id, product]));
  const plannedIds = new Set(buys.map((row) => row.option));
  const ownedIds = new Set(ownedRows.map((row) => row.option));

  const items = [];
  const baselineList = kind === "infrastructure"
    ? (base.assets || []).filter((asset) => (asset.asset_class || "infrastructure") === "infrastructure")
    : (base.applications || []).filter((asset) => (asset.asset_class || "application") === "application");
  const baselinePriority = BASELINE_FEATURED[kind] || [];
  const sortedBaseline = [...baselineList].sort((a, b) => {
    const ai = baselinePriority.indexOf(a.key || "");
    const bi = baselinePriority.indexOf(b.key || "");
    return (ai === -1 ? 99 : ai) - (bi === -1 ? 99 : bi);
  });
  const shownBaseline = sortedBaseline.slice(0, kind === "infrastructure" ? 4 : 2);
  for (const asset of shownBaseline) {
    const model = deviceModelFor({ id: asset.key, name: asset.name, category: asset.category });
    items.push({
      id: `asset:${asset.key || asset.name}`,
      productId: null,
      assetKey: asset.key || null,
      name: asset.name,
      eyebrow: "In service today",
      meta: `${asset.vendor || "Inherited"} · ${asset.category || "Inherited estate"}`,
      summary: asset.used_for || "Inherited at Round 0 and already running across the firm.",
      status: "installed",
      statusLabel: "Installed",
      statusClass: "installed",
      model,
      modelLabel: modelLabel(model),
      priceLine: `Inherited at Round 0${asset.rating ? ` · rating ${asset.rating}` : ""}`,
      facts: [
        { label: "Vendor", value: asset.vendor || "Inherited" },
        { label: "Category", value: asset.category || "Inherited estate" },
        { label: "Used for", value: asset.used_for || "—" },
        { label: "Status", value: "Inherited at Round 0" },
      ],
    });
  }

  for (const row of buys) {
    const product = byId.get(row.option);
    if (!product || (product.assetClass || "infrastructure") !== expectedClass) continue;
    if (items.some((item) => item.id === product.id)) continue;
    const model = deviceModelFor(product);
    items.push({
      id: product.id,
      productId: product.id,
      name: product.name,
      eyebrow: "Planned this round",
      meta: `${product.assetClassLabel || "System"} · ${product.cat || product.needName || ""} · ${product.readyText ? `ready in ${product.readyText}` : ""}`,
      summary: product.what || product.statusText || "Planned for the next round.",
      status: "planned",
      statusLabel: "In plan",
      statusClass: "planned",
      model,
      modelLabel: modelLabel(model),
      priceLine: `${product.capexText || "—"} capital · ${product.perText || "—"}`,
      facts: [
        { label: "Capital", value: product.capexText || "—" },
        { label: "Operating / round", value: product.perText || "—" },
        { label: "Lead time", value: product.readyText || "—" },
        { label: "Status", value: product.statusText || "Planned" },
      ],
      product,
      buy: row,
    });
  }

  for (const row of ownedRows) {
    const product = byId.get(row.option);
    if (!product || (product.assetClass || "infrastructure") !== expectedClass) continue;
    if (plannedIds.has(product.id) || items.some((item) => item.id === product.id)) continue;
    const model = deviceModelFor(product);
    items.push({
      id: product.id,
      productId: product.id,
      name: product.name,
      eyebrow: "Live in the firm",
      meta: `${product.assetClassLabel || "System"} · ${row.golive != null ? `live since round ${row.golive}` : "already owned"}`,
      summary: product.what || "Owned from an earlier round and running in the firm.",
      status: "owned",
      statusLabel: "Live",
      statusClass: "owned",
      model,
      modelLabel: modelLabel(model),
      priceLine: `${product.capexText || "—"} capital · ${product.perText || "—"}`,
      facts: [
        { label: "Capital", value: product.capexText || "—" },
        { label: "Operating / round", value: product.perText || "—" },
        { label: "Go-live", value: row.golive != null ? `Round ${row.golive}` : "Earlier round" },
        { label: "Status", value: "Live" },
      ],
      product,
      owned: row,
    });
  }

  const available = [];
  const seenAvailable = new Set();
  const pushAvailable = (product) => {
    if (!product || seenAvailable.has(product.id)) return;
    if ((product.assetClass || "infrastructure") !== expectedClass) return;
    if (plannedIds.has(product.id) || ownedIds.has(product.id) || items.some((item) => item.id === product.id)) return;
    if (product.status !== "available" && !(product.status === "locked" && product.gateText)) return;
    seenAvailable.add(product.id);
    available.push(product);
  };
  if (kind === "applications") {
    // The feature list is curated for applications; also make sure supplier-facing
    // infrastructure options are offered where their asset class puts them.
    for (const id of FEATURED_PRODUCTS.infrastructure) {
      const product = byId.get(id);
      if (product && available.length < 12) {
        const onlyIfApp = (product.assetClass || "infrastructure") === expectedClass;
        if (onlyIfApp) pushAvailable(product);
      }
    }
  }
  for (const id of FEATURED_PRODUCTS[kind] || []) pushAvailable(byId.get(id));
  const fallback = [...products]
    .filter((product) => (product.assetClass || "infrastructure") === expectedClass)
    .sort((a, b) => Number(a.needId || 99) - Number(b.needId || 99) || String(a.name).localeCompare(String(b.name)));
  for (const product of fallback) pushAvailable(product);

  for (const product of available.slice(0, 6)) {
    const model = deviceModelFor(product);
    const locked = product.status !== "available";
    items.push({
      id: product.id,
      productId: product.id,
      name: product.name,
      eyebrow: locked ? "Needs an IS objective" : "Available to add",
      meta: `${product.assetClassLabel || "System"} · ${product.cat || product.needName || ""} · ${product.type || ""}`.replace(/ · $/, ""),
      summary: locked ? (product.gateText || product.statusText) : (product.what || product.statusText || "Available for the next round."),
      status: locked ? "locked" : "available",
      statusLabel: locked ? "Needs objective" : (product.statusText || "Available"),
      statusClass: locked ? "locked" : "available",
      model,
      modelLabel: modelLabel(model),
      priceLine: `${product.capexText || "—"} capital · ${product.perText || "—"}`,
      facts: [
        { label: "Capital", value: product.capexText || "—" },
        { label: "Operating / round", value: product.perText || "—" },
        { label: "Lead time", value: product.readyText || "—" },
        { label: "Category", value: product.cat || product.needName || "—" },
      ],
      gateText: product.gateText || "",
      product,
    });
  }

  return items;
}
