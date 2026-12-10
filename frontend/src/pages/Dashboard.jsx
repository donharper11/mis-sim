/* eslint-disable react/prop-types */
import { StatusBadge } from "../components/index.js";
import { AdoptionBars, Sparkline, TrendChart } from "../components/DashboardCharts.jsx";

const scorecard = [
  ["financial", "Financial"],
  ["customer", "Customer"],
  ["internal_process", "Internal Process"],
  ["learning_growth", "Learning & Growth"],
];

// The dashboard API reports unit and strategy keys; show them as words.
function humanize(value) {
  if (typeof value !== "string") return value;
  const text = value.replace(/[_-]+/g, " ").trim();
  return text.replace(/\b(it|hr|ai)\b/gi, (m) => m.toUpperCase()).replace(/^\w/, (c) => c.toUpperCase());
}

function percent(value) {
  return typeof value === "number" && Number.isFinite(value)
    ? `${Math.round(value * 100)}%`
    : "—";
}

function TeamEmpty() {
  return (
    <section className="dashboard-empty" aria-live="polite">
      <h2>Your team has not entered the runtime yet</h2>
      <p>Results and unit responses will appear here after the first round is advanced.</p>
    </section>
  );
}

export default function Dashboard({ data }) {
  const team = data?.teams?.find((item) => item.id === data.selected_team_id) || data?.teams?.[0];
  if (!team) return <TeamEmpty />;
  const hasAttention = team.attention.length > 0;
  const history = team.history || [];
  const rounds = data.total_rounds || 6;
  const hasMargin = history.some((row) => typeof row.profit_margin === "number");
  const target = history.find((row) => typeof row.margin_target === "number")?.margin_target;
  return (
    <div className="dashboard-page">
      <section className="dashboard-context">
        <div>
          <p className="eyebrow">Where the business stands this round</p>
          <p className="dashboard-context__copy">{team.name} · {team.latest_result_round ? `Results through round ${team.latest_result_round}` : "No round results yet"}</p>
        </div>
        {team.strategy && <span className="dashboard-context__chip">{team.strategy_label || humanize(team.strategy)}</span>}
      </section>

      {hasAttention && (
        <section className="dashboard-attention" aria-labelledby="dashboard-attention-heading">
          <div className="dashboard-section-heading">
            <h2 id="dashboard-attention-heading">Needs attention</h2>
            <StatusBadge status="needs-attention" label={`${team.attention.length} open`} />
          </div>
          <ul>
            {team.attention.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </section>
      )}

      <section className="dashboard-trends" aria-label="Results by round">
        <TrendChart title="Firm score" subtitle="How much of its strategy the firm realised, 0–100." rounds={rounds}
          points={history.map((row) => ({ round: row.round, value: typeof row.firm_score === "number" ? row.firm_score * 100 : null }))}
          format={(v) => v.toFixed(0)} minValue={0} maxValue={100} />
        {hasMargin ? (
          <TrendChart title="Operating margin" subtitle="Profit as a share of the round's revenue, after IT costs, losses and process value." rounds={rounds}
            points={history.map((row) => ({ round: row.round, value: typeof row.profit_margin === "number" ? row.profit_margin * 100 : null }))}
            format={(v) => `${v.toFixed(1)}%`} reference={typeof target === "number" ? { value: target * 100, label: `Target ${(target * 100).toFixed(0)}%` } : null} />
        ) : (
          <TrendChart title="Capital spent" subtitle="Capital spent in each round." rounds={rounds}
            points={history.map((row) => ({ round: row.round, value: typeof row.capital_spend === "number" ? row.capital_spend / 1000 : null }))}
            format={(v) => `$${Math.round(v).toLocaleString()}k`} minValue={0} />
        )}
      </section>

      <div className="dashboard-grid">
        <section className="dashboard-chain" aria-labelledby="dashboard-chain-heading">
          <div className="dashboard-section-heading">
            <h2 id="dashboard-chain-heading">How each unit is responding</h2>
            <span className="dashboard-muted">{team.units.length} business units</span>
          </div>
          {team.units.length === 0 ? (
            <p className="dashboard-muted dashboard-empty-inline">Each unit&apos;s response appears here after the first round is advanced.</p>
          ) : team.units.map((unit) => (
            <article className="dashboard-unit" key={unit.key}>
              <h3>{humanize(unit.name)}{unit.people !== null ? ` · ${unit.people} people` : ""}</h3>
              <p><b>Running</b> {unit.running.length ? unit.running.join(", ") : "No applications yet"}</p>
              <p><b>Implemented</b> {unit.implemented.length ? unit.implemented.join(" · ") : "Nothing rolled out yet"}</p>
              <p><b>Responding</b> adoption {percent(unit.adoption)}{unit.process ? ` · process ${unit.process}` : ""}</p>
              <p><b>Contributing</b> {unit.contributing.length ? unit.contributing.join(", ") : "Not part of a process yet"}</p>
            </article>
          ))}
        </section>

        <aside className="dashboard-side">
          {team.units.length > 0 && <AdoptionBars units={team.units.map((unit) => ({ ...unit, name: humanize(unit.name) }))} />}
          <section className="dashboard-scorecard" aria-labelledby="dashboard-scorecard-heading">
            <h2 id="dashboard-scorecard-heading">Balanced Scorecard</h2>
            <div className="dashboard-scorecard__grid">
              {scorecard.map(([key, label]) => (
                <div className="dashboard-scorecard__tile" key={key}>
                  <span>{label}</span>
                  <strong>{percent(team.scorecard[key])}</strong>
                  <Sparkline label={label} values={history.map((row) => row.scorecard?.[key])} />
                </div>
              ))}
            </div>
          </section>
          <section className="dashboard-signals" aria-labelledby="dashboard-signals-heading">
            <div className="dashboard-section-heading">
              <h2 id="dashboard-signals-heading">Open signals</h2>
              <StatusBadge status={team.open_signals.length ? "needs-attention" : "complete"} label={`${team.open_signals.length} open`} />
            </div>
            {team.open_signals.length === 0 ? <p className="dashboard-muted">No open signal records.</p> : (
              <ul>
                {team.open_signals.map((signal) => <li key={`${signal.key}-${signal.first_shown_round || "now"}`}><strong>{signal.label || humanize(signal.key)}</strong>{signal.capability ? ` · ${signal.capability_label || humanize(signal.capability)}` : ""}</li>)}
              </ul>
            )}
          </section>
        </aside>
      </div>
    </div>
  );
}
