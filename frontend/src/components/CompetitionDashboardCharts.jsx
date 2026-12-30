/* eslint-disable react/prop-types */
import { useId, useMemo, useState } from "react";
import ScoreEvidence from "./ScoreEvidence.jsx";
import "./CompetitionDashboardCharts.css";

const SERIES_COLORS = [
  "#0C66E4", "#00A3BF", "#7B61FF", "#FF8B00", "#36B37E",
  "#E34935", "#6554C0", "#008DA6", "#97A0AF", "#FF5630",
];
const PERSPECTIVES = [
  ["financial", "Financial"],
  ["customer", "Customer"],
  ["internal", "Internal process"],
  ["learning", "Learning and growth"],
];

function clamp01(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return 0;
  return Math.max(0, Math.min(1, n));
}

function pct(value, digits = 1) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return `${(n * 100).toFixed(digits)}%`;
}

function signedPct(value, digits = 1) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "";
  return `${n >= 0 ? "+" : ""}${(n * 100).toFixed(digits)} pts`;
}

function money(value) {
  return typeof value === "number" && Number.isFinite(value) ? `$${value.toFixed(2)}M` : "—";
}

function metricNumber(point, mode) {
  if (!point) return null;
  const raw = mode === "share" ? point.share : (point.cumulative_score ?? point.firm_score);
  const n = Number(raw);
  return Number.isFinite(n) ? n : null;
}

function polar(cx, cy, r, angleDeg) {
  const rad = (angleDeg * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function arcPath(cx, cy, r, startAngle, endAngle) {
  const start = polar(cx, cy, r, startAngle);
  const end = polar(cx, cy, r, endAngle);
  const largeArc = Math.abs(endAngle - startAngle) > 180 ? 1 : 0;
  return `M ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${r} ${r} 0 ${largeArc} 1 ${end.x.toFixed(2)} ${end.y.toFixed(2)}`;
}

export function ScoreGauge({ value, opening, delta, roundLabel, rank, advantage, note = "" }) {
  const gradientId = useId().replace(/:/g, "");
  const fraction = clamp01(value);
  const cx = 142;
  const cy = 138;
  const radius = 104;
  const startAngle = 180;
  const endAngle = 360;
  const valueAngle = startAngle + (endAngle - startAngle) * fraction;
  const valueEnd = polar(cx, cy, radius, valueAngle);
  const track = arcPath(cx, cy, radius, startAngle, endAngle);
  const valueArc = fraction > 0.002 ? arcPath(cx, cy, radius, startAngle, valueAngle) : "";
  const ticks = [0, 25, 50, 75, 100].map((label) => {
    const angle = startAngle + (endAngle - startAngle) * (label / 100);
    const outer = polar(cx, cy, radius + 11, angle);
    const inner = polar(cx, cy, radius + 4, angle);
    const text = polar(cx, cy, radius + 23, angle);
    return { label, outer, inner, text };
  });
  return (
    <section className="dash-gauge-card" aria-label="Firm index gauge">
      <div className="dash-card-heading">
        <div>
          <p className="dash-eyebrow">Performance index</p>
          <h2>{rank && advantage === "Cumulative" ? "Cumulative performance index" : "Opening position"}</h2>
        </div>
        <span className="dash-round-chip">{roundLabel}</span>
      </div>
      <div className="dash-gauge-wrap">
        <svg viewBox="0 0 284 152" role="img" aria-label={`Firm index ${pct(fraction)}${rank ? `, rank ${rank}` : ""}`}>
          <defs>
            <linearGradient id={`gauge-${gradientId}`} x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#FF8B00" />
              <stop offset="55%" stopColor="#0C66E4" />
              <stop offset="100%" stopColor="#36B37E" />
            </linearGradient>
          </defs>
          <path d={track} fill="none" stroke="#EBECF0" strokeWidth="16" strokeLinecap="round" />
          {valueArc ? (
            <path d={valueArc} fill="none" stroke={`url(#gauge-${gradientId})`} strokeWidth="16" strokeLinecap="round" className="dash-gauge-arc" />
          ) : null}
          {ticks.map((tick) => (
            <g key={tick.label}>
              <line x1={tick.inner.x} y1={tick.inner.y} x2={tick.outer.x} y2={tick.outer.y} stroke="#C7CCD4" strokeWidth="1.5" />
              <text x={tick.text.x} y={tick.text.y + 3} textAnchor="middle" className="dash-gauge-tick">{tick.label}</text>
            </g>
          ))}
          <line x1={cx} y1={cy} x2={valueEnd.x} y2={valueEnd.y} stroke="#172B4D" strokeWidth="2.5" strokeLinecap="round" />
          <circle cx={cx} cy={cy} r="7" fill="#172B4D" stroke="#fff" strokeWidth="3" />
          <circle cx={valueEnd.x} cy={valueEnd.y} r="4" fill="#fff" stroke="#172B4D" strokeWidth="2" />
        </svg>
        <div className="dash-gauge-value">
          <strong>{pct(fraction)}</strong>
          <span>{advantage || "Firm index"}{rank ? ` · rank ${rank}` : ""}</span>
        </div>
      </div>
      <div className="dash-gauge-foot">
        <span>Opening {pct(opening)}</span>
        {delta != null && Number.isFinite(Number(delta)) ? (
          <span className={Number(delta) >= 0 ? "dash-up" : "dash-down"}>{signedPct(delta)} this round</span>
        ) : null}
      </div>
      {note ? <p className="dash-muted dash-small">{note}</p> : null}
    </section>
  );
}

export function MetricMeter({ label, value, delta, hint, tone = "blue", compact = false }) {
  const pctValue = clamp01(value);
  return (
    <div className={`dash-meter${compact ? " is-compact" : ""}`}>
      <div className="dash-meter-top">
        <span>{label}</span>
        <strong>{pct(pctValue)}</strong>
      </div>
      <div className="dash-meter-track" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(pctValue * 100)}>
        <span className={`dash-meter-fill tone-${tone}`} style={{ width: `${pctValue * 100}%` }} />
      </div>
      {(delta != null || hint) ? (
        <div className="dash-meter-sub">
          {delta != null && Number.isFinite(Number(delta)) ? <span className={Number(delta) >= 0 ? "dash-up" : "dash-down"}>{signedPct(delta)}</span> : null}
          {hint ? <span>{hint}</span> : null}
        </div>
      ) : null}
    </div>
  );
}

export function MultiFirmTrendChart({ competition }) {
  const [mode, setMode] = useState("score");
  const [focusKey, setFocusKey] = useState(null);
  const [hover, setHover] = useState(null);
  const series = useMemo(
    () => (mode === "share" ? competition.share_trend : competition.score_trend) || [],
    [mode, competition.share_trend, competition.score_trend],
  );
  const totalRounds = Math.max(1, Number(competition.total_rounds || 10));
  const currentRound = Math.max(1, Number(competition.round || 1));
  const closedRounds = Array.isArray(competition.closed_rounds) ? competition.closed_rounds : [];
  const maxClosed = closedRounds.length ? Math.max(...closedRounds) : 0;
  const openRound = maxClosed >= totalRounds ? null : Math.min(totalRounds, Math.max(currentRound, maxClosed + 1));
  const width = 760;
  const height = 286;
  const margin = { left: 48, right: 20, top: 20, bottom: 34 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const values = series.flatMap((entry) => (entry.points || []).map((point) => metricNumber(point, mode))).filter((n) => n != null);
  const rawMin = values.length ? Math.min(...values) : mode === "share" ? 0 : 0.1;
  const rawMax = values.length ? Math.max(...values) : 0.5;
  const domainMin = Math.max(0, Math.floor((rawMin - 0.06) * 10) / 10);
  const domainMax = Math.min(1, Math.ceil((rawMax + 0.06) * 10) / 10);
  const maxDomain = domainMax - domainMin > 0.05 ? domainMax : Math.min(1, domainMin + 0.2);
  const x = (round) => margin.left + (Number(round) / totalRounds) * plotW;
  const y = (value) => margin.top + (1 - (value - domainMin) / (maxDomain - domainMin || 1)) * plotH;
  const tickValues = [0, 0.25, 0.5, 0.75, 1].map((fraction) => domainMin + fraction * (maxDomain - domainMin));
  const xRounds = Array.from({ length: totalRounds + 1 }, (_, index) => index);
  const defaultReadout = useMemo(() => {
    const current = series.find((entry) => entry.is_current_team) || series[0];
    if (!current) return null;
    const point = [...(current.points || [])].reverse().find((item) => metricNumber(item, mode) != null);
    if (!point) return null;
    return { name: current.name, point, value: metricNumber(point, mode), isCurrent: current.is_current_team };
  }, [series, mode]);
  const readout = hover || defaultReadout;
  const title = mode === "share" ? "Market share by round — every firm" : "Cumulative index by round";
  const note = mode === "share"
    ? "Weighted market share across the four segments, including the two non-player incumbents."
    : "Round 0 shows the opening position. The cumulative index averages completed rounds from round 1 onward.";

  const toggle = (next) => {
    setMode(next);
    setFocusKey(null);
    setHover(null);
  };

  return (
    <section className="dash-trend-card" aria-label={title}>
      <div className="dash-card-heading">
        <div>
          <p className="dash-eyebrow">Trend</p>
          <h2>{title}</h2>
          <p className="dash-muted dash-small">{note}</p>
        </div>
        <div className="dash-toggle" role="group" aria-label="Trend metric">
          <button type="button" className={mode === "score" ? "is-on" : ""} aria-pressed={mode === "score"} onClick={() => toggle("score")}>Cumulative index</button>
          <button type="button" className={mode === "share" ? "is-on" : ""} aria-pressed={mode === "share"} onClick={() => toggle("share")}>Market share</button>
        </div>
      </div>
      <div className="dash-trend-readout" role="status" aria-live="polite">
        {readout ? (
          <>
            <strong>{readout.name}{readout.isCurrent ? " (you)" : ""}</strong>
            <span>Round {readout.point.round === 0 ? "0 · opening" : readout.point.round}</span>
            <strong>{pct(readout.value)}</strong>
            {mode === "score" && readout.point.rank ? <span>rank #{readout.point.rank}</span> : null}
          </>
        ) : (
          <span>No closed round yet. Opening positions are plotted at round 0.</span>
        )}
      </div>
      <div className="dash-trend-plot">
        <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={title}>
          {tickValues.map((tick) => (
            <g key={`y-${tick}`}>
              <line x1={margin.left} y1={y(tick)} x2={width - margin.right} y2={y(tick)} stroke="#EBECF0" strokeWidth="1" />
              <text x={margin.left - 8} y={y(tick) + 4} textAnchor="end" className="dash-axis-label">{pct(tick, 0)}</text>
            </g>
          ))}
          {xRounds.map((round) => (
            <g key={`x-${round}`}>
              <line x1={x(round)} y1={margin.top} x2={x(round)} y2={height - margin.bottom} stroke="#F4F5F7" strokeWidth="1" />
              <text x={x(round)} y={height - 12} textAnchor="middle" className="dash-axis-label">
                {round === 0 ? "Open" : `R${round}`}
              </text>
            </g>
          ))}
          {openRound != null ? (
            <g>
              <line x1={x(openRound)} y1={margin.top} x2={x(openRound)} y2={height - margin.bottom} stroke="#C7CCD4" strokeDasharray="4 4" strokeWidth="1.5" />
              <text x={x(openRound)} y={margin.top - 5} textAnchor="middle" className="dash-open-label">open</text>
            </g>
          ) : null}
          {series.map((entry, index) => {
            const color = entry.kind === "incumbent" ? "#8590A2" : SERIES_COLORS[index % SERIES_COLORS.length];
            const points = [...(entry.points || [])]
              .map((point) => ({ ...point, value: metricNumber(point, mode) }))
              .filter((point) => point.value != null)
              .sort((a, b) => a.round - b.round);
            if (!points.length) return null;
            const path = points.map((point, pointIndex) => `${pointIndex === 0 ? "M" : "L"} ${x(point.round).toFixed(2)} ${y(point.value).toFixed(2)}`).join(" ");
            const dim = focusKey != null && focusKey !== entry.key;
            const active = focusKey === entry.key;
            return (
              <g key={entry.key} opacity={dim ? 0.18 : 1} className={active ? "dash-series-active" : ""}>
                {points.length > 1 ? (
                  <path
                    d={path}
                    fill="none"
                    stroke={color}
                    strokeWidth={entry.is_current_team ? 3.6 : 2.2}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeDasharray={entry.kind === "incumbent" ? "6 5" : undefined}
                  />
                ) : null}
                {points.map((point) => (
                  <g key={`${entry.key}-${point.round}`}>
                    <circle
                      cx={x(point.round)}
                      cy={y(point.value)}
                      r={entry.is_current_team ? 5 : 3.5}
                      fill={entry.is_current_team ? "#fff" : color}
                      stroke={color}
                      strokeWidth={entry.is_current_team ? 2.5 : 1.5}
                      aria-label={`${entry.name}, round ${point.round === 0 ? "opening" : point.round}, ${pct(point.value)}`}
                      onMouseEnter={() => setHover({ name: entry.name, point, value: point.value, isCurrent: entry.is_current_team })}
                      onMouseLeave={() => setHover(null)}
                      onFocus={() => setHover({ name: entry.name, point, value: point.value, isCurrent: entry.is_current_team })}
                      onBlur={() => setHover(null)}
                    >
                      <title>{`${entry.name} · round ${point.round} · ${pct(point.value)}${mode === "score" && point.rank ? ` · rank ${point.rank}` : ""}`}</title>
                    </circle>
                  </g>
                ))}
              </g>
            );
          })}
        </svg>
      </div>
      <div className="dash-legend" aria-label="Firms in the trend chart">
        {series.map((entry, index) => {
          const color = entry.kind === "incumbent" ? "#8590A2" : SERIES_COLORS[index % SERIES_COLORS.length];
          const active = focusKey === entry.key;
          return (
            <button
              key={entry.key}
              type="button"
              className={`dash-legend-item${active ? " is-on" : ""}${entry.is_current_team ? " is-you" : ""}`}
              aria-pressed={active}
              onClick={() => setFocusKey(active ? null : entry.key)}
            >
              <span className="dash-legend-swatch" style={{ background: color }} />
              {entry.name}
              {entry.is_current_team ? <em>you</em> : null}
            </button>
          );
        })}
      </div>
    </section>
  );
}

export function FirmBarChart({ competition }) {
  const teams = (competition.score_trend || []).map((entry) => {
    const last = [...(entry.points || [])].reverse().find((point) => Number.isFinite(Number(point.firm_score)));
    return { ...entry, last };
  }).filter((entry) => entry.last);
  teams.sort((a, b) => (a.last.rank - b.last.rank) || Number(b.last.firm_score) - Number(a.last.firm_score));
  const latestRound = competition.latest?.round || 0;
  return (
    <section className="dash-bars-card" aria-label="Firm index bar chart">
      <div className="dash-card-heading">
        <div>
          <p className="dash-eyebrow">Market position</p>
          <h2>Industry Overview</h2>
          <p className="dash-muted dash-small">{latestRound ? `Cumulative index through round ${latestRound}.` : "Opening firm index; every student firm on the same scale."} Your firm is highlighted.</p>
        </div>
      </div>
      <div className="dash-bars" role="img" aria-label="Firm index by firm">
        {teams.map((entry, index) => {
          const value = clamp01(entry.last.cumulative_score ?? entry.last.firm_score);
          const color = entry.is_current_team ? "#0C66E4" : SERIES_COLORS[(index + 2) % SERIES_COLORS.length];
          return (
            <div key={entry.key} className={`dash-bar-row${entry.is_current_team ? " is-you" : ""}`}>
              <span className="dash-bar-rank">{index + 1}</span>
              <span className="dash-bar-name" title={entry.name}>{entry.name}{entry.is_current_team ? <em>you</em> : null}</span>
              <div className="dash-bar-track">
                <span className="dash-bar-fill" style={{ width: `${value * 100}%`, background: color }} />
              </div>
              <strong>{pct(value)}</strong>
            </div>
          );
        })}
      </div>
    </section>
  );
}

const KPI_KEYS = ["cost_kwh", "op_margin", "share", "nps", "on_time", "fill", "inventory_accuracy", "dq_index", "trained"];
const RATIO_KPIS = new Set(["op_margin", "share", "on_time", "fill", "inventory_accuracy", "dq_index", "trained"]);

function kpiValueText(key, raw) {
  if (typeof raw !== "number" || !Number.isFinite(raw)) return String(raw ?? "—");
  if (RATIO_KPIS.has(key)) return `${(raw * 100).toFixed(1)}%`;
  if (key === "nps") return `${raw.toFixed(0)} pts`;
  if (key === "cost_kwh") return `${raw.toFixed(1)} per kWh`;
  return raw.toFixed(2);
}

function firmKpiMeters(competition) {
  const latest = competition?.latest;
  const baseline = competition?.baseline || {};
  const values = latest?.kpis || baseline.kpis || {};
  const indices = latest?.kpi_indices || baseline.kpi_indices || {};
  return KPI_KEYS.filter((key) => values[key] != null).map((key) => ({
    key,
    label: competition?.kpi_names?.[key] || key.replaceAll("_", " "),
    value: indices[key],
    hint: `Value ${kpiValueText(key, values[key])}`,
  }));
}

export function FirmKpiMeters({ competition }) {
  const meters = firmKpiMeters(competition);
  if (!meters.length) return null;
  return (
    <section className="dash-kpi-card" aria-label="Firm performance measures">
      <div className="dash-card-heading">
        <div>
          <p className="dash-eyebrow">Firm performance measures</p>
          <h2>Where the operating measures sit on their scales</h2>
          <p className="dash-muted dash-small">Full marks is 100%; each measure is shown at its current scale position.</p>
        </div>
      </div>
      <div className="dash-kpi-meters">
        {meters.slice(0, 8).map((item, index) => (
          <MetricMeter key={item.key} label={item.label} value={item.value} hint={item.hint} tone={["blue", "teal", "orange", "purple", "green", "blue", "teal", "orange"][index % 8]} compact />
        ))}
      </div>
    </section>
  );
}

const STAKEHOLDER_GROUPS = [
  { key: "customers", label: "Customers", metric: "nps", metricLabel: "Customer advocacy (NPS)", note: "How customers view the firm's offer and service.", kind: "number", unit: "pts" },
  { key: "suppliers", label: "Suppliers", metric: "supplier_fill", metricLabel: "Supplier fill rate", note: "How reliably suppliers deliver and view the relationship.", kind: "percent", unit: "%" },
  { key: "employees", label: "Employees", metric: "trust", metricLabel: "Employee trust", note: "How employees view the firm and the changes underway.", kind: "percent", unit: "%" },
  { key: "internal_units", label: "Internal units", metric: "adoption", metricLabel: "Adoption of the new way", note: "Average share of work in the business units using new systems.", kind: "percent", unit: "%" },
  { key: "owners_board", label: "Owners and board", metric: "op_margin", metricLabel: "Operating margin", note: "How owners and the board see the firm's financial performance.", kind: "percent", unit: "%" },
  { key: "regulators_community", label: "Regulators and community", metric: "dq_index", metricLabel: "Data quality index", note: "How reliable the firm's data and controls look from outside.", kind: "percent", unit: "%" },
];

function formatStakeholderValue(group, value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  if (group.kind === "percent") return `${(value * 100).toFixed(group.metric === "op_margin" ? 1 : 0)}%`;
  return `${Math.round(value)} ${group.unit}`;
}

function StakeholderTrendChart({ group, points }) {
  const width = 360;
  const height = 158;
  const pad = { left: 38, right: 16, top: 14, bottom: 26 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;
  const recorded = points.filter((p) => typeof p.value === "number" && Number.isFinite(p.value));
  if (!recorded.length) return <p className="dash-muted dash-small">No data recorded.</p>;
  const values = recorded.map((p) => p.value);
  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const span = rawMax - rawMin || Math.max(Math.abs(rawMax), 0.1);
  const lo = group.kind === "percent" ? Math.max(0, rawMin - span * 0.18) : rawMin - span * 0.18;
  const hi = group.kind === "percent" ? Math.min(1, rawMax + span * 0.18) : rawMax + span * 0.18;
  const single = recorded.length === 1;
  const axisMax = Math.max(0, Number(recorded.at(-1)?.round) || 0);
  const x = (round) => (single ? pad.left + plotW / 2 : pad.left + (Number(round) / Math.max(1, axisMax)) * plotW);
  const y = (value) => pad.top + (1 - (value - lo) / (hi - lo || 1)) * plotH;
  const line = recorded.map((p, i) => `${i ? "L" : "M"}${x(p.round).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
  const area = `${line} L${x(recorded.at(-1).round).toFixed(1)},${(pad.top + plotH).toFixed(1)} L${x(recorded[0].round).toFixed(1)},${(pad.top + plotH).toFixed(1)} Z`;
  const ticks = [0, 0.5, 1].map((fraction) => lo + fraction * (hi - lo));
  const rounds = single ? [0] : Array.from({ length: axisMax + 1 }, (_, i) => i);
  const labelledRounds = new Set(single ? [0] : rounds.filter((round) => axisMax <= 5 || round === 0 || round === axisMax || round % 2 === 0));
  const last = recorded.at(-1);
  return (
    <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${group.label} by round: ${recorded.map((p) => `${p.round === 0 ? "opening" : `round ${p.round}`} ${formatStakeholderValue(group, p.value)}`).join(", ")}`}>
      {ticks.map((tick, index) => (
        <g key={index}>
          <line className="dash-grid-line" x1={pad.left} x2={width - pad.right} y1={y(tick)} y2={y(tick)} />
          <text className="dash-axis-label" x={pad.left - 8} y={y(tick)} dy="0.32em" textAnchor="end">{formatStakeholderValue(group, tick)}</text>
        </g>
      ))}
      {rounds.map((round) => (
        labelledRounds.has(round) ? (
          <text key={round} className="dash-axis-label" x={x(round)} y={height - 8} textAnchor="middle">{round === 0 ? "Open" : `R${round}`}</text>
        ) : null
      ))}
      <path className="dash-stakeholder-area" d={area} />
      <path className="dash-stakeholder-line" d={line} />
      {recorded.map((p) => (
        <circle key={p.round} className="dash-stakeholder-dot" cx={x(p.round)} cy={y(p.value)} r={p === last ? 4.5 : 3.2} />
      ))}
      <text className="dash-stakeholder-endlabel" x={Math.min(width - pad.right, x(last.round) + 8)} y={y(last.value) - 8} textAnchor={!single && last.round >= axisMax ? "end" : "start"}>{formatStakeholderValue(group, last.value)}</text>
    </svg>
  );
}

export function StakeholderTrends({ competition }) {
  const history = Array.isArray(competition?.stakeholder_history) ? competition.stakeholder_history : [];
  return (
    <div className="dash-stakeholder-trends" aria-label="Stakeholder trends">
      {STAKEHOLDER_GROUPS.map((group) => {
        const points = history.map((row) => ({
          round: Number(row.round),
          value: row.metrics?.[group.key]?.[group.metric],
        }));
        const recorded = points.filter((p) => typeof p.value === "number");
        const last = recorded.at(-1);
        const first = recorded[0];
        const change = last && first && recorded.length > 1 ? last.value - first.value : null;
        return (
          <section key={group.key} className="dash-stakeholder-card" aria-label={`${group.label} trend`}>
            <div className="dash-card-heading">
              <div>
                <p className="dash-eyebrow">{group.label}</p>
                <h3>{group.metricLabel}</h3>
              </div>
              <div className="dash-stakeholder-readout">
                <strong>{last ? formatStakeholderValue(group, last.value) : "—"}</strong>
                {change != null ? (
                  <span className={change >= 0 ? "dash-up" : "dash-down"}>{change >= 0 ? "+" : ""}{formatStakeholderValue(group, change)}</span>
                ) : null}
              </div>
            </div>
            <p className="dash-muted dash-small">{group.note}</p>
            <div className="dash-stakeholder-plot">
              <StakeholderTrendChart group={group} points={points} />
            </div>
            <details className="dash-stakeholder-table">
              <summary>Show as table</summary>
              <table className="detail-table">
                <thead><tr><th>Round</th><th>{group.metricLabel}</th></tr></thead>
                <tbody>
                  {recorded.map((p) => <tr key={p.round}><td>{p.round === 0 ? "Open" : `Round ${p.round}`}</td><td>{formatStakeholderValue(group, p.value)}</td></tr>)}
                </tbody>
              </table>
            </details>
          </section>
        );
      })}
    </div>
  );
}

export default function CompetitionDashboardCharts({ competition, onOpenReports }) {
  const latest = competition?.latest;
  const baseline = competition?.baseline || {};
  const history = competition?.history || [];
  const currentScore = latest?.firm_score ?? baseline.opening_index ?? baseline.common_index ?? 0;
  const previousScore = history.length > 1 ? history[history.length - 2]?.firm_score
    : (baseline.opening_index ?? baseline.common_index);
  const scoreDelta = latest && Number.isFinite(Number(previousScore)) ? Number(currentScore) - Number(previousScore) : null;
  const roundLabel = latest ? `After round ${latest.round}` : `Round ${competition?.round || 1}`;
  const perspectives = latest?.perspectives || baseline.perspectives || {};
  const previousPerspectives = history.length > 1 ? history[history.length - 2]?.perspectives : baseline.perspectives;
  const myBoard = (competition?.industry_board || []).find((row) => row.is_current_team);
  const currentShare = latest?.share ?? myBoard?.share ?? baseline.start_share ?? 0;
  const shareDelta = latest && history.length > 1 ? Number(currentShare) - Number(history[history.length - 2]?.share ?? 0) : null;
  const revenue = latest?.revenue ?? baseline.revenue ?? baseline.start_revenue;
  const operatingProfit = latest?.operating_profit ?? baseline.operating_profit;
  const rank = latest?.rank ?? baseline.rank ?? myBoard?.rank;
  return (
    <div className="dash-charts">
      <div className="dash-hero-grid">
        <ScoreGauge
          value={latest?.cumulative_score ?? currentScore}
          opening={baseline.opening_index ?? baseline.common_index}
          delta={history.length > 1 ? scoreDelta : null}
          roundLabel={roundLabel}
          rank={rank}
          advantage={latest ? "Cumulative" : "Opening"}
          note={latest ? "Latest round " + pct(currentScore) + " · Each completed round counts equally." : ""}
        />
        <MultiFirmTrendChart competition={competition} />
      </div>
      <div className="dash-mid-grid">
        <section className="dash-perspective-card" aria-label="Balanced Scorecard">
          <div className="dash-card-heading">
            <div>
              <p className="dash-eyebrow">Performance</p>
              <h2>Balanced Scorecard</h2>
              <p className="dash-muted dash-small">{latest ? `Scores after round ${latest.round}, on the shared balanced-scorecard scale.` : "Scores on the shared balanced-scorecard scale."}</p>
            </div>
            <button type="button" className="cc-button cc-button--ghost" aria-label="Open reports" onClick={() => onOpenReports?.()}>Open reports</button>
          </div>
          <div className="dash-perspective-meters">
            {PERSPECTIVES.map(([key, label], index) => (
              <MetricMeter
                key={key}
                label={label}
                value={perspectives?.[key]}
                delta={latest && previousPerspectives?.[key] != null ? Number(perspectives?.[key] || 0) - Number(previousPerspectives[key] || 0) : null}
                tone={["blue", "teal", "purple", "green"][index]}
              />
            ))}
          </div>
          <ScoreEvidence competition={competition} />
          <div className="dash-stat-strip">
            <div><span>Revenue</span><strong>{money(revenue)}</strong></div>
            <div><span>Operating profit</span><strong>{money(operatingProfit)}</strong></div>
            <div><span>Market share</span><strong>{pct(currentShare)}</strong>{shareDelta != null ? <em className={shareDelta >= 0 ? "dash-up" : "dash-down"}>{signedPct(shareDelta)}</em> : null}</div>
            <div><span>Overall rank</span><strong>{rank ? `#${rank}` : "—"}</strong></div>
          </div>
        </section>
        <FirmBarChart competition={competition} />
      </div>
    </div>
  );
}
