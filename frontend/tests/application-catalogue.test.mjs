import { test } from "node:test";
import assert from "node:assert/strict";
import { applicationCard } from "../src/design/applicationCatalogue.js";
import { glyphKindFor } from "../src/visuals/deviceGlyphSvg.js";

const system = { type: "system", alternatives: [{ key: "lake", name: "Amazon S3", area: "infrastructure" }] };
const data = { type: "data", name: "Item master", entity: "item", limit: "5%" };
const app = { status: "locked", requirements: [system, data] };
test("direct links and audit guidance respect the status of each prerequisite", () => {
  const card = applicationCard(app, {});
  assert.deepEqual(card.actions.map(a => a.href), ["/infrastructure?view=workbench&product=lake", "/data"]);
  assert.match(card.requirements.join(" "), /Audit/);
  const ordered = applicationCard(app, { buys: [{ option: "lake" }], entities: [{ id: "item", audited: true, errorText: "9%" }] });
  assert.deepEqual(ordered.actions.map(a => a.href), ["/data"]);
  assert.match(ordered.requirements.join(" "), /already|in your plan/);
  assert.match(ordered.requirements.join(" "), /9%/);
  const active = applicationCard({ ...app, status: "available", requirements: [{ ...system, met: true }, data] }, {});
  assert.equal(active.locked, false);
  assert.equal(active.actions.length, 0);
});
test("the purchase strategy and the deployment model are distinct", () => {
  const card = applicationCard({ type: "Hybrid", gateText: "Requires IS objective: Innovation", status: "locked" }, {});
  assert.match(card.meta, /Buy and customize/);
  assert.equal(card.actions[0].href, "/strategy");
});
test("vendor names do not override application illustrations", () => {
  assert.equal(glyphKindFor({ id: "ml_forecast", name: "Alibaba Cloud PAI" }), "forecast");
  assert.equal(glyphKindFor({ id: "sap", name: "SAP S/4HANA Cloud" }), "erp");
});

test("application details allow selection only when eligible and retain the cost breakdown", () => {
  const product = { ...app, cat: "Demand forecasting", capexText: "$300,000", readyText: "1 round",
    perText: "$40,000 operating cost per round from go-live" };
  const locked = applicationCard(product, {});
  assert.equal(locked.canSelect, false);
  assert.equal(locked.status, "Locked");
  assert.equal(locked.category, product.cat);
  assert.equal(locked.capital, product.capexText);
  assert.equal(locked.lead, product.readyText);
  assert.equal(locked.operating, "$40,000 per round once live");
  const ready = { ...product, status: "available", requirements: [] };
  assert.equal(applicationCard(ready, {}).canSelect, true);
  assert.equal(applicationCard(ready, {}, null, true).status, "Selected");
});

test("Select application advances directly to add-ons with the chosen draft", async () => {
  const { planVals } = await import("../src/design/planModel.js");
  const products = ["available", "available", "locked"].map((status, i) => ({
    id: "app" + i, name: "App " + i, assetClass: "application", status, needId: 1,
  }));
  const form = {
    props: { live: { products, buys: [] } }, state: { liveView: "wizard" },
    setState(update) { Object.assign(this.state, update); },
  };
  const view = () => planVals(form, "applications");
  let closes = 0;
  const dialog = { close() { closes++; }, closest: () => null };
  const event = { currentTarget: { closest: () => dialog } };
  view().planOptions[0].pick();
  assert.equal(view().planStepPick, true);
  view().planOptions[2].choose(event);
  assert.equal(closes, 0);
  view().planOptions[1].choose(event);
  assert.equal(closes, 1);
  assert.equal(form.state.liveDraft.optionKey, "app1");
  assert.equal(view().planStepConfig, true);
  view().planWizardPrev();
  assert.equal(view().planOptions[1].pressed, "true");
  view().planWizardNext();
  view().planWizardNext();
  assert.equal(view().planStepReview, true);
  assert.deepEqual(form.props.live.buys, []);
});
