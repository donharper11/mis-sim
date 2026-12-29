// Use the simulation's need IDs for browsing and its eligibility result for purchasing.
export const applicationAreas = {
  2: "Enterprise resource planning",
  3: "Manufacturing and quality",
  4: "Supply chain",
  5: "Sales and customer service",
  6: "Human resources",
  7: "Data and decision support",
  8: "AI and innovation",
};

export function applicationCard(product, live, showSystems, picked = false) {
  const locked = product.status === "locked";
  const actions = [];
  const notes = [];
  const addLink = (label, href) => actions.push({ label, href });
  if (product.gateText) {
    notes.push(locked ? product.gateText : "Objective met · " + product.gateText.replace(/^Requires IS objective: /, ""));
    if (locked) addLink("Open Strategy", "/strategy");
  }
  const data = [];
  let needsAudit = false;
  for (const rule of product.requirements || []) {
    if (rule.type === "data") {
      const record = live.entities?.find(row => row.id === rule.entity);
      if (!record?.audited) needsAudit = true;
      data.push(rule.name + " ≤ " + rule.limit + (record?.errorText ? " (last audit " + record.errorText + ")" : ""));
      continue;
    }
    const names = rule.alternatives.map(row => row.name).join(" or ");
    const ordered = rule.alternatives.find(row => row.round != null || live.buys?.some(buy => buy.option === row.key));
    if (rule.met) notes.push("Live requirement met · " + names);
    else if (ordered) notes.push(ordered.name + (ordered.round ? " goes live in round " + ordered.round : " is in your plan. Wait for it to go live."));
    else {
      notes.push((rule.alternatives.length > 1 ? "One of these must be live — " : "Must be live — ") + names);
      const systems = rule.alternatives.filter(row => row.area === "application");
      if (systems.length) {
        actions.push({ label: "View qualifying applications", pick: () => showSystems(systems.map(row => row.key)) });
      }
      for (const row of rule.alternatives.filter(row => row.area === "infrastructure")) {
        addLink("View " + row.name, "/infrastructure?view=workbench&product=" + encodeURIComponent(row.key));
      }
    }
  }
  if (data.length) {
    notes.push("Maximum error rates · " + data.join(", "));
    if (locked) {
      notes.push(needsAudit ? "Audit these records in Data to check the error rates." : "Cleanse records above the limit in Data.");
      addLink("Review data quality", "/data");
    }
  }
  if (locked && !notes.length) notes.push(product.statusText);
  return {
    capital: product.capexText, operating: product.perText?.replace(" operating cost per round from go-live", " per round once live"), lead: product.readyText, category: product.cat,
    canSelect: !locked,
    requirementTitle: locked ? "What you need before purchase" : notes.length ? "Requirements met" : "No prerequisites",
    openDetails: event => {
      const dialog = event.currentTarget.getRootNode().getElementById("app-info-" + product.id);
      dialog.showModal();
      dialog.scrollTop = 0;
    },
    closeDetails: event => event.currentTarget.closest("dialog").close(),
    purpose: product.what,
    meta: [product.cat, product.vendor, product.type === "Hybrid" ? "Buy and customize" : product.type].filter(Boolean).join(" · "),
    status: locked ? "Locked" : picked ? "Selected" : "Available",
    requirements: notes,
    related: product.relatedProducts?.length ? "This application can help meet the requirements for " + product.relatedProducts.join(", ") + "." : "",
    actions,
    locked,
  };
}
