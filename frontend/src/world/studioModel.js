// Adapter for the IT Infrastructure Studio. Reads only the existing
// transformation payload; no new rules or calculations.

function list(value) {
  return Array.isArray(value) ? value : [];
}

function norm(value) {
  return String(value || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}

function roleMatches(role, tags) {
  const roleKey = norm(role.key);
  const roleLabel = norm(role.label);
  const roleName = norm(role.name);
  return list(tags).some((tag) => {
    const value = norm(tag);
    if (!value) return false;
    return value === roleKey || value.includes(roleKey) || roleLabel.includes(value) || value.includes(roleLabel)
      || roleName.includes(value) || value.includes(roleName);
  });
}

function roundInText(text, fallback) {
  const match = String(text || "").match(/round\s+(\d+)/i);
  return match ? Number(match[1]) : fallback;
}

function groupFor(product) {
  if (product.hostingPlatform) return "base";
  if (product.id === "integration" || product.id === "mdm") return "integration";
  if (product.needId === 7) return "data";
  if (product.id === "collab" || product.id === "knowledge") return "collab";
  return product.id === "supplier_exchange" ? "supplier" : "edge";
}

function applianceFor(group, product) {
  if (group === "base") return "server";
  if (group === "data") return "storage";
  if (group === "integration") return "hub";
  if (group === "collab") return "appliance";
  if (product.id === "edge_kit") return "edge";
  return "gateway";
}

export function buildStudioModel(live) {
  const rawMap = live?.map || {};
  const rawNodes = list(rawMap.nodes);
  const rawEdges = list(rawMap.edges);
  const nodeById = Object.fromEntries(rawNodes.map((node) => [node.id, node]));
  const allProducts = list(live?.products);
  const products = allProducts.filter((product) => product.assetClass === "infrastructure");
  const roles = list(live?.systemTypes?.roles || rawMap?.diagnostics?.system_types?.roles);
  const buys = list(live?.buys);
  const buyByOption = Object.fromEntries(buys.map((buy) => [buy.option, buy]));
  const decisionFields = live?.decisionFields || {};
  const tiers = list(decisionFields.tiers);
  const addons = list(decisionFields.addons);
  const addonScale = decisionFields.addon_scale || { min: 0, max: 100, step: 5 };
  const round = Number(live?.round || 1);
  const units = rawNodes.filter((node) => node.cluster === "unit");

  const options = products.map((product) => {
    const nodeId = `opt:${product.id}`;
    const mapNode = nodeById[nodeId] || null;
    const buy = buyByOption[product.id] || null;
    const hosting = Boolean(product.hostingPlatform) || mapNode?.cluster === "platform";
    const group = hosting ? "base" : groupFor(product);
    const deps = rawEdges.filter((edge) => edge.from === nodeId || edge.to === nodeId).map((edge) => {
      const incoming = edge.to === nodeId;
      const otherId = incoming ? edge.from : edge.to;
      const otherNode = nodeById[otherId] || null;
      return {
        id: edge.id,
        incoming,
        otherId,
        otherLabel: otherNode?.label || otherId.replace(/^opt:/, ""),
        otherKey: otherNode?.key || otherId.replace(/^opt:/, ""),
        state: edge.state || "active",
        label: edge.label || "",
        volume: edge.volume_label || "",
      };
    });
    const unitLabels = list(product.units);
    const unitKeys = new Set(unitLabels.map((row) => String(row || "").toLowerCase()));
    const unitIds = units.filter((unit) => {
      const candidates = [unit.label, unit.short_label, unit.key, unit.id?.replace(/^unit:/, "")];
      return candidates.some((value) => unitKeys.has(String(value || "").toLowerCase()));
    }).map((unit) => unit.id);
    const roleTags = [...list(product.roleTags), ...list(product.systemRoles)];
    const roleKeys = roles.filter((role) => roleMatches(role, roleTags)).map((role) => role.key);
    const status = product.status || "locked";
    const lead = Number(product.lead || 1);
    const readyRound = status === "live" || status === "ordered"
      ? roundInText(product.statusText, status === "live" ? null : round + lead)
      : round + lead;
    const locked = Boolean(live?.locked);
    return {
      id: product.id,
      key: product.id,
      label: product.name || product.id,
      vendor: product.vendor === product.needName ? "" : product.vendor,
      requiresLive: product.requiresLive || [],
      relatedProducts: product.relatedProducts || [],
      relatedLabs: product.relatedLabs || [],
      fullLabel: product.name || product.id,
      needId: product.needId,
      needName: product.needName || "Platform",
      category: product.cat || product.type || "Infrastructure",
      kindLabel: product.type || "Infrastructure",
      riskLabel: product.riskLabel || "",
      status,
      statusText: product.statusText || status,
      summary: mapNode?.summary || product.what || "",
      entities: list(mapNode?.entities),
      blocker: mapNode?.blocker || "",
      objectiveGate: product.gateText || mapNode?.objective_gate || "",
      requiresObjectives: list(product.requiresObjectives),
      capabilities: list(product.needs || product.capabilities),
      units: unitLabels,
      unitIds,
      unitsText: unitLabels.length ? unitLabels.join(", ") : "No units listed",
      roleKeys,
      roleTooltip: product.roleTooltip || "",
      roleTags,
      capexNote: product.capexNote,
      capexText: product.capexText || "",
      opexText: product.perText || "",
      leadText: product.readyText || (lead === 1 ? "1 round" : `${lead} rounds`),
      lead,
      goliveRound: product.goliveRound,
      readyRound,
      liveRound: status === "live" ? roundInText(product.statusText, null) : null,
      fitText: product.fitText || "",
      slipText: product.slip || "",
      adoptionText: product.adoption || "",
      buy,
      inPlan: Boolean(buy),
      addable: status === "available" && !locked,
      editable: (status === "available" || status === "ordered") && !locked,
      owned: status === "live",
      hosting,
      hostingPlatform: product.hostingPlatform || (hosting ? product.id : ""),
      group,
      appliance: applianceFor(group, product),
      deps,
      tiers,
      addons: addons.filter((addon) => (!product.allowedAddons || product.allowedAddons.includes(addon.key))
        && !list(addon.exclude_needs).includes(product.needId)),
      addonScale,
    };
  });

  const optionByKey = Object.fromEntries(options.map((option) => [option.key, option]));
  const groupDefs = [
    ["base", "Servers and cloud computing"],
    ["data", "Data management"],
    ["integration", "Systems integration"],
    ["collab", "Collaboration and knowledge management"],
    ["edge", "Edge computing and IoT"],
    ["supplier", "Supplier networks"],
  ];
  const groups = groupDefs.map(([key, name]) => ({
    key,
    name,
    options: options.filter((option) => option.group === key),
  })).filter((group) => group.options.length);

  const baseOptions = options.filter((option) => option.hosting);
  const currentBase = baseOptions.find((option) => option.status === "live")
    || baseOptions.find((option) => option.status === "ordered")
    || null;
  const currentPlatformLabel = live?.platform || "Legacy server room";

  const inheritedApps = list(live?.baseline?.assets)
    .filter((asset) => asset.asset_class === "application")
    .map((asset) => ({ id: asset.key, label: asset.name, status: "inherited", statusText: "Inherited", inherited: true }));
  const productApps = allProducts
    .filter((product) => product.assetClass === "application" && ["live", "ordered"].includes(product.status))
    .map((product) => ({
      id: product.id,
      label: product.name || product.id,
      status: product.status,
      statusText: product.statusText || product.status,
      inherited: false,
    }));
  const hostedApps = [...inheritedApps, ...productApps];

  return {
    options,
    optionByKey,
    groups,
    baseOptions,
    currentBase,
    currentPlatformLabel,
    hostedApps,
    applications: productApps,
    roles,
    rawMap,
    meta: rawMap?.meta || {},
    tiers,
    addons,
    addonScale,
    round,
  };
}

export function studioPlanFromLive(live) {
  return {
    buys: list(live?.buys).map((buy) => ({ ...buy })),
    data: list(live?.data).map((row) => ({ ...row })),
    hires: list(live?.hires).map((row) => ({ ...row })),
    training: list(live?.training).map((row) => ({ ...row })),
  };
}

export function buyForOption(plan, optionKey) {
  return list(plan?.buys).find((buy) => buy.option === optionKey) || null;
}

export function buyKey(plan) {
  return list(plan?.buys).map((buy) => [
    buy.option,
    buy.rollout,
    buy.cutover,
    buy.train,
    buy.licences,
    buy.tier || "",
    JSON.stringify(buy.addons || {}),
  ].join(":")).sort().join("|");
}
