// Shared model for the firm building: infrastructure rack-room lens and operations lens.
// Reads only existing transformation payload fields (options, owned, map, baseline).

import { buildStudioModel } from "./studioModel.js";
import { buildFirmWorld } from "./worldModel.js";

export const ESTATE_ZONES = [
  { key: "base", label: "Servers and cloud", x: 0, z: -1.55, w: 3.3, d: 2.05, color: 0x5b8def },
  { key: "data", label: "Data management", x: -3.75, z: -1.55, w: 3.1, d: 2.05, color: 0x12b5b0 },
  { key: "integration", label: "Systems integration", x: 3.75, z: -1.55, w: 3.1, d: 2.05, color: 0x1f9f9a },
  { key: "collab", label: "Collaboration", x: -2.45, z: 1.35, w: 3.3, d: 2.1, color: 0xff8a6a },
  { key: "edge", label: "Edge and IoT", x: 1.45, z: 1.35, w: 1.85, d: 2.1, color: 0xe2a03f },
  { key: "supplier", label: "Supplier networks", x: 3.65, z: 1.35, w: 1.85, d: 2.1, color: 0xb69aff },
];

function list(value) {
  return Array.isArray(value) ? value : [];
}

function roundInText(text, fallback) {
  const match = String(text || "").match(/round\s+(\d+)/i);
  return match ? Number(match[1]) : fallback;
}

function bandLabel(addon, level) {
  const band = list(addon?.levels).find((row) => level >= row.min && level <= row.max);
  return band?.label || "";
}

export function buildEstateModel(live) {
  const studio = buildStudioModel(live);
  const ownedList = list(live?.owned);
  const ownedByOption = Object.fromEntries(ownedList.map((row) => [row.option, row]));
  const buys = list(live?.buys);
  const addonDefs = Object.fromEntries(list(studio.addons).map((row) => [row.key, row]));
  const round = Number(live?.round || studio.round || 1);
  const firmName = String(live?.map?.company || live?.baseline?.company || live?.company || "").trim();

  const items = studio.options.map((option) => {
    const owned = ownedByOption[option.id] || null;
    const buy = buys.find((row) => row.option === option.id) || null;
    const tier = owned?.tier || buy?.tier || "standard";
    const rawAddons = owned?.addons || buy?.addons || {};
    const tierLabel = option.tiers.find((row) => row.key === tier)?.label || (tier ? tier.replace(/^./, (c) => c.toUpperCase()) : "Standard");
    const addonRows = Object.entries(rawAddons).map(([key, rawLevel]) => {
      const level = Number(rawLevel || 0);
      const def = addonDefs[key];
      return {
        key,
        label: def?.label || key.replace(/_/g, " "),
        level,
        band: bandLabel(def, level),
        description: def?.description || "",
      };
    }).filter((row) => row.level > 0);
    const lifecycle = option.status === "live"
      ? "online"
      : option.status === "ordered" || owned || buy
        ? "provisioning"
        : "available";
    const readyRound = option.status === "live" || option.status === "ordered"
      ? roundInText(option.statusText, option.status === "live" ? null : round + option.lead)
      : round + option.lead;
    const liveRound = option.status === "live" ? roundInText(option.statusText, null) : null;
    const included = lifecycle !== "available" || option.status === "live" || option.status === "ordered";
    return {
      ...option,
      owned,
      lifecycle,
      readyRound,
      liveRound,
      included,
      asBuilt: { tier, tierLabel, addons: rawAddons, addonRows },
      key: `opt:${option.id}`,
      optionKey: option.id,
    };
  });

  const ownedItems = items.filter((item) => item.included);
  const ownedByOptionKey = new Map(ownedItems.map((item) => [item.optionKey, item]));
  for (const item of ownedItems) {
    // Only show integrations to other owned platforms that are actually online (live),
    // never available catalogue items or planned/on-order platforms.
    item.integrations = list(item.deps).filter((dep) => {
      const otherKey = dep.otherId?.startsWith("opt:") ? dep.otherId.slice(4) : "";
      const other = ownedByOptionKey.get(otherKey);
      return other && other.lifecycle === "online" && otherKey !== item.optionKey;
    }).map((dep) => {
      const otherKey = dep.otherId.slice(4);
      return {
        ...dep,
        otherLabel: ownedByOptionKey.get(otherKey)?.label || studio.optionByKey[otherKey]?.label || dep.otherLabel,
        otherKey,
        otherLifecycle: ownedByOptionKey.get(otherKey)?.lifecycle || "online",
      };
    });
  }

  const baseItems = ownedItems.filter((item) => item.hosting);
  const noHosting = baseItems.length === 0;
  const baselineInfra = list(live?.baseline?.assets).filter((asset) => asset.asset_class === "infrastructure");
  const legacy = noHosting ? {
    key: "legacy",
    legacy: true,
    label: live?.platform || "Legacy server room",
    category: "Inherited estate",
    group: "base",
    lifecycle: "legacy",
    hosting: true,
    statusText: "Inherited server room",
    summary: live?.baseline?.platform_note || live?.baseline?.headline || "Inherited infrastructure before a hosting platform is provisioned.",
    baselineInfra,
    integrations: [],
    asBuilt: { tier: "", tierLabel: "Inherited", addons: {}, addonRows: [] },
    readyRound: null,
    liveRound: null,
  } : null;

  const zones = ESTATE_ZONES.map((zone) => {
    const options = ownedItems.filter((item) => item.group === zone.key);
    if (zone.key === "base" && legacy) options.push(legacy);
    return { ...zone, options };
  });

  const byKey = Object.fromEntries(ownedItems.map((item) => [item.key, item]));
  if (legacy) byKey.legacy = legacy;
  const currentHost = ownedItems.find((item) => item.hosting && item.lifecycle === "online")
    || ownedItems.find((item) => item.hosting)
    || legacy;
  const hostedApps = studio.hostedApps || [];
  const hostedAppSummary = {
    total: hostedApps.length,
    live: hostedApps.filter((app) => app.status === "live").length,
    inherited: hostedApps.filter((app) => app.status === "inherited").length,
    onOrder: hostedApps.filter((app) => app.status === "ordered").length,
  };

  return {
    items: ownedItems,
    byKey,
    zones,
    legacy,
    currentHost,
    firmName,
    currentPlatformLabel: live?.platform || "Legacy server room",
    hostedApps,
    hostedAppSummary,
    addonDefs,
    round,
  };
}

export function buildBuildingOperations(live) {
  const world = buildFirmWorld(live?.map);
  const firmName = String(live?.map?.company || live?.baseline?.company || live?.company || "").trim();
  const units = world.nodes.filter((node) => node.cluster === "unit");
  const externals = world.nodes.filter((node) => node.cluster === "external");
  const systems = world.nodes.filter((node) => node.cluster !== "unit" && node.cluster !== "external");
  const flows = world.edges.filter((edge) => edge.lens === "material");
  const links = world.edges.filter((edge) => edge.lens !== "material");
  const materialByNode = new Map();
  for (const edge of world.edges) {
    for (const id of [edge.from, edge.to]) {
      if (!materialByNode.has(id)) materialByNode.set(id, []);
      materialByNode.get(id).push(edge);
    }
  }
  return {
    firmName,
    nodes: world.nodes,
    nodeById: Object.fromEntries(world.nodes.map((node) => [node.id, node])),
    units,
    externals,
    systems,
    roles: world.roles,
    kpis: world.kpis,
    flows,
    links,
    materialByNode,
    meta: world.meta,
  };
}
