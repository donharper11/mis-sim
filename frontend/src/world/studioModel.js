// Adapter for the IT Infrastructure Studio. Reads only the existing
// transformation payload; never computes new financial or role outcomes.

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

export function buildStudioModel(live) {
  const rawMap = live?.map || {};
  const rawNodes = list(rawMap.nodes);
  const rawEdges = list(rawMap.edges);
  const nodeById = Object.fromEntries(rawNodes.map((node) => [node.id, node]));
  const products = list(live?.products).filter((product) => product.assetClass === "infrastructure");
  const productByKey = Object.fromEntries(products.map((product) => [product.id, product]));
  const roles = list(live?.systemTypes?.roles || rawMap?.diagnostics?.system_types?.roles);
  const buys = list(live?.buys);
  const buyByOption = Object.fromEntries(buys.map((buy) => [buy.option, buy]));
  const decisionFields = live?.decisionFields || {};
  const tiers = list(decisionFields.tiers);
  const addons = list(decisionFields.addons);
  const addonScale = decisionFields.addon_scale || { min: 0, max: 100, step: 5 };

  const currentSystems = rawNodes.filter((node) => {
    if (!["live", "inherited", "planned"].includes(node.status)) return false;
    if (["unit", "external", "decision"].includes(node.cluster)) return false;
    if (node.kind === "inherited") return true;
    return node.asset_class === "infrastructure" || productByKey[node.key]?.assetClass === "infrastructure";
  });
  const currentIds = new Set(currentSystems.map((node) => node.id));
  const currentEdges = rawEdges.filter((edge) => currentIds.has(edge.from) && currentIds.has(edge.to));
  const units = rawNodes.filter((node) => node.cluster === "unit");

  const options = products.map((product) => {
    const nodeId = `opt:${product.id}`;
    const mapNode = nodeById[nodeId] || null;
    const buy = buyByOption[product.id] || null;
    const deps = rawEdges.filter((edge) => edge.from === nodeId || edge.to === nodeId).map((edge) => {
      const incoming = edge.to === nodeId;
      const otherId = incoming ? edge.from : edge.to;
      const otherNode = nodeById[otherId] || null;
      return {
        id: edge.id,
        from: edge.from,
        to: edge.to,
        incoming,
        otherId,
        otherLabel: otherNode?.label || otherId.replace(/^opt:/, ""),
        otherKey: otherNode?.key || otherId.replace(/^opt:/, ""),
        otherKind: otherNode?.kind || "",
        state: edge.state || "active",
        lens: edge.lens || "data",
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
    const locked = Boolean(live?.locked);
    const unitsText = unitLabels.length ? unitLabels.join(", ") : "No units listed";
    return {
      id: product.id,
      key: product.id,
      label: product.name || product.id,
      needId: product.needId,
      needName: product.needName || "Other",
      category: product.cat || product.type || "Infrastructure",
      kindLabel: product.type || "Infrastructure",
      riskLabel: product.riskLabel || list(product.tags).find((tag) => /risk/i.test(tag)) || "",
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
      unitsText,
      roleKeys,
      roleTooltip: product.roleTooltip || "",
      roleTags,
      capexText: product.capexText || "",
      opexText: product.perText || "",
      leadText: product.readyText || (product.lead ? `${product.lead} round${product.lead === 1 ? "" : "s"}` : ""),
      lead: Number(product.lead || 1),
      goliveRound: product.goliveRound,
      fitText: product.fitText || "",
      slipText: product.slip || "",
      adoptionText: product.adoption || "",
      buy,
      inPlan: Boolean(buy),
      addable: status === "available" && !locked,
      editable: (status === "available" || status === "ordered") && !locked,
      owned: status === "live",
      deps,
      node: mapNode || {
        id: nodeId,
        key: product.id,
        label: product.name || product.id,
        short_label: product.name || product.id,
        kind: "option",
        status,
        cluster: "operations",
        asset_class: "infrastructure",
      },
      tiers,
      addons: addons.filter((addon) => !list(addon.exclude_needs).includes(product.needId)),
      addonScale,
    };
  });

  const optionByKey = Object.fromEntries(options.map((option) => [option.key, option]));
  const needOrder = list(live?.needs);
  const groups = [];
  const seen = new Set();
  for (const need of needOrder) {
    const rows = options.filter((option) => option.needId === need.id);
    if (rows.length) {
      groups.push({ id: need.id, name: need.name, options: rows });
      seen.add(need.id);
    }
  }
  for (const option of options) {
    if (seen.has(option.needId)) continue;
    let group = groups.find((row) => row.id === option.needId);
    if (!group) {
      group = { id: option.needId, name: option.needName, options: [] };
      groups.push(group);
    }
    group.options.push(option);
  }

  const decisionHub = nodeById["decision:hub"] || null;
  const kpis = {
    metrics: list(decisionHub?.metrics),
    meta: {
      demand: rawMap?.meta?.material_volume_text || "",
      kpiMeasures: rawMap?.meta?.kpi_measures != null ? String(rawMap.meta.kpi_measures) : "",
      entities: rawMap?.meta?.entity_count != null ? String(rawMap.meta.entity_count) : "",
    },
  };

  return {
    options,
    optionByKey,
    groups,
    currentSystems,
    currentEdges,
    units,
    roles,
    kpis,
    rawMap,
    meta: rawMap?.meta || {},
    tiers,
    addons,
    addonScale,
    needs: needOrder,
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
