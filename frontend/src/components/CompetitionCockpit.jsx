/* eslint-disable react/prop-types */
import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";
import DebriefNarration from "./DebriefNarration.jsx";
import CompetitionDashboardCharts from "./CompetitionDashboardCharts.jsx";
import "./CompetitionCockpit.css";

const INCOME_LABELS = [
  ["revenue", "Revenue"],
  ["materials_cogs", "Materials"],
  ["fixed_conversion", "Fixed conversion and downtime"],
  ["unit_run_cost", "Unit running cost"],
  ["it_opex", "IT operating cost"],
  ["inventory_carry", "Inventory carrying cost"],
  ["flex_cost", "Flex band cost"],
  ["depreciation", "Depreciation"],
  ["operating_profit", "Operating profit (recurring)"],
  ["change_expense", "Transformation and change costs"],
  ["operating_profit_after_change", "Operating profit after change costs"],
  ["interest_expense", "Interest"],
  ["tax_expense", "Tax"],
  ["net_income", "Net income"],
];
const BALANCE_LABELS = [
  ["cash", "Cash"], ["inventory", "Inventory"], ["systems_gross", "Systems at cost"],
  ["accum_depreciation", "Accumulated depreciation"], ["assets", "Total assets"],
  ["capex_payable", "Capex payable"], ["emergency_debt", "Emergency debt"],
  ["liabilities", "Total liabilities"], ["contributed_capital", "Board grants"],
  ["retained_earnings", "Retained earnings"], ["equity", "Total equity"],
];
const CASH_LABELS = [
  ["cfo", "Operating cash flow"], ["cfi", "Investing cash flow"],
  ["cff", "Financing cash flow"], ["net_change", "Net change in cash"],
];

function pct(value, digits = 1) {
  return typeof value === "number" && Number.isFinite(value) ? `${(value * 100).toFixed(digits)}%` : "—";
}
function num(value, digits = 2) {
  return typeof value === "number" && Number.isFinite(value) ? value.toFixed(digits) : "—";
}
function signed(value, digits = 3) {
  return typeof value === "number" && Number.isFinite(value)
    ? `${value >= 0 ? "+" : ""}${value.toFixed(digits)}` : "—";
}
function money(value) {
  return typeof value === "number" && Number.isFinite(value) ? `$${value.toFixed(2)}M` : "—";
}
function label(map, key) {
  return map?.[key] || String(key || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
function cleanText(text, competition) {
  let out = String(text || "");
  const names = competition?.option_names || {};
  for (const [key, name] of Object.entries(names)) {
    if (key.length > 3) out = out.replaceAll(key, name);
  }
  return out;
}
function perspectiveName(key) {
  return { financial: "Financial", customer: "Customer", internal: "Internal process", learning: "Learning and growth" }[key] || key;
}

function Bar({ value }) {
  const width = Math.max(0, Math.min(100, Math.round((Number(value) || 0) * 100)));
  return <span className="cc-bar" aria-hidden="true"><span style={{ width: `${width}%` }} /></span>;
}

function StatementTables({ record }) {
  if (!record) return <p className="cc-muted">No round has closed yet, so there are no statements to show.</p>;
  const income = record.income_statement || {};
  const balance = record.balance_sheet || {};
  const cash = record.cash_flow || {};
  return (
    <div className="cc-statements">
      <div className="cc-statement-head">
        <h4>Round {record.round} financial statements</h4>
        <div className="cc-badges">
          <span className={`cc-badge ${balance.balanced ? "cc-badge--ok" : "cc-badge--warn"}`}>
            Balance sheet {balance.balanced ? "balances" : "out of balance"}
          </span>
          <span className={`cc-badge ${cash.reconciles ? "cc-badge--ok" : "cc-badge--warn"}`}>
            Cash flow {cash.reconciles ? "reconciles" : "does not reconcile"}
          </span>
          {record.survival_warning ? <span className="cc-badge cc-badge--warn">Emergency debt in use</span> : null}
        </div>
      </div>
      <div className="cc-statement-grid">
        <div>
          <h5>Income statement</h5>
          <table className="cc-table cc-table--numbers">
            <tbody>
              {INCOME_LABELS.map(([key, text]) => (
                <tr key={key} className={key.startsWith("operating_profit") || key === "net_income" ? "cc-row-strong" : ""}>
                  <td>{text}</td>
                  <td>{money(income[key])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div>
          <h5>Balance sheet</h5>
          <table className="cc-table cc-table--numbers">
            <tbody>
              {BALANCE_LABELS.map(([key, text]) => (
                <tr key={key} className={key === "assets" || key === "equity" ? "cc-row-strong" : ""}>
                  <td>{text}</td>
                  <td>{key === "accum_depreciation" ? money(-(balance[key] || 0)) : money(balance[key])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div>
          <h5>Cash flow</h5>
          <table className="cc-table cc-table--numbers">
            <tbody>
              {CASH_LABELS.map(([key, text]) => (
                <tr key={key} className={key === "net_change" ? "cc-row-strong" : ""}>
                  <td>{text}</td>
                  <td>{money(cash[key])}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="cc-muted cc-small">
            One-off transformation costs such as training, rollout and programme spend sit below recurring operating profit.
          </p>
        </div>
      </div>
    </div>
  );
}

export function CompetitionDebrief({ transformation, instanceId }) {
  const competition = transformation?.competition;
  const [tab, setTab] = useState("score");
  if (!competition?.enabled) return null;
  const latest = competition.latest;
  const history = competition.history || [];
  if (!latest) {
    return (
      <section className="cc-card">
        <h2>Debrief</h2>
        <p className="cc-muted">No round has closed yet. The debrief will appear after the first round.</p>
      </section>
    );
  }
  return (
    <div className="cc-debrief">
      <DebriefNarration instanceId={instanceId} />
      <section className="cc-card">
        <div className="cc-head-row">
          <div>
            <p className="cc-eyebrow">Debrief</p>
            <h2>Round {latest.round} · firm score {pct(latest.firm_score)}</h2>
            <p className="cc-muted">
              {latest.competitive_advantage?.label || "Standing"} · rank {latest.rank ?? "—"} · share {pct(latest.share)} · revenue {money(latest.revenue)}
            </p>
          </div>
          <div className="cc-tabs">
            {[["score", "Why the score moved"], ["share", "Why share moved"], ["pl", "Profit bridge"], ["statements", "Statements"], ["trace", "Decisions and diagnostics"]].map(([key, text]) => (
              <button key={key} type="button" className={`cc-tab ${tab === key ? "is-on" : ""}`} onClick={() => setTab(key)}>{text}</button>
            ))}
          </div>
        </div>
        {tab === "score" && (
          <div className="cc-grid-2">
            <div>
              <h3>Score bridge</h3>
              <p className="cc-muted">Previous {pct(latest.bridges?.score?.previous_score ?? competition.baseline?.opening_index ?? competition.baseline?.common_index)} → current {pct(latest.firm_score)} ({signed(latest.bridges?.score?.delta || 0, 4)}).</p>
              <table className="cc-table cc-table--numbers">
                <thead><tr><th>Perspective</th><th>Contribution to score change</th></tr></thead>
                <tbody>
                  {Object.entries(latest.bridges?.score?.perspective_contributions || {}).map(([key, value]) => (
                    <tr key={key}><td>{perspectiveName(key)}</td><td>{signed(value, 4)}</td></tr>
                  ))}
                </tbody>
              </table>
              <h4>Largest score drivers</h4>
              <table className="cc-table cc-table--numbers">
                <thead><tr><th>Measure</th><th>Value</th><th>Scale position</th><th>Score effect</th></tr></thead>
                <tbody>
                  {(latest.bridges?.score?.kpi_contributions || []).slice(0, 8).map((row) => (
                    <tr key={row.kpi}>
                      <td>{label(competition.kpi_names, row.kpi)}<br /><span className="cc-muted cc-small">{perspectiveName(row.perspective)}</span></td>
                      <td>{num(row.raw, 3)}</td>
                      <td>{pct(row.index, 0)}</td>
                      <td>{signed(row.contribution, 4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div>
              <h3>Why the needle moved — or did not</h3>
              <ul className="cc-notes">
                {(latest.diagnostics || []).map((note, index) => (
                  <li key={index}>{cleanText(note, competition)}</li>
                ))}
              </ul>
              <h4>Category and position</h4>
              <p className="cc-muted">
                {latest.competitive_advantage?.label || "—"} · score {pct(latest.competitive_advantage?.score)} ·
                {" "}{latest.coherence?.objective_coherence !== undefined ? `objective fit ${pct(latest.coherence.objective_coherence, 0)}` : ""}
              </p>
              <h4>Statements</h4>
              <StatementTables record={latest} />
            </div>
          </div>
        )}
        {tab === "share" && <ShareBridgeView record={latest} />}
        {tab === "pl" && <PlBridgeView record={latest} />}
        {tab === "statements" && <StatementsWithPicker history={history} />}
        {tab === "trace" && (
          <div className="cc-grid-2">
            <div>
              <h3>What was saved this round</h3>
              <DecisionTrace record={latest} competition={competition} />
            </div>
            <div>
              <h3>What it meant</h3>
              <ul className="cc-notes">
                {(latest.diagnostics || []).map((note, index) => <li key={index}>{cleanText(note, competition)}</li>)}
              </ul>
              {latest.value_ledger && Object.keys(latest.value_ledger).length > 0 && (
                <>
                  <h4>Managerial value of live systems</h4>
                  <table className="cc-table cc-table--numbers">
                    <thead><tr><th>System</th><th>Direct value</th><th>Round cost</th><th>Net</th></tr></thead>
                    <tbody>
                      {Object.values(latest.value_ledger).map((row) => (
                        <tr key={row.option}>
                          <td>{label(competition.option_names, row.option)}</td>
                          <td>{num(row.direct_value, 3)}</td>
                          <td>{num(row.round_cost, 3)}</td>
                          <td>{signed(row.net_direct_value, 3)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="cc-muted cc-small">Managerial view only; it is not a separate scorecard weight. Market and supply effects are in the bridges.</p>
                </>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

function StatementsWithPicker({ history }) {
  const closed = [...(history || [])].reverse();
  const [selected, setSelected] = useState(closed[0]?.round ?? null);
  const record = closed.find((row) => row.round === selected) || closed[0];
  return (
    <div>
      {closed.length > 1 && (
        <label className="cc-select-row">
          <span>Round</span>
          <select value={record?.round ?? ""} onChange={(event) => setSelected(Number(event.target.value))}>
            {closed.map((row) => <option key={row.round} value={row.round}>Round {row.round}</option>)}
          </select>
        </label>
      )}
      <StatementTables record={record} />
    </div>
  );
}

function ScoreDelta({ value }) {
  const tone = value > 0 ? "is-up" : value < 0 ? "is-down" : "";
  return <span className={`cc-delta ${tone}`}>{signed(value, 4)}</span>;
}

export function ShareBridgeView({ record }) {
  const total = record?.bridges?.share?.total || {};
  const segments = record?.bridges?.share?.segments || {};
  return (
    <div>
      <h3>Why share changed</h3>
      <p className="cc-muted">
        Total share change {signed(total.actual_delta, 4)}. The bridge splits your move from rivals, incumbents, customer inertia and market mix.
      </p>
      <div className="cc-bridge-cards">
        {[
          ["Your offer", total.own, "Your price, product and service improvements"],
          ["Rival teams", total.rival_teams, "Competing teams moving at the same time"],
          ["Incumbents", total.incumbents, "Meridian and Atlas improving their offer"],
          ["Customer inertia", total.inertia, "Customers staying with last round's choice"],
          ["Market mix", total.mix_residual, "Segment mix and demand shifts"],
        ].map(([name, value, hint]) => (
          <article key={name} className="cc-bridge-card">
            <span className="cc-muted cc-small">{name}</span>
            <strong><ScoreDelta value={value || 0} /></strong>
            <span className="cc-muted cc-small">{hint}</span>
          </article>
        ))}
      </div>
      <table className="cc-table cc-table--numbers">
        <thead>
          <tr><th>Segment</th><th>Share last round</th><th>Share now</th><th>Your move</th><th>Rivals</th><th>Incumbents</th><th>Inertia</th><th>Change</th></tr>
        </thead>
        <tbody>
          {Object.entries(segments).map(([segment, row]) => (
            <tr key={segment}>
              <td>{segment.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</td>
              <td>{pct(row.share_prev)}</td><td>{pct(row.share)}</td>
              <td>{signed(row.own, 4)}</td><td>{signed(row.rival_teams, 4)}</td>
              <td>{signed(row.incumbents, 4)}</td><td>{signed(row.inertia, 4)}</td>
              <td><ScoreDelta value={row.actual_delta} /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="cc-muted cc-small">
        Segment demand moved by {signed(record?.bridges?.demand?.delta ?? 0, 1)} MWh:
        market pool growth {signed(record?.bridges?.demand?.pool_growth ?? 0, 1)} and share change {signed(record?.bridges?.demand?.share_effect ?? 0, 1)}.
      </p>
    </div>
  );
}

export function PlBridgeView({ record }) {
  const bridge = record?.bridges?.pl || {};
  return (
    <div>
      <h3>Profit bridge</h3>
      <p className="cc-muted">Change from last round. Recurring operating profit excludes one-off transformation and change costs.</p>
      <table className="cc-table cc-table--numbers">
        <thead><tr><th>Line</th><th>Change vs last round</th></tr></thead>
        <tbody>
          {Object.entries(bridge).filter(([key]) => key !== "check").map(([key, value]) => {
            const found = INCOME_LABELS.find(([code]) => code === key);
            return <tr key={key}><td>{found ? found[1] : label({}, key)}</td><td>{signed(value)}</td></tr>;
          })}
        </tbody>
      </table>
    </div>
  );
}

function DecisionTrace({ record, competition }) {
  const trace = record?.decision_trace || {};
  const decisions = [
    ...(trace.buys || []).map((row) => `${label(competition.option_names, row.option)} — goes live round ${row.go_live}; capital cost ${money(row.gross_cost)}`),
    ...(trace.data_actions || []).map((row) => `${row.action} on ${row.entity} records`),
    ...(trace.programs || []).map((key) => `Programme committed: ${label({}, key)}`),
    ...(trace.hires || []).map((row) => `${row.units} ${row.kind} hire(s)`),
    ...(trace.training_targets || []).map((row) => `Training on ${label(competition.option_names, row.target)}: ${pct(row.train, 0)} coverage`),
    ...(trace.strategy ? [`Strategy set to ${trace.strategy}`] : []),
    ...(trace.objectives ? [`Objectives: ${trace.objectives.join(", ")}`] : []),
  ];
  if (!decisions.length) return <p className="cc-muted">No decisions were saved for this round.</p>;
  return <ul className="cc-notes">{decisions.map((text, index) => <li key={index}>{text}</li>)}</ul>;
}

function SituationBrief({ competition, context, onClose }) {
  const rules = competition.strategy_rules || {};
  const objectives = competition.strategy_fit?.objectives || [];
  const checklist = [
    ["Confirm your strategy and objectives", "/strategy", objectives.length ? `${competition.strategy_fit.strategy_name} · ${objectives.length} objective(s)` : "Not chosen yet"],
    ["Review your data", "/data", "Govern, cleanse and audit records"],
    ["Plan applications and infrastructure", "/applications", "Choose systems that fit your strategy"],
    ["Plan rollout and adoption", "/rollout", "Training, cutover and support"],
    ["Check messages and choices", "/inbox", "Inbox requests and challenges"],
    ["Advance the round", "/debrief", "See results and the debrief"],
  ];
  return (
    <section className="cc-card cc-brief" aria-label="Situation brief">
      <div className="cc-head-row">
        <div>
          <p className="cc-eyebrow">Round 1 situation brief</p>
          <h2>Your starting position</h2>
          <p className="cc-muted">
            Every firm starts from the same inherited battery operation and the same balanced-scorecard yardstick.
            Incumbents begin with different strengths and market shares. Your choices decide where you compete and how capabilities become results.
          </p>
        </div>
        <button type="button" className="cc-button cc-button--ghost" onClick={onClose}>Dismiss brief</button>
      </div>
      <div className="cc-brief-grid">
        <article>
          <h3>Opening baseline</h3>
          <p className="cc-big">{pct(competition.baseline?.opening_index ?? competition.baseline?.common_index)}</p>
          <p className="cc-muted">Firm index at the opening position on the shared scorecard. Teams with identical starting profiles begin level.</p>
          <div className="cc-budget-line">Transformation budget each round: <strong>{context?.transformation?.budget?.per_round_text || "—"}</strong></div>
        </article>
        <article>
          <h3>Your strategy</h3>
          <p className="cc-big">{competition.strategy_fit?.strategy_name || "Not chosen"}</p>
          <p className="cc-muted">
            {objectives.length
              ? `Objectives: ${objectives.map((item) => item.name).join(", ")}. Fit: ${pct(competition.strategy_fit?.objective_coherence, 0)}.`
              : "Choose a strategy and up to three IS objectives on the Strategy screen before you commit your first plan."}
          </p>
          <p className="cc-muted cc-small">
            Strategy is free to set through round {rules.free_through_round ?? 2}; one paid change is allowed from round {(rules.free_through_round ?? 2) + 1} to {rules.change_until_round ?? 5}, and it locks from round {rules.lock_round ?? 6}.
          </p>
        </article>
        <article>
          <h3>What to review before round 1</h3>
          <ul className="cc-checklist">
            {checklist.map(([text, href, hint]) => (
              <li key={text}><a href={href}>{text}</a><span className="cc-muted cc-small">{hint}</span></li>
            ))}
          </ul>
        </article>
      </div>
    </section>
  );
}

function StrategyFitPanel({ competition, transformation, instanceId, onData }) {
  const fit = competition.strategy_fit || {};
  const catalog = competition.strategy_catalog || [];
  const rules = competition.strategy_rules || {};
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [tab, setTab] = useState("strategy");
  const round = competition.round || 1;
  const currentKey = fit.strategy;
  const pendingKey = transformation?.strategy?.pending_key || "";
  const strategies = transformation?.strategies || [];
  const lockedFrom = rules.lock_round ?? 6;
  const canChange = round < lockedFrom;
  const fitObjectiveKeys = (fit.objectives || []).map((item) => item.key).join("|");
  const [selectedObjectives, setSelectedObjectives] = useState(() => (fit.objectives || []).map((item) => item.key));
  useEffect(() => {
    setSelectedObjectives(fitObjectiveKeys ? fitObjectiveKeys.split("|") : []);
  }, [fit.strategy, transformation?.revision, fitObjectiveKeys]);

  function toggleObjective(key) {
    setNotice(""); setError("");
    setSelectedObjectives((current) => {
      if (current.includes(key)) return current.filter((item) => item !== key);
      if (current.length >= 3) return current;
      return [...current, key];
    });
  }

  async function saveObjectives() {
    if (selectedObjectives.length < 1 || selectedObjectives.length > 3) {
      setError("Choose between one and three IS objectives.");
      return;
    }
    setBusy("objectives"); setError(""); setNotice("");
    try {
      const existing = (transformation?.decisions || []).filter((command) => command && command.op !== "model_objectives");
      const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
        expected_revision: transformation.revision ?? 0,
        commands: [...existing, { key: "objectives_current", op: "model_objectives", objectives: selectedObjectives }],
      });
      onData(response.data);
      setNotice("IS objectives saved. Fit and coherence have been updated.");
    } catch (err) {
      setError(errorMessage(err, "The IS objectives could not be saved."));
    } finally {
      setBusy("");
    }
  }

  async function changeStrategy(key) {
    if (!instanceId || key === currentKey) return;
    setBusy(key); setError(""); setNotice("");
    try {
      const existing = (transformation?.decisions || []).filter((command) => command && command.op !== "model_strategy");
      const response = await apiClient.patch(`/instances/${instanceId}/transformation`, {
        expected_revision: transformation.revision ?? 0,
        commands: [...existing, { key: "strategy_current", op: "model_strategy", strategy: key }],
      });
      onData(response.data);
      setNotice(`Strategy saved for this round: ${label({}, key)}.`);
    } catch (err) {
      setError(errorMessage(err, "The strategy could not be saved."));
    } finally {
      setBusy("");
    }
  }

  return (
    <section className="cc-card" aria-label="Strategy and objective fit">
      <div className="cc-head-row">
        <div>
          <p className="cc-eyebrow">Strategy and objectives</p>
          <h2>{fit.strategy_name || "Strategy not chosen"}</h2>
          <p className="cc-muted">{fit.note}</p>
        </div>
        <div className="cc-fit-score">
          <span className="cc-muted cc-small">Objective fit</span>
          <strong>{pct(fit.objective_coherence, 0)}</strong>
        </div>
      </div>
      <div className="cc-tabs" role="tablist" aria-label="Strategy sections">
        <button type="button" role="tab" aria-selected={tab === "strategy"} className={`cc-tab ${tab === "strategy" ? "is-on" : ""}`}
                onClick={() => setTab("strategy")}>Strategy</button>
        <button type="button" role="tab" aria-selected={tab === "objectives"} className={`cc-tab ${tab === "objectives" ? "is-on" : ""}`}
                onClick={() => setTab("objectives")}>Objectives</button>
      </div>
      {tab === "strategy" ? (
        <div className="cc-strategy-pane">
          <h3>Change strategy</h3>
          <p className="cc-muted cc-small">
            Setting a strategy is free through round {rules.free_through_round ?? 2}. One paid change (cost {money(rules.change_cost_after_free ?? 0.48)}) is allowed from round {(rules.free_through_round ?? 2) + 1} to {rules.change_until_round ?? 5}; it locks from round {lockedFrom}.
            A paid change delays the full effect of your strategy for {rules.disruption_rounds ?? 2} rounds.
          </p>
          <div className="cc-strategy-grid">
            {catalog.map((row) => {
              const selected = row.key === currentKey;
              const pending = row.key === pendingKey;
              return (
                <article key={row.key} className={`cc-strategy-card ${selected ? "is-selected" : ""}`}>
                  <div>
                    <strong>{row.name}</strong>
                    {selected ? <span className="cc-chip">current</span> : null}
                    {pending && !selected ? <span className="cc-chip">pending</span> : null}
                  </div>
                  <p className="cc-muted cc-small">{row.summary}</p>
                  <button type="button" className="cc-button" disabled={!canChange || busy === row.key || selected}
                          onClick={() => changeStrategy(row.key)}>
                    {selected ? "Current strategy" : busy === row.key ? "Saving…" : canChange ? "Set this strategy" : "Locked"}
                  </button>
                </article>
              );
            })}
          </div>
          {!canChange ? <p className="cc-muted cc-small">The strategy is locked from round {lockedFrom}; your portfolio and objectives still shape your results.</p> : null}
          {strategies.length ? null : <p className="cc-muted cc-small">Strategy options load with this section.</p>}
        </div>
      ) : (
        <div className="cc-objectives-pane">
          <h3>Objective fit with this strategy</h3>
          <p className="cc-muted cc-small">Select up to three IS objectives. Their fit with the current strategy and each other shapes what the portfolio delivers.</p>
          <div className="cc-table-wrap">
            <table className="cc-table">
              <thead><tr><th>Objective</th><th>Fit</th><th>What it steers</th></tr></thead>
              <tbody>
                {(competition.objective_catalog || []).map((row) => (
                  <tr key={row.key}>
                    <td>
                      <button type="button" className={`cc-objective-toggle ${selectedObjectives.includes(row.key) ? "is-selected" : ""}`}
                              aria-pressed={selectedObjectives.includes(row.key)} onClick={() => toggleObjective(row.key)}>
                        {selectedObjectives.includes(row.key) ? "Selected" : "Select"}
                      </button>
                      {row.name}
                    </td>
                    <td><div className="cc-fit-cell"><Bar value={row.fit} /><span>{pct(row.fit, 0)}</span></div></td>
                    <td className="cc-muted">{row.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="cc-objective-actions">
            <span className="cc-muted cc-small">{selectedObjectives.length} of 3 objectives selected</span>
            <button type="button" className="cc-button" disabled={busy === "objectives" || selectedObjectives.length < 1}
                    onClick={saveObjectives}>
              {busy === "objectives" ? "Saving…" : "Save IS objectives"}
            </button>
          </div>
        </div>
      )}
      {error ? <p className="cc-alert" role="alert">{error}</p> : null}
      {notice ? <p className="cc-notice" role="status">{notice}</p> : null}
      <h3>Why strategy matters</h3>
      <p className="cc-muted">
        Your strategy does not change the scorecard weights. It changes which customers you attract, how well each
        objective and system fits, how your commercial team prices, and how strongly capabilities turn into results.
        A mismatched objective or portfolio weakens the effect of every purchase.
      </p>
    </section>
  );
}

export function IndustryBoard({ competition }) {
  const sorted = useMemo(() => [...(competition.industry_board || [])].sort((a, b) => {
    if (a.firm_score === null || a.firm_score === undefined) return 1;
    if (b.firm_score === null || b.firm_score === undefined) return -1;
    const scoreA = Number(a.firm_score) || 0;
    const scoreB = Number(b.firm_score) || 0;
    if (Math.abs(scoreA - scoreB) > 1e-9) return scoreB - scoreA;
    return (Number(b.share) || 0) - (Number(a.share) || 0);
  }), [competition.industry_board]);
  const teamRows = (competition.industry_board || []).filter((row) => row.kind === "team");
  const profiledCount = teamRows.filter((row) => row.opening_profile).length;
  const genericCount = teamRows.length - profiledCount;
  const boardNote = profiledCount === 0
    ? "Same balanced scorecard for every firm. Every team starts from the neutral opening portfolio on the shared scorecard scales and weights."
    : genericCount === 0
      ? "Same balanced scorecard for every firm. Each company's opening index reflects its own segment positions, products, price points, revenues and cost structures; identical starting profiles begin level."
      : "Same balanced scorecard for every firm. Named companies open with their own segment positions, products, price points, revenues and cost structures; generic teams use the neutral opening portfolio.";
  return (
    <section className="cc-card" aria-label="Industry board">
      <div className="cc-head-row">
        <div>
          <p className="cc-eyebrow">Industry board</p>
          <h3>Where every firm stands</h3>
          <p className="cc-muted cc-small">{boardNote}</p>
        </div>
      </div>
      <div className="cc-table-wrap">
        <table className="cc-table cc-table--numbers">
          <thead>
            <tr>
              <th>Firm and market position</th><th>Type</th><th>Strategy</th>
              <th>Share start</th><th>Share now</th><th>Revenue</th><th>Op margin</th>
              <th>Firm index</th><th>Rank / standing</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((row) => (
              <tr key={row.key} className={row.is_current_team ? "cc-row-self" : ""}>
                <td>
                  <strong>{row.name}</strong>{row.is_current_team ? <span className="cc-chip">you</span> : null}
                  {row.kind === "team" && row.opening_label ? (
                    <span className="cc-board-role">{row.opening_label}</span>
                  ) : null}
                  {(row.segments || []).length > 0 && (
                    <div className="cc-board-segments">
                      {(row.segments || []).map((seg) => (
                        <span key={seg.key} className={`cc-seg-chip ${seg.exclusive ? "is-exclusive" : ""}`}>
                          {seg.name} {pct(seg.share, 0)} · {seg.price_position}{seg.exclusive ? " ★ exclusive" : ""}
                        </span>
                      ))}
                    </div>
                  )}
                </td>
                <td>{row.kind === "incumbent" ? "Incumbent" : "Team"}</td>
                <td>{row.kind === "incumbent" ? "Incumbent offer" : row.strategy_label || label({}, row.strategy)}</td>
                <td>{pct(row.start_share)}</td>
                <td>{pct(row.share)}</td>
                <td>{row.revenue === null || row.revenue === undefined ? "—" : money(row.revenue)}</td>
                <td>{row.op_margin === null || row.op_margin === undefined ? "—" : pct(row.op_margin)}</td>
                <td>{row.firm_score === null || row.firm_score === undefined ? "—" : pct(row.firm_score)}</td>
                <td>{row.kind === "incumbent" ? "Non-player leader" : `${row.rank ? `#${row.rank}` : "—"} · ${row.competitive_advantage?.label || "—"}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {competition.latest ? (
        <p className="cc-muted cc-small">
          Scores and standing use the same scorecard scales and weights for every firm, measured from each firm&apos;s own opening position.
        </p>
      ) : (
        <p className="cc-muted cc-small">
          Round 1 has not closed yet; the board shows each company&apos;s opening portfolio, price points and opening scorecard index.
        </p>
      )}
    </section>
  );
}

export function StakeholderStrip({ competition }) {
  const groups = competition.stakeholder_strip || [];
  return (
    <section className="cc-card" aria-label="Stakeholders">
      <div className="cc-head-row">
        <div>
          <p className="cc-eyebrow">Stakeholders</p>
          <h3>What each group is experiencing</h3>
        </div>
      </div>
      <div className="cc-stakeholder-grid">
        {groups.map((group) => (
          <article key={group.key} className="cc-stakeholder-card">
            <h4>{group.label}</h4>
            <p className="cc-stakeholder-status">{group.status}</p>
            <ul>
              {(group.metrics || []).map((metric) => (
                <li key={metric.key}><span>{metric.label}</span><strong>{metric.text}</strong></li>
              ))}
            </ul>
            {group.key === "customers" && (group.segments || []).length > 0 && (
              <div className="cc-mini-list">
                {group.segments.map((segment) => <span key={segment.key} className="cc-chip">{segment.name}: {pct(segment.share)}</span>)}
              </div>
            )}
            {group.key === "suppliers" && (group.suppliers || []).length > 0 && (
              <div className="cc-mini-list">
                {group.suppliers.map((supplier) => (
                  <span key={supplier.key} className={`cc-chip ${supplier.tight ? "cc-chip--warn" : ""}`}>
                    {label(competition.suppliers?.reduce((acc, row) => ({ ...acc, [row.key]: row.name }), {}), supplier.key)}: {pct(supplier.allocation_share)} of capacity
                  </span>
                ))}
              </div>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

function ExplanationDrawer({ kind, competition, record, onClose, onKind }) {
  if (!kind) return null;
  const latest = record;
  const title = {
    score: "Why the firm score moved",
    share: "Why market share moved",
    pl: "Why profit moved",
    units: "Internal adoption",
    suppliers: "Supplier allocation",
    statements: "Financial statements",
    kpi: kind?.kpi ? label(competition.kpi_names, kind.kpi) : "Measure detail",
  }[kind.kind] || "Explanation";
  const diagnostics = (latest?.diagnostics || []).map((note) => cleanText(note, competition));
  return (
    <div className="cc-drawer-backdrop" role="presentation" onClick={onClose}>
      <aside className="cc-drawer" role="dialog" aria-modal="true" aria-label={title} onClick={(event) => event.stopPropagation()}>
        <header className="cc-drawer-head">
          <div>
            <p className="cc-eyebrow">Explain</p>
            <h3>{title}</h3>
          </div>
          <button type="button" className="cc-button cc-button--ghost" onClick={onClose}>Close</button>
        </header>
        <div className="cc-drawer-body">
          {!latest ? <p className="cc-muted">No round has closed yet. This explanation appears after results are posted.</p> : null}
          {latest && kind.kind === "score" && <ScoreExplanation competition={competition} record={latest} onKind={onKind} />}
          {latest && kind.kind === "kpi" && <KpiExplanation competition={competition} record={latest} kpi={kind.kpi} onKind={onKind} />}
          {latest && kind.kind === "share" && <ShareBridgeView record={latest} />}
          {latest && kind.kind === "pl" && <PlBridgeView record={latest} />}
          {latest && kind.kind === "units" && (
            <>
              <p className="cc-muted">Internal units are the first customers of new capability. Adoption is capped by change capacity, support and licence coverage.</p>
              <div className="cc-table-wrap">
                <table className="cc-table cc-table--numbers">
                  <thead><tr><th>Unit</th><th>Using new way</th><th>Workaround</th><th>Potential</th><th>Available</th><th>Stalled</th><th>Unused</th><th>Trust</th><th>Change load</th><th>Fatigue</th></tr></thead>
                  <tbody>
                    {Object.entries(latest.units || {}).map(([unit, row]) => (
                      <tr key={unit}>
                        <td>{label(competition.unit_names, unit)}</td>
                        <td>{pct(row.adoption)}</td><td>{pct(row.workaround_share)}</td>
                        <td>{pct(row.potential)}</td><td>{pct(row.available)}</td>
                        <td>{pct(row.stalled)}</td><td>{pct(row.unused)}</td>
                        <td>{pct(row.trust, 0)}</td>
                        <td>{num(row.change_load, 0)} / {num(row.change_capacity, 0)}</td>
                        <td>{num(row.fatigue, 2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {latest && kind.kind === "suppliers" && (
            <>
              <p className="cc-muted">Suppliers share finite capacity. Your visibility, payment behaviour, stability and compliance decide your standing and terms.</p>
              <div className="cc-table-wrap">
                <table className="cc-table cc-table--numbers">
                  <thead><tr><th>Supplier</th><th>Capacity</th><th>Wanted</th><th>Allocated</th><th>Allocation share</th><th>Standing</th><th>Price multiplier</th><th>Market</th></tr></thead>
                  <tbody>
                    {Object.entries(latest.suppliers || {}).map(([key, row]) => {
                      const supplier = (competition.suppliers || []).find((item) => item.key === key);
                      return (
                        <tr key={key}>
                          <td>{supplier?.name || label({}, key)}</td>
                          <td>{num(row.capacity, 0)}</td><td>{num(row.want, 1)}</td><td>{num(row.allocation, 1)}</td>
                          <td>{pct(row.allocation_share)}</td><td>{num(row.standing, 2)}</td>
                          <td>{num(row.price_multiplier, 3)}</td><td>{row.tight ? "Tight" : "Available"}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {latest && kind.kind === "statements" && <StatementTables record={latest} />}
          {latest && kind.kind !== "statements" && (
            <>
              <h4>Why this moved — or did not</h4>
              {diagnostics.length ? <ul className="cc-notes">{diagnostics.map((note, index) => <li key={index}>{note}</li>)}</ul>
                : <p className="cc-muted">No offsetting constraint or competitive drag was found this round.</p>}
            </>
          )}
        </div>
      </aside>
    </div>
  );
}

function ScoreExplanation({ competition, record, onKind }) {
  const bridge = record.bridges?.score || {};
  const latest = record;
  return (
    <div>
      <p className="cc-muted">
        Firm score {pct(latest.firm_score)} (previous {pct(bridge.previous_score)}; change {signed(bridge.delta, 4)}).
      </p>
      <div className="cc-bridge-cards">
        {Object.entries(bridge.perspective_contributions || {}).map(([key, value]) => (
          <article key={key} className="cc-bridge-card">
            <span className="cc-muted cc-small">{perspectiveName(key)}</span>
            <strong><ScoreDelta value={value} /></strong>
            <span className="cc-muted cc-small">Contribution to score change</span>
          </article>
        ))}
      </div>
      <h4>Measure drivers</h4>
      <p className="cc-muted cc-small">Select a measure to see its current value, scale position and contribution.</p>
      <table className="cc-table cc-table--numbers">
        <thead><tr><th>Measure</th><th>Raw value</th><th>Scale position</th><th>Contribution</th><th /></tr></thead>
        <tbody>
          {(bridge.kpi_contributions || []).map((row) => (
            <tr key={row.kpi} className="cc-row-click" onClick={() => onKind({ kind: "kpi", kpi: row.kpi })}>
              <td>{label(competition.kpi_names, row.kpi)}<br /><span className="cc-muted cc-small">{perspectiveName(row.perspective)}</span></td>
              <td>{num(row.raw, 3)}</td>
              <td>{pct(row.index, 0)} <span className="cc-muted cc-small">({signed(row.delta_index, 3)})</span></td>
              <td><ScoreDelta value={row.contribution} /></td>
              <td><button type="button" className="cc-button cc-button--ghost" onClick={(event) => { event.stopPropagation(); onKind({ kind: "kpi", kpi: row.kpi }); }}>Why?</button></td>
            </tr>
          ))}
        </tbody>
      </table>
      <h4>Standing</h4>
      <p className="cc-muted">
        Rank {latest.rank ?? "—"} · {latest.competitive_advantage?.label || "—"} · share {pct(latest.share)} ·
        {" "}market pool demand {num(latest.ops?.demand_potential, 1)} MWh · sold {num(latest.ops?.sold, 1)} MWh.
      </p>
      {latest.value_ledger && Object.keys(latest.value_ledger).length > 0 && (
        <>
          <h4>Managerial value of live systems</h4>
          <table className="cc-table cc-table--numbers">
            <thead><tr><th>System</th><th>Direct value</th><th>Round cost</th><th>Net</th></tr></thead>
            <tbody>
              {Object.values(latest.value_ledger).map((row) => (
                <tr key={row.option}>
                  <td>{label(competition.option_names, row.option)}</td>
                  <td>{num(row.direct_value, 3)}</td>
                  <td>{num(row.round_cost, 3)}</td>
                  <td>{signed(row.net_direct_value, 3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="cc-muted cc-small">Managerial view only; market and supply effects are in the bridges.</p>
        </>
      )}
    </div>
  );
}

function KpiExplanation({ competition, record, kpi, onKind }) {
  const row = (record.bridges?.score?.kpi_contributions || []).find((item) => item.kpi === kpi);
  const spec = competition.kpi_names?.[kpi] ? { name: competition.kpi_names[kpi] } : {};
  const value = record.kpis?.[kpi];
  const index = record.kpi_indices?.[kpi];
  return (
    <div>
      <h4>{spec.name || label({}, kpi)}</h4>
      <div className="cc-bridge-cards">
        <article className="cc-bridge-card"><span className="cc-muted cc-small">Current value</span><strong>{num(value, 3)}</strong></article>
        <article className="cc-bridge-card"><span className="cc-muted cc-small">Scale position</span><strong>{pct(index, 0)}</strong></article>
        <article className="cc-bridge-card"><span className="cc-muted cc-small">Change in position</span><strong>{signed(row?.delta_index ?? 0, 3)}</strong></article>
        <article className="cc-bridge-card"><span className="cc-muted cc-small">Score effect</span><strong>{signed(row?.contribution ?? 0, 4)}</strong></article>
      </div>
      <p className="cc-muted">
        {perspectiveName(row?.perspective)} perspective. A measure at its scale floor or ceiling cannot move the score further even if the underlying result improves.
      </p>
      {row ? (
        <>
          <p className="cc-muted cc-small">Previous position {pct(row.previous_index, 0)} → current {pct(row.index, 0)}.</p>
          <button type="button" className="cc-button cc-button--ghost" onClick={() => onKind({ kind: "score" })}>Back to score drivers</button>
        </>
      ) : null}
    </div>
  );
}

export default function CompetitionCockpit({ view, context }) {
  const transformation = context?.transformation;
  const competition = transformation?.competition;
  const [localView, setLocalView] = useState(transformation);
  const [drawer, setDrawer] = useState(null);
  const [briefOpen, setBriefOpen] = useState(false);
  useEffect(() => {
    setLocalView(transformation);
  }, [transformation]);
  const active = localView?.competition || competition;
  const instanceId = context?.instance?.instance_id;
  const round = active?.round || context?.instance?.current_round || 1;
  const latest = active?.latest;
  const briefContext = useMemo(() => ({ ...context, transformation: localView }), [context, localView]);

  useEffect(() => {
    if (!active?.enabled) return;
    let dismissed = false;
    try {
      dismissed = window.localStorage.getItem(`mis-sim:brief:${instanceId}:${active.team_key}`) === "1";
    } catch { /* storage unavailable: show brief */ }
    setBriefOpen(round <= 1 && !dismissed);
  }, [active?.enabled, active?.team_key, instanceId, round]);

  if (!active?.enabled) return null;
  if (!["dashboard", "strategy"].includes(view)) return null;

  const dismissBrief = () => {
    setBriefOpen(false);
    try {
      window.localStorage.setItem(`mis-sim:brief:${instanceId}:${active.team_key}`, "1");
    } catch { /* storage unavailable */ }
  };
  const openDrawer = (value) => setDrawer(value);
  const myBoard = (active.industry_board || []).find((row) => row.is_current_team);
  const currentScore = latest?.firm_score ?? active.baseline?.opening_index ?? active.baseline?.common_index;
  const ranking = myBoard?.rank ? `Rank ${myBoard.rank}` : "Full competition report";
  return (
    <div className="cc-cockpit" data-competition-cockpit>
      <div className="cc-topbar">
        <div className="cc-topbar-main">
          <span className="cc-eyebrow">Competition cockpit</span>
          <strong>{view === "dashboard" ? `Round ${active.round} of ${active.total_rounds}` : pct(currentScore)}</strong>
          <span className="cc-muted">{ranking} · share {pct(latest?.share ?? myBoard?.start_share)}</span>
          <span className="cc-muted cc-small">Budget left {context?.transformation?.budget?.available_text || "—"}</span>
        </div>
        <div className="cc-topbar-actions">
          <button type="button" className="cc-button cc-button--ghost" onClick={() => setBriefOpen(true)}>Situation brief</button>
          <button type="button" className="cc-button cc-button--ghost" onClick={() => openDrawer({ kind: "score" })}>Explain score</button>
          <button type="button" className="cc-button cc-button--ghost" onClick={() => openDrawer({ kind: "share" })}>Share bridge</button>
          <button type="button" className="cc-button cc-button--ghost" onClick={() => openDrawer({ kind: "pl" })}>Profit bridge</button>
          <button type="button" className="cc-button cc-button--ghost" onClick={() => openDrawer({ kind: "statements" })}>Statements</button>
          <button type="button" className="cc-button cc-button--ghost" onClick={() => openDrawer({ kind: "units" })}>Internal adoption</button>
          <button type="button" className="cc-button cc-button--ghost" onClick={() => openDrawer({ kind: "suppliers" })}>Suppliers</button>
        </div>
      </div>

      {view === "strategy" && (
        <StrategyFitPanel competition={active} transformation={localView} instanceId={instanceId}
                          onData={(next) => setLocalView(next)} />
      )}

      {view === "dashboard" && (
        <>
          {briefOpen && <SituationBrief competition={active} context={briefContext} onClose={dismissBrief} />}
          <CompetitionDashboardCharts competition={active} onOpenDrawer={openDrawer} />
          {!latest && (
            <section className="cc-card">
              <h3>Round 1 is open</h3>
              <p className="cc-muted">
                No market round has closed yet. Confirm your strategy and objectives, review your data and systems, save your plan,
                and lock the sheet when ready. After the round closes, this cockpit explains what moved and what did not.
              </p>
            </section>
          )}
          {latest && (
            <section className="cc-card" aria-label="Score summary">
              <div className="cc-head-row">
                <div>
                  <p className="cc-eyebrow">Round {latest.round} results</p>
                  <h2>{pct(latest.firm_score)} firm index · rank {latest.rank ?? "—"} · {latest.competitive_advantage?.label || "Standing"}</h2>
                  <p className="cc-muted">Shared scorecard, relative to your own starting baseline and peer firms.</p>
                </div>
                <button type="button" className="cc-button" onClick={() => openDrawer({ kind: "score" })}>Why did my score move?</button>
              </div>
              <div className="cc-perspective-grid">
                {["financial", "customer", "internal", "learning"].map((key) => (
                  <article key={key}>
                    <span className="cc-muted cc-small">{perspectiveName(key)}</span>
                    <strong>{pct(latest.perspectives?.[key])}</strong>
                    <Bar value={latest.perspectives?.[key]} />
                  </article>
                ))}
              </div>
              <div className="cc-kpi-grid">
                {Object.entries(latest.kpis || {}).map(([key, value]) => {
                  const row = (latest.bridges?.score?.kpi_contributions || []).find((item) => item.kpi === key);
                  return (
                    <button key={key} type="button" className="cc-kpi" onClick={() => openDrawer({ kind: "kpi", kpi: key })}>
                      <span className="cc-muted cc-small">{label(active.kpi_names, key)}</span>
                      <strong>{num(value, key === "cost_kwh" ? 1 : 3)}</strong>
                      <span className="cc-muted cc-small">scale {pct(latest.kpi_indices?.[key], 0)} · {signed(row?.contribution ?? 0, 3)}</span>
                    </button>
                  );
                })}
              </div>
              {(latest.in_flight || []).length > 0 && (
                <p className="cc-muted cc-small">
                  In flight: {(latest.in_flight || []).map((row) => `${label(active.option_names, row.option)} (goes live round ${row.go_live})`).join(" · ")}.
                </p>
              )}
            </section>
          )}
          <IndustryBoard competition={active} />
          <StakeholderStrip competition={active} />
        </>
      )}

      <ExplanationDrawer kind={drawer} competition={active} record={latest} onClose={() => setDrawer(null)} onKind={setDrawer} />
    </div>
  );
}
