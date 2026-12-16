// Shared live decision model for Applications, Training, Rollout and IT infrastructure.
// It maps the 10-round transformation view (products, planned buys, prior owned buys and
// inherited estate) into one dual-landing / View-Existing / Add-wizard / wide-modal flow.
// Saving writes the same model_buy decisions Marketplace writes, so every screen stays in sync.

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
    needs: [2, 3, 4, 5, 6, 7, 8], inherited: "applications",
    viewDesc: "Inherited applications, live systems and systems planned for this round. Open any item to read or change its details.",
    addDesc: "Choose a system, then set rollout, cut-over, training and licences.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review the applications the firm runs today, or add a new application for the next round.",
    listDesc: "Click an item for details. Planned applications can be changed for the next round; inherited ones show what the firm started with.",
    emptyText: "No applications yet. Add one to plan a system for the next round.",
    wizardTitle: "Add a new application",
  },
  training: {
    title: "Training", tag: "Laudon ch. 1, Table 1.3",
    viewLabel: "View existing training programs", addLabel: "Add a new training program",
    needs: null, inherited: "training",
    viewDesc: "Training programs attached to systems in this round's plan and the inherited on-the-job way of working. Open any program to change its details.",
    addDesc: "Choose a system and set training coverage, rollout and licences.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review current training coverage, or add a training program tied to a system plan for the next round.",
    listDesc: "Click a program for details. Programs attached to this round's planned systems can be changed for the next round.",
    emptyText: "No training programs yet. Add one to plan training coverage for a new system.",
    wizardTitle: "Add a new training program",
  },
  rollout: {
    title: "Rollout", tag: "Laudon ch. 1, Table 1.3",
    viewLabel: "View existing rollout plans", addLabel: "Add a new rollout plan",
    needs: null, inherited: "assets",
    viewDesc: "Systems planned for this round and systems ordered or live from earlier rounds, with their rollout, cut-over, training and licences.",
    addDesc: "Pick a system, then choose its rollout approach, cut-over, training share and licences.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review rollout plans for systems being added, or add a rollout plan for a new system.",
    listDesc: "Click a plan for details. Planned rollouts can be changed for the next round. Systems inherited at Round 0 are already live and are not rollout plans.",
    emptyText: "No rollout plans yet. Add one to plan a new system rollout.",
    wizardTitle: "Add a new rollout plan",
  },
  infrastructure: {
    title: "IT infrastructure", tag: "Round 0 estate",
    viewLabel: "View existing infrastructure", addLabel: "Add a new infrastructure",
    needs: [1, 7, 8], inherited: "assets",
    viewDesc: "The inherited hardware, network and platform estate, plus platform, data and AI capabilities planned for this round. Open any item for details.",
    addDesc: "Choose a platform, data or AI option and set its rollout, training and licences.",
    addMeta: "3 short steps · saved for this round",
    landingDesc: "Review the infrastructure the firm inherited, or add a platform, data or AI option for the next round.",
    listDesc: "Click an item for details. Planned infrastructure can be changed for the next round; inherited items show the starting hardware and network estate.",
    emptyText: "No infrastructure plans yet. Add one to plan the next platform, data or AI decision.",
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

function labelOf(rows, key) {
  const hit = (rows || []).find((row) => row && row.key === key);
  return hit ? hit.label : (key || "—");
}

function codeFor(key, fallback) {
  const parts = String(key || "").split("_").filter(Boolean);
  if (parts.length > 1) return (parts[0][0] + parts[1][0]).toUpperCase();
  return fallback || String(key || "?").slice(0, 3).toUpperCase();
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
  if (kind === "rollout") return [];
  const infraCategories = new Set(["Infrastructure", "Network", "End-user", "Plant"]);
  let assets = cfg.inherited === "applications" ? (base.applications || []) : (base.assets || []);
  if (kind === "infrastructure") assets = assets.filter((asset) => infraCategories.has(asset.category));
  return assets.map((asset, index) => {
    const category = asset.category || (kind === "applications" ? "Applications" : "Infrastructure");
    const tone = category === "Applications" || category === "Collaboration" || category === "Data" ? TONES[7] : (category === "End-user" ? ["#007A78", "#E6F7F5"] : TONES[4]);
    return {
      id: `inherited:${asset.key || index}`,
      kind: "inherited", name: asset.name,
      meta: `${category} · ${asset.vendor || "Inherited"}`,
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
  const st = self.state || {};
  const cfg = CONFIG[kind] || CONFIG.applications;
  const overlayOpen = (kind === "applications" && st.view === "demo") || (kind === "training" && st.view === "lesson");
  const visible = opts.visible !== undefined ? !!opts.visible && !overlayOpen : !!live && !overlayOpen;
  const locked = !!(live && live.locked);
  const saving = !!st.liveSaving;
  const liveView = st.liveView || "landing";
  const liveStep = Math.max(0, Math.min(2, Number(st.liveStep || 0)));
  const liveError = st.liveError || "";
  const liveMsg = st.liveMsg || "";
  const buys = Array.isArray(live && live.buys) ? live.buys : [];
  const owned = Array.isArray(live && live.owned) ? live.owned : [];
  const products = Array.isArray(live && live.products) ? live.products : [];
  const rollouts = (live && live.rollouts) || [];
  const cutovers = (live && live.cutovers) || [];
  const allowedNeed = (product) => !cfg.needs || cfg.needs.includes(Number(product.needId));
  const productById = (id) => products.find((p) => p.id === id) || null;
  const rolloutOpts = rollouts.map((row) => ({ v: row.key, label: row.label }));
  const cutoverOpts = cutovers.map((row) => ({ v: row.key, label: row.label }));

  // Build the View Existing list: inherited estate, planned buys for this round, and prior owned buys.
  const rawItems = [];
  if (live && live.baseline) rawItems.push(...inheritedItems(kind, live, cfg));
  const seen = new Set();
  for (const buy of buys) {
    const product = productById(buy.option);
    if (!product || !allowedNeed(product) || seen.has(buy.option)) continue;
    seen.add(buy.option);
    const tone = TONES[Number(product.needId)] || NEUTRAL;
    const trainPct = Math.round(Number(buy.train || 0) * 100);
    const licPct = Math.round(Number(buy.licences || 0) * 100);
    const summary = kind === "training"
      ? `Training coverage ${trainPct}% · rollout ${labelOf(rollouts, buy.rollout)} · ${product.name}`
      : kind === "rollout"
        ? `${labelOf(rollouts, buy.rollout)} · ${labelOf(cutovers, buy.cutover)} · ${trainPct}% trained · ${licPct}% licensed`
        : kind === "infrastructure"
          ? `${product.cat} · ${product.type} · ${product.capexText} upfront · ${labelOf(rollouts, buy.rollout)}`
          : `${product.cat} · ${product.type} · ${product.capexText} upfront · ${product.perText}`;
    rawItems.push({
      id: `planned:${buy.option}`, kind: "planned", optionKey: buy.option,
      name: product.name, meta: `${product.cat} · ${product.type}`,
      code: product.mono || codeFor(buy.option), color: tone[0], tint: tone[1],
      status: kind === "training" ? "Planned training" : "Planned", statusBg: "#E9F2FF", statusFg: "#0055CC",
      summary, footer: "Click to edit for this round", editable: true, canReplace: false,
      rollout: buy.rollout, cutover: buy.cutover, train: trainPct, licences: licPct, product,
    });
  }
  for (const own of owned) {
    if (seen.has(own.option)) continue;
    const product = productById(own.option);
    if (!product || !allowedNeed(product)) continue;
    seen.add(own.option);
    const tone = TONES[Number(product.needId)] || NEUTRAL;
    const liveNow = own.golive != null && Number(own.golive) <= Number(live.round || 0);
    const status = liveNow ? "Live" : "On order";
    const trainPct = Math.round(Number(own.train || 0) * 100);
    const summary = kind === "training"
      ? `Training coverage ${trainPct}% · ${status.toLowerCase()}${own.golive != null ? ` since round ${own.golive}` : ""}`
      : kind === "rollout"
        ? `${labelOf(rollouts, own.rollout)} · ${labelOf(cutovers, own.cutover)} · ${trainPct}% trained · ${Math.round(Number(own.licences || 0) * 100)}% licensed`
        : kind === "infrastructure"
          ? `${product.cat} · ${product.type} · ${own.golive != null ? `goes live round ${own.golive}` : "in the plan"}`
          : `${product.cat} · ${product.type} · ${own.golive != null ? `goes live round ${own.golive}` : "in the plan"}`;
    rawItems.push({
      id: `owned:${own.option}`, kind: "owned", optionKey: own.option,
      name: product.name, meta: `${product.cat} · ${product.type}`,
      code: product.mono || codeFor(own.option), color: tone[0], tint: tone[1],
      status, statusBg: liveNow ? "#DCFFF1" : "#FFF7D6", statusFg: liveNow ? "#216E4E" : "#7F5F01",
      summary, footer: "Already in the plan · click for details", editable: false, canReplace: true,
      rollout: own.rollout, cutover: own.cutover, train: trainPct,
      licences: Math.round(Number(own.licences || 0) * 100), golive: own.golive, product,
    });
  }

  function openModal(item) {
    const editable = item.kind === "planned";
    self.setState({
      liveModal: {
        id: item.id, kind: item.kind, optionKey: item.optionKey || "",
        title: item.name, meta: item.meta, status: item.status,
        statusBg: item.statusBg, statusFg: item.statusFg, summary: item.modalSummary || item.summary,
        code: item.code, color: item.color, tint: item.tint, golive: item.golive,
        facts: item.facts || [
          { k: "Need", v: item.product.cat }, { k: "Type", v: item.product.type },
          { k: "Vendor", v: item.product.vendor }, { k: "Upfront", v: item.product.capexText },
          { k: "Per round", v: item.product.perText }, { k: "Ready in", v: item.product.readyText },
          { k: "Rollout", v: labelOf(rollouts, item.rollout) }, { k: "Cut-over", v: labelOf(cutovers, item.cutover) },
          { k: "Training", v: `${pctText(item.train)} trained` }, { k: "Licences", v: `${pctText(item.licences)} licensed` },
          { k: "Status", v: item.status },
        ],
        editable, canRemove: editable, canReplace: item.canReplace || false,
        rollout: item.rollout || (rolloutOpts[0] && rolloutOpts[0].v) || "",
        cutover: item.cutover || (cutoverOpts[0] && cutoverOpts[0].v) || "",
        train: String(item.train != null ? item.train : 80),
        licences: String(item.licences != null ? item.licences : 100),
      },
      liveError: "", liveMsg: "",
    });
  }

  const planItems = rawItems.map((item) => ({ ...item, open: () => openModal(item) }));
  const editableCount = planItems.filter((item) => item.editable).length;
  const countLine = `${planItems.length} item${planItems.length === 1 ? "" : "s"} · ${editableCount} editable this round`;
  const needHint = cfg.needs ? cfg.needs.map((n) => (products.find((p) => Number(p.needId) === n) || {}).cat || "").filter(Boolean) : [];
  const uniqueNeedHint = Array.from(new Set(needHint)).join(", ");

  const draft = st.liveDraft || {
    optionKey: "", rollout: (rolloutOpts[0] && rolloutOpts[0].v) || "",
    cutover: (cutoverOpts[0] && cutoverOpts[0].v) || "",
    train: kind === "training" ? 100 : 80, licences: 100,
  };
  const selectedProduct = productById(draft.optionKey);
  const optionChoices = products.filter((product) => allowedNeed(product)
    && product.status === "available" && !seen.has(product.id)).map((product) => {
    const tone = TONES[Number(product.needId)] || NEUTRAL;
    const picked = draft.optionKey === product.id;
    return {
      id: product.id, name: product.name, meta: `${product.cat} · ${product.type} · ${product.capexText} upfront`,
      detail: `${product.perText} · ready in ${product.readyText} · ${product.statusText || "Available"}`,
      status: product.statusText || "Available", statusBg: "#DCFFF1", statusFg: "#216E4E",
      pressed: picked ? "true" : "false",
      border: picked ? `2px solid ${tone[0]}` : "1px solid #DCDFE4",
      bg: picked ? tone[1] : "#fff",
      pick: () => self.setState({ liveDraft: { ...draft, optionKey: product.id }, liveError: "" }),
    };
  });

  function persist(nextBuys, successMessage) {
    if (locked) { self.setState({ liveError: "This round is locked." }); return; }
    if (saving) return;
    if (!self.props.onSave) { self.setState({ liveError: "Saving is not available for this screen." }); return; }
    self.setState({ liveSaving: true, liveError: "", liveMsg: "" });
    Promise.resolve(self.props.onSave({ buys: nextBuys, data: (live && live.data) || [], hires: (live && live.hires) || [] }))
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
      liveWizardFrom: from,
      liveDraft: {
        optionKey: "", rollout: (rolloutOpts[0] && rolloutOpts[0].v) || "",
        cutover: (cutoverOpts[0] && cutoverOpts[0].v) || "",
        train: kind === "training" ? 100 : 80, licences: 100,
      },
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
      self.setState({ liveError: "Choose a system before continuing." });
      return;
    }
    self.setState({ liveStep: Math.min(2, liveStep + 1), liveError: "" });
  }

  function wizardSave() {
    if (!draft.optionKey) { self.setState({ liveError: "Choose a system before saving." }); return; }
    const buy = {
      option: draft.optionKey, rollout: draft.rollout, cutover: draft.cutover,
      train: clampPct(draft.train) / 100, licences: clampPct(draft.licences) / 100,
    };
    const nextBuys = buys.filter((row) => row.option !== draft.optionKey).concat([buy]);
    persist(nextBuys, kind === "training" ? "Training program saved for this round." : `${selectedProduct ? selectedProduct.name : "Plan"} saved for this round.`);
  }

  const modalRaw = st.liveModal || null;
  let planModal = null;
  if (modalRaw) {
    const editable = !!modalRaw.editable && modalRaw.kind === "planned";
    const product = productById(modalRaw.optionKey);
    const isInherited = !product;
    const isApplications = kind === "applications" && !isInherited;
    const isInfrastructure = kind === "infrastructure" && !isInherited;
    const isRollout = kind === "rollout" && !isInherited;
    const isTraining = kind === "training" && !isInherited;
    const caps = product ? capabilityBars(product) : [];
    const units = product ? (product.units || []) : [];
    const risk = product ? ((product.tags || [])[0] || "—") : "—";
    const currentBuy = editable ? buys.find((b) => b.option === modalRaw.optionKey) : null;
    const editableRollout = modalRaw.rollout || (currentBuy && currentBuy.rollout) || "";
    const editableCutover = modalRaw.cutover || (currentBuy && currentBuy.cutover) || "";
    const editableTrain = modalRaw.train != null ? modalRaw.train : "0";
    const editableLicences = modalRaw.licences != null ? modalRaw.licences : "100";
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
    const rolloutLabel = labelOf(rollouts, editableRollout);
    const cutoverLabel = labelOf(cutovers, editableCutover);
    const isOwned = modalRaw.kind === "owned";
    const roundText = live && live.round ? `Round ${live.round} of ${live.totalRounds || 10}` : "This round";
    const deliveryRows = [
      { k: "Rollout", v: rolloutLabel }, { k: "Cut-over", v: cutoverLabel },
      { k: "Training", v: trainText }, { k: "Licences", v: licenceText },
    ];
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
        metrics.push({ k: "Category", v: product.cat }, { k: "Upfront", v: product.capexText },
          { k: "Per round", v: product.perText }, { k: "Lead time", v: product.readyText });
      } else {
        metrics.push({ k: "Catalog fit", v: product.fitText || "—" }, { k: "Upfront", v: product.capexText },
          { k: "Per round", v: product.perText }, { k: "Lead time", v: product.readyText });
      }
      if (isRollout) {
        atGlance.push(
          { k: "System", v: product.name }, { k: "Need", v: product.cat }, { k: "Sourcing", v: product.type },
          { k: "Risk", v: risk }, { k: "Units served", v: unitsText }, { k: "Upfront", v: product.capexText },
          { k: "Per round", v: product.perText }, { k: "Lead time", v: product.readyText },
          { k: "Status", v: modalRaw.status },
        );
        if (modalRaw.golive != null) atGlance.push({ k: "Go-live", v: `Round ${modalRaw.golive}` });
        if (product.adoption) atGlance.push({ k: "Adoption", v: product.adoption });
        atGlance.push(...deliveryRows);
      } else if (isTraining) {
        atGlance.push(
          { k: "Covers", v: product.name }, { k: "Need", v: product.cat }, { k: "Sourcing", v: product.type },
          { k: "Units served", v: unitsText }, { k: "Rollout", v: rolloutLabel },
          { k: "System cut-over", v: cutoverLabel }, { k: "System licences", v: licenceText },
          { k: "Status", v: modalRaw.status },
        );
        if (wf) {
          atGlance.push({ k: "Workforce", v: `${wf.people} people` },
            { k: "System users", v: `${wf.system_users} users` }, { k: "Formal training", v: wf.trained_text });
        }
      } else if (isInfrastructure) {
        atGlance.push(
          { k: "Category", v: product.cat }, { k: "Sourcing", v: product.type }, { k: "Risk", v: risk },
          { k: "Current platform", v: platformLabel }, { k: "Units served", v: unitsText },
          { k: "Status", v: modalRaw.status }, ...deliveryRows,
        );
        if (isOwned && modalRaw.golive != null) atGlance.push({ k: "Go-live", v: `Round ${modalRaw.golive}` });
        if (product.adoption) atGlance.push({ k: "Adoption", v: product.adoption });
      } else {
        atGlance.push(
          { k: "Need", v: product.cat }, { k: "Sourcing", v: product.type }, { k: "Risk", v: risk },
          { k: "Catalog fit", v: product.fitText || "—" }, { k: "Units served", v: unitsText },
          { k: "Status", v: modalRaw.status }, ...deliveryRows,
        );
        if (isOwned && modalRaw.golive != null) atGlance.push({ k: "Go-live", v: `Round ${modalRaw.golive}` });
        if (product.adoption) atGlance.push({ k: "Adoption", v: product.adoption });
      }
    }
    const updateModal = (patch) => self.setState({ liveModal: { ...modalRaw, ...patch }, liveError: "" });
    const note = isInherited
      ? "This item is inherited or already ordered, so it is not edited directly. Use \"Plan a replacement\" to add a new system for the next round."
      : editable
        ? (isTraining
          ? `Saving updates this training program's coverage and rollout approach for ${roundText}. Cut-over and licences stay as set on the system plan.`
          : `Saving records these choices on ${roundText}'s decision sheet. They take effect when the round closes.`)
        : `This system was ordered in an earlier round, so its record is read-only. Use "Plan a replacement" to add a new system for the next round.`;
    planModal = {
      ...modalRaw,
      editable,
      canRemove: editable,
      canReplace: !editable && !!modalRaw.canReplace,
      isInherited, isApplications, isInfrastructure, isRollout, isTraining, isOwned,
      hasProduct: !!product, hasCaps: caps.length > 0, hasUnits: units.length > 0,
      caps, units, metrics, atGlance, facts: modalRaw.facts || [],
      eyebrow: isInherited ? `${cfg.title} · inherited record`
        : isApplications ? "Application decision"
        : isInfrastructure ? "Infrastructure decision"
        : isTraining ? "Training program" : "Rollout plan",
      title: isInherited ? modalRaw.title
        : isRollout ? `${product.name} rollout plan`
        : isTraining ? `${product.name} training` : product.name,
      subtitle: isInherited ? modalRaw.meta
        : `${product.cat} · ${product.type}${risk ? ` · ${risk}` : ""}`,
      accent: tone[0], tint: tone[1],
      code: product ? (product.mono || "SYS") : (modalRaw.code || "REC"),
      productName: product ? product.name : modalRaw.title,
      what: product ? (product.what || "") : "",
      planRows: deliveryRows,
      cat: product ? product.cat : "",
      kindLabel: product ? product.type : "",
      risk,
      fitText: product ? (product.fitText || "—") : "",
      capexText: product ? product.capexText : "",
      perText: product ? product.perText : "",
      readyText: product ? product.readyText : "",
      slipText: product ? (product.slip || "") : "",
      adoptionText: product ? (product.adoption || "") : "",
      rolloutLabel, cutoverLabel, trainText, licenceText,
      rolloutHelp: rolloutRow ? rolloutRow.training_text : "",
      cutoverHelp: cutoverRow ? cutoverRow.capital_text : "",
      platformLabel, platformNote,
      workforcePeople: wf ? String(wf.people) : "—",
      workforceUsers: wf ? String(wf.system_users) : "—",
      workforceTrained: wf ? wf.trained_text : "—",
      workforceNote: wf ? wf.note : "",
      rollout: editableRollout, cutover: editableCutover,
      train: String(editableTrain), licences: String(editableLicences),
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
        const updated = {
          option: modalRaw.optionKey, rollout: editableRollout, cutover: editableCutover,
          train: clampPct(editableTrain) / 100, licences: clampPct(editableLicences) / 100,
        };
        persist(buys.filter((row) => row.option !== modalRaw.optionKey).concat([updated]), "Changes saved for this round.");
      },
      remove: () => {
        if (!editable) return;
        persist(buys.filter((row) => row.option !== modalRaw.optionKey), "Removed from this round's plan.");
      },
    };
  }

  const stepLabels = kind === "applications"
    ? ["1 Select application", "2 Delivery plan", "3 Review and save"]
    : kind === "training"
      ? ["1 Select system", "2 Training coverage", "3 Review and save"]
      : kind === "rollout"
        ? ["1 Select system", "2 Rollout approach", "3 Review and save"]
        : ["1 Select capability", "2 Deployment plan", "3 Review and save"];
  const steps = stepLabels.map((label, index) => {
    const done = index < liveStep;
    const active = index === liveStep;
    return {
      label,
      bg: active ? "#0C66E4" : (done ? "#E9F2FF" : "#F1F2F4"),
      fg: active ? "#fff" : (done ? "#0055CC" : "#5E6B81"),
    };
  });
  const selectedTrain = clampPct(draft.train);
  const selectedLicences = clampPct(draft.licences);
  const product = selectedProduct;
  const review = product ? [
    { k: kind === "training" ? "Covers system" : "System", v: product.name },
    { k: "Need", v: product.cat },
    { k: "Sourcing", v: product.type },
    { k: "Units served", v: (product.units || []).join(", ") || "—" },
    { k: "Upfront", v: product.capexText }, { k: "Per round", v: product.perText },
    { k: "Ready in", v: product.readyText },
    { k: "Rollout", v: labelOf(rollouts, draft.rollout) },
    ...(kind === "training"
      ? [
          { k: "People trained", v: pctText(selectedTrain) },
          { k: "System cut-over", v: labelOf(cutovers, draft.cutover) },
          { k: "System licences", v: pctText(selectedLicences) },
        ]
      : [
          { k: "Cut-over", v: labelOf(cutovers, draft.cutover) },
          { k: "People trained", v: pctText(selectedTrain) },
          { k: "Licences", v: pctText(selectedLicences) },
        ]),
  ] : [];
  const hasPlannedOrOwned = planItems.some((item) => item.kind === "planned" || item.kind === "owned");
  const listDesc = cfg.listDesc;
  const headingDesc = liveView === "landing" ? cfg.landingDesc
    : liveView === "list" ? listDesc
    : liveView === "wizard" ? `${cfg.wizardTitle} · step ${liveStep + 1} of 3`
    : cfg.title;

  return {
    planVisible: visible,
    planTitle: cfg.title, planTag: cfg.tag,
    planViewLabel: cfg.viewLabel, planAddLabel: cfg.addLabel,
    planViewDesc: cfg.viewDesc, planAddDesc: cfg.addDesc, planAddMeta: cfg.addMeta,
    planHeadingDesc: headingDesc,
    planShowBack: liveView !== "landing",
    planIsLanding: liveView === "landing",
    planIsList: liveView === "list",
    planIsWizard: liveView === "wizard",
    planItems, planHasItems: planItems.length > 0, planNoItems: planItems.length === 0,
    planCountLine: countLine,
    planEmptyText: kind === "rollout"
      ? `No rollout plans yet. The ${((live && live.baseline && live.baseline.assets) || []).length} inherited systems went live in Round 0; add a rollout plan for a new system.`
      : cfg.emptyText,
    planMsg: liveMsg, planError: liveView === "wizard" ? liveError : "",
    planBack: back,
    planViewExisting: () => self.setState({ liveView: "list", liveError: "", liveMsg: "" }),
    planAdd: openWizard,
    planSteps: steps,
    planWizardTitle: cfg.wizardTitle,
    planWizardIntro: liveStep === 0
      ? (kind === "training"
        ? "Choose the system this training program will cover. Saving also plans that system for this round with the training coverage you set."
        : `Choose the ${kind === "infrastructure" ? "infrastructure option" : "system"} to add for the next round.${uniqueNeedHint ? ` Available here: ${uniqueNeedHint}.` : ""}`)
      : liveStep === 1
        ? (kind === "training"
          ? "Choose the rollout approach and how many of the system's people are trained. Cut-over and licences use the system plan defaults shown below."
          : kind === "rollout"
            ? "Choose the rollout approach, cut-over, training share and licences for this system."
            : kind === "applications"
              ? "Set the delivery plan for this application: rollout, cut-over, training and licences."
              : "Set the deployment plan: rollout, cut-over, training and licences.")
        : "Check the details. Saving records the decision for this round; it takes effect when the round closes.",
    planStepPick: liveView === "wizard" && liveStep === 0,
    planStepConfig: liveView === "wizard" && liveStep === 1,
    planStepReview: liveView === "wizard" && liveStep === 2,
    planOptions: optionChoices,
    planNoOptions: optionChoices.length === 0,
    planNoOptionsText: kind === "infrastructure"
      ? "No platform, data or AI option is available to add right now. Check Marketplace for options or wait until prerequisites go live."
      : "No new system is available to add right now. Already planned or live systems are in View Existing.",
    planDraft: { optionKey: draft.optionKey, rollout: draft.rollout, cutover: draft.cutover, train: String(draft.train), licences: String(draft.licences) },
    planRolloutOpts: rolloutOpts, planCutoverOpts: cutoverOpts,
    planSetRollout: (event) => self.setState({ liveDraft: { ...draft, rollout: event.target.value }, liveError: "" }),
    planSetCutover: (event) => self.setState({ liveDraft: { ...draft, cutover: event.target.value }, liveError: "" }),
    planSetTrain: (event) => self.setState({ liveDraft: { ...draft, train: String(clampPct(event.target.value)) }, liveError: "" }),
    planSetLicences: (event) => self.setState({ liveDraft: { ...draft, licences: String(clampPct(event.target.value)) }, liveError: "" }),
    planWizardShowCutover: kind !== "training",
    planWizardShowLicences: kind !== "training",
    planRolloutHelp: ((rollouts || []).find((row) => row.key === draft.rollout) || {}).training_text || "",
    planCutoverHelp: ((cutovers || []).find((row) => row.key === draft.cutover) || {}).capital_text || "",
    planWizardTrainingDefaults: kind === "training"
      ? `System plan defaults: cut-over ${labelOf(cutovers, draft.cutover)}, ${pctText(selectedLicences)} licences.`
      : "",
    planDraftSummary: product
      ? (kind === "training"
        ? `${product.name} · rollout ${labelOf(rollouts, draft.rollout)} (${planRolloutHelpFor(rollouts, draft.rollout)}). Training ${pctText(selectedTrain)} of the unit's people. ${planTrainingDefaultsFor(cutovers, draft.cutover, selectedLicences)}`
        : `${product.name} · ${product.cat} · rollout ${labelOf(rollouts, draft.rollout)} · cut-over ${labelOf(cutovers, draft.cutover)}. Training ${pctText(selectedTrain)}, licences ${pctText(selectedLicences)}. Training cost is charged for the unit's people at the chosen rollout rate.`)
      : "Choose a system in step 1 to see its rollout and cost summary.",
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
          : kind === "rollout" ? "Next: rollout approach"
            : kind === "applications" ? "Next: delivery plan" : "Next: deployment plan")
        : "Choose a system")
      : "Next: review",
    planNextOpacity: liveStep === 0 && !draft.optionKey ? ".55" : "1",
    planSaveLabel: saving ? "Saving…" : "Save for this round",
    planSaveOpacity: saving ? ".5" : "1",
    planModalOpen: !!planModal,
    planModal,
    planHasPlannedOrOwned: hasPlannedOrOwned,
  };
}
