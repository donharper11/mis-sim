// Maps the transformation student view onto the Marketplace prototype.
// Prices and status come from the engine. There is no vendor-quote field.

import { glyphSrcFor } from "../visuals/deviceGlyphSvg.js";

const NEED_COLOR = {
  1: "#0055CC",
  2: "#C9372C",
  3: "#007A78",
  4: "#0C66E4",
  5: "#1D7AFC",
  6: "#A54800",
  7: "#0B7EA3",
  8: "#5E4DB2",
};

function mono(key) {
  const parts = String(key || "").split("_").filter(Boolean);
  if (parts.length > 1) return (parts[0][0] + parts[1][0]).toUpperCase();
  return String(key || "").slice(0, 3).toUpperCase();
}

const OPTIONAL_BUY_FIELDS = [
  "tier", "addons",
  "training_format", "training_provider", "training_hours", "training_practice", "training_coach",
  "rollout_redesign", "rollout_rights", "rollout_project_team", "rollout_sponsor",
  "rollout_power_users", "rollout_incentives",
];
const OPTIONAL_TRAINING_FIELDS = [
  "training_format", "training_provider", "training_hours", "training_practice", "training_coach",
];

export function planFrom(decisions) {
  return {
    buys: (decisions || []).filter((row) => row.op === "model_buy").map((row) => {
      const buy = { option: row.option, rollout: row.rollout, cutover: row.cutover, train: row.train, licences: row.licences };
      for (const field of OPTIONAL_BUY_FIELDS) {
        if (row[field] !== undefined && row[field] !== null) buy[field] = row[field];
      }
      return buy;
    }),
    data: (decisions || []).filter((row) => row.op === "model_data").map((row) => ({ action: row.action, entity: row.entity })),
    hires: (decisions || []).filter((row) => row.op === "model_hire").map((row) => ({ kind: row.kind, units: row.units })),
    training: (decisions || []).filter((row) => row.op === "model_training").map((row) => {
      const plan = { target: row.target, train: row.train };
      for (const field of OPTIONAL_TRAINING_FIELDS) {
        if (row[field] !== undefined && row[field] !== null) plan[field] = row[field];
      }
      return plan;
    }),
  };
}

export function commandsFrom(plan) {
  const commands = [];
  const buys = plan?.buys || [];
  const data = plan?.data || [];
  const hires = plan?.hires || [];
  for (const buy of buys) {
    const command = {
      key: `buy_${buy.option}`, op: "model_buy", option: buy.option, rollout: buy.rollout,
      train: buy.train, licences: buy.licences, cutover: buy.cutover,
    };
    for (const field of OPTIONAL_BUY_FIELDS) {
      const value = buy[field];
      if (value === undefined || value === null) continue;
      if (field === "addons") {
        const levels = {};
        for (const [name, level] of Object.entries(value || {})) {
          const n = Math.round(Number(level));
          if (Number.isFinite(n) && n > 0) levels[name] = Math.max(0, Math.min(100, n));
        }
        if (Object.keys(levels).length) command.addons = levels;
        continue;
      }
      if (Array.isArray(value) && value.length === 0) continue;
      if (field.startsWith("rollout_") && Number(value) <= 0) continue;
      command[field] = value;
    }
    commands.push(command);
  }
  for (const row of data) {
    commands.push({ key: `data_${row.action}_${row.entity}`, op: "model_data", action: row.action, entity: row.entity });
  }
  for (const hire of hires) {
    if (hire.units > 0) commands.push({ key: `hire_${hire.kind}`, op: "model_hire", kind: hire.kind, units: hire.units });
  }
  for (const row of plan?.training || []) {
    const command = { key: `training_${row.target}`, op: "model_training", target: row.target, train: row.train };
    for (const field of OPTIONAL_TRAINING_FIELDS) {
      const value = row[field];
      if (value === undefined || value === null) continue;
      command[field] = value;
    }
    commands.push(command);
  }
  return commands;
}

export function mapLive(view) {
  const plan = planFrom(view?.decisions);
  const products = (view?.options || []).map((option) => {
    const caps = option.capabilities || [];
    const what = caps.length
      ? caps.map((cap) => `${cap.label} (${cap.level_text})`).join(". ") + "."
      : option.status_text;
    return {
      id: option.key,
      needId: option.need,
      allowedAddons: option.allowed_addons,
      cat: option.category_name || option.need_name,
      needName: option.need_name,
      assetClass: option.asset_class || "infrastructure",
      assetClassLabel: option.asset_class_label || "Infrastructure",
      type: option.kind_label,
      name: option.label,
      vendor: option.vendor || option.need_name,
      requirements: option.requirements || [],
      requiresLive: option.requires_live || [],
      relatedProducts: option.related_products || [],
      relatedLabs: option.related_labs || [],
      mono: mono(option.key),
      color: NEED_COLOR[option.need] || "#44546F",
      units: option.units || [],
      tags: [`${option.risk_label} risk`],
      what: option.what || what,
      needs: caps.map((cap) => `${cap.label} · ${cap.level_text}`),
      capexText: option.capex_text,
      capexNote: option.capex_note || "",
      perText: option.opex_text,
      operatingNote: option.opex_note || "",
      goliveRound: option.golive_round != null ? Number(option.golive_round) : null,
      lead: Number(option.lead || 1),
      capex: Number(option.capex || 0),
      opex: Number(option.opex || 0),
      pool: Number(option.pool || 0),
      userPool: Number(option.user_pool || option.pool || 0),
      readyText: option.lead_text,
      status: option.status,
      statusText: option.status_text,
      gateText: option.objective_gate || "",
      gateKeys: option.objective_gate_keys || [],
      requiresObjectives: option.requires_objectives || [],
      fitText: option.fit_text,
      slip: option.slip_text || "",
      adoption: option.adoption_text || "",
      roleTags: Array.isArray(option.role_tags) ? option.role_tags : [],
      systemRoles: Array.isArray(option.system_roles) ? option.system_roles : [],
      hostingPlatform: option.platform || "",
      roleTooltip: option.role_tooltip || "",
      riskLabel: option.risk_label || "",
      glyphSrc: glyphSrcFor({
        id: option.key,
        key: option.key,
        name: option.label,
        category: option.category_name || option.need_name,
        cat: option.category_name || option.need_name,
        needName: option.need_name,
        type: option.kind_label,
        assetClass: option.asset_class,
      }),
    };
  });
  return {
    products,
    needs: view?.needs || [],
    rollouts: (view?.rollouts || []).map((row) => ({ ...row, trainingPerUser: Number(row.training_per_user || 0) })),
    cutovers: (view?.cutovers || []).map((row) => ({ ...row, capexMultiplier: Number(row.capex_multiplier || 1) })),
    buys: plan.buys,
    data: plan.data,
    hires: plan.hires,
    training: plan.training,
    roles: (view?.hires || []).map((row) => ({
      key: row.key,
      label: row.label,
      count: row.count,
      cost: row.cost_text || "",
    })),
    hiringNote: view?.hiring_note || "",
    entities: (view?.data || []).map((row) => ({
      id: row.entity,
      name: row.label,
      symptom: row.symptom || "",
      errorText: row.error_text || "",
      audited: Boolean(row.audited),
      cleansing: Boolean(row.cleansing),
      governed: Boolean(row.governed),
      linked_systems: Array.isArray(row.linked_systems) ? row.linked_systems : [],
    })),
    actions: {
      auditCost: view?.data_actions?.audit?.cost_text || "",
      auditEffect: view?.data_actions?.audit?.effect || "",
      cleanseCost: view?.data_actions?.cleanse?.cost_text || "",
      cleanseEffect: view?.data_actions?.cleanse?.effect || "",
      governEffect: view?.data_actions?.govern?.effect || "",
    },
    revision: view?.revision,
    invoices: view?.competition?.payables ? {
      ...view.competition.payables,
      names: view.competition.option_names,
      suppliers: Object.fromEntries((view.competition.suppliers || []).map(s => [s.key, s.name])),
    } : null,
    locked: Boolean(view?.locked),
    budget: view?.budget || {},
    round: view?.round,
    totalRounds: view?.total_rounds,
    owned: view?.owned || [],
    trainingCoverage: view?.competition?.training_coverage,
    trainedUse: Boolean(view?.competition?.trained_use_v1),
    decisionFields: view?.decision_fields || {},
    platform: view?.platform?.label || "",
    objectives: view?.objectives || null,
    governance: view?.governance || null,
    supplyChain: view?.supply_chain || null,
    systemTypes: view?.system_types || null,
    inbox: view?.inbox || null,
    programs: view?.programs || null,
    lab: view?.lab || null,
    challenges: view?.challenges || null,
    decisions: Array.isArray(view?.decisions) ? view.decisions : [],
  };
}
