/* eslint-disable react/prop-types */
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient, clearAccessToken } from "../api/client.js";
import { errorMessage } from "../api/errors.js";
import { mountDesignScreen } from "./dcRuntime.js";
import DesignShell, { DesignSidebar, DESIGN_VIEW_PATHS } from "../components/DesignShell.jsx";
import CompetitionCockpit from "../components/CompetitionCockpit.jsx";
import { commandsFrom, mapLive } from "./marketLive.js";
import { glyphSrcFor } from "../visuals/deviceGlyphSvg.js";

const InvoiceOperations = lazy(() => import("./InvoiceOperations.jsx"));
const InfrastructureStudio = lazy(() => import("../studio/InfrastructureStudio.jsx"));

function programsWithGlyphs(programs) {
  if (!programs) return programs;
  return {
    ...programs,
    items: (programs.items || []).map((item) => ({
      ...item,
      glyphSrc: glyphSrcFor({
        key: item.key,
        id: item.code,
        name: item.name,
        category: "IT Powerhouse",
        type: item.complement_label,
        table_item: item.table_item,
        tagline: item.what,
      }),
    })),
  };
}

function labWithGlyphs(lab) {
  if (!lab) return lab;
  const modules = Array.isArray(lab.modules) ? lab.modules : Object.values(lab.modules || {});
  return {
    ...lab,
    modules: modules.map((module) => ({
      ...module,
      glyphSrc: glyphSrcFor({
        key: module.key,
        id: module.code,
        name: module.name,
        category: "IT Lab",
        tagline: module.tagline,
      }),
    })),
  };
}

const loaders = {
  dashboard: () => import("./screens/Dashboard.dc.html?raw"),
  inbox: () => import("./screens/Inbox.dc.html?raw"),
  research: () => import("./screens/Research.dc.html?raw"),
  strategy: () => import("./screens/Strategy.dc.html?raw"),
  infrastructure: () => import("./screens/Platform.dc.html?raw"),
  lab: () => import("./screens/Lab.dc.html?raw"),
  applications: () => import("./screens/Applications.dc.html?raw"),
  training: () => import("./screens/Training.dc.html?raw"),
  rollout: () => import("./screens/Rollout.dc.html?raw"),
  powerhouse: () => import("./screens/Powerhouse.dc.html?raw"),
  market: () => import("./screens/Market.dc.html?raw"),
  data: () => import("./screens/Data.dc.html?raw"),
};

const SCREEN_LABELS = {
  dashboard: "Dashboard",
  inbox: "Ethics & challenges",
  research: "Business Units",
  strategy: "Strategy",
  infrastructure: "IT infrastructure",
  lab: "IT Lab",
  applications: "Applications",
  training: "Training",
  rollout: "Rollout & Adoption",
  powerhouse: "IT Powerhouse",
  market: "Marketplace",
  data: "Data quality & governance",
};

let screensPrefetched = false;

// Navigation between design screens loads a screen chunk on demand. Prefetch the other
// screen chunks once the browser is idle so clicks feel immediate; if a click still arrives
// first, the screen itself shows a loading state while the chunk and API load in parallel.
function prefetchScreenChunks() {
  if (screensPrefetched) return;
  screensPrefetched = true;
  const schedule = typeof window.requestIdleCallback === "function"
    ? (fn) => window.requestIdleCallback(fn, { timeout: 2000 })
    : (fn) => window.setTimeout(fn, 1200);
  schedule(() => {
    for (const load of Object.values(loaders)) {
      try {
        load().catch(() => {});
      } catch {
        /* a missing preview chunk must never break navigation */
      }
    }
  });
}

function budgetRemainingText(budget) {
  return budget?.after_decisions_text || budget?.available_text || "";
}

function liveFacts(context) {
  const instance = context?.instance;
  const dashboard = context?.dashboard;
  const team = dashboard?.teams?.find((item) => item.id === dashboard.selected_team_id) || dashboard?.teams?.[0];
  const round = instance ? Math.max(instance.current_round || 1, 1) : null;
  const total = instance?.total_rounds || null;
  const strategy = team?.strategy_label || "";
  return {
    caseLabel: context?.transformation?.baseline?.industry || "",
    team: team?.name ? (strategy ? `${team.name} · ${strategy}` : team.name) : "",
    budget: budgetRemainingText(context?.transformation?.budget),
    lock: context?.schedule?.decisions_locked ? "Locked" : "Open",
    round: round && total ? `Round ${round} of ${total}` : "",
    roundNumber: round || 1,
  };
}

function strategyLive(context) {
  const dashboard = context?.dashboard;
  const team = dashboard?.teams?.find((item) => item.id === dashboard.selected_team_id) || dashboard?.teams?.[0];
  return { name: team?.strategy_label || "" };
}

function showProblem(host, message) {
  const shadow = host.shadowRoot || host.attachShadow({ mode: "open" });
  shadow.replaceChildren();
  const note = document.createElement("p");
  note.setAttribute("role", "alert");
  note.textContent = message;
  shadow.append(note);
}

function researchLive(briefs, walks, progress) {
  const procs = {};
  for (const item of walks?.processes || []) {
    if (item?.id && item.walk) procs[item.id] = item.walk;
  }
  return {
    lede: briefs?.lede || "",
    source: briefs?.source || "",
    units: briefs?.units || [],
    procs,
    progress: progress?.items || {},
  };
}

function saveResearchProgress(instanceId, proc, state) {
  const item = `walk.${String(proc).toLowerCase()}`;
  return apiClient
    .put(`/instances/${instanceId}/learning/${item}`, { state })
    .then(() => ({ ok: true }))
    .catch((error) => ({ error: errorMessage(error, "This walk could not be saved.") }));
}

function demosLive(catalog, progress) {
  return {
    demos: catalog?.demos || [],
    progress: progress?.items || {},
  };
}

function saveDemoProgress(instanceId, id, state) {
  const item = `demo.${String(id).toLowerCase()}`;
  return apiClient
    .put(`/instances/${instanceId}/learning/${item}`, { state })
    .then(() => ({ ok: true }))
    .catch((error) => ({ error: errorMessage(error, "This demo could not be saved.") }));
}

function lessonLive(catalog, progress) {
  const lesson = (catalog?.lessons || [])[0] || null;
  return {
    lesson,
    progress: progress?.items || {},
  };
}

function saveLessonProgress(instanceId, id, state) {
  const item = `lesson.${String(id).toLowerCase()}`;
  return apiClient
    .put(`/instances/${instanceId}/learning/${item}`, { state })
    .then(() => ({ ok: true }))
    .catch((error) => ({ error: errorMessage(error, "This lesson could not be saved.") }));
}

function numberFrom(text) {
  const match = String(text ?? "").replace(/,/g, "").match(/-?\d+(?:\.\d+)?/);
  return match ? Number(match[0]) : null;
}


function dashboardLive(view) {
  const history = Array.isArray(view?.history) ? view.history : [];
  const latest = history.length ? history[history.length - 1] : null;
  const revenue = (latest?.market || []).find((item) => item?.name === "Revenue");
  const baseline = view?.baseline || null;
  const industry = view?.industry || null;
  const companies = [
    ...(industry?.companies || []).map((row) => ({
      ...row,
      kind: row.is_you ? "You" : "Rival",
      rank_text: row.rank ? String(row.rank) : "—",
      firm_score_text: row.firm_score_text || "—",
      revenue_text: row.revenue_text || "—",
    })),
    ...(industry?.incumbents || []).map((row) => ({
      name: row.name,
      is_you: false,
      strategy: "Non-player leader",
      kind: "Incumbent",
      rank_text: "—",
      share_text: row.share_text,
      revenue_text: "—",
      firm_score_text: "—",
      status: row.status,
      share: row.share,
    })),
  ];
  const keyKpiKeys = ["revenue", "op_margin", "K3_cost_kwh", "K11_yield", "K8_on_time", "K15_ap_match", "K16_close_days", "K18_uptime"];
  const kpis = baseline?.kpis || [];
  const trend = history.map((row) => {
    const rev = (row.market || []).find((item) => item?.name === "Revenue");
    return { round: row.round, firm: numberFrom(row.firm_score), revenue: numberFrom(rev?.text) };
  });
  const latestValues = {};
  for (const row of [...(latest?.market || []), ...(latest?.measures || [])]) {
    if (row?.name) latestValues[row.name] = row.text;
  }
  return {
    closed: Boolean(latest),
    competitiveAdvantage: view?.objectives?.competitive_advantage || null,
    latestAudit: latest?.audit_report || null,
    bullwhip: latest?.bullwhip || view?.supply_chain?.bullwhip || null,
    crm: latest?.crm || view?.supply_chain?.crm || null,
    challenges: view?.challenges || null,
    round: latest?.round ?? null,
    currentRound: view?.round ?? null,
    firmScore: latest?.firm_score || "",
    revenue: revenue?.text || "",
    perspectives: latest?.perspectives || [],
    baseline,
    baselineKpis: keyKpiKeys.map((key) => kpis.find((row) => row.key === key)).filter(Boolean),
    companies,
    trend,
    latestValues,
  };
}

function labelOf(rows, key) {
  return (rows || []).find((row) => row.key === key)?.label || "";
}

function percentText(shareValue, suffix) {
  if (shareValue === "" || shareValue == null) return "—";
  const n = Number(shareValue);
  if (!Number.isFinite(n)) return "—";
  return `${Math.round(n * 1000) / 10}% ${suffix}`;
}

function rolloutLive(view) {
  const live = mapLive(view);
  const baseline = view?.baseline || null;
  const inherited = (baseline?.assets || []).map((asset) => ({
    name: asset.name,
    category: asset.category,
    vendor: asset.vendor,
    used_for: asset.used_for,
    implemented: asset.implemented,
    rating: asset.rating,
  }));
  return {
    ...live,
    baseline,
    inherited,
    orders: (live.buys || []).map((buy) => ({
      name: live.products.find((row) => row.id === buy.option)?.name || "—",
      rollout: labelOf(live.rollouts, buy.rollout) || "—",
      cutover: labelOf(live.cutovers, buy.cutover) || "—",
      trained: percentText(buy.train, "trained"),
      licensed: percentText(buy.licences, "licensed"),
    })),
  };
}

const migrationOps = ["model_ap_transfer", "model_ap_parallel", "model_ap_lifecycle"];

async function saveMarket(instanceId, props, facts, plan) {
  try {
    const commands = commandsFrom(plan);
    commands.push(...(props.live?.decisions || []).filter(c => ["model_ap_policy", ...migrationOps, "model_ap_route", "model_ap_staff", "model_stock_count", "model_collections", "model_guide_access", "model_challenge_response", "model_strategy"].includes(c.op)));
    const selectedObjectives = props.live?.objectives?.selected || [];
    if (selectedObjectives.length) {
      const withoutOld = commands.filter((command) => command.op !== "model_objectives");
      withoutOld.push({ key: "objectives_current", op: "model_objectives", objectives: selectedObjectives });
      commands.length = 0;
      commands.push(...withoutOld);
    }
    const selectedGovernance = props.live?.governance?.selected;
    if (selectedGovernance && typeof selectedGovernance === "object" && Object.keys(selectedGovernance).length) {
      const withoutOld = commands.filter((command) => command.op !== "model_governance");
      withoutOld.push({ key: "governance_current", op: "model_governance", ...selectedGovernance });
      commands.length = 0;
      commands.push(...withoutOld);
    }
    const selectedSupply = props.live?.supplyChain?.policy?.selected;
    if (selectedSupply) {
      const withoutOld = commands.filter((command) => command.op !== "model_supply_chain");
      withoutOld.push({ key: "supply_chain_current", op: "model_supply_chain", signal_sharing: selectedSupply });
      commands.length = 0;
      commands.push(...withoutOld);
    }
    const inboxCommands = (props.live?.decisions || []).filter((command) => command && command.op === "model_request_response");
    if (inboxCommands.length) {
      const withoutOld = commands.filter((command) => command.op !== "model_request_response");
      commands.length = 0;
      commands.push(...withoutOld, ...inboxCommands);
    }
    const programCommands = (props.live?.decisions || []).filter((command) => command && command.op === "model_program");
    if (programCommands.length) {
      const withoutOld = commands.filter((command) => command.op !== "model_program");
      commands.length = 0;
      commands.push(...withoutOld, ...programCommands);
    }
    const labCommands = (props.live?.decisions || []).filter((command) => command && command.op === "model_lab");
    if (labCommands.length) {
      const withoutOld = commands.filter((command) => command.op !== "model_lab");
      commands.length = 0;
      commands.push(...withoutOld, ...labCommands);
    }
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: props.live.revision,
      commands,
    });
    const next = {
      ...props.live,
      ...mapLive(response.data),
      ...(props.live?.map && response.data?.map ? {
        map: response.data.map,
        systemTypes: response.data.system_types || response.data.map?.diagnostics?.system_types || props.live.systemTypes,
      } : {}),
    };
    props.live = next;
    if (budgetRemainingText(next.budget)) facts.budget = budgetRemainingText(next.budget);
    return next;
  } catch (error) {
    return { error: errorMessage(error, "These decisions could not be saved.") };
  }
}

async function saveObjectives(instanceId, props, facts, selected, revision) {
  try {
    const base = (props.live?.decisions || []).filter((command) => command && command.op !== "model_objectives");
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: revision != null ? revision : props.live.revision,
      commands: [...base, { key: "objectives_current", op: "model_objectives", objectives: selected }],
    });
    const view = response.data;
    props.live = {
      ...props.live,
      revision: view.revision,
      objectives: view.objectives || null,
      budget: view.budget || props.live.budget,
      decisions: view.decisions || [],
    };
    if (budgetRemainingText(view.budget)) facts.budget = budgetRemainingText(view.budget);
    return { ok: true, data: view };
  } catch (error) {
    return { error: errorMessage(error, "The IS objectives could not be saved.") };
  }
}

async function saveGovernance(instanceId, props, facts, selected, revision) {
  try {
    const base = (props.live?.decisions || []).filter((command) => command && command.op !== "model_governance");
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: revision != null ? revision : props.live.revision,
      commands: [...base, { key: "governance_current", op: "model_governance", ...selected }],
    });
    const view = response.data;
    props.live = {
      ...props.live,
      revision: view.revision,
      governance: view.governance || null,
      budget: view.budget || props.live.budget,
      decisions: view.decisions || [],
    };
    if (budgetRemainingText(view.budget)) facts.budget = budgetRemainingText(view.budget);
    return { ok: true, data: view };
  } catch (error) {
    return { error: errorMessage(error, "The governance policy could not be saved.") };
  }
}

async function saveSupplyChain(instanceId, props, facts, selectedKey, revision) {
  try {
    const base = (props.live?.decisions || []).filter((command) => command && command.op !== "model_supply_chain");
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: revision != null ? revision : props.live.revision,
      commands: [...base, { key: "supply_chain_current", op: "model_supply_chain", signal_sharing: selectedKey }],
    });
    const view = response.data;
    props.live = {
      ...props.live,
      revision: view.revision,
      supplyChain: mapLive(view).supplyChain,
      budget: view.budget || props.live.budget,
      decisions: view.decisions || [],
    };
    if (budgetRemainingText(view.budget)) facts.budget = budgetRemainingText(view.budget);
    return { ok: true, data: view };
  } catch (error) {
    return { error: errorMessage(error, "The supply-chain choice could not be saved.") };
  }
}

async function saveInboxResponse(instanceId, props, facts, requestKey, choice, note, revision) {
  try {
    const base = (props.live?.decisions || []).filter(
      (command) => !(command && command.op === "model_request_response" && command.request === requestKey),
    );
    const command = { key: `request_${requestKey}`.slice(0, 48), op: "model_request_response", request: requestKey, choice };
    if (note && String(note).trim()) command.note = String(note).trim().slice(0, 400);
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: revision != null ? revision : props.live.revision,
      commands: [...base, command],
    });
    const view = response.data;
    props.live = {
      ...props.live,
      ...mapLive(view),
      inbox: view.inbox || props.live.inbox,
    };
    if (budgetRemainingText(view.budget)) facts.budget = budgetRemainingText(view.budget);
    return { ok: true, data: view };
  } catch (error) {
    return { error: errorMessage(error, "The response could not be saved.") };
  }
}

async function saveChallengeResponse(instanceId, props, facts, challengeId, choice, note, revision) {
  try {
    const base = (props.live?.decisions || []).filter(
      (command) => !(command && command.op === "model_challenge_response" && command.challenge === challengeId),
    );
    const challenge = { key: `challenge_${challengeId}`.slice(0, 48), op: "model_challenge_response", challenge: challengeId, choice };
    if (note && String(note).trim()) {
      const limit = props.live?.challenges?.note_max || 400;
      challenge.note = String(note).trim().slice(0, limit);
    }
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: revision != null ? revision : props.live.revision,
      commands: [...base, challenge],
    });
    const view = response.data;
    props.live = {
      ...props.live,
      ...mapLive(view),
      inbox: view.inbox || props.live.inbox,
      challenges: view.challenges || props.live.challenges,
    };
    if (budgetRemainingText(view.budget)) facts.budget = budgetRemainingText(view.budget);
    return { ok: true, data: view };
  } catch (error) {
    return { error: errorMessage(error, "The challenge response could not be saved.") };
  }
}

async function askInboxPersona(instanceId, personaKey) {
  try {
    const response = await apiClient.get(`/instances/${instanceId}/transformation/persona/${personaKey}`);
    return { ok: true, data: response.data };
  } catch (error) {
    return { error: errorMessage(error, "The persona reply could not be loaded.") };
  }
}

async function savePrograms(instanceId, props, facts, programCommands, revision) {
  try {
    const base = (props.live?.decisions || []).filter((command) => command && command.op !== "model_program");
    const normalized = (programCommands || []).map((command) => {
      const row = { key: String(command.key || `program_${command.program}`).slice(0, 48), op: "model_program", program: command.program };
      if (command.target) row.target = command.target;
      return row;
    });
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: revision != null ? revision : props.live.revision,
      commands: [...base, ...normalized],
    });
    const view = response.data;
    props.live = {
      ...props.live,
      ...mapLive(view),
      programs: programsWithGlyphs(view.programs || props.live.programs),
    };
    if (budgetRemainingText(view.budget)) facts.budget = budgetRemainingText(view.budget);
    return { ok: true, data: view };
  } catch (error) {
    return { error: errorMessage(error, "The program plan could not be saved.") };
  }
}

async function saveLab(instanceId, props, facts, labCommands, revision) {
  try {
    const base = (props.live?.decisions || []).filter((command) => command && command.op !== "model_lab");
    const normalized = (labCommands || []).map((command) => {
      const row = {
        key: String(command.key || `lab_${command.module}_${command.action}`).slice(0, 48),
        op: "model_lab", module: command.module, action: command.action,
      };
      if (command.lab_config && typeof command.lab_config === "object") row.lab_config = command.lab_config;
      return row;
    });
    const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
      expected_revision: revision != null ? revision : props.live.revision,
      commands: [...base, ...normalized],
    });
    const view = response.data;
    props.live = {
      ...props.live,
      ...mapLive(view),
      lab: labWithGlyphs(view.lab || props.live.lab),
    };
    if (budgetRemainingText(view.budget)) facts.budget = budgetRemainingText(view.budget);
    return { ok: true, data: view };
  } catch (error) {
    return { error: errorMessage(error, "The IT Lab action could not be saved.") };
  }
}

async function saveStrategy(instanceId, key, revision) {
  try {
    await apiClient.patch(`/instances/${instanceId}/controls/strategy`, {
      version: 1,
      expected_revision: revision,
      commands: [{ key: "strategy_declaration", op: "declare_strategy", strategy: key }],
    });
    return { ok: true };
  } catch (error) {
    return { error: errorMessage(error, "The strategy could not be saved.") };
  }
}

export default function DesignScreen({ view, context }) {
  const hostRef = useRef(null);
  const navigate = useNavigate();
  const facts = liveFacts(context);
  const strategyName = strategyLive(context).name;
  const instanceId = context?.instance?.instance_id;
  const [loading, setLoading] = useState(true);
  const selectedTeam = context?.dashboard?.selected_team_id;
  const [invoiceScreen, setInvoiceScreen] = useState(null);
  const [infraState, setInfraState] = useState(null);
  const infraRef = useRef(null);
  infraRef.current = infraState?.live || null;

  async function handleInfraSave(plan) {
    const current = infraRef.current;
    if (!current) return { error: "IT infrastructure could not be saved." };
    const holder = { live: current };
    const result = await saveMarket(instanceId, holder, facts, plan);
    if (!result || result.error) return result;
    setInfraState({ live: result });
    return result;
  }

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return undefined;
    let cancel = false;
    let unmount = () => {};
    const loader = loaders[view] || loaders.dashboard;
    setInvoiceScreen(null);
    setInfraState(null);
    setLoading(true);
    prefetchScreenChunks();

    async function open() {
      const screenProps = { round: facts.roundNumber, planKind: view };
      // Start downloading the screen chunk immediately, in parallel with the data requests.
      const modPromise = loader().then((mod) => ({ mod })).catch((error) => ({ error }));
      if (view === "research") {
        if (!instanceId) {
          showProblem(host, "Research could not be loaded.");
          return;
        }
        try {
          const [briefs, walks, progress] = await Promise.all([
            apiClient.get(`/instances/${instanceId}/learning/unit-briefs`),
            apiClient.get(`/instances/${instanceId}/learning/walks`),
            apiClient.get(`/instances/${instanceId}/learning`),
          ]);
          if (cancel) return;
          const live = researchLive(briefs.data, walks.data, progress.data);
          if (!live.units.length || !Object.keys(live.procs).length) {
            showProblem(host, "This case does not include unit briefs and process walks.");
            return;
          }
          screenProps.live = live;
          screenProps.onProgress = (proc, state) => saveResearchProgress(instanceId, proc, state);
        } catch (error) {
          if (!cancel) showProblem(host, errorMessage(error, "Research could not be loaded."));
          return;
        }
      }
      if (view === "applications") {
        screenProps.openInvoices = (props) => setInvoiceScreen({ props, instanceId, selectedTeam });
        if (!instanceId) {
          showProblem(host, "Applications could not be loaded.");
          return;
        }
        try {
          const [demos, progress, transformation] = await Promise.all([
            apiClient.get(`/instances/${instanceId}/learning/demos`),
            apiClient.get(`/instances/${instanceId}/learning`),
            apiClient.get(`/instances/${instanceId}/transformation`),
          ]);
          if (cancel) return;
          const live = {
            ...mapLive(transformation.data),
            ...demosLive(demos.data, progress.data),
            invoiceTeamId: transformation.data?.competition?.team_key,
            baseline: transformation.data?.baseline || null,
          };
          if (live.demos.length !== 3) {
            showProblem(host, "This case does not include the three vendor demos.");
            return;
          }
          screenProps.live = live;
          screenProps.onSave = (plan) => saveMarket(instanceId, screenProps, facts, plan);
          screenProps.onSaveSupplyChain = (selected, revision) => saveSupplyChain(instanceId, screenProps, facts, selected, revision);
          screenProps.onProgress = (id, state) => saveDemoProgress(instanceId, id, state);
        } catch (error) {
          if (!cancel) showProblem(host, errorMessage(error, "Applications could not be loaded."));
          return;
        }
      }
      if (view === "training") {
        if (!instanceId) {
          showProblem(host, "Training could not be loaded.");
          return;
        }
        try {
          const [lessons, progress, transformation] = await Promise.all([
            apiClient.get(`/instances/${instanceId}/learning/lessons`),
            apiClient.get(`/instances/${instanceId}/learning`),
            apiClient.get(`/instances/${instanceId}/transformation`),
          ]);
          if (cancel) return;
          const live = {
            ...mapLive(transformation.data),
            ...lessonLive(lessons.data, progress.data),
            baseline: transformation.data?.baseline || null,
          };
          const lesson = live.lesson;
          if (!lesson || !lesson.screens?.length || !lesson.questions?.length) {
            showProblem(host, "This case does not include a sample lesson.");
            return;
          }
          screenProps.live = live;
          screenProps.onSave = (plan) => saveMarket(instanceId, screenProps, facts, plan);
          screenProps.onProgress = (id, state) => saveLessonProgress(instanceId, id, state);
        } catch (error) {
          if (!cancel) showProblem(host, errorMessage(error, "Training could not be loaded."));
          return;
        }
      }
      if (view === "dashboard") {
        if (!instanceId) {
          showProblem(host, "The dashboard could not be loaded.");
          return;
        }
        try {
          const response = await apiClient.get(`/instances/${instanceId}/transformation`);
          if (cancel) return;
          if (!response.data?.enabled) {
            showProblem(host, "This case does not include a firm score.");
            return;
          }
          screenProps.live = dashboardLive(response.data);
        } catch (error) {
          if (!cancel) showProblem(host, errorMessage(error, "The dashboard could not be loaded."));
          return;
        }
      }
      if (view === "rollout") {
        if (!instanceId) {
          showProblem(host, "Rollout could not be loaded.");
          return;
        }
        try {
          const response = await apiClient.get(`/instances/${instanceId}/transformation`);
          if (cancel) return;
          if (!response.data?.enabled) {
            showProblem(host, "This case does not include a rollout.");
            return;
          }
          screenProps.live = rolloutLive(response.data);
          screenProps.onSave = (plan) => saveMarket(instanceId, screenProps, facts, plan);
        } catch (error) {
          if (!cancel) showProblem(host, errorMessage(error, "Rollout could not be loaded."));
          return;
        }
      }
      if (view === "strategy") {
        if (!strategyName) {
          showProblem(host, "This section does not have a strategy.");
          return;
        }
        if (!instanceId) {
          screenProps.live = { name: strategyName, strategies: [] };
        } else {
          try {
            const response = await apiClient.get(`/instances/${instanceId}/transformation`);
            if (cancel) return;
            screenProps.live = {
              name: strategyName,
              baseline: response.data?.baseline || null,
              strategies: response.data?.strategies || [],
              strategy: response.data?.strategy || null,
              objectives: response.data?.objectives || null,
              decisions: response.data?.decisions || [],
              budget: response.data?.budget || null,
              revision: response.data?.revision ?? 0,
              locked: Boolean(response.data?.locked),
            };
            screenProps.onSaveStrategy = (key, revision) => saveStrategy(instanceId, key, revision);
            screenProps.onSaveObjectives = (keys, revision) => saveObjectives(instanceId, screenProps, facts, keys, revision);
          } catch (error) {
            if (!cancel) showProblem(host, errorMessage(error, "The strategy could not be loaded."));
            return;
          }
        }
      }
      if (view === "inbox") {
        if (!instanceId) {
          screenProps.live = { note: true };
        } else {
          try {
            const response = await apiClient.get(`/instances/${instanceId}/transformation`);
            if (cancel) return;
            if (response.data?.enabled && response.data?.inbox) {
              screenProps.live = {
                ...mapLive(response.data),
                inbox: response.data.inbox,
                challenges: response.data.challenges || null,
              };
              screenProps.onSaveResponse = (requestKey, choice, note, revision) => (
                saveInboxResponse(instanceId, screenProps, facts, requestKey, choice, note, revision)
              );
              screenProps.onSaveChallengeResponse = (challengeId, choice, note, revision) => (
                saveChallengeResponse(instanceId, screenProps, facts, challengeId, choice, note, revision)
              );
              screenProps.onPersonaTurn = (personaKey) => askInboxPersona(instanceId, personaKey);
            } else {
              screenProps.live = { note: true };
            }
          } catch (error) {
            if (!cancel) showProblem(host, errorMessage(error, "Inbox could not be loaded."));
            return;
          }
        }
      }
      if (view === "powerhouse") {
        if (!instanceId) {
          screenProps.live = { note: true };
        } else {
          try {
            const response = await apiClient.get(`/instances/${instanceId}/transformation`);
            if (cancel) return;
            if (response.data?.enabled && response.data?.programs) {
              screenProps.live = { ...mapLive(response.data), programs: programsWithGlyphs(response.data.programs) };
              screenProps.onSavePrograms = (commands, revision) => (
                savePrograms(instanceId, screenProps, facts, commands, revision)
              );
            } else {
              screenProps.live = { note: true };
            }
          } catch (error) {
            if (!cancel) showProblem(host, errorMessage(error, "IT Powerhouse could not be loaded."));
            return;
          }
        }
      }
      if (view === "lab") {
        if (!instanceId) {
          screenProps.live = { note: true };
        } else {
          try {
            const response = await apiClient.get(`/instances/${instanceId}/transformation`);
            if (cancel) return;
            if (response.data?.enabled && response.data?.lab) {
              screenProps.live = { ...mapLive(response.data), lab: labWithGlyphs(response.data.lab) };
              screenProps.openInfrastructure = (key) => navigate("/infrastructure?view=workbench&product=" + encodeURIComponent(key));
              screenProps.onSaveLab = (commands, revision) => (
                saveLab(instanceId, screenProps, facts, commands, revision)
              );
            } else {
              screenProps.live = { note: true };
            }
          } catch (error) {
            if (!cancel) showProblem(host, errorMessage(error, "IT Lab could not be loaded."));
            return;
          }
        }
      }
      if (view === "infrastructure") {
        if (!instanceId) {
          showProblem(host, "IT infrastructure could not be loaded.");
          return;
        }
        try {
          const response = await apiClient.get(`/instances/${instanceId}/transformation`);
          if (cancel) return;
          if (!response.data?.enabled) {
            showProblem(host, "This case does not include IT infrastructure.");
            return;
          }
          const mapped = mapLive(response.data);
          const platform = mapped.platform || "—";
          screenProps.live = {
            ...mapped,
            baseline: response.data.baseline || null,
            platform,
            map: response.data.map || null,
            systemTypes: response.data.system_types || response.data.map?.diagnostics?.system_types || null,
          };
          screenProps.onSave = (plan) => saveMarket(instanceId, screenProps, facts, plan);
          if (!cancel) {
            setInfraState({ live: screenProps.live });
            setLoading(false);
            return;
          }
        } catch (error) {
          if (!cancel) showProblem(host, errorMessage(error, "IT infrastructure could not be loaded."));
          return;
        }
      }
      if (view === "market" || view === "data") {
        const screenName = view === "data" ? "data hub" : "marketplace";
        if (!instanceId) {
          showProblem(host, `The ${screenName} could not be loaded.`);
          return;
        }
        try {
          const response = await apiClient.get(`/instances/${instanceId}/transformation`);
          if (cancel) return;
          if (!response.data?.enabled) {
            showProblem(host, `This case does not use the ${screenName}.`);
            return;
          }
          screenProps.live = mapLive(response.data);
          screenProps.onSave = (plan) => saveMarket(instanceId, screenProps, facts, plan);
          if (view === "data") {
            screenProps.onSaveGovernance = (selected, revision) => saveGovernance(instanceId, screenProps, facts, selected, revision);
          }
        } catch (error) {
          if (!cancel) showProblem(host, errorMessage(error, `The ${screenName} could not be loaded.`));
          return;
        }
      }
      const loaded = await modPromise;
      if (loaded.error) {
        console.error(loaded.error);
        if (!cancel) showProblem(host, "This screen could not be opened.");
        return;
      }
      if (cancel) return;
      const mod = loaded.mod;
      unmount = mountDesignScreen(host, {
        html: mod.default,
        props: screenProps,
        facts,
        inboxChrome: context?.transformation?.inbox || null,
        programsChrome: context?.transformation?.programs || null,
        labChrome: context?.transformation?.lab || null,
        onNavigate: (path) => navigate(path),
        onSignOut: () => {
          clearAccessToken();
          navigate("/login", { replace: true });
        },
      });
    }

    open()
      .catch((error) => {
        console.error(error);
        if (!cancel) showProblem(host, "This screen could not be opened.");
      })
      .finally(() => {
        if (!cancel) setLoading(false);
      });
    return () => {
      cancel = true;
      unmount();
    };
    // liveFacts returns a new object every render. These fields are the values
    // the screen reads, so the effect does not depend on that object.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view, navigate, instanceId, selectedTeam, strategyName, facts.team, facts.budget, facts.lock, facts.round, facts.roundNumber]);

  const competition = context?.transformation?.competition;
  if (competition?.enabled && (view === "dashboard" || view === "strategy")) {
    const instance = context?.instance;
    const pageTitle = view === "dashboard" ? "Dashboard" : "Strategy";
    return (
      <DesignShell
        transformation={context?.transformation}
        activePath={DESIGN_VIEW_PATHS[view] || "/"}
        pageTitle={pageTitle}
        instance={instance}
        schedule={context?.schedule}
        dashboard={context?.dashboard}
        onSignOut={() => {
          clearAccessToken();
          navigate("/login", { replace: true });
        }}
      >
        <div className="cc-page">
          <CompetitionCockpit view={view} context={context} />
        </div>
      </DesignShell>
    );
  }
  if (view === "infrastructure" && infraState?.live) {
    const transformation = infraState.live.budget
      ? { ...context?.transformation, budget: infraState.live.budget }
      : context?.transformation;
    return (
      <DesignShell
        transformation={transformation}
        activePath={DESIGN_VIEW_PATHS[view] || "/infrastructure"}
        instance={context?.instance}
        schedule={context?.schedule}
        dashboard={context?.dashboard}
        onSignOut={() => {
          clearAccessToken();
          navigate("/login", { replace: true });
        }}
      >
        <Suspense fallback={<div className="studio-loading" role="status">Loading IT infrastructure studio…</div>}>
          <InfrastructureStudio live={infraState.live} onSave={handleInfraSave} />
        </Suspense>
      </DesignShell>
    );
  }
  const label = SCREEN_LABELS[view] || "page";
  const loadingPanel = loading ? (
    <div
      className="design-shell design-shell--loading"
      style={{ position: "fixed", inset: 0, zIndex: 30, overflow: "auto", background: "#F7F8F9" }}
    >
      <DesignSidebar
        transformation={context?.transformation}
        activePath={DESIGN_VIEW_PATHS[view] || "/"}
        onSignOut={() => {
          clearAccessToken();
          navigate("/login", { replace: true });
        }}
      />
      <div className="design-shell__loading-main">
        <main className="design-shell__main" style={{ flex: 1 }}>
          <div
            role="status"
            aria-live="polite"
            className="loading-state"
            style={{ minHeight: "calc(100vh - 64px)", flexDirection: "column", color: "#44546F" }}
          >
            <div className="loading-spinner" />
            <span>Loading {label}…</span>
          </div>
        </main>
      </div>
    </div>
  ) : null;
  return (
    <div style={{ position: "relative", minHeight: "100vh", background: "#fff" }}>
      <div ref={hostRef} style={{ minHeight: "100vh", background: "#fff" }} />
      {loadingPanel}
      {view === "applications" && invoiceScreen && invoiceScreen.instanceId === instanceId && invoiceScreen.selectedTeam === selectedTeam &&
        <Suspense fallback={<span role="status">Loading invoice operations…</span>}>
          <InvoiceOperations apiClient={apiClient} instanceId={instanceId} teamId={invoiceScreen.props.live.invoiceTeamId}
            live={invoiceScreen.props.live} close={() => setInvoiceScreen(null)}
            save={async (choice, key, host) => {
              const { props } = invoiceScreen;
              const op = "model_" + key;
              const replace = migrationOps.includes(op) ? migrationOps : [op];
              const commands = props.live.decisions.filter(c => !replace.includes(c.op));
              if (choice) commands.push({ key, op, choice, ...(host ? { target: host } : {}) });
              const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
                expected_revision: props.live.revision, commands,
              });
              Object.assign(props.live, mapLive(response.data));
            }} />
        </Suspense>}
    </div>
  );
}
