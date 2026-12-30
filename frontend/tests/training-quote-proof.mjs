// Run with a disposable Quellis v9 {view,history} student API fixture.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { mapLive } from "../src/design/marketLive.js";
import { planVals } from "../src/design/planModel.js";

const live = mapLive(JSON.parse(await readFile(process.argv[2], "utf8")).view);
assert.equal(live.invoices.dictionary.version, "invoice_operations_v9");
const draft = () => ({
  props: { live }, state: { liveView: "wizard" },
  setState(update) { Object.assign(this.state, update); },
});

for (const [rollout, expected] of [["role","$16,380"],["basic","$5,460"],["none","$0"],["owned","$5,460"]]) {
  const row = { option:"knowledge", rollout, train:0.2, licences:0.5, cutover:"phased" };
  live.buys = rollout === "owned" ? [] : [row];
  live.owned = rollout === "owned" ? [row] : [];
  const form = draft();
  planVals(form,"training").planOptions[0].pick();
  form.state.liveDraft.train = "20";
  const result = planVals(form,"training");
  assert.equal(result.planDraftTrainingCostText, expected + " charged this round");
  if (rollout === "none") assert.match(result.planWizardCostNote,/Announcement only/);
}
live.buys = [];
live.owned = [];
const form = draft();
form.state.liveDraft = {
  optionKey:"cloud", tier:"advanced", licences:"50", train:"20",
  cutover:"phased", rollout:"role", addons:{security:100},
};
assert.equal(planVals(form,"infrastructure").planDraftComponentCostText,
  "$487,500 capital · $132,500 operating per round from go-live");
console.log("Verified licensed training and retraining, announcement and hosting costs.");
