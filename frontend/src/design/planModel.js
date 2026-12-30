import { applicationAreas, applicationCard } from "./applicationCatalogue.js";
// Shared live decision model for Applications, Training, Rollout and IT infrastructure.
// It maps the 10-round transformation view (products, planned buys, prior owned buys and
// inherited estate) into one dual-landing / View-Existing / Add-wizard / wide-modal flow.
// Saving writes the same model_buy decisions Marketplace writes, so every screen stays in sync.

import { glyphSrcFor } from "../visuals/deviceGlyphSvg.js";

const TONES = {
  1: ["#0055CC", "#E9F2FF"], 2: ["#C9372C", "#FFECEB"], 3: ["#007A78", "#E6F7F5"],
  4: ["#0C66E4", "#E9F2FF"], 5: ["#1D7AFC", "#E9F2FF"], 6: ["#A54800", "#FFF3EB"],
  7: ["#0B7EA3", "#E6F7F5"], 8: ["#5E4DB2", "#F3F0FF"],
};
const NEUTRAL = ["#5E6B81", "#F1F2F4"];
const CONFIG = {
  applications: {
    title: "Applications", tag: "Laudon ch. 2, 9",
    viewLabel: "View existing applications", addLabel: "Add a new application",
    assetClass: "application", inherited: "applications",
    viewDesc: "Department applications the firm runs today, plus applications planned for this round. Open any item to read or change its details.",
    addDesc: "Compare products, check requirements and choose a tier and add-ons.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review the department applications the firm runs today, or add a new application for the next round.",
    listDesc: "Click an item for details. Planned applications can be changed for the next round; inherited ones show what the firm started with.",
    emptyText: "No applications yet. Add one to plan an operational system for the next round.",
    wizardTitle: "Add a new application",
  },
  training: {
    title: "Training", tag: "Laudon ch. 1, Table 1.3",
    viewLabel: "View existing training programs", addLabel: "Add a new training program",
    needs: null, inherited: "training", trainingTargets: true,
    viewDesc: "Training programs for systems the team has purchased or has pending install, across applications and infrastructure, plus the inherited on-the-job way of working. Open any program to change its details.",
    addDesc: "Choose a purchased or pending-install system, then set training coverage and program design.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review training coverage, or add a training program for a purchased or pending-install system.",
    listDesc: "Click a program for details. Training can target a system purchased earlier or one planned this round.",
    emptyText: "No training programs yet. Add one for a purchased or pending-install system.",
    wizardTitle: "Add a new training program",
  },
  rollout: {
    title: "Rollout", tag: "Laudon ch. 1, Table 1.3",
    viewLabel: "View existing rollout plans", addLabel: "Plan a new rollout",
    needs: null, inherited: "none", rolloutNewOnly: false, showAdd: true,
    viewDesc: "Rollout plans for applications and IT infrastructure planned this round. Open one to set its rollout approach, cut-over, licences and rollout assets.",
    addDesc: "Choose whether you are planning an application or IT infrastructure rollout, pick a system pending install, then configure its rollout settings.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review rollout plans for applications and IT infrastructure, or plan a new rollout in three steps.",
    listDesc: "Rollout plans planned this round. Choose one to set its rollout approach, cut-over, licences and rollout assets.",
    emptyText: "No rollout plans yet. Plan a new rollout to configure an application or IT infrastructure item that is pending install this round.",
    wizardTitle: "Plan a new rollout",
  },
  infrastructure: {
    title: "IT infrastructure", tag: "Shared enterprise estate",
    viewLabel: "View existing infrastructure", addLabel: "Add a new infrastructure",
    assetClass: "infrastructure", inherited: "assets",
    viewDesc: "The shared enterprise estate and shared platforms, data, AI, collaboration and knowledge services planned for this round.",
    addDesc: "Choose a shared enterprise option, then set its tier and add-ons.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review the shared infrastructure the firm inherited, or add a platform, data, AI, collaboration or knowledge option for the next round.",
    listDesc: "Click an item for details. Planned infrastructure can be changed for the next round; inherited items show the starting shared estate.",
    emptyText: "No infrastructure plans yet. Add one to plan the next shared enterprise decision.",
    wizardTitle: "Add a new infrastructure",
  },
};

function clampPct(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return 0;
  return Math.max(0, Math.min(100, Math.round(n)));
}

function pctText(value) {
  return `${clampPct(value)}%`;
}

function roundsText(value) {
  const n = Math.max(1, Number(value || 1));
  return `${n} round${n === 1 ? "" : "s"}`;
}

function rateLine(value) {
  const amount = Number(value || 0);
  if (!amount) return "$0 per person";
  return `$${Math.round(amount * 1_000_000).toLocaleString("en-US")} per person`;
}

function labelOf(rows, key) {
  const hit = (rows || []).find((row) => row && row.key === key);
  return hit ? hit.label : (key || "—");
}

function codeFor(key, fallback) {
  const parts = String(key || "").split("_").filter(Boolean);
  if (parts.length > 1) return (parts[0][0] + parts[1][0]).toUpperCase();
  return fallback || String(key || "?").slice(0, 3).toUpperCase();
}

function buyDefaults(df) {
  const base = (df && df.training && df.training.baseline) || {};
  return {
    tier: "standard", addons: {},
    training_format: base.format || "class", training_provider: base.provider || "hr",
    training_hours: base.hours != null ? Number(base.hours) : 12,
    training_practice: base.practice != null ? Number(base.practice) : 40,
    training_coach: base.coach != null ? Number(base.coach) : 20,
    rollout_redesign: 0, rollout_rights: 0, rollout_project_team: 0,
    rollout_sponsor: 0, rollout_power_users: 0, rollout_incentives: 0,
  };
}

function buyWithDefaults(df, buy) {
  return { ...buyDefaults(df), ...(buy || {}) };
}

function intInRange(value, min, max) {
  const n = Math.round(Number(value));
  if (!Number.isFinite(n)) return min;
  return Math.max(min, Math.min(max, n));
}

function moneyText(millions) {
  const value = Math.round(Number(millions || 0) * 1_000_000);
  return `$${value.toLocaleString("en-US")}`;
}

function addonLevel(value) {
  const n = Math.round(Number(value));
  if (!Number.isFinite(n)) return 0;
  return Math.max(0, Math.min(100, n));
}

function normalizeAddons(raw) {
  const out = {};
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    for (const [key, value] of Object.entries(raw)) {
      const level = addonLevel(value);
      if (level > 0) out[key] = level;
    }
  }
  return out;
}

function addonDefsFor(df, product) {
  const rows = Array.isArray(df && df.addons) ? df.addons : [];
  const need = product ? Number(product.needId) : null;
  return rows.filter((row) => (!product?.allowedAddons || product.allowedAddons.includes(row.key))
    && (need == null || !(row.exclude_needs || []).map(Number).includes(need)));
}

function sanitizeAddons(df, addons, product) {
  const clean = normalizeAddons(addons);
  const allowed = new Set(addonDefsFor(df, product).map((row) => row.key));
  const out = {};
  for (const [key, level] of Object.entries(clean)) {
    if (allowed.has(key)) out[key] = level;
  }
  return out;
}

function addonBand(row, level) {
  if (!level) return { label: "Not included", description: "Move the slider to add this capability." };
  const bands = row.levels || [];
  return bands.find((band) => level >= Number(band.min) && level <= Number(band.max))
    || bands[bands.length - 1]
    || { label: "Selected", description: row.description || "" };
}

function addonCosts(df, addons, product) {
  let capex = 0;
  let opex = 0;
  const clean = normalizeAddons(addons);
  for (const row of addonDefsFor(df, product)) {
    const level = clean[row.key] || 0;
    if (!level) continue;
    capex += Number(row.capex || 0) * level / 100;
    opex += Number(row.opex || 0) * level / 100;
  }
  return { capex, opex };
}

function addonSummary(df, addons, product) {
  const clean = normalizeAddons(addons);
  const rows = addonDefsFor(df, product).filter((row) => clean[row.key] > 0);
  if (!rows.length) return "None";
  return rows.map((row) => `${row.label} ${clean[row.key]}%`).join(", ");
}

function tierMultiplier(df, tier) {
  const row = ((df && df.tiers) || []).find((item) => item.key === (tier || "standard"));
  return Number((row && row.cost_multiplier) || 1);
}

function trainingCostMultiplier(df, data) {
  const training = (df && df.training) || {};
  const base = training.baseline || {};
  const formats = training.formats || [];
  const providers = training.providers || [];
  const fmt = formats.find((row) => row.key === (data.training_format || base.format)) || {};
  const prov = providers.find((row) => row.key === (data.training_provider || base.provider)) || {};
  const weights = training.cost_weights || {};
  const baseHours = Number(base.hours != null ? base.hours : 12);
  const basePractice = Number(base.practice != null ? base.practice : 40);
  const baseCoach = Number(base.coach != null ? base.coach : 20);
  const hours = Number(data.training_hours != null ? data.training_hours : baseHours);
  const practice = Number(data.training_practice != null ? data.training_practice : basePractice);
  const coach = Number(data.training_coach != null ? data.training_coach : baseCoach);
  const depth = 1 + Number(weights.hours || 0) * (hours - baseHours)
    + Number(weights.practice || 0) * (practice - basePractice)
    + Number(weights.coach || 0) * (coach - baseCoach);
  const cost = Number(fmt.cost_multiplier || 1) * Number(prov.cost_multiplier || 1) * depth;
  return Math.max(Number(training.cost_min || 0.4), Math.min(Number(training.cost_cap || 4), cost));
}

function estimateBuy(df, product, buy, cutoverRow, rolloutRow) {
  const addon = addonCosts(df, buy && buy.addons, product);
  const tierMult = tierMultiplier(df, buy && buy.tier);
  const cutoverMult = Number((cutoverRow && cutoverRow.capexMultiplier) || 1);
  const licences = clampPct((buy && buy.licences != null ? buy.licences : 1) * 100) / 100;
  const baseCapex = Number((product && product.capex) || 0) * cutoverMult * tierMult;
  const baseOpex = Number((product && product.opex) || 0) * (df.licensedTraining ? 1 : licences) * tierMult;
  if (df.licensedTraining) {
    addon.capex *= tierMult;
    addon.opex *= tierMult;
  }
  const trainShare = Number(buy && buy.train != null ? buy.train : 0);
  const trainingCost = Number((rolloutRow && rolloutRow.trainingPerUser) || 0)
    * (df.licensedTraining ? product.userPool * licences : Number((product && product.pool) || 0))
    * trainShare * trainingCostMultiplier(df, buy || {});
  const assetCost = ((df && df.rollout_assets) || []).reduce((sum, row) => {
    const field = `rollout_${row.key}`;
    return sum + Number(row.cost_max || 0) * Number((buy && buy[field]) || 0) / 100;
  }, 0);
  return {
    componentCapex: baseCapex + addon.capex,
    componentOpex: baseOpex + addon.opex,
    addonCapex: addon.capex, addonOpex: addon.opex,
    trainingCost, assetCost,
    capex: baseCapex + addon.capex,
    opex: baseOpex + addon.opex,
    thisRound: trainingCost + assetCost,
  };
}

function sliderBand(bands, value) {
  const list = bands || [];
  const pct = Number(value || 0);
  if (list.length) {
    const hit = list.find((band) => pct >= Number(band.min) && pct <= Number(band.max));
    return hit ? { label: hit.label, description: hit.description || "" } : { label: "Selected", description: "" };
  }
  if (pct <= 0) return { label: "Not included", description: "Move the slider to add this capability." };
  if (pct <= 25) return { label: "Basic", description: "Limited, focused coverage." };
  if (pct <= 50) return { label: "Standard", description: "Working coverage for the rollout." };
  if (pct <= 75) return { label: "Advanced", description: "Broad coverage with active reinforcement." };
  return { label: "Leading", description: "Full-strength, organisation-wide coverage." };
}

function planRolloutHelpFor(rollouts, key) {
  const row = (rollouts || []).find((item) => item.key === key);
  return row && row.training_text ? row.training_text : "rollout training rate";
}

function planTrainingDefaultsFor(cutovers, cutover, licences) {
  return `System plan defaults: cut-over ${labelOf(cutovers, cutover)}, ${pctText(licences)} licences.`;
}

function capabilityBars(product) {
  return ((product && product.needs) || []).map((item) => {
    const text = String(item);
    const parts = text.split(" · ");
    const label = parts[0] || text;
    const levelText = parts[1] || "";
    const match = levelText.match(/(\d+)/);
    return { label, levelText, pct: match ? Math.max(0, Math.min(100, Number(match[1]))) : 0 };
  });
}

function inheritedItems(kind, live, cfg) {
  const base = live.baseline || {};
  if (kind === "training") {
    const w = base.workforce || {};
    const people = w.people != null ? w.people : 0;
    const users = w.system_users != null ? w.system_users : 0;
    const trained = w.trained_text || "0.0%";
    const note = w.note || "No formal training programs yet: learning is on the job.";
    return [{
      id: "inherited:on-the-job", kind: "inherited",
      name: "Inherited on-the-job learning", meta: "Round 0 · no formal program",
      glyphSrc: glyphSrcFor({ id: "on-the-job", name: "Inherited on-the-job learning", category: "Training" }),
      code: "ONJ", color: NEUTRAL[0], tint: NEUTRAL[1],
      status: "Inherited", statusBg: "#F1F2F4", statusFg: "#44546F",
      summary: `At Round 0 all learning is on the job and spreadsheet-based. Formal training coverage is ${trained}.`,
      footer: "Click for details", editable: false, canReplace: true,
      facts: [
        { k: "People", v: String(people) }, { k: "System users", v: String(users) },
        { k: "Formal training", v: trained }, { k: "Status", v: "Inherited at Round 0" },
      ],
      modalSummary: note,
    }];
  }
  if (kind === "rollout" || cfg.inherited === "none") return [];
  let assets = cfg.inherited === "applications" ? (base.applications || []) : (base.assets || []);
  if (kind === "infrastructure") assets = assets.filter((asset) => (asset.asset_class || "infrastructure") === "infrastructure");
  return assets.map((asset, index) => {
    const category = asset.category || (kind === "applications" ? "Applications" : "Infrastructure");
    const assetClass = asset.asset_class || (kind === "applications" ? "application" : "infrastructure");
    const assetClassLabel = asset.asset_class_label || (assetClass === "application" ? "Application" : "Infrastructure");
    const tone = assetClass === "application" ? TONES[7] : (category === "End-user" ? ["#007A78", "#E6F7F5"] : TONES[4]);
    const roleTags = Array.isArray(asset.role_tags) ? asset.role_tags : [];
    return {
      id: `inherited:${asset.key || index}`,
      kind: "inherited", name: asset.name,
      assetClass, assetClassLabel, targetKey: asset.key,
      meta: `${category} · ${assetClassLabel} · ${asset.vendor || "Inherited"}`,
      glyphSrc: glyphSrcFor({ id: asset.key || asset.name, name: asset.name, category, type: asset.vendor }),
      roleTags, roleText: roleTags.join(" · "), roleTooltip: asset.role_tooltip || "",
      code: codeFor(asset.key || asset.name, String(asset.name || "?").slice(0, 3).toUpperCase()),
      color: tone[0], tint: tone[1],
      status: "Inherited", statusBg: "#F1F2F4", statusFg: "#44546F",
      summary: asset.used_for || "",
      footer: asset.implemented ? `${asset.implemented} · click for details` : "Inherited at Round 0 · click for details",
      editable: false, canReplace: true,
      facts: [
        { k: "System", v: asset.name }, { k: "Category", v: category },
        { k: "Vendor", v: asset.vendor || "—" }, { k: "Used for", v: asset.used_for || "—" },
        { k: "Implemented", v: asset.implemented || "Round 0" }, { k: "Rating", v: asset.rating || "—" },
      ],
      modalSummary: "Inherited at Round 0: this system is always in service. Use \"Plan a replacement\" to add a new system for the next round.",
    };
  });
}

export function planVals(self, kind, opts) {
  opts = opts || {};
  const live = self.props.live || null;
  const licensedTraining = live?.invoices?.dictionary?.version === "invoice_operations_v9";
  const audience = (product, plan) => Number(product.userPool || product.pool || 0) * (licensedTraining ? (plan.licences ?? 1) : 1);
  const st = self.state || {};
  const cfg = CONFIG[kind] || CONFIG.applications;
  const overlayOpen = (kind === "applications" && st.view === "demo") || (kind === "training" && st.view === "lesson");
  const visible = opts.visible !== undefined ? !!opts.visible && !overlayOpen : !!live && !overlayOpen;
  const locked = !!(live && live.locked);
  const saving = !!st.liveSaving;
  const liveView = st.liveView || "landing";
  const baseView = liveView === "wizard" ? (st.liveWizardFrom || "landing") : liveView;
  const liveStep = Math.max(0, Math.min(2, Number(st.liveStep || 0)));
  const liveError = st.liveError || "";
  const liveMsg = st.liveMsg || "";
  const buys = Array.isArray(live && live.buys) ? live.buys : [];
  const owned = Array.isArray(live && live.owned) ? live.owned : [];
  const products = Array.isArray(live && live.products) ? live.products : [];
  const planHasGated = products.some((product) => !!product.gateText);
  const rollouts = (live && live.rollouts) || [];
  const cutovers = (live && live.cutovers) || [];
  const allowedNeed = (product) => !cfg.assetClass || product.assetClass === cfg.assetClass;
  const productById = (id) => products.find((p) => p.id === id) || null;
  const liveTraining = Array.isArray(live && live.training) ? live.training : [];
  const baselineAssets = Array.isArray(live && live.baseline && live.baseline.assets) ? live.baseline.assets : [];
  const activePrograms = Array.isArray(live && live.programs && live.programs.owned)
    ? live.programs.owned.filter((row) => row.status === "active") : [];
  const planProgramsLine = activePrograms.length
    ? `Active IT Powerhouse programs: ${activePrograms.map((row) => `${row.code} ${row.name} → ${row.target_text} (${row.effect_multiplier_text})`).join(" · ")}.` : "";
  const assetClassLabelOf = (value) => (value === "application" ? "Application" : "Infrastructure");
  // Inherited Round 0 assets stay resolvable so an already-saved training program can still
  // be opened, but they are not offered in the add picker: training is only for systems the
  // team has purchased or has pending install.
  const inheritedTrainingOptions = [];
  for (const asset of baselineAssets) {
    const assetClass = asset.asset_class || "infrastructure";
    inheritedTrainingOptions.push({
      key: `asset:${asset.key}`, target: asset.key, targetKind: "asset", targetType: "Existing system",
      name: asset.name, cat: asset.category || "Applications", assetClass, assetClassLabel: asset.asset_class_label || assetClassLabelOf(assetClass),
      type: "Existing system", mono: codeFor(asset.key || asset.name, String(asset.name || "?").slice(0, 3).toUpperCase()),
      pool: Number(asset.training_pool || 0), units: asset.training_unit_names || [],
      detail: `Existing system · ${(asset.training_unit_names || []).length || 0} units in training audience · inherited Round 0`,
    });
  }
  const ownedTrainingOptions = [];
  for (const own of owned) {
    const product = productById(own.option);
    if (!product || !allowedNeed(product)) continue;
    if (buys.some((row) => row.option === own.option)) continue;
    ownedTrainingOptions.push({
      key: `owned:${own.option}`, target: own.option, targetKind: "owned", targetType: "Existing system",
      name: product.name, cat: product.cat, assetClass: product.assetClass || "application",
      assetClassLabel: product.assetClassLabel || assetClassLabelOf(product.assetClass),
      type: product.type, mono: product.mono || codeFor(own.option),
      pool: audience(product, own), units: product.units || [],
      detail: `Existing system · owned in an earlier round${own.golive != null ? ` · go-live round ${own.golive}` : ""}`,
    });
  }
  const plannedTrainingOptions = [];
  for (const buy of buys) {
    const product = productById(buy.option);
    if (!product || !allowedNeed(product)) continue;
    plannedTrainingOptions.push({
      key: `buy:${buy.option}`, target: buy.option, targetKind: "buy", targetType: "New system",
      optionKey: buy.option, name: product.name, cat: product.cat,
      assetClass: product.assetClass || "application", assetClassLabel: product.assetClassLabel || assetClassLabelOf(product.assetClass),
      type: product.type, mono: product.mono || codeFor(buy.option),
      pool: audience(product, buy), units: product.units || [],
      detail: `New system planned this round · ${product.capexText} capital · ${product.perText}`,
      product, buy,
    });
  }
  // The picker offers only purchased (owned) or pending-install (planned this round) systems.
  const trainingTargets = plannedTrainingOptions.concat(ownedTrainingOptions);
  const trainingTargetLookup = plannedTrainingOptions.concat(ownedTrainingOptions, inheritedTrainingOptions);
  const trainingTargetByKey = (key) => trainingTargetLookup.find((row) => row.key === key) || null;
  const trainingTargetForCommand = (target) => trainingTargetLookup.find((row) => row.target === target) || null;
  const replacementsFor = (item) => {
    if (!item) return [];
    const available = products.filter((p) => allowedNeed(p) && p.status === "available"
      && !buys.some((row) => row.option === p.id));
    const text = `${item.name || ""} ${item.title || ""} ${item.meta || ""} ${item.summary || ""}`.toLowerCase();
    let preferNeed = null;
    if (kind === "applications") {
      if (/stock|sql|database/.test(text)) preferNeed = 7;
      else if (/sage|excel|access|spreadsheet|account|ledger|erp/.test(text)) preferNeed = 2;
      else preferNeed = 2;
    } else if (kind === "infrastructure") {
      preferNeed = /assembly|robot|plant|line|mes|production/.test(text) ? 3 : 1;
    }
    return available.slice().sort((a, b) => {
      const pa = preferNeed != null && Number(a.needId) === preferNeed ? 0 : 1;
      const pb = preferNeed != null && Number(b.needId) === preferNeed ? 0 : 1;
      if (pa !== pb) return pa - pb;
      return String(a.name).localeCompare(String(b.name));
    });
  };
  const rolloutOpts = rollouts.map((row) => ({ v: row.key, label: row.label }));
  const defaultRollout = ((rolloutOpts.find((row) => row.v === "basic") || rolloutOpts[0] || {}).v) || "";
  const cutoverOpts = cutovers.map((row) => ({ v: row.key, label: row.label }));
  const decisionFields = { ...live?.decisionFields, licensedTraining };
  const tierOptions = Array.isArray(decisionFields.tiers) ? decisionFields.tiers : [];
  const addonScale = decisionFields.addon_scale || { min: 0, max: 100, step: 5 };
  const trainingDef = decisionFields.training || {};
  const trainingFormats = Array.isArray(trainingDef.formats) ? trainingDef.formats : [];
  const trainingProviders = Array.isArray(trainingDef.providers) ? trainingDef.providers : [];
  const rolloutAssetOptions = Array.isArray(decisionFields.rollout_assets) ? decisionFields.rollout_assets : [];
  const defaults = buyDefaults(decisionFields);
  const existingTrainingRate = Number((decisionFields.training || {}).existing_per_user || 0);
  const estimatedTrainingCost = (row) => {
    const info = trainingTargetForCommand(row.target);
    if (!info || !existingTrainingRate) return 0;
    return existingTrainingRate * Number(info.pool || 0) * Number(row.train || 0) * trainingCostMultiplier(decisionFields, row);
  };
  const tierOpts = tierOptions.map((row) => ({ v: row.key, label: `${row.label} (${row.cost_text || "standard cost"})` }));
  const trainingFormatOpts = trainingFormats.map((row) => ({ v: row.key, label: row.label }));
  const trainingProviderOpts = trainingProviders.map((row) => ({ v: row.key, label: row.label }));
  const cutoverByKey = (key) => cutovers.find((row) => row.key === key) || null;
  const rolloutByKey = (key) => rollouts.find((row) => row.key === key) || null;
  const planEstimate = (skipOption, candidate, trainingCandidate) => {
    const total = { capex: 0, opex: 0, thisRound: 0 };
    for (const row of buys) {
      if (skipOption && row.option === skipOption) continue;
      if (candidate && row.option === candidate.option) continue;
      const rowProduct = productById(row.option);
      if (!rowProduct) continue;
      const est = estimateBuy(decisionFields, rowProduct, buyWithDefaults(decisionFields, row), cutoverByKey(row.cutover), rolloutByKey(row.rollout));
      total.capex += est.capex; total.opex += est.opex; total.thisRound += est.thisRound;
    }
    if (candidate) {
      const candidateProduct = productById(candidate.option);
      if (candidateProduct) {
        const est = estimateBuy(decisionFields, candidateProduct, candidate, cutoverByKey(candidate.cutover), rolloutByKey(candidate.rollout));
        total.capex += est.capex; total.opex += est.opex; total.thisRound += est.thisRound;
      }
    }
    for (const row of liveTraining) {
      if (trainingCandidate && row.target === trainingCandidate.target) continue;
      total.thisRound += estimatedTrainingCost(row);
    }
    if (trainingCandidate) total.thisRound += estimatedTrainingCost(trainingCandidate);
    return total;
  };
  const estimateTexts = (est, planEst) => ({
    addonsText: est ? `${moneyText(est.addonCapex)} capital · ${moneyText(est.addonOpex)} operating per round from go-live` : "",
    componentText: est ? `${moneyText(est.componentCapex)} capital · ${moneyText(est.componentOpex)} operating per round from go-live` : "",
    trainingText: est ? `${moneyText(est.trainingCost)} charged this round` : "",
    assetsText: est ? `${moneyText(est.assetCost)} charged this round` : "",
    planText: planEst ? `${moneyText(planEst.capex)} capital · ${moneyText(planEst.thisRound)} this round · ${moneyText(planEst.opex)} operating per round from go-live` : "",
  });
  const costBreakdown = (est, planEst) => ({
    addonCapex: est ? `${moneyText(est.addonCapex)} capital` : "$0 capital",
    addonOpex: est ? `${moneyText(est.addonOpex)} operating per round from go-live` : "$0 operating per round from go-live",
    componentCapex: est ? `${moneyText(est.componentCapex)} capital` : "",
    componentOpex: est ? `${moneyText(est.componentOpex)} operating per round from go-live` : "",
    planCapital: planEst ? `${moneyText(planEst.capex)} capital · ${moneyText(planEst.thisRound)} this round` : "",
    planOpex: planEst ? `${moneyText(planEst.opex)} operating per round from go-live` : "",
  });

  // Build the View Existing list. Rollout is new-systems-only (current-round planned buys);
  // Training adds training-only programs for existing inherited/owned systems.
  const rawItems = [];
  if (live && live.baseline && cfg.inherited !== "none") rawItems.push(...inheritedItems(kind, live, cfg));
  const seen = new Set();
  for (const buy of buys) {
    const product = productById(buy.option);
    if (!product || !allowedNeed(product) || seen.has(buy.option)) continue;
    seen.add(buy.option);
    const tone = TONES[Number(product.needId)] || NEUTRAL;
    const trainPct = Math.round(Number(buy.train || 0) * 100);
    const licPct = Math.round(Number(buy.licences || 0) * 100);
    const assetClass = product.assetClass || "application";
    const assetClassLabel = product.assetClassLabel || assetClassLabelOf(assetClass);
    const announcement = licensedTraining && buy.rollout === "none";
    const summary = announcement && ["training", "rollout"].includes(kind)
      ? "Announcement only · No training delivered or charged. Choose basic or role-based training in Rollout."
      : kind === "training"
      ? `Training coverage ${trainPct}% · new system · rollout ${labelOf(rollouts, buy.rollout)} · ${product.name}`
      : kind === "rollout"
        ? `${assetClassLabel} · ${labelOf(rollouts, buy.rollout)} · ${labelOf(cutovers, buy.cutover)} · ${trainPct}% trained · ${licPct}% licensed`
        : kind === "infrastructure"
          ? `${product.cat} · ${product.type} · ${product.capexText} capital · ${labelOf(rollouts, buy.rollout)}`
          : `${product.cat} · ${product.type} · ${product.capexText} capital · ${product.perText}`;
    rawItems.push({
      id: `planned:${buy.option}`, kind: "planned", optionKey: buy.option,
      assetClass, assetClassLabel, targetKey: `buy:${buy.option}`,
      name: product.name, meta: `${assetClassLabel} · ${product.cat} · ${product.type}`,
      glyphSrc: glyphSrcFor(product),
      roleTags: product.roleTags || [], roleText: (product.roleTags || []).join(" · "),
      roleTooltip: product.roleTooltip || "",
      code: product.mono || codeFor(buy.option), color: tone[0], tint: tone[1],
      status: "New this round", statusBg: "#E9F2FF", statusFg: "#0055CC",
      summary, footer: "Click to edit for this round", editable: true, canReplace: false,
      rollout: buy.rollout, cutover: buy.cutover, train: trainPct, licences: licPct, product, buyData: buy,
    });
  }
  if (kind !== "rollout") {
    for (const own of owned) {
      if (seen.has(own.option)) continue;
      const product = productById(own.option);
      if (!product || !allowedNeed(product)) continue;
      seen.add(own.option);
      const tone = TONES[Number(product.needId)] || NEUTRAL;
      const liveNow = own.golive != null && Number(own.golive) <= Number(live.round || 0);
      const status = liveNow ? "Live" : "On order";
      const trainPct = Math.round(Number(live.trainingCoverage?.[own.option] ?? own.train ?? 0) * 100);
      const assetClass = product.assetClass || "application";
      const assetClassLabel = product.assetClassLabel || assetClassLabelOf(assetClass);
      const summary = kind === "training"
        ? `Training coverage ${trainPct}% · existing system · ${status.toLowerCase()}${own.golive != null ? ` since round ${own.golive}` : ""}`
        : kind === "infrastructure"
          ? `${product.cat} · ${product.type} · ${own.golive != null ? `goes live round ${own.golive}` : "in the plan"}`
          : `${product.cat} · ${product.type} · ${own.golive != null ? `goes live round ${own.golive}` : "in the plan"}`;
      rawItems.push({
        id: `owned:${own.option}`, kind: "owned", optionKey: own.option,
        assetClass, assetClassLabel, targetKey: `owned:${own.option}`,
        name: product.name, meta: `${assetClassLabel} · ${product.cat} · ${product.type}`,
        glyphSrc: glyphSrcFor(product),
        roleTags: product.roleTags || [], roleText: (product.roleTags || []).join(" · "),
        roleTooltip: product.roleTooltip || "",
        code: product.mono || codeFor(own.option), color: tone[0], tint: tone[1],
        status, statusBg: liveNow ? "#DCFFF1" : "#FFF7D6", statusFg: liveNow ? "#216E4E" : "#7F5F01",
        summary, footer: "Already in the plan · click for details", editable: false, canReplace: true,
        rollout: own.rollout, cutover: own.cutover, train: trainPct,
        licences: Math.round(Number(own.licences || 0) * 100), golive: own.golive, product, buyData: own,
      });
    }
  }
  if (kind === "training") {
    for (const plan of liveTraining) {
      const info = trainingTargetForCommand(plan.target);
      if (!info) continue;
      const tone = info.assetClass === "application" ? TONES[7] : TONES[3];
      const trainPct = Math.round(Number(plan.train || 0) * 100);
      rawItems.push({
        id: `training:${plan.target}`, kind: "existingTraining", optionKey: info.target, targetKey: info.key,
        target: info.target, trainingPlan: plan,
        assetClass: info.assetClass, assetClassLabel: info.assetClassLabel,
        name: info.name, meta: `${info.assetClassLabel} · ${info.cat} · Existing system`,
        glyphSrc: glyphSrcFor(info.product || { id: info.target, name: info.name, cat: info.cat, assetClass: info.assetClass }),
        code: info.mono, color: tone[0], tint: tone[1],
        status: "Existing training", statusBg: "#F3F0FF", statusFg: "#5E4DB2",
        summary: `Training coverage ${trainPct}% · ${info.targetKind === "asset" ? "inherited system" : "owned system"} · ${info.cat}`,
        footer: "Click to edit this training program", editable: true, canReplace: false,
        rollout: defaultRollout, cutover: (cutoverOpts[0] && cutoverOpts[0].v) || "", train: trainPct, licences: 100,
        training_format: plan.training_format || defaults.training_format,
        training_provider: plan.training_provider || defaults.training_provider,
        training_hours: plan.training_hours != null ? plan.training_hours : defaults.training_hours,
        training_practice: plan.training_practice != null ? plan.training_practice : defaults.training_practice,
        training_coach: plan.training_coach != null ? plan.training_coach : defaults.training_coach,
        product: null, buyData: {}, existingTrainingInfo: info,
      });
    }
  }

  function openModal(item) {
    const editable = item.kind === "planned" || item.kind === "existingTraining";
    const data = buyWithDefaults(decisionFields, item.buyData || {});
    const replacementOptions = replacementsFor(item);
    const targetInfo = item.existingTrainingInfo || null;
    self.setState({
      liveModal: {
        id: item.id, kind: item.kind, optionKey: item.optionKey || "",
        existingTraining: item.kind === "existingTraining", targetKey: item.targetKey || "",
        existingTrainingInfo: targetInfo,
        title: item.name, meta: item.meta, status: item.status,
        statusBg: item.statusBg, statusFg: item.statusFg, summary: item.modalSummary || item.summary,
        glyphSrc: item.glyphSrc || "",
        code: item.code, color: item.color, tint: item.tint, golive: item.golive,
        facts: item.facts || (targetInfo ? [
          { k: "System", v: targetInfo.name }, { k: "Category", v: targetInfo.cat },
          { k: "Asset class", v: targetInfo.assetClassLabel },
          { k: "Target", v: targetInfo.targetKind === "asset" ? "Existing system · inherited at Round 0" : "Existing system · owned earlier" },
          { k: "Training audience", v: `${targetInfo.pool} system users` },
          { k: "Status", v: item.status },
        ] : [
          { k: "Need", v: item.product.cat }, { k: "Type", v: item.product.type },
          { k: "Vendor", v: item.product.vendor }, { k: "Capital cost", v: item.product.capexText },
          { k: "Operating cost/round from go-live", v: item.product.perText }, { k: "Lead time", v: item.product.readyText },
          { k: "Rollout", v: labelOf(rollouts, item.rollout) }, { k: "Cut-over", v: labelOf(cutovers, item.cutover) },
          { k: "Training", v: `${pctText(item.train)} trained` }, { k: "Licences", v: `${pctText(item.licences)} licensed` },
          { k: "Status", v: item.status },
        ]),
        editable, canRemove: editable, canReplace: item.canReplace || false,
        rollout: item.rollout || defaultRollout,
        cutover: item.cutover || (cutoverOpts[0] && cutoverOpts[0].v) || "",
        train: String(item.train != null ? item.train : 80),
        licences: String(item.licences != null ? item.licences : 100),
        tier: data.tier || "standard",
        addons: normalizeAddons(data.addons),
        training_format: data.training_format || defaults.training_format,
        training_provider: data.training_provider || defaults.training_provider,
        training_hours: String(data.training_hours != null ? data.training_hours : defaults.training_hours),
        training_practice: String(data.training_practice != null ? data.training_practice : defaults.training_practice),
        training_coach: String(data.training_coach != null ? data.training_coach : defaults.training_coach),
        rollout_redesign: String(data.rollout_redesign != null ? data.rollout_redesign : 0),
        rollout_rights: String(data.rollout_rights != null ? data.rollout_rights : 0),
        rollout_project_team: String(data.rollout_project_team != null ? data.rollout_project_team : 0),
        rollout_sponsor: String(data.rollout_sponsor != null ? data.rollout_sponsor : 0),
        rollout_power_users: String(data.rollout_power_users != null ? data.rollout_power_users : 0),
        rollout_incentives: String(data.rollout_incentives != null ? data.rollout_incentives : 0),
        planOption: replacementOptions.length ? replacementOptions[0].id : "",
      },
      liveError: "", liveMsg: "",
    });
  }

  const liveFilter = st.liveFilter || "all";
  const showFilters = kind === "rollout" || kind === "training";
  const filteredRaw = showFilters && liveFilter !== "all" ? rawItems.filter((item) => item.assetClass === liveFilter) : rawItems;
  const planItems = filteredRaw.map((item) => ({ ...item, open: () => openModal(item) }));
  const editableCount = planItems.filter((item) => item.editable).length;
  const countLine = `${planItems.length} item${planItems.length === 1 ? "" : "s"} · ${editableCount} editable this round`;
  const planFilters = showFilters ? [
    { key: "all", label: "All", pressed: liveFilter === "all", set: () => self.setState({ liveFilter: "all" }) },
    { key: "application", label: "Applications", pressed: liveFilter === "application", set: () => self.setState({ liveFilter: "application" }) },
    { key: "infrastructure", label: "Infrastructure", pressed: liveFilter === "infrastructure", set: () => self.setState({ liveFilter: "infrastructure" }) },
  ] : [];
  const needHint = Array.from(new Set(products.filter(allowedNeed).map((p) => p.cat))).filter(Boolean);
  const uniqueNeedHint = needHint.join(", ");

  const draft = st.liveDraft || {
    ...defaults,
    optionKey: "", rollout: defaultRollout, rolloutType: "",
    cutover: (cutoverOpts[0] && cutoverOpts[0].v) || "",
    train: kind === "training" ? 100 : 80, licences: 100,
  };
  const draftIsTraining = kind === "training";
  const selectedTarget = draftIsTraining ? trainingTargetByKey(draft.optionKey) : null;
  const selectedProduct = draftIsTraining ? ((selectedTarget && selectedTarget.product) || null) : productById(draft.optionKey);
  const draftExistingTarget = draftIsTraining && !!selectedTarget && selectedTarget.targetKind !== "buy";
  const draftTrainingPool = selectedTarget ? Number(selectedTarget.pool || 0) : 0;
  const draftAddons = sanitizeAddons(decisionFields, draft.addons, selectedProduct);
  const setDraft = (patch) => self.setState({ liveDraft: { ...draft, ...patch }, liveError: "" });
  const setDraftAddon = (key, value) => setDraft({ addons: { ...draftAddons, [key]: addonLevel(value) } });
  const draftAddonRows = addonDefsFor(decisionFields, selectedProduct).map((row) => {
    const level = draftAddons[row.key] || 0;
    const band = addonBand(row, level);
    const tierCost = licensedTraining ? tierMultiplier(decisionFields, draft.tier) : 1;
    const capex = Number(row.capex || 0) * level / 100 * tierCost;
    const opex = Number(row.opex || 0) * level / 100 * tierCost;
    return {
      key: row.key, label: row.label, description: row.description || "",
      value: String(level), min: Number(addonScale.min || 0), max: Number(addonScale.max || 100), step: Number(addonScale.step || 5),
      levelLabel: band.label, bandDescription: band.description,
      costText: level > 0 ? `${moneyText(capex)} capital · ${moneyText(opex)} operating per round from go-live` : "$0 · not included",
      set: (event) => setDraftAddon(row.key, event.target.value),
    };
  });
  const draftTier = draft.tier || defaults.tier;
  const draftTrainingFormat = draft.training_format || defaults.training_format;
  const draftTrainingProvider = draft.training_provider || defaults.training_provider;
  const draftTrainingHours = draft.training_hours != null ? draft.training_hours : defaults.training_hours;
  const draftTrainingPractice = draft.training_practice != null ? draft.training_practice : defaults.training_practice;
  const draftTrainingCoach = draft.training_coach != null ? draft.training_coach : defaults.training_coach;
  const draftTrainingLevels = trainingDef.levels || {};
  const draftHoursBand = sliderBand(draftTrainingLevels.hours, Number(draftTrainingHours));
  const draftPracticeBand = sliderBand(draftTrainingLevels.practice, Number(draftTrainingPractice));
  const draftCoachBand = sliderBand(draftTrainingLevels.coach, Number(draftTrainingCoach));
  const draftRolloutAssetRows = rolloutAssetOptions.map((row) => {
    const field = `rollout_${row.key}`;
    const level = clampPct(draft[field] != null ? draft[field] : 0);
    const band = sliderBand([], level);
    const cost = Number(row.cost_max || 0) * level / 100;
    return {
      key: row.key, field, label: row.label, description: row.description || "", costMaxText: row.cost_max_text || "",
      value: String(level), levelLabel: band.label,
      bandDescription: level > 0 ? `${level}% · ${band.label}: ${band.description}` : band.description,
      costText: level > 0 ? `${moneyText(cost)} charged this round` : "$0 · not included",
      set: (event) => setDraft({ [field]: String(clampPct(event.target.value)) }),
    };
  });
  const draftRolloutAssetCost = rolloutAssetOptions.reduce((sum, row) => sum + Number(row.cost_max || 0) * Number(draft[`rollout_${row.key}`] || 0) / 100, 0);
  const draftRolloutAssetCostText = rolloutAssetOptions.length ? `${moneyText(draftRolloutAssetCost)} charged this round` : "";
  const draftTierRow = tierOptions.find((row) => row.key === draftTier) || null;
  const draftAddonSummary = addonSummary(decisionFields, draftAddons, selectedProduct);
  const draftCandidate = selectedProduct ? {
    ...defaults,
    option: licensedTraining && selectedTarget?.buy ? selectedTarget.buy.option : draft.optionKey, rollout: draft.rollout, cutover: draft.cutover,
    train: clampPct(draft.train) / 100, licences: clampPct(draft.licences) / 100,
    tier: draftTier, addons: draftAddons,
    training_format: draftTrainingFormat, training_provider: draftTrainingProvider,
    training_hours: intInRange(draftTrainingHours, 2, 40),
    training_practice: intInRange(draftTrainingPractice, 0, 100),
    training_coach: intInRange(draftTrainingCoach, 0, 100),
    rollout_redesign: intInRange(draft.rollout_redesign, 0, 100),
    rollout_rights: intInRange(draft.rollout_rights, 0, 100),
    rollout_project_team: intInRange(draft.rollout_project_team, 0, 100),
    rollout_sponsor: intInRange(draft.rollout_sponsor, 0, 100),
    rollout_power_users: intInRange(draft.rollout_power_users, 0, 100),
    rollout_incentives: intInRange(draft.rollout_incentives, 0, 100),
  } : null;
  const draftTrainingCandidate = draftIsTraining && selectedTarget
    ? {
        target: selectedTarget.target, train: clampPct(draft.train) / 100,
        training_format: draftTrainingFormat, training_provider: draftTrainingProvider,
        training_hours: intInRange(draftTrainingHours, 2, 40),
        training_practice: intInRange(draftTrainingPractice, 0, 100),
        training_coach: intInRange(draftTrainingCoach, 0, 100),
      } : null;
  const draftEstimate = draftCandidate
    ? estimateBuy(decisionFields, selectedProduct, draftCandidate, cutoverByKey(draft.cutover), rolloutByKey(draft.rollout)) : null;
  const draftPlanEstimate = draftExistingTarget
    ? planEstimate(null, null, draftTrainingCandidate)
    : draftCandidate ? planEstimate(draft.optionKey, draftCandidate) : planEstimate(null, null);
  const draftTrainingCost = draftExistingTarget
    ? estimatedTrainingCost(draftTrainingCandidate)
    : (draftEstimate ? draftEstimate.trainingCost : 0);
  const draftEstimateTexts = draftExistingTarget
    ? {
        addonsText: "", componentText: "",
        trainingText: `${moneyText(draftTrainingCost)} charged this round`, assetsText: "",
        planText: `${moneyText(draftPlanEstimate.capex)} capital · ${moneyText(draftPlanEstimate.thisRound)} this round · ${moneyText(draftPlanEstimate.opex)} operating per round from go-live`,
      }
    : estimateTexts(draftEstimate, draftPlanEstimate);
  const draftCostBreakdown = costBreakdown(draftEstimate, draftPlanEstimate);
  const catalogue = kind === "applications";
  const area = st.appArea || "all";
  const showSystems = (ids) => {
    self.setState({ appArea: ids ? "required" : "all", appIds: ids, liveError: "",
      liveDraft: { ...draft, optionKey: "" } });
    requestAnimationFrame(() => document.querySelector(".dc-wizard-body")?.scrollTo(0, 0));
  };
  const optionChoices = kind === "training"
    ? trainingTargets.map((target) => {
        const tone = target.assetClass === "application" ? TONES[7] : TONES[3];
        const picked = draft.optionKey === target.key;
        const existingPlan = liveTraining.find((row) => row.target === target.target) || null;
        const buy = target.buy || {};
        const isNew = target.targetKind === "buy";
        const trainPct = existingPlan ? Math.round(Number(existingPlan.train || 0) * 100)
          : (isNew ? Math.round(Number(buy.train != null ? buy.train : 1) * 100) : 80);
        return {
          id: target.key, name: target.name,
          glyphSrc: glyphSrcFor(target.product || { id: target.target, name: target.name, cat: target.cat, assetClass: target.assetClass }),
          meta: `${target.targetType} · ${target.assetClassLabel} · ${target.cat}${target.product ? ` · ${target.product.type}` : ""}`,
          detail: target.detail,
          status: target.targetType, statusBg: isNew ? "#E9F2FF" : "#F3F0FF", statusFg: isNew ? "#0055CC" : "#5E4DB2",
          pressed: picked ? "true" : "false",
          border: picked ? `2px solid ${tone[0]}` : "1px solid #DCDFE4",
          bg: picked ? tone[1] : "#fff",
          pick: () => self.setState({
            liveDraft: {
              ...draft, optionKey: target.key, train: String(trainPct),
              ...(isNew && licensedTraining ? {
                rollout: buy.rollout, cutover: buy.cutover, licences: String(Math.round((buy.licences ?? 1) * 100)),
                tier: buy.tier, addons: buy.addons,
              } : {}),
              training_format: (existingPlan && existingPlan.training_format) || (isNew && buy.training_format) || defaults.training_format,
              training_provider: (existingPlan && existingPlan.training_provider) || (isNew && buy.training_provider) || defaults.training_provider,
              training_hours: String((existingPlan && existingPlan.training_hours) || (isNew && buy.training_hours) || defaults.training_hours),
              training_practice: String((existingPlan && existingPlan.training_practice) || (isNew && buy.training_practice) || defaults.training_practice),
              training_coach: String((existingPlan && existingPlan.training_coach) || (isNew && buy.training_coach) || defaults.training_coach),
            },
            liveError: "",
          }),
        };
      })
    : products.filter((product) => allowedNeed(product)
      && !seen.has(product.id)
      && (product.status === "available" || (catalogue ? product.status === "locked" : !!product.gateText))
      && (!catalogue || area === "all" || (area === "required" ? st.appIds?.includes(product.id)
        : area === "available" ? product.status === "available" : String(product.needId) === area))).map((product) => {
      const tone = TONES[Number(product.needId)] || NEUTRAL;
      const picked = draft.optionKey === product.id;
      const gated = product.status !== "available";
      const pick = () => {
        if (catalogue && gated) return;
        if (gated) {
          self.setState({ liveError: `${product.gateText}. Choose it in Strategy first.` });
          return;
        }
        self.setState({ liveDraft: { ...draft, optionKey: product.id }, liveError: "" });
      };
      return {
        id: product.id, name: product.name,
        glyphSrc: glyphSrcFor(product),
        roleTags: product.roleTags || [], roleText: (product.roleTags || []).join(" · "),
        roleTooltip: product.roleTooltip || "",
        meta: `${product.assetClassLabel || ""} · ${product.cat} · ${product.type} · ${product.capexText} capital`,
        detail: gated
          ? `${product.gateText}. Choose it in Strategy first, then come back to add this system.`
          : `${product.capexNote || `capital paid over ${roundsText(product.lead)}`} · ${product.perText}${product.operatingNote ? ` (${product.operatingNote})` : ""} · ready in ${product.readyText} · ${product.statusText || "Available"}`,
        status: gated ? "Needs objective" : (product.statusText || "Available"),
        ...(catalogue ? applicationCard(product, live, showSystems, picked) : {}),
        statusBg: gated ? "#FFF7D6" : "#DCFFF1", statusFg: gated ? "#7F5F01" : "#216E4E",
        pressed: picked ? "true" : "false",
        border: picked ? `2px solid ${tone[0]}` : gated ? "1px dashed #C7CCD4" : "1px solid #DCDFE4",
        bg: picked ? tone[1] : gated ? "#F7F8FA" : "#fff",
        pick,
        choose: event => {
          if (gated) return;
          const dialog = event.currentTarget.closest("dialog");
          const body = dialog.closest(".dc-wizard-body");
          dialog.close();
          self.setState({ liveDraft: { ...draft, optionKey: product.id }, liveStep: 1, liveError: "" });
          body?.scrollTo(0, 0);
        },
      };
    });

  // Rollout wizard step 1: choose Application or IT infrastructure, then pick from a
  // dropdown of systems planned for this round (pending install). The whole marketplace
  // catalogue is deliberately not offered here.
  const rolloutType = draft.rolloutType || "";
  const rolloutPlannedIds = new Set(buys.map((row) => row.option));
  const rolloutClasses = [
    { key: "application", label: "Application", description: "Department applications such as ERP, CRM, BI and collaboration." },
    { key: "infrastructure", label: "IT infrastructure", description: "Shared platforms, data, AI, network, edge and knowledge services." },
  ].map((row) => {
    const on = rolloutType === row.key;
    return {
      key: row.key, label: row.label, description: row.description,
      checked: on ? "true" : "false",
      border: on ? "2px solid #0C66E4" : "1px solid #DCDFE4",
      bg: on ? "#E9F2FF" : "#fff",
      ring: on ? "#0C66E4" : "#8590A2",
      dot: on ? "#0C66E4" : "transparent",
      pick: () => {
        if (rolloutType === row.key) return;
        self.setState({ liveDraft: { ...draft, rolloutType: row.key, optionKey: "" }, liveError: "" });
      },
    };
  });
  const rolloutPickPool = products.filter((p) => {
    if ((p.assetClass || "application") !== rolloutType) return false;
    return rolloutPlannedIds.has(p.id);
  }).sort((a, b) => String(a.name).localeCompare(String(b.name)));
  const rolloutPickOptions = rolloutPickPool.map((p) => ({
    v: p.id,
    label: `${p.name}${rolloutPlannedIds.has(p.id) ? " · planned this round" : ""}`,
  }));
  const setRolloutOption = (event) => {
    const value = String(event.target.value || "");
    const existing = buys.find((row) => row.option === value) || null;
    const patch = { optionKey: value };
    if (existing) {
      patch.rollout = existing.rollout || draft.rollout;
      patch.cutover = existing.cutover || draft.cutover;
      patch.train = String(Math.round(Number(existing.train != null ? existing.train : 0.8) * 100));
      patch.licences = String(Math.round(Number(existing.licences != null ? existing.licences : 1) * 100));
      for (const row of rolloutAssetOptions) {
        const field = `rollout_${row.key}`;
        patch[field] = String(existing[field] != null ? existing[field] : 0);
      }
    } else {
      patch.train = "80";
      patch.licences = "100";
      for (const row of rolloutAssetOptions) patch[`rollout_${row.key}`] = "0";
    }
    self.setState({ liveDraft: { ...draft, ...patch }, liveError: "" });
  };

  function persist(nextBuys, successMessage, nextTraining) {
    if (locked) { self.setState({ liveError: "This round is locked." }); return; }
    if (saving) return;
    if (!self.props.onSave) { self.setState({ liveError: "Saving is not available for this screen." }); return; }
    self.setState({ liveSaving: true, liveError: "", liveMsg: "" });
    Promise.resolve(self.props.onSave({
      buys: nextBuys, data: (live && live.data) || [], hires: (live && live.hires) || [],
      training: nextTraining != null ? nextTraining : liveTraining,
    }))
      .then((res) => {
        if (!res || res.error) {
          self.setState({ liveSaving: false, liveError: (res && res.error) || "These decisions could not be saved." });
        } else {
          self.setState({
            liveSaving: false, liveError: "", liveMsg: successMessage,
            liveView: "list", liveStep: 0, liveDraft: null, liveModal: null,
          });
        }
      })
      .catch(() => self.setState({ liveSaving: false, liveError: "These decisions could not be saved." }));
  }

  function openWizard() {
    const from = liveView === "list" || st.liveModal ? "list" : "landing";
    self.setState({
      liveView: "wizard", liveStep: 0, liveModal: null, liveError: "", liveMsg: "",
      liveWizardFrom: from, appArea: "all", appIds: null,
      liveDraft: {
        ...defaults,
        optionKey: "", rollout: defaultRollout, rolloutType: "",
        cutover: (cutoverOpts[0] && cutoverOpts[0].v) || "",
        train: kind === "training" ? 100 : 80, licences: 100,
      },
    });
  }

  function closeWizard() {
    self.setState({
      liveView: st.liveWizardFrom || "landing", liveStep: 0, liveDraft: null,
      liveError: "", liveMsg: "",
    });
  }

  function back() {
    if (liveView === "wizard") {
      if (liveStep > 0) self.setState({ liveStep: liveStep - 1, liveError: "" });
      else self.setState({ liveView: st.liveWizardFrom || "landing", liveError: "" });
    } else if (liveView === "list") {
      self.setState({ liveView: "landing", liveError: "" });
    }
  }

  function wizardNext() {
    if (liveView !== "wizard") return;
    if (liveStep === 0 && !draft.optionKey) {
      const message = kind === "rollout"
        ? (draft.rolloutType ? "Choose a system from the dropdown before continuing." : "Select Application or IT infrastructure before continuing.")
        : "Choose a system before continuing.";
      self.setState({ liveError: message });
      return;
    }
    self.setState({ liveStep: Math.min(2, liveStep + 1), liveError: "" });
  }

  function wizardSave() {
    if (!draft.optionKey) {
      self.setState({ liveError: kind === "rollout" ? "Choose an application or IT infrastructure item before saving." : "Choose a system before saving." });
      return;
    }
    if (kind === "training" && selectedTarget) {
      const training = {
        train: clampPct(draft.train) / 100,
        training_format: draft.training_format || defaults.training_format,
        training_provider: draft.training_provider || defaults.training_provider,
        training_hours: intInRange(draft.training_hours, 2, 40),
        training_practice: intInRange(draft.training_practice, 0, 100),
        training_coach: intInRange(draft.training_coach, 0, 100),
      };
      if (selectedTarget.targetKind === "buy") {
        const current = buys.find((row) => row.option === selectedTarget.target) || null;
        const updated = {
          ...defaults, ...(current || {}),
          option: selectedTarget.target,
          rollout: (current && current.rollout) || draft.rollout,
          cutover: (current && current.cutover) || draft.cutover,
          licences: current ? current.licences : clampPct(draft.licences) / 100,
          tier: (current && current.tier) || draft.tier || defaults.tier,
          addons: current && current.addons ? current.addons : sanitizeAddons(decisionFields, draft.addons, selectedProduct),
          ...training,
        };
        persist(buys.filter((row) => row.option !== selectedTarget.target).concat([updated]), "Training program saved for this round.");
        return;
      }
      const row = { target: selectedTarget.target, ...training };
      const nextTraining = liveTraining.filter((item) => item.target !== row.target).concat([row]);
      persist(buys, "Training program saved for this round.", nextTraining);
      return;
    }
    const currentBuy = kind === "rollout" ? (buys.find((row) => row.option === draft.optionKey) || null) : null;
    const buy = {
      ...defaults,
      ...(currentBuy || {}),
      option: licensedTraining && selectedTarget?.buy ? selectedTarget.buy.option : draft.optionKey, rollout: draft.rollout, cutover: draft.cutover,
      train: currentBuy ? currentBuy.train : clampPct(draft.train) / 100, licences: clampPct(draft.licences) / 100,
      tier: (currentBuy && currentBuy.tier) || draft.tier || defaults.tier,
      addons: currentBuy && currentBuy.addons ? currentBuy.addons : sanitizeAddons(decisionFields, draft.addons, selectedProduct),
      training_format: (currentBuy && currentBuy.training_format) || draft.training_format || defaults.training_format,
      training_provider: (currentBuy && currentBuy.training_provider) || draft.training_provider || defaults.training_provider,
      training_hours: currentBuy && currentBuy.training_hours != null ? currentBuy.training_hours : intInRange(draft.training_hours, 2, 40),
      training_practice: currentBuy && currentBuy.training_practice != null ? currentBuy.training_practice : intInRange(draft.training_practice, 0, 100),
      training_coach: currentBuy && currentBuy.training_coach != null ? currentBuy.training_coach : intInRange(draft.training_coach, 0, 100),
      rollout_redesign: intInRange(draft.rollout_redesign, 0, 100),
      rollout_rights: intInRange(draft.rollout_rights, 0, 100),
      rollout_project_team: intInRange(draft.rollout_project_team, 0, 100),
      rollout_sponsor: intInRange(draft.rollout_sponsor, 0, 100),
      rollout_power_users: intInRange(draft.rollout_power_users, 0, 100),
      rollout_incentives: intInRange(draft.rollout_incentives, 0, 100),
    };
    const nextBuys = buys.filter((row) => row.option !== draft.optionKey).concat([buy]);
    const success = kind === "training"
      ? "Training program saved for this round."
      : kind === "rollout"
        ? `${selectedProduct ? selectedProduct.name + " rollout plan" : "Rollout plan"} saved for this round.`
        : `${selectedProduct ? selectedProduct.name : "Plan"} saved for this round.`;
    persist(nextBuys, success);
  }

  const modalRaw = st.liveModal || null;
  let planModal = null;
  if (modalRaw) {
    const isExistingTraining = !!modalRaw.existingTraining;
    const editable = !!modalRaw.editable && (modalRaw.kind === "planned" || isExistingTraining);
    const product = isExistingTraining ? null : productById(modalRaw.optionKey);
    const isInherited = !product && !isExistingTraining;
    const existingTrainingInfo = isExistingTraining
      ? (modalRaw.existingTrainingInfo || trainingTargetByKey(modalRaw.targetKey) || trainingTargetForCommand(modalRaw.optionKey)) : null;
    const isApplications = kind === "applications" && !isInherited && !isExistingTraining;
    const isInfrastructure = kind === "infrastructure" && !isInherited && !isExistingTraining;
    const isRollout = kind === "rollout" && !isInherited && !isExistingTraining;
    const isTraining = kind === "training" && (isExistingTraining || !isInherited);
    const replacementList = !editable ? replacementsFor({ title: modalRaw.title, meta: modalRaw.meta, summary: modalRaw.summary }) : [];
    const planOption = modalRaw.planOption && replacementList.some((row) => row.id === modalRaw.planOption)
      ? modalRaw.planOption : (replacementList[0] ? replacementList[0].id : "");
    const inheritedPlan = !editable && replacementList.length > 0;
    const inheritedPlanApplications = inheritedPlan && kind === "applications";
    const inheritedPlanInfrastructure = inheritedPlan && kind === "infrastructure";
    const inheritedPlanTraining = inheritedPlan && kind === "training";
    const inheritedPlanRollout = inheritedPlan && kind === "rollout";
    const inheritedPlanAddons = inheritedPlan && (kind === "applications" || kind === "infrastructure");
    const caps = product ? capabilityBars(product) : [];
    const units = product ? (product.units || []) : (existingTrainingInfo ? (existingTrainingInfo.units || []) : []);
    const risk = product ? ((product.tags || [])[0] || "—") : "—";
    const currentBuy = editable ? buys.find((b) => b.option === modalRaw.optionKey) : null;
    const editableRollout = modalRaw.rollout || (currentBuy && currentBuy.rollout) || "";
    const editableCutover = modalRaw.cutover || (currentBuy && currentBuy.cutover) || "";
    const editableTrain = modalRaw.train != null ? modalRaw.train : "0";
    const editableLicences = modalRaw.licences != null ? modalRaw.licences : "100";
    const updateModal = (patch) => self.setState({ liveModal: { ...modalRaw, ...patch }, liveError: "" });
    const editableTier = modalRaw.tier || defaults.tier;
    const editableAddonLevels = normalizeAddons(modalRaw.addons);
    const targetProduct = product || (planOption ? productById(planOption) : null);
    const editableTrainingFormat = modalRaw.training_format || defaults.training_format;
    const editableTrainingProvider = modalRaw.training_provider || defaults.training_provider;
    const editableTrainingHours = modalRaw.training_hours != null ? modalRaw.training_hours : defaults.training_hours;
    const editableTrainingPractice = modalRaw.training_practice != null ? modalRaw.training_practice : defaults.training_practice;
    const editableTrainingCoach = modalRaw.training_coach != null ? modalRaw.training_coach : defaults.training_coach;
    const editableRolloutAssets = {};
    for (const asset of rolloutAssetOptions) {
      const field = `rollout_${asset.key}`;
      editableRolloutAssets[field] = modalRaw[field] != null ? modalRaw[field] : 0;
    }
    const rolloutRow = (rollouts || []).find((row) => row.key === editableRollout) || null;
    const cutoverRow = (cutovers || []).find((row) => row.key === editableCutover) || null;
    const wf = (live && live.baseline && live.baseline.workforce) || null;
    const platformInfo = (live && live.baseline && live.baseline.platform) || null;
    const platformLabel = (platformInfo && platformInfo.label) || (live && live.platform) || "Legacy platform";
    const platformNote = (platformInfo && platformInfo.note) || "";
    const unitsText = units.length ? units.join(", ") : "—";
    const tone = product ? (TONES[Number(product.needId)] || NEUTRAL) : [modalRaw.color || NEUTRAL[0], modalRaw.tint || NEUTRAL[1]];
    const trainText = `${pctText(editableTrain)} trained`;
    const licenceText = `${pctText(editableLicences)} licensed`;
    const rolloutLabel = isExistingTraining ? "Not applicable" : labelOf(rollouts, editableRollout);
    const cutoverLabel = isExistingTraining ? "Not applicable" : labelOf(cutovers, editableCutover);
    const isOwned = modalRaw.kind === "owned";
    const roundText = live && live.round ? `Round ${live.round} of ${live.totalRounds || 10}` : "This round";
    const deliveryRows = isExistingTraining
      ? [{ k: "Target", v: "Existing system" }, { k: "Training", v: trainText }]
      : [
          { k: "Rollout", v: rolloutLabel }, { k: "Cut-over", v: cutoverLabel },
          { k: "Training", v: trainText }, { k: "Licences", v: licenceText },
        ];
    const activeTier = tierOptions.find((row) => row.key === editableTier) || null;
    const tierLabel = activeTier ? activeTier.label : editableTier;
    const tierCostText = activeTier ? (activeTier.cost_text || (activeTier.cost_multiplier === 1 ? "Same cost" : `Cost × ${activeTier.cost_multiplier}`)) : "";
    const editableAddons = sanitizeAddons(decisionFields, editableAddonLevels, targetProduct);
    const addonRows = addonDefsFor(decisionFields, targetProduct).map((row) => {
      const level = editableAddons[row.key] || 0;
      const band = addonBand(row, level);
      const tierCost = licensedTraining ? tierMultiplier(decisionFields, editableTier) : 1;
      const capex = Number(row.capex || 0) * level / 100 * tierCost;
      const opex = Number(row.opex || 0) * level / 100 * tierCost;
      return {
        key: row.key, label: row.label, description: row.description || "",
        value: String(level), min: Number(addonScale.min || 0), max: Number(addonScale.max || 100), step: Number(addonScale.step || 5),
        levelLabel: band.label, bandDescription: band.description,
        costText: level > 0 ? `${moneyText(capex)} capital · ${moneyText(opex)} operating per round from go-live` : "$0 · not included",
        set: (event) => updateModal({ addons: { ...editableAddons, [row.key]: addonLevel(event.target.value) } }),
      };
    });
    const addonSummaryText = addonSummary(decisionFields, editableAddons, targetProduct);
    const formatLabel = (trainingFormats.find((row) => row.key === editableTrainingFormat) || {}).label || editableTrainingFormat;
    const providerLabel = (trainingProviders.find((row) => row.key === editableTrainingProvider) || {}).label || editableTrainingProvider;
    const trainingProgramSummary = `${formatLabel} · ${providerLabel} · ${editableTrainingHours}h · ${editableTrainingPractice}% practice · ${editableTrainingCoach}% coaching`;
    const rolloutAssetRows = rolloutAssetOptions.map((row) => {
      const field = `rollout_${row.key}`;
      const level = clampPct(editableRolloutAssets[field]);
      const band = sliderBand([], level);
      const cost = Number(row.cost_max || 0) * level / 100;
      return {
        key: row.key, field, label: row.label, description: row.description || "", costMaxText: row.cost_max_text || "",
        value: String(level), levelLabel: band.label,
        bandDescription: level > 0 ? `${level}% · ${band.label}: ${band.description}` : band.description,
        costText: level > 0 ? `${moneyText(cost)} charged this round` : "$0 · not included",
        set: (event) => updateModal({ [field]: String(clampPct(event.target.value)) }),
      };
    });
    const rolloutAssetCost = rolloutAssetOptions.reduce((sum, row) => {
      const field = `rollout_${row.key}`;
      return sum + Number(row.cost_max || 0) * Number(editableRolloutAssets[field] || 0) / 100;
    }, 0);
    const rolloutAssetCostText = rolloutAssetOptions.length ? `${moneyText(rolloutAssetCost)} charged this round` : "";
    const rolloutAssetSummary = rolloutAssetOptions.filter((row) => Number(editableRolloutAssets[`rollout_${row.key}`] || 0) > 0)
      .map((row) => `${row.label.split(" (")[0]} ${pctText(editableRolloutAssets[`rollout_${row.key}`])}`).join(", ") || "None";
    const trainingLevels = trainingDef.levels || {};
    const editableHoursBand = sliderBand(trainingLevels.hours, Number(editableTrainingHours));
    const editablePracticeBand = sliderBand(trainingLevels.practice, Number(editableTrainingPractice));
    const editableCoachBand = sliderBand(trainingLevels.coach, Number(editableTrainingCoach));
    const modalRolloutFields = {};
    for (const row of rolloutAssetOptions) {
      modalRolloutFields[`rollout_${row.key}`] = intInRange(editableRolloutAssets[`rollout_${row.key}`], 0, 100);
    }
    const modalCandidate = targetProduct ? {
      ...defaults,
      option: product ? modalRaw.optionKey : planOption,
      rollout: editableRollout, cutover: editableCutover,
      train: clampPct(editableTrain) / 100, licences: clampPct(editableLicences) / 100,
      tier: editableTier, addons: editableAddons,
      training_format: editableTrainingFormat, training_provider: editableTrainingProvider,
      training_hours: intInRange(editableTrainingHours, 2, 40),
      training_practice: intInRange(editableTrainingPractice, 0, 100),
      training_coach: intInRange(editableTrainingCoach, 0, 100),
      ...modalRolloutFields,
    } : null;
    const modalEstimate = modalCandidate && targetProduct
      ? estimateBuy(decisionFields, targetProduct, modalCandidate, cutoverRow, rolloutRow) : null;
    const modalExistingCandidate = isExistingTraining ? {
      target: modalRaw.optionKey, train: clampPct(editableTrain) / 100,
      training_format: editableTrainingFormat, training_provider: editableTrainingProvider,
      training_hours: intInRange(editableTrainingHours, 2, 40),
      training_practice: intInRange(editableTrainingPractice, 0, 100),
      training_coach: intInRange(editableTrainingCoach, 0, 100),
    } : null;
    const modalExistingCost = modalExistingCandidate ? estimatedTrainingCost(modalExistingCandidate) : 0;
    const modalPlanEstimate = isExistingTraining
      ? planEstimate(null, null, modalExistingCandidate)
      : (modalCandidate && targetProduct && (editable || inheritedPlan)
        ? planEstimate(product ? modalRaw.optionKey : planOption, modalCandidate) : null);
    const modalEstimateTexts = isExistingTraining
      ? {
          addonsText: "", componentText: "",
          trainingText: `${moneyText(modalExistingCost)} charged this round`, assetsText: "",
          planText: modalPlanEstimate
            ? `${moneyText(modalPlanEstimate.capex)} capital · ${moneyText(modalPlanEstimate.thisRound)} this round · ${moneyText(modalPlanEstimate.opex)} operating per round from go-live` : "",
        }
      : estimateTexts(modalEstimate, modalPlanEstimate);
    const modalCostBreakdown = costBreakdown(modalEstimate, modalPlanEstimate);
    const estimateUpfrontText = modalEstimate ? moneyText(modalEstimate.componentCapex) : (product ? product.capexText : "");
    const estimatePerRoundText = modalEstimate ? `${moneyText(modalEstimate.componentOpex)} per round` : (product ? product.perText : "");
    const metrics = [];
    const atGlance = [];
    if (product) {
      if (isRollout) {
        metrics.push({ k: "Rollout approach", v: rolloutLabel }, { k: "Cut-over", v: cutoverLabel },
          { k: "People trained", v: pctText(editableTrain) }, { k: "Licences", v: pctText(editableLicences) });
      } else if (isTraining) {
        metrics.push({ k: "People trained", v: pctText(editableTrain) }, { k: "Rollout approach", v: rolloutLabel },
          { k: "Units served", v: units.length ? String(units.length) : "—" }, { k: "Status", v: modalRaw.status });
      } else if (isInfrastructure) {
        metrics.push({ k: "Category", v: product.cat }, { k: "Capital cost", v: estimateUpfrontText },
          { k: "Operating cost/round from go-live", v: estimatePerRoundText }, { k: "Lead time", v: product.readyText });
      } else {
        metrics.push({ k: "Catalog fit", v: product.fitText || "—" }, { k: "Capital cost", v: estimateUpfrontText },
          { k: "Operating cost/round from go-live", v: estimatePerRoundText }, { k: "Lead time", v: product.readyText });
      }
      if (isRollout) {
        atGlance.push(
          { k: "System", v: product.name }, { k: "Need", v: product.cat }, { k: "Sourcing", v: product.type },
          { k: "Risk", v: risk }, { k: "Units served", v: unitsText }, { k: "Capital cost", v: product.capexText },
          { k: "Operating cost/round from go-live", v: product.perText }, { k: "Lead time", v: product.readyText },
          { k: "Status", v: modalRaw.status },
        );
        if (modalRaw.golive != null) atGlance.push({ k: "Go-live", v: `Round ${modalRaw.golive}` });
        if (product.adoption) atGlance.push({ k: "Adoption", v: product.adoption });
        atGlance.push(...deliveryRows);
        atGlance.push({ k: "Tier", v: `${tierLabel}${tierCostText ? ` · ${tierCostText}` : ""}` });
        if (addonSummaryText !== "None") atGlance.push({ k: "Add-ons", v: addonSummaryText });
        atGlance.push({ k: "Training program", v: trainingProgramSummary }, { k: "Rollout assets", v: rolloutAssetSummary });
      } else if (isTraining) {
        atGlance.push(
          { k: "Covers", v: product.name }, { k: "Need", v: product.cat }, { k: "Sourcing", v: product.type },
          { k: "Units served", v: unitsText }, { k: "Rollout", v: rolloutLabel },
          { k: "System cut-over", v: cutoverLabel }, { k: "System licences", v: licenceText },
          { k: "Status", v: modalRaw.status },
          { k: "Tier", v: tierLabel },
          { k: "Training program", v: trainingProgramSummary },
          { k: "Rollout assets", v: rolloutAssetSummary },
        );
        if (addonSummaryText !== "None") atGlance.push({ k: "Add-ons", v: addonSummaryText });
        if (wf) {
          atGlance.push({ k: "Workforce", v: `${wf.people} people` },
            { k: "System users", v: `${wf.system_users} users` }, { k: "Formal training", v: wf.trained_text });
        }
      } else if (isInfrastructure) {
        atGlance.push(
          { k: "Category", v: product.cat }, { k: "Sourcing", v: product.type }, { k: "Risk", v: risk },
          { k: "Current platform", v: platformLabel }, { k: "Units served", v: unitsText },
          { k: "Status", v: modalRaw.status }, ...deliveryRows,
          { k: "Tier", v: `${tierLabel}${tierCostText ? ` · ${tierCostText}` : ""}` },
        );
        atGlance.push({ k: "Add-ons", v: addonSummaryText }, { k: "Training program", v: trainingProgramSummary }, { k: "Rollout assets", v: rolloutAssetSummary });
        if (isOwned && modalRaw.golive != null) atGlance.push({ k: "Go-live", v: `Round ${modalRaw.golive}` });
        if (product.adoption) atGlance.push({ k: "Adoption", v: product.adoption });
      } else {
        atGlance.push(
          { k: "Need", v: product.cat }, { k: "Sourcing", v: product.type }, { k: "Risk", v: risk },
          { k: "Catalog fit", v: product.fitText || "—" }, { k: "Units served", v: unitsText },
          { k: "Status", v: modalRaw.status }, ...deliveryRows,
          { k: "Tier", v: `${tierLabel}${tierCostText ? ` · ${tierCostText}` : ""}` },
        );
        atGlance.push({ k: "Add-ons", v: addonSummaryText }, { k: "Training program", v: trainingProgramSummary }, { k: "Rollout assets", v: rolloutAssetSummary });
        if (isOwned && modalRaw.golive != null) atGlance.push({ k: "Go-live", v: `Round ${modalRaw.golive}` });
        if (product.adoption) atGlance.push({ k: "Adoption", v: product.adoption });
      }
    } else if (isExistingTraining) {
      metrics.push(
        { k: "People trained", v: pctText(editableTrain) },
        { k: "Training cost", v: modalEstimateTexts.trainingText },
        { k: "Training audience", v: existingTrainingInfo ? `${existingTrainingInfo.pool} users` : "—" },
        { k: "Status", v: modalRaw.status },
      );
      atGlance.push(
        { k: "System", v: modalRaw.title },
        { k: "Category", v: existingTrainingInfo ? existingTrainingInfo.cat : modalRaw.meta },
        { k: "Asset class", v: existingTrainingInfo ? existingTrainingInfo.assetClassLabel : "—" },
        { k: "Target", v: existingTrainingInfo && existingTrainingInfo.targetKind === "asset"
            ? "Existing system · inherited at Round 0" : "Existing system · owned in an earlier round" },
        { k: "People trained", v: pctText(editableTrain) },
        { k: "Training cost", v: modalEstimateTexts.trainingText },
        { k: "Training program", v: trainingProgramSummary },
        { k: "Status", v: modalRaw.status },
      );
      if (wf) {
        atGlance.push({ k: "Workforce", v: `${wf.people} people` },
          { k: "System users", v: `${wf.system_users} users` }, { k: "Formal training", v: wf.trained_text });
      }
    }
    const note = inheritedPlan
      ? (isInherited
        ? "This record was inherited at Round 0 and stays in service. Complete the form below to plan its replacement or addition for the next round; the decision saves on this round's sheet and takes effect when the round closes."
        : "This system was ordered in an earlier round and stays in service. Complete the form below to plan a replacement or addition for the next round; the decision saves on this round's sheet and takes effect when the round closes.")
      : isInherited
        ? "This item is inherited, so it is not edited directly. Use \"Plan a replacement\" to add a new system for the next round."
        : editable
          ? (isExistingTraining
            ? `Saving records a training-only plan for this existing system for ${roundText}. Rollout, cut-over and licences are unchanged.`
            : isTraining
            ? `Saving updates this training program's coverage and program design for ${roundText}. Rollout approach, cut-over and licences stay as set on the Rollout screen.`
            : isRollout
              ? `Saving records this rollout plan for ${roundText}. Training coverage stays as set on the Training screen.`
              : `Saving records these choices on ${roundText}'s decision sheet. Rollout, cut-over, training and licences are managed on the Rollout and Training screens.`)
          : `This system was ordered in an earlier round, so its record is read-only. Use "Plan a replacement" to add a new system for the next round.`;
    planModal = {
      ...modalRaw,
      supportsInvoices: isApplications && !!live?.invoices?.periods.some(p =>
        Object.values(p.sources).includes(modalRaw.optionKey)),
      editable,
      canRemove: editable,
      canReplace: !editable && !!modalRaw.canReplace && !inheritedPlan,
      isInherited, isApplications, isInfrastructure, isRollout, isTraining, isOwned,
      inheritedPlan, inheritedPlanApplications, inheritedPlanInfrastructure, inheritedPlanTraining, inheritedPlanRollout,
      inheritedPlanAddons,
      inheritedPlanShowDelivery: inheritedPlan && (kind === "training" || kind === "rollout"),
      inheritedPlanShowRolloutFields: inheritedPlan && kind === "rollout",
      inheritedPlanShowTrainingFields: inheritedPlan && kind === "training",
      deliveryManagedNote: isExistingTraining ? ""
        : (kind === "applications" || kind === "infrastructure"
          ? "Rollout, cut-over, training and licences are managed on the Rollout and Training screens. They use the current plan values until changed there."
          : ""),
      costPolicyNote: isExistingTraining ? ""
        : (product
          ? `Capital cost ${product.capexText} is paid in equal parts over ${roundsText(product.lead)}, starting this round. Operating cost per round starts at go-live${product.goliveRound ? ` (round ${product.goliveRound})` : ""} and is charged every round while the system remains live.`
          : "Capital cost is paid in equal parts over the lead time, starting this round. Operating cost per round starts at go-live and is charged every round while the system remains live."),
      isExistingTraining,
      showTrainingRolloutContext: isTraining && !isExistingTraining,
      trainingCoverageLine: licensedTraining && editableRollout === "none" ? "Announcement only. No training is delivered or charged." : `${pctText(editableTrain)} trained — set on the Training screen.`,
      trainingHoursMin: Number(trainingDef.hours_min != null ? trainingDef.hours_min : 2),
      trainingHoursMax: Number(trainingDef.hours_max != null ? trainingDef.hours_max : 40),
      trainingPracticeMin: Number(trainingDef.practice_min != null ? trainingDef.practice_min : 0),
      trainingPracticeMax: Number(trainingDef.practice_max != null ? trainingDef.practice_max : 100),
      trainingCoachMin: Number(trainingDef.coach_min != null ? trainingDef.coach_min : 0),
      trainingCoachMax: Number(trainingDef.coach_max != null ? trainingDef.coach_max : 100),
      planOption, planOptions: replacementList.map((row) => ({ v: row.id, label: `${row.name} · ${row.cat} · ${row.capexText}` })),
      saveReplacementLabel: saving ? "Saving…" : "Save plan for this round",
      saveReplacementOpacity: saving ? ".5" : "1",
      hasProduct: !!product || isExistingTraining, hasCaps: caps.length > 0, hasUnits: units.length > 0,
      caps, units, metrics, atGlance, facts: modalRaw.facts || [],
      eyebrow: isInherited ? `${cfg.title} · inherited record`
        : isExistingTraining ? "Training program · existing system"
        : isApplications ? "Application decision"
        : isInfrastructure ? "Infrastructure decision"
        : isTraining ? "Training program" : "Rollout plan",
      title: isInherited ? modalRaw.title
        : isExistingTraining ? `${modalRaw.title} training`
        : isRollout ? `${product.name} rollout plan`
        : isTraining ? `${product.name} training` : product.name,
      subtitle: isInherited ? modalRaw.meta
        : isExistingTraining ? `${existingTrainingInfo ? existingTrainingInfo.assetClassLabel : "Existing"} · Existing system${existingTrainingInfo && existingTrainingInfo.cat ? ` · ${existingTrainingInfo.cat}` : ""}`
        : `${product.assetClassLabel ? `${product.assetClassLabel} · ` : ""}${product.cat} · ${product.type}${risk ? ` · ${risk}` : ""}`,
      roleTags: product ? (product.roleTags || []) : (modalRaw.roleTags || []),
      roleText: product ? (product.roleTags || []).join(" · ") : (modalRaw.roleText || ""),
      roleTooltip: product ? (product.roleTooltip || "") : (modalRaw.roleTooltip || ""),
      accent: tone[0], tint: tone[1],
      glyphSrc: modalRaw.glyphSrc || (product ? glyphSrcFor(product) : (existingTrainingInfo ? glyphSrcFor({ id: existingTrainingInfo.target, name: existingTrainingInfo.name, cat: existingTrainingInfo.cat, assetClass: existingTrainingInfo.assetClass }) : "")),
      code: product ? (product.mono || "SYS") : (modalRaw.code || "REC"),
      productName: product ? product.name : modalRaw.title,
      what: product ? (product.what || "") : "",
      planRows: deliveryRows,
      cat: product ? product.cat : (existingTrainingInfo ? existingTrainingInfo.cat : ""),
      kindLabel: product ? product.type : "Existing system",
      risk,
      fitText: product ? (product.fitText || "—") : "",
      capexText: product ? product.capexText : "",
      perText: product ? product.perText : "",
      readyText: product ? product.readyText : "",
      slipText: product ? (product.slip || "") : "",
      adoptionText: product ? (product.adoption || "") : "",
      rolloutLabel, cutoverLabel, trainText, licenceText,
      rolloutHelp: isExistingTraining
        ? (trainingDef.existing_per_user_text || rateLine(existingTrainingRate))
        : (rolloutRow ? rolloutRow.training_text : ""),
      cutoverHelp: cutoverRow ? cutoverRow.capital_text : "",
      platformLabel, platformNote,
      workforcePeople: wf ? String(wf.people) : "—",
      workforceUsers: wf ? String(wf.system_users) : "—",
      workforceTrained: wf ? wf.trained_text : "—",
      workforceNote: wf ? wf.note : "",
      rollout: editableRollout, cutover: editableCutover,
      train: String(editableTrain), licences: String(editableLicences),
      tier: editableTier, addons: editableAddons,
      addonRows, addonSummaryText,
      addonTotalsText: modalEstimateTexts.addonsText,
      componentCostText: modalEstimateTexts.componentText,
      planCostText: modalEstimateTexts.planText,
      trainingCostText: modalEstimateTexts.trainingText,
      assetsCostText: modalEstimateTexts.assetsText,
      addonCapexText: modalCostBreakdown.addonCapex,
      addonOpexText: modalCostBreakdown.addonOpex,
      componentCapexText: modalCostBreakdown.componentCapex,
      componentOpexText: modalCostBreakdown.componentOpex,
      planCapitalText: modalCostBreakdown.planCapital,
      planOpexText: modalCostBreakdown.planOpex,
      estimateUpfrontText, estimatePerRoundText,
      training_format: editableTrainingFormat, training_provider: editableTrainingProvider,
      training_hours: String(editableTrainingHours), training_practice: String(editableTrainingPractice),
      training_coach: String(editableTrainingCoach),
      hoursBandLabel: editableHoursBand.label, hoursBandDescription: editableHoursBand.description,
      practiceBandLabel: editablePracticeBand.label, practiceBandDescription: editablePracticeBand.description,
      coachBandLabel: editableCoachBand.label, coachBandDescription: editableCoachBand.description,
      tierLabel, tierCostText, trainingProgramSummary, rolloutAssetRows, rolloutAssetCostText,
      setPlanOption: (event) => updateModal({ planOption: event.target.value }),
      setTier: (event) => updateModal({ tier: event.target.value }),
      setTrainingFormat: (event) => updateModal({ training_format: event.target.value }),
      setTrainingProvider: (event) => updateModal({ training_provider: event.target.value }),
      setTrainingHours: (event) => updateModal({ training_hours: String(intInRange(event.target.value, 2, 40)) }),
      setTrainingPractice: (event) => updateModal({ training_practice: String(intInRange(event.target.value, 0, 100)) }),
      setTrainingCoach: (event) => updateModal({ training_coach: String(intInRange(event.target.value, 0, 100)) }),
      note, message: liveError,
      saveLabel: saving ? "Saving…" : "Save changes",
      saveOpacity: saving ? ".5" : "1",
      removeLabel: "Remove from plan",
      setRollout: (event) => updateModal({ rollout: event.target.value }),
      setCutover: (event) => updateModal({ cutover: event.target.value }),
      setTrain: (event) => updateModal({ train: String(clampPct(event.target.value)) }),
      setLicences: (event) => updateModal({ licences: String(clampPct(event.target.value)) }),
      close: () => self.setState({ liveModal: null, liveError: "" }),
      replace: () => openWizard(),
      save: () => {
        if (!editable) return;
        if (isExistingTraining) {
          const row = {
            target: modalRaw.optionKey, train: clampPct(editableTrain) / 100,
            training_format: editableTrainingFormat, training_provider: editableTrainingProvider,
            training_hours: intInRange(editableTrainingHours, 2, 40),
            training_practice: intInRange(editableTrainingPractice, 0, 100),
            training_coach: intInRange(editableTrainingCoach, 0, 100),
          };
          persist(buys, "Changes saved for this round.",
            liveTraining.filter((item) => item.target !== row.target).concat([row]));
          return;
        }
        const rolloutFields = {};
        for (const asset of rolloutAssetOptions) {
          rolloutFields[`rollout_${asset.key}`] = intInRange(editableRolloutAssets[`rollout_${asset.key}`], 0, 100);
        }
        const updated = {
          ...defaults,
          option: modalRaw.optionKey, rollout: editableRollout, cutover: editableCutover,
          train: clampPct(editableTrain) / 100, licences: clampPct(editableLicences) / 100,
          tier: editableTier, addons: editableAddons,
          training_format: editableTrainingFormat, training_provider: editableTrainingProvider,
          training_hours: intInRange(editableTrainingHours, 2, 40),
          training_practice: intInRange(editableTrainingPractice, 0, 100),
          training_coach: intInRange(editableTrainingCoach, 0, 100),
          ...rolloutFields,
        };
        persist(buys.filter((row) => row.option !== modalRaw.optionKey).concat([updated]), "Changes saved for this round.");
      },
      remove: () => {
        if (!editable) return;
        if (isExistingTraining) {
          persist(buys, "Removed from this round's plan.",
            liveTraining.filter((item) => item.target !== modalRaw.optionKey));
          return;
        }
        persist(buys.filter((row) => row.option !== modalRaw.optionKey), "Removed from this round's plan.");
      },
      saveReplacement: () => {
        if (!inheritedPlan || !planOption) return;
        const rolloutFields = {};
        for (const asset of rolloutAssetOptions) {
          rolloutFields[`rollout_${asset.key}`] = intInRange(editableRolloutAssets[`rollout_${asset.key}`], 0, 100);
        }
        const updated = {
          ...defaults,
          option: planOption, rollout: editableRollout, cutover: editableCutover,
          train: clampPct(editableTrain) / 100, licences: clampPct(editableLicences) / 100,
          tier: editableTier, addons: editableAddons,
          training_format: editableTrainingFormat, training_provider: editableTrainingProvider,
          training_hours: intInRange(editableTrainingHours, 2, 40),
          training_practice: intInRange(editableTrainingPractice, 0, 100),
          training_coach: intInRange(editableTrainingCoach, 0, 100),
          ...rolloutFields,
        };
        persist(buys.filter((row) => row.option !== planOption).concat([updated]), "Plan saved for this round.");
      },
    };
  }

  const stepLabels = kind === "applications"
    ? ["1 Select application", "2 Tier and add-ons", "3 Review and save"]
    : kind === "training"
      ? ["1 Select system", "2 Training coverage", "3 Review and save"]
      : kind === "rollout"
        ? ["1 Select application or IT infrastructure", "2 Rollout settings", "3 Review and save"]
        : ["1 Select capability", "2 Tier and add-ons", "3 Review and save"];
  const steps = stepLabels.map((label, index) => {
    const done = index < liveStep;
    const active = index === liveStep;
    return {
      label,
      bg: active ? "#0C66E4" : (done ? "#E9F2FF" : "#F1F2F4"),
      fg: active ? "#fff" : (done ? "#0055CC" : "#5E6B81"),
    };
  });
  const announcementOnly = licensedTraining && !draftExistingTarget && draft.rollout === "none";
  const selectedTrain = announcementOnly ? 0 : clampPct(draft.train);
  const selectedLicences = clampPct(draft.licences);
  const product = selectedProduct;
  const draftFormatLabel = (trainingFormats.find((row) => row.key === draftTrainingFormat) || {}).label || draftTrainingFormat;
  const draftProviderLabel = (trainingProviders.find((row) => row.key === draftTrainingProvider) || {}).label || draftTrainingProvider;
  const draftTrainingSummary = `${draftFormatLabel} · ${draftProviderLabel} · ${draftTrainingHours}h · ${draftTrainingPractice}% practice · ${draftTrainingCoach}% coaching`;
  const draftRolloutAssetSummary = rolloutAssetOptions.filter((row) => Number(draft[`rollout_${row.key}`] || 0) > 0)
    .map((row) => `${row.label.split(" (")[0]} ${pctText(draft[`rollout_${row.key}`])}`).join(", ") || "None";
  const review = (product || draftExistingTarget) ? [
    { k: kind === "training" ? "Covers system" : "System", v: product ? product.name : selectedTarget.name },
    { k: "Need", v: product ? product.cat : selectedTarget.cat },
    { k: "Asset class", v: product ? (product.assetClassLabel || "Application") : selectedTarget.assetClassLabel },
    ...(product ? [{ k: "Sourcing", v: product.type }, { k: "Units served", v: (product.units || []).join(", ") || "—" }]
      : [{ k: "Target", v: selectedTarget.targetKind === "asset" ? "Existing system · inherited at Round 0" : "Existing system · owned in an earlier round" },
         { k: "Units served", v: (selectedTarget.units || []).join(", ") || "—" }]),
    ...(kind === "applications" || kind === "infrastructure"
      ? [
          { k: "Tier", v: draftTierRow ? `${draftTierRow.label}${draftTierRow.cost_text ? ` · ${draftTierRow.cost_text}` : ""}` : draftTier },
          { k: "Add-ons", v: draftAddonSummary },
        ]
      : []),
    ...(product
      ? [{ k: "Capital and operating cost", v: draftEstimateTexts.componentText || `${product.capexText} capital · ${product.perText}` },
         { k: "Round plan", v: draftEstimateTexts.planText }]
      : [{ k: "Round plan", v: draftEstimateTexts.planText }]),
    ...(kind === "training" ? [{ k: "Training cost", v: draftEstimateTexts.trainingText }] : []),
    ...(kind === "rollout" ? [{ k: "Rollout assets", v: draftEstimateTexts.assetsText }] : []),
    ...(product ? [{ k: "Ready in", v: product.readyText }] : []),
    ...(kind === "applications" || kind === "infrastructure"
      ? [{ k: "Delivery settings", v: "Managed on Rollout and Training screens" }]
      : kind === "training" && draftExistingTarget
        ? [
            { k: "People trained", v: pctText(selectedTrain) },
            { k: "Training program", v: draftTrainingSummary },
            { k: "Delivery settings", v: "Existing system · rollout and cut-over do not apply" },
          ]
        : kind === "training"
          ? [
              { k: "People trained", v: pctText(selectedTrain) },
              { k: "Training program", v: draftTrainingSummary },
              { k: "Rollout approach", v: `${labelOf(rollouts, draft.rollout)} · set on Rollout screen` },
              { k: "System cut-over", v: labelOf(cutovers, draft.cutover) },
              { k: "System licences", v: pctText(selectedLicences) },
            ]
          : [
              { k: "Rollout approach", v: labelOf(rollouts, draft.rollout) },
              { k: "Cut-over", v: labelOf(cutovers, draft.cutover) },
              { k: "Training coverage", v: `${pctText(selectedTrain)} · set on Training screen` },
              { k: "Licences", v: pctText(selectedLicences) },
            ]),
    ...(kind === "rollout" ? [{ k: "Complementary assets", v: `${draftRolloutAssetSummary}${draftRolloutAssetCost ? ` · ${moneyText(draftRolloutAssetCost)}` : ""}` }] : []),
  ] : [];
  const wizardTone = product ? (TONES[Number(product.needId)] || NEUTRAL)
    : (selectedTarget && selectedTarget.assetClass === "application" ? TONES[7] : TONES[3]);
  const wizardSelection = product ? {
    name: product.name,
    purpose: catalogue ? product.what : "",
    glyphSrc: glyphSrcFor(product),
    code: product.mono || codeFor(product.id),
    color: wizardTone[0], tint: wizardTone[1],
    eyebrow: kind === "training" ? "Configuring training for"
      : kind === "rollout" ? "Configuring rollout for"
      : kind === "infrastructure" ? "Configuring infrastructure option"
      : "Configuring application",
    meta: `${product.assetClassLabel ? `${product.assetClassLabel} · ` : ""}${product.cat} · ${product.type}${product.fitText ? ` · ${product.fitText}` : ""}`,
    roleTags: product.roleTags || [], roleText: (product.roleTags || []).join(" · "), roleTooltip: product.roleTooltip || "",
    capexText: product.capexText,
    capexNote: product.capexNote || `capital cost, paid in equal parts over ${roundsText(product.lead)}`,
    perText: product.perText,
    readyText: `Ready in ${product.readyText}`,
  } : (draftExistingTarget ? {
    name: selectedTarget.name,
    glyphSrc: glyphSrcFor(selectedTarget.product || { id: selectedTarget.target, name: selectedTarget.name, cat: selectedTarget.cat, assetClass: selectedTarget.assetClass }),
    code: selectedTarget.mono,
    color: wizardTone[0], tint: wizardTone[1],
    eyebrow: "Configuring training for",
    meta: `${selectedTarget.assetClassLabel} · Existing system · ${selectedTarget.cat}`,
    capexText: "Existing system",
    capexNote: selectedTarget.targetKind === "asset" ? "inherited at Round 0" : "owned in an earlier round",
    perText: `Training ${trainingDef.existing_per_user_text || rateLine(existingTrainingRate)} per person`,
    readyText: "",
  } : null);
  const hasPlannedOrOwned = planItems.some((item) => item.kind === "planned" || item.kind === "owned");
  const listDesc = cfg.listDesc;
  const headingDesc = baseView === "landing" ? cfg.landingDesc
    : baseView === "list" ? listDesc
    : cfg.title;

  return {
    planVisible: visible,
    invoiceLabel: live?.invoices?.register?.sales ? "Orders and invoices" : "Invoice operations",
    hasInvoices: kind === "applications" && !!live?.invoices && !saving,
    showInvoices: () => self.props.openInvoices?.(self.props),
    planTitle: cfg.title, planTag: cfg.tag,
    planViewLabel: cfg.viewLabel, planAddLabel: cfg.addLabel,
    planViewDesc: cfg.viewDesc, planAddDesc: cfg.addDesc, planAddMeta: cfg.addMeta,
    planHeadingDesc: headingDesc,
    planShowBack: baseView !== "landing",
    planIsLanding: baseView === "landing",
    planIsList: baseView === "list",
    planIsWizard: liveView === "wizard",
    planItems, planHasItems: planItems.length > 0, planNoItems: planItems.length === 0,
    planCountLine: countLine,
    planShowFilters: showFilters,
    planFilters,
    planShowAdd: cfg.showAdd !== false,
    planRolloutNewOnly: false,
    planRolloutClassOptions: rolloutClasses,
    planRolloutType: rolloutType,
    planRolloutHasClass: rolloutType === "application" || rolloutType === "infrastructure",
    planRolloutNoClass: !rolloutType,
    planRolloutPickLabel: rolloutType === "application" ? "Select an application" : "Select IT infrastructure",
    planRolloutPickOptions: rolloutPickOptions,
    planRolloutPickEmpty: !!(rolloutType && rolloutPickOptions.length === 0),
    planRolloutPickEmptyText: rolloutType === "application"
      ? "No application is pending install this round. Buy one in Applications first."
      : "No IT infrastructure is pending install this round. Buy one in IT infrastructure first.",
    planRolloutPickNote: "Only applications and IT infrastructure planned for this round are listed. Saving sets the standard tier and default training; tier, add-ons and training remain editable on their own screens.",
    planEmptyText: cfg.emptyText,
    planMsg: liveMsg, planError: liveView === "wizard" ? liveError : "",
    planBack: back,
    planViewExisting: () => self.setState({ liveView: "list", liveError: "", liveMsg: "", liveFilter: "all" }),
    planAdd: openWizard,
    planSteps: steps,
    planWizardTitle: cfg.wizardTitle,
    planWizardSelection: wizardSelection,
    planWizardHasSelection: !!wizardSelection && (liveStep > 0 || kind === "rollout"),
    planWizardEyebrow: `${cfg.title} · new decision`,
    planWizardStepLine: `Step ${liveStep + 1} of 3`,
    planWizardClose: closeWizard,
    planWizardIntro: liveStep === 0
      ? (kind === "training"
        ? "Choose a system the team has purchased or has pending install to train."
        : kind === "rollout"
          ? "Choose whether you are planning an application or IT infrastructure rollout, then pick a system pending install from the dropdown."
          : catalogue ? "Choose an application or view details for costs and prerequisites."
          : `Choose the ${kind === "infrastructure" ? "shared enterprise option" : "department application"} to add for the next round.${uniqueNeedHint ? ` Available here: ${uniqueNeedHint}.` : ""}`)
      : liveStep === 1
        ? (kind === "training" && draftExistingTarget
          ? "Set training coverage and program design for this existing system. Rollout and cut-over do not apply; only training is charged this round."
          : kind === "training"
          ? "Set training coverage and the training-program design. Rollout approach, cut-over and licences are set on the Rollout screen."
          : kind === "rollout"
            ? "Choose the rollout approach, cut-over, licences and complementary rollout assets. Training coverage is set on the Training screen."
            : kind === "applications"
              ? "Set the application tier and add-on slider levels. Rollout, cut-over, training and licences are configured on their own screens."
              : "Set the infrastructure tier and add-on slider levels. Rollout, cut-over, training and licences are configured on their own screens.")
        : "Check the details. Saving records the decision for this round; it takes effect when the round closes.",
    planStepPick: liveView === "wizard" && liveStep === 0,
    planStepPickCards: liveView === "wizard" && liveStep === 0 && kind !== "rollout",
    planStepPickRollout: liveView === "wizard" && liveStep === 0 && kind === "rollout",
    planStepConfig: liveView === "wizard" && liveStep === 1,
    planStepReview: liveView === "wizard" && liveStep === 2,
    planOptions: optionChoices,
    appArea: area,
    appCount: optionChoices.length + (optionChoices.length === 1 ? " application" : " applications"),
    appAreas: [{ value: "all", label: "All applications" }, { value: "available", label: "Available now" },
      ...(st.appIds ? [{ value: "required", label: "Qualifying applications" }] : []),
      ...Object.entries(applicationAreas).map(([value, label]) => ({ value, label }))],
    setAppArea: event => self.setState({ appArea: event.target.value, liveError: "", liveDraft: { ...draft, optionKey: "" } }),
    planHasGated: !catalogue && planHasGated,
    planNoOptions: optionChoices.length === 0,
    planProgramsLine,
    planShowProgramsLine: !!planProgramsLine && baseView !== "landing",
    planNoOptionsText: catalogue && area !== "all" ? "No new applications match this filter. Check existing applications for purchases already planned or on order." : kind === "infrastructure"
      ? "No platform, data or AI option is available to add right now. Check Marketplace for options or wait until prerequisites go live."
      : "No new system is available to add right now. Already planned or live systems are in View Existing.",
    planStandardCards: kind === "training" || kind === "infrastructure",
    planWizardApplications: kind === "applications",
    planWizardInfrastructure: kind === "infrastructure",
    planWizardAddons: kind === "applications" || kind === "infrastructure",
    planWizardRollout: kind === "rollout",
    planWizardTraining: kind === "training",
    planTrainingHoursMin: Number(trainingDef.hours_min != null ? trainingDef.hours_min : 2),
    planTrainingHoursMax: Number(trainingDef.hours_max != null ? trainingDef.hours_max : 40),
    planTrainingPracticeMin: Number(trainingDef.practice_min != null ? trainingDef.practice_min : 0),
    planTrainingPracticeMax: Number(trainingDef.practice_max != null ? trainingDef.practice_max : 100),
    planTrainingCoachMin: Number(trainingDef.coach_min != null ? trainingDef.coach_min : 0),
    planTrainingCoachMax: Number(trainingDef.coach_max != null ? trainingDef.coach_max : 100),
    planDraft: {
      optionKey: draft.optionKey, rollout: draft.rollout, cutover: draft.cutover,
      train: String(draft.train), licences: String(draft.licences),
      tier: draftTier, addons: draftAddons,
      training_format: draftTrainingFormat, training_provider: draftTrainingProvider,
      training_hours: String(draftTrainingHours), training_practice: String(draftTrainingPractice),
      training_coach: String(draftTrainingCoach),
    },
    planTierOpts: tierOpts,
    planTrainingFormatOpts: trainingFormatOpts,
    planTrainingProviderOpts: trainingProviderOpts,
    planDraftAddonRows: draftAddonRows,
    planDraftAddonSummary: draftAddonSummary,
    planDraftAddonTotalsText: draftEstimateTexts.addonsText,
    planDraftComponentCostText: draftEstimateTexts.componentText,
    planDraftPlanCostText: draftEstimateTexts.planText,
    planDraftAddonCapexText: draftCostBreakdown.addonCapex,
    planDraftAddonOpexText: draftCostBreakdown.addonOpex,
    planDraftComponentCapexText: draftCostBreakdown.componentCapex,
    planDraftComponentOpexText: draftCostBreakdown.componentOpex,
    planDraftPlanCapitalText: draftCostBreakdown.planCapital,
    planDraftPlanOpexText: draftCostBreakdown.planOpex,
    planDraftTrainingCostText: draftEstimateTexts.trainingText,
    planDraftAssetsCostText: draftEstimateTexts.assetsText,
    planDraftHoursBandLabel: draftHoursBand.label, planDraftHoursBandDescription: draftHoursBand.description,
    planDraftPracticeBandLabel: draftPracticeBand.label, planDraftPracticeBandDescription: draftPracticeBand.description,
    planDraftCoachBandLabel: draftCoachBand.label, planDraftCoachBandDescription: draftCoachBand.description,
    planDraftRolloutAssetRows: draftRolloutAssetRows,
    planDraftRolloutAssetCostText: draftRolloutAssetCostText,
    planSetTier: (event) => setDraft({ tier: event.target.value }),
    planSetTrainingFormat: (event) => setDraft({ training_format: event.target.value }),
    planSetTrainingProvider: (event) => setDraft({ training_provider: event.target.value }),
    planSetTrainingHours: (event) => setDraft({ training_hours: String(intInRange(event.target.value, 2, 40)) }),
    planSetTrainingPractice: (event) => setDraft({ training_practice: String(intInRange(event.target.value, 0, 100)) }),
    planSetTrainingCoach: (event) => setDraft({ training_coach: String(intInRange(event.target.value, 0, 100)) }),
    planRolloutOpts: rolloutOpts, planCutoverOpts: cutoverOpts,
    planSetRollout: (event) => self.setState({ liveDraft: { ...draft, rollout: event.target.value }, liveError: "" }),
    planSetRolloutOption: setRolloutOption,
    planSetCutover: (event) => self.setState({ liveDraft: { ...draft, cutover: event.target.value }, liveError: "" }),
    planSetTrain: (event) => self.setState({ liveDraft: { ...draft, train: String(clampPct(event.target.value)) }, liveError: "" }),
    planSetLicences: (event) => self.setState({ liveDraft: { ...draft, licences: String(clampPct(event.target.value)) }, liveError: "" }),
    planWizardShowDelivery: kind === "training" || kind === "rollout",
    planWizardShowRollout: kind === "rollout",
    planWizardShowCutover: kind === "rollout",
    planWizardShowLicences: kind === "rollout",
    planWizardShowTrained: kind === "training",
    planWizardExistingTraining: kind === "training" && !!draftExistingTarget,
    planWizardShowTrainingRolloutLine: kind === "training" && !draftExistingTarget,
    planWizardTrainingCoverageLine: licensedTraining && draft.rollout === "none" ? "Announcement only. No training is delivered or charged." : `${pctText(selectedTrain)} trained — set on the Training screen.`,
    planWizardRolloutLine: `${labelOf(rollouts, draft.rollout)} — set on the Rollout screen`,
    planWizardDeliveryNote: kind === "applications" || kind === "infrastructure"
      ? "Rollout, cut-over, training and licences are managed on the Rollout and Training screens."
      : kind === "training" && draftExistingTarget
        ? "Existing system: rollout, cut-over and licences do not apply. Only training coverage and program design are saved."
        : kind === "training"
          ? "Rollout approach, cut-over and licences are set on the Rollout screen."
          : "Training coverage and program design are set on the Training screen.",
    planRolloutHelp: ((rollouts || []).find((row) => row.key === draft.rollout) || {}).training_text || "",
    planCutoverHelp: ((cutovers || []).find((row) => row.key === draft.cutover) || {}).capital_text || "",
    planWizardTrainingDefaults: kind === "training" && !draftExistingTarget
      ? `System plan defaults: cut-over ${labelOf(cutovers, draft.cutover)}, ${pctText(selectedLicences)} licences.`
      : "",
    planDraftSummary: (product || draftExistingTarget)
      ? (kind === "training" && draftExistingTarget
        ? `${selectedTarget.name} · ${selectedTarget.assetClassLabel} · existing system. Training ${pctText(selectedTrain)} of ${draftTrainingPool} system users · ${draftTrainingSummary}. Cost ${moneyText(draftTrainingCost)} at ${trainingDef.existing_per_user_text || rateLine(existingTrainingRate)} per person.`
        : kind === "training"
        ? `${product.name} · ${product.assetClassLabel || "Application"} · new system this round · training ${pctText(selectedTrain)} of ${licensedTraining ? "licensed users" : "the unit's people"} · ${draftTrainingSummary}. ${planTrainingDefaultsFor(cutovers, draft.cutover, selectedLicences)}`
        : kind === "rollout"
          ? `${product.name} · ${product.assetClassLabel || "Application"} · rollout ${labelOf(rollouts, draft.rollout)} (${planRolloutHelpFor(rollouts, draft.rollout)}) · cut-over ${labelOf(cutovers, draft.cutover)} · ${pctText(selectedLicences)} licences.`
          : `${product.name} · ${product.assetClassLabel || "Application"} · ${product.cat} · tier ${draftTierRow ? draftTierRow.label : draftTier} · add-ons ${draftAddonSummary}.`)
      : "Choose a system in step 1 to see its configuration and cost summary.",
    planCostNote: kind === "rollout"
      ? "Rollout assets are charged this round. Training coverage and program design are set on the Training screen."
      : kind === "applications" || kind === "infrastructure"
        ? "Capital costs are paid in equal parts over each system's lead time, starting this round. Operating costs per round start at go-live and are charged every round while the system remains live."
        : kind === "training"
          ? "Training costs are charged this round. System capital costs are paid over their lead time; system operating costs start at go-live."
          : "",
    planWizardCostNote: announcementOnly
      ? "Announcement only. No training is delivered or charged. Choose basic or role-based training in Rollout."
      : kind === "rollout"
      ? "Rollout assets are charged this round; training coverage and program design are set on the Training screen."
      : kind === "applications" || kind === "infrastructure"
        ? (product
          ? `Capital cost ${product.capexText} is paid in equal parts over ${roundsText(product.lead)}, starting this round. Operating cost per round starts at go-live${product.goliveRound ? ` (round ${product.goliveRound})` : ""} and is charged every round while the system remains live.`
          : "Capital cost is paid in equal parts over the lead time, starting this round. Operating cost per round starts at go-live and is charged every round while the system remains live.")
      : kind === "training" && !draftExistingTarget
        ? "Training cost is charged this round; system capital and operating costs follow the system plan."
        : kind === "training"
          ? "Training cost is charged this round for this existing system; no system capital or operating cost is added."
          : "",
    planReview: review,
    planStepBack: liveView === "wizard" && liveStep > 0,
    planStepNext: liveView === "wizard" && liveStep < 2,
    planStepSave: liveView === "wizard" && liveStep === 2,
    planWizardPrev: () => self.setState({ liveStep: Math.max(0, liveStep - 1), liveError: "" }),
    planWizardNext: wizardNext,
    planWizardSave: wizardSave,
    planNextLabel: liveStep === 0
      ? (draft.optionKey
        ? (kind === "training" ? "Next: training coverage"
          : kind === "rollout" ? "Next: rollout settings"
            : "Next: configure add-ons")
        : "Choose a system")
      : "Next: review",
    planNextOpacity: liveStep === 0 && !draft.optionKey ? ".55" : "1",
    planSaveLabel: saving ? "Saving…" : (kind === "rollout" ? "Save rollout plan" : "Save for this round"),
    planSaveOpacity: saving ? ".5" : "1",
    planModalOpen: !!planModal,
    planModal,
    planHasPlannedOrOwned: hasPlannedOrOwned,
  };
}
