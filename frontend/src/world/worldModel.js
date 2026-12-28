// Shared front-end world model for the 3D living cutaway.
// Reads only existing API payload fields; never computes new business outcomes.

export const VISIBLE_ESTATE_STATUSES = new Set(["live", "inherited", "planned"]);
export const CUTAWAY_LAYERS = [
  ["all", "All storeys"],
  ["flow", "Flow floor"],
  ["systems", "Systems hall"],
  ["control", "Control gallery"],
];

function list(value) {
  return Array.isArray(value) ? value : [];
}

export function nodeLayer(node) {
  if (node.cluster === "external" || node.cluster === "unit") return "flow";
  return "systems";
}

export function machineType(node) {
  const key = String(node.key || node.id || "").toLowerCase();
  const label = String(node.label || node.short_label || "").toLowerCase();
  const haystack = `${key} ${label}`;
  if (/spreadsheet|excel|access/.test(haystack)) return "spreadsheet";
  if (/outlook|exchange|email/.test(haystack)) return "mail";
  if (/sage|erp/.test(haystack)) return "erp";
  if (/stock_database|sql server|database/.test(haystack)) return "database";
  if (/paper|phone/.test(haystack)) return "paper";
  if (/integration|middleware|api/.test(haystack)) return "conduit";
  if (/mdm|master data/.test(haystack)) return "registry";
  if (/warehouse|data lake|lakehouse|data mart/.test(haystack)) return "reservoir";
  if (/cloud|hybrid|on.?prem|platform/.test(haystack)) return "platform";
  if (/firewall/.test(haystack)) return "firewall";
  if (/poweredge|server/.test(haystack)) return "rack";
  if (/elitedesk|desktop|laptop|pc/.test(haystack)) return "desktop";
  if (/android|phone/.test(haystack)) return "phone";
  if (/robot|assembly|plant equipment|machine/.test(haystack)) return "robot";
  if (/power bi|tableau|analytics|ai |bi |data mining|decision|executive|cockpit|forecast|vision|churn/.test(haystack)) return "analytics";
  return node.kind === "inherited" ? "legacy" : "cabinet";
}

export function isFlowNode(node) {
  return nodeLayer(node) === "flow";
}

export function isSystemNode(node) {
  return nodeLayer(node) === "systems";
}

export function buildFirmWorld(map) {
  const rawNodes = list(map?.nodes);
  const rawEdges = list(map?.edges);
  const nodes = rawNodes.filter(
    (node) => node.cluster !== "decision" && VISIBLE_ESTATE_STATUSES.has(node.status),
  );
  const visibleIds = new Set(nodes.map((node) => node.id));
  const edges = rawEdges.filter((edge) => visibleIds.has(edge.from) && visibleIds.has(edge.to));
  const decisionHub = rawNodes.find((node) => node.id === "decision:hub") || null;
  const meta = map?.meta || {};
  const roles = list(map?.diagnostics?.system_types?.roles).map((role) => ({
    key: role.key,
    label: role.label || String(role.key || "").toUpperCase(),
    name: role.name || role.label || role.key,
    description: role.description || "",
    effect: role.effect || "",
    active: Boolean(role.active),
    statusText: role.status_text || (role.active ? "Active" : "Locked"),
    sources: list(role.sources),
    failed: list(role.failed),
    note: role.note || "",
    prerequisites: list(role.prerequisites).map((row) => ({
      label: row.label || "",
      passed: Boolean(row.passed),
      actual: row.actual || "",
    })),
  }));
  const controlFeeds = rawEdges.filter(
    (edge) => edge.to === "decision:hub" && visibleIds.has(edge.from),
  );
  const kpis = {
    title: "Decision makers & scorecard",
    metrics: list(decisionHub?.metrics),
    summary: decisionHub?.summary || "",
    meta: {
      demand: meta.material_volume_text || "",
      kpiMeasures: meta.kpi_measures != null ? String(meta.kpi_measures) : "",
      entities: meta.entity_count != null ? String(meta.entity_count) : "",
    },
  };
  return {
    nodes,
    edges,
    roles,
    kpis,
    controlFeeds,
    rawNodes,
    rawEdges,
    decisionHub,
    meta,
    counts: {
      flow: nodes.filter(isFlowNode).length,
      systems: nodes.filter(isSystemNode).length,
      roles: roles.length,
    },
  };
}

export function roleSourceMatches(role, node) {
  const label = `${node.label || ""} ${node.short_label || ""}`.toLowerCase();
  return list(role.sources).some((source) => {
    const clean = String(source || "").toLowerCase().trim();
    if (!clean) return false;
    return label.includes(clean) || clean.includes(String(node.short_label || node.label || "").toLowerCase());
  });
}
