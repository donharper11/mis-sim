/* eslint-disable react/prop-types */
import { useState } from "react";

// Plain-SVG charts for the dashboard. One series per chart (one colour, the app accent);
// every value comes from a recorded round result, nothing is interpolated or projected.

const W = 560;
const H = 220;
const PAD = { top: 16, right: 56, bottom: 32, left: 44 };

function niceMax(value) {
  if (!(value > 0)) return 1;
  const steps = [0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 25, 50, 100];
  const step = steps.find((s) => value / s <= 5) || 100;
  return Math.ceil(value / step) * step;
}

function ticks(min, max) {
  const span = max - min;
  const steps = [0.01, 0.02, 0.025, 0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 25, 50];
  const step = steps.find((s) => span / s <= 5) || span / 4;
  const out = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) out.push(Math.round(v * 1e6) / 1e6);
  return out;
}

/**
 * Line chart of one measure by round.
 * points: [{ round, value }] (value null = not recorded); rounds: total rounds for the x axis.
 * format: value -> text. reference: optional { value, label } drawn as a hairline.
 */
export function TrendChart({ title, subtitle, points, rounds, format, reference, minValue, maxValue }) {
  const [hover, setHover] = useState(null);
  const recorded = points.filter((p) => typeof p.value === "number");
  if (!recorded.length) {
    return (
      <section className="dashboard-chart" aria-label={title}>
        <h3>{title}</h3>
        <p className="dashboard-muted">No round results yet. The chart starts after round 1 is advanced.</p>
      </section>
    );
  }
  const values = recorded.map((p) => p.value).concat(reference ? [reference.value] : []);
  const lo = minValue ?? Math.min(0, ...values);
  const hi = maxValue ?? niceMax(Math.max(...values) * 1.1);
  const lastRound = Math.max(rounds || 1, ...recorded.map((p) => p.round));
  const x = (r) => PAD.left + (lastRound === 1 ? 0.5 : (r - 1) / (lastRound - 1)) * (W - PAD.left - PAD.right);
  const y = (v) => PAD.top + (1 - (v - lo) / (hi - lo || 1)) * (H - PAD.top - PAD.bottom);
  const line = recorded.map((p, i) => `${i ? "L" : "M"}${x(p.round).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
  const area = `${line} L${x(recorded.at(-1).round).toFixed(1)},${y(Math.max(lo, 0)).toFixed(1)} L${x(recorded[0].round).toFixed(1)},${y(Math.max(lo, 0)).toFixed(1)} Z`;
  const last = recorded.at(-1);
  const band = (W - PAD.left - PAD.right) / Math.max(lastRound - 1, 1);
  const hovered = hover === null ? null : points.find((p) => p.round === hover);

  return (
    <section className="dashboard-chart" aria-label={title}>
      <h3>{title}</h3>
      {subtitle && <p className="dashboard-muted dashboard-chart__subtitle">{subtitle}</p>}
      <div className="dashboard-chart__plot">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}: ${recorded.map((p) => `round ${p.round} ${format(p.value)}`).join(", ")}`} onMouseLeave={() => setHover(null)}>
          {ticks(lo, hi).map((t) => (
            <g key={t}>
              <line className="dashboard-chart__grid" x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} />
              <text className="dashboard-chart__tick" x={PAD.left - 8} y={y(t)} dy="0.32em" textAnchor="end">{format(t)}</text>
            </g>
          ))}
          {Array.from({ length: lastRound }, (_, i) => i + 1).map((r) => (
            <text key={r} className="dashboard-chart__tick" x={x(r)} y={H - PAD.bottom + 18} textAnchor="middle">R{r}</text>
          ))}
          {reference && (
            <g>
              <line className="dashboard-chart__reference" x1={PAD.left} x2={W - PAD.right} y1={y(reference.value)} y2={y(reference.value)} />
              <text className="dashboard-chart__tick" x={W - PAD.right + 6} y={y(reference.value)} dy="0.32em">{reference.label}</text>
            </g>
          )}
          {hover !== null && <line className="dashboard-chart__crosshair" x1={x(hover)} x2={x(hover)} y1={PAD.top} y2={H - PAD.bottom} />}
          <path className="dashboard-chart__area" d={area} />
          <path className="dashboard-chart__line" d={line} />
          {recorded.map((p) => (
            <circle key={p.round} className="dashboard-chart__dot" cx={x(p.round)} cy={y(p.value)} r={hover === p.round || p === last ? 5 : 4} />
          ))}
          <text className="dashboard-chart__end" x={x(last.round) + 10} y={y(last.value)} dy="0.32em">{format(last.value)}</text>
          {Array.from({ length: lastRound }, (_, i) => i + 1).map((r) => (
            <rect key={r} x={x(r) - band / 2} y={PAD.top} width={band} height={H - PAD.top - PAD.bottom} fill="transparent" onMouseEnter={() => setHover(r)} />
          ))}
        </svg>
        {hovered && (
          <div className="dashboard-chart__tooltip" style={{ left: `${(x(hovered.round) / W) * 100}%` }}>
            <strong>Round {hovered.round}</strong>
            <span>{typeof hovered.value === "number" ? format(hovered.value) : "not played yet"}</span>
          </div>
        )}
      </div>
      <details className="dashboard-chart__table">
        <summary>Show as table</summary>
        <table className="detail-table">
          <thead><tr><th>Round</th><th>{title}</th></tr></thead>
          <tbody>{recorded.map((p) => <tr key={p.round}><td>{p.round}</td><td>{format(p.value)}</td></tr>)}</tbody>
        </table>
      </details>
    </section>
  );
}

/** Tiny line for a scorecard tile; the tile's headline carries the value. */
export function Sparkline({ values, label }) {
  const pts = values.map((v, i) => [i, v]).filter(([, v]) => typeof v === "number");
  if (pts.length < 2) return null;
  const w = 120, h = 28, n = values.length - 1;
  const px = (i) => 2 + (i / n) * (w - 4);
  const py = (v) => 2 + (1 - Math.max(0, Math.min(1, v))) * (h - 4);
  const d = pts.map(([i, v], k) => `${k ? "L" : "M"}${px(i).toFixed(1)},${py(v).toFixed(1)}`).join(" ");
  return (
    <svg className="dashboard-sparkline" viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`${label} by round: ${pts.map(([i, v]) => `R${i + 1} ${Math.round(v * 100)}%`).join(", ")}`}>
      <title>{pts.map(([i, v]) => `R${i + 1} ${Math.round(v * 100)}%`).join(" · ")}</title>
      <path d={d} />
      <circle cx={px(pts.at(-1)[0])} cy={py(pts.at(-1)[1])} r="3" />
    </svg>
  );
}

/** Horizontal bars: adoption per business unit (0-100%). */
export function AdoptionBars({ units }) {
  const [hover, setHover] = useState(null);
  const rows = units.map((u) => ({ key: u.key, name: u.name, people: u.people, value: u.adoption, apps: u.running.length }));
  return (
    <section className="dashboard-chart" aria-label="Adoption by unit">
      <h3>Adoption by unit</h3>
      <p className="dashboard-muted dashboard-chart__subtitle">Share of the people in each unit using its applications, as of the last advanced round.</p>
      <ul className="dashboard-bars">
        {rows.map((row) => (
          <li key={row.key} onMouseEnter={() => setHover(row.key)} onMouseLeave={() => setHover(null)}>
            <span className="dashboard-bars__label">{row.name}</span>
            {typeof row.value === "number" ? (
              <span className="dashboard-bars__track">
                <span className="dashboard-bars__bar" style={{ width: `${Math.max(row.value * 100, 0.5)}%` }} />
                <span className="dashboard-bars__value">{Math.round(row.value * 100)}%</span>
                {hover === row.key && (
                  <span className="dashboard-chart__tooltip dashboard-bars__tooltip">
                    <strong>{row.name}</strong>
                    <span>{Math.round(row.value * 100)}% adoption · {row.apps} application{row.apps === 1 ? "" : "s"}{row.people !== null ? ` · ${row.people} people` : ""}</span>
                  </span>
                )}
              </span>
            ) : <span className="dashboard-muted">No applications yet</span>}
          </li>
        ))}
      </ul>
    </section>
  );
}
