/* eslint-disable react/prop-types */
// Vendor demos: a learning view. Students click through a product’s screens,
// replaying a problem from the inbox, then mark a fit-gap checklist.
// Content comes from the case pack (GET .../learning/demos). Marks are saved
// per student and have no score effect (design/12 D2).
import { useEffect, useRef, useState } from "react";
import { apiClient } from "../api/client.js";

const TONE = { link: "vd-tone--link", bad: "vd-tone--bad" };

function progressItem(id) {
  return `demo.${id.toLowerCase()}`;
}

function rowOf(row) {
  if (Array.isArray(row)) return { cells: row, highlight: false };
  return { cells: row.cells || [], highlight: !!row.highlight };
}

function savedOf(raw) {
  const marks = raw?.marks && typeof raw.marks === "object" ? raw.marks : {};
  const step = Number.isInteger(raw?.step) && raw.step >= 0 ? raw.step : 0;
  return { step, marks, compared: !!raw?.compared };
}

export default function VendorDemos({ catalog, instanceId, learningItems }) {
  const demos = catalog?.demos || [];
  const options = catalog?.options || [];
  const [currentId, setCurrentId] = useState(demos[0]?.id || "");
  const [byDemo, setByDemo] = useState(() => {
    const saved = {};
    demos.forEach((demo) => { saved[demo.id] = savedOf(learningItems?.[progressItem(demo.id)]); });
    return saved;
  });
  const [saveProblem, setSaveProblem] = useState(false);
  const latest = useRef(byDemo);
  latest.current = byDemo;
  const current = demos.find((demo) => demo.id === currentId) || demos[0];
  const state = current ? (byDemo[current.id] || savedOf(null)) : null;
  const stepIndex = current && state ? Math.min(state.step, current.steps.length - 1) : 0;
  const screen = current?.steps[stepIndex];
  const marks = state?.marks || {};
  const marked = current ? current.needs.filter((_, index) => marks[index]).length : 0;
  const progressKey = JSON.stringify(state);
  const lastSaved = useRef({});

  useEffect(() => {
    if (!instanceId || !current) return undefined;
    const item = progressItem(current.id);
    if (lastSaved.current[item] === undefined) lastSaved.current[item] = JSON.stringify(savedOf(learningItems?.[item]));
    if (lastSaved.current[item] === progressKey) return undefined;
    const handle = setTimeout(() => {
      apiClient.put(`/instances/${instanceId}/learning/${item}`, { state: JSON.parse(progressKey) })
        .then(() => { lastSaved.current[item] = progressKey; setSaveProblem(false); })
        .catch(() => setSaveProblem(true));
    }, 600);
    return () => clearTimeout(handle);
  }, [instanceId, current, learningItems, progressKey]);

  if (!current || !screen) return null;

  const patch = (next) => setByDemo((all) => ({ ...all, [current.id]: { ...all[current.id], ...next } }));
  const agree = current.answers.filter((answer, index) => marks[index] === answer.choice).length;
  const statusOf = (demo) => {
    const saved = byDemo[demo.id] || savedOf(null);
    const count = demo.needs.filter((_, index) => saved.marks[index]).length;
    if (saved.compared) {
      const matched = demo.answers.filter((answer, index) => saved.marks[index] === answer.choice).length;
      return [`Fit-gap done · ${matched} of ${demo.needs.length} agree with the vendor`, "vd-status--done"];
    }
    if (count) return [`Fit-gap ${count} of ${demo.needs.length} marked`, "vd-status--mid"];
    return ["Not started", "vd-status--new"];
  };

  return (
    <div className="vd">
      <header className="pw-head">
        <div className="pw-head__title"><h2>Vendor demos and fit-gap</h2><span className="pw-tag">Laudon ch. 2, 9</span></div>
        <p className="page-lede">Click through a product’s main screens with the firm&apos;s own records, then mark how well it covers the unit’s needs. These screens are illustrations for this case, not the vendors’ real products.</p>
      </header>

      <div role="tablist" aria-label="Demos" className="vd-list">
        {demos.map((demo) => {
          const [status, tone] = statusOf(demo);
          const on = demo.id === current.id;
          return (
            <button key={demo.id} type="button" role="tab" aria-selected={on} className={`vd-pick${on ? " vd-pick--on" : ""}`} onClick={() => setCurrentId(demo.id)}>
              <span className="vd-glyph" style={{ background: demo.color }}>{demo.glyph}</span>
              <span className="vd-pick__text">
                <strong>{demo.product} <span className="vd-pid">{demo.pid}</span></strong>
                <span>{demo.unit} · {demo.problem}</span>
                <span className={tone}>{status}</span>
              </span>
            </button>
          );
        })}
      </div>
      {saveProblem && <p className="pw-warn" role="status">Your fit-gap is not saved yet. It will be saved when the connection is back.</p>}

      <section className="vd-inbox" aria-label="Inbox problem">
        <span className="vd-avatar" aria-hidden="true">{current.initials}</span>
        <div>
          <div className="vd-who">{current.who}</div>
          <strong>{current.subject}</strong>
          <p>“{current.quote}”</p>
        </div>
      </section>

      <div className="vd-split">
        <section className="vd-stage" aria-label="Product demo">
          <ol aria-label="Demo steps" className="vd-steps">
            {current.steps.map((item, index) => (
              <li key={item.tab}>
                <button type="button" className={`vd-step${index === stepIndex ? " vd-step--on" : ""}${index < stepIndex ? " vd-step--past" : ""}`} aria-current={index === stepIndex ? "step" : undefined} onClick={() => patch({ step: index })}>
                  {index + 1}. {item.tab}
                </button>
              </li>
            ))}
          </ol>
          <div className="vd-window">
            <div className="vd-chrome" aria-hidden="true"><span /><span /><span /><div className="vd-url">{current.url}</div></div>
            <div className="vd-bar" style={{ background: current.color }}>
              <strong>{current.product}</strong>
              <span>{screen.crumb}</span>
              <span className="vd-signed">Signed in as {screen.user}</span>
            </div>
            <div className="vd-body">
              <h3>{screen.title}</h3>
              {screen.alert && <div role="alert" className={`vd-alert vd-alert--${screen.alert.kind || "info"}`}><strong>{screen.alert.head}</strong><span>{screen.alert.text}</span></div>}
              {screen.fields?.length > 0 && (
                <div className="vd-fields">
                  {screen.fields.map((field) => (
                    <div key={field.k}><div className="vd-k">{field.k}</div><div className={TONE[field.tone] || ""}>{field.v}</div></div>
                  ))}
                </div>
              )}
              {screen.rows?.length > 0 && (
                <div className="vd-table-wrap">
                  <table className="grid">
                    <thead><tr>{(screen.cols || []).map((col) => <th key={col} scope="col">{col}</th>)}</tr></thead>
                    <tbody>
                      {screen.rows.map((row) => {
                        const drawn = rowOf(row);
                        return (
                          <tr key={drawn.cells.join("|")} className={drawn.highlight ? "vd-row--hot" : ""}>
                            {drawn.cells.map((cell, index) => <td key={`${cell}-${index}`}>{cell}</td>)}
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
              <div className="vd-actions">
                {screen.hot
                  ? <button type="button" className="btn-primary" onClick={() => patch({ step: stepIndex + 1 })}>{screen.hot}</button>
                  : <button type="button" className="btn-secondary" onClick={() => patch({ step: 0 })}>Watch again</button>}
              </div>
            </div>
          </div>
          <p className="vd-say"><strong>What you are seeing.</strong> {screen.say}</p>
          {screen.note && <p className="vd-note">{screen.note}</p>}
        </section>

        <section className="vd-fit" aria-label="Fit-gap checklist">
          <div className="vd-fit__head"><h3>Fit-gap: {current.unit}</h3><span>{marked} of {current.needs.length} marked</span></div>
          <p>For each need, what would it take with {current.product}? <strong>Fits</strong> works as delivered · <strong>Configure</strong> set up by the firm, no code · <strong>Add-on</strong> another module or product · <strong>Gap</strong> not covered.</p>
          {current.needs.map((need, index) => {
            const answer = current.answers[index];
            const chosen = marks[index];
            const show = state.compared;
            return (
              <div key={need.text} className="vd-need">
                <div className="vd-need__title">{need.text} <span>{need.weight}</span></div>
                <div role="radiogroup" aria-label={need.text} className="vd-opts">
                  {options.map((option) => {
                    const on = chosen === option.id;
                    return (
                      <button key={option.id} type="button" role="radio" aria-checked={on} className={`vd-opt${on ? " vd-opt--on" : ""}`} onClick={() => patch({ marks: { ...marks, [index]: option.id } })}>
                        {option.label}
                      </button>
                    );
                  })}
                </div>
                {show && (
                  <p className={chosen === answer.choice ? "vd-verdict vd-verdict--yes" : "vd-verdict vd-verdict--no"}>
                    <strong>Vendor says {options.find((option) => option.id === answer.choice)?.label}.</strong> {answer.why}
                  </p>
                )}
              </div>
            );
          })}
          <div className="vd-compare">
            <button type="button" className="btn-primary" disabled={marked < current.needs.length} onClick={() => { if (marked === current.needs.length) patch({ compared: true }); }}>Compare with the vendor’s answers</button>
            <span>
              {state.compared
                ? `You agree with the vendor on ${agree} of ${current.needs.length}. A vendor’s answers are its own claims: trust what the demo showed.`
                : marked < current.needs.length ? "Mark all five needs first." : "Ready to compare."}
            </span>
          </div>
        </section>
      </div>
    </div>
  );
}

export function useDemoCatalog(instanceId) {
  const [catalog, setCatalog] = useState(null);
  const [items, setItems] = useState({});
  const [error, setError] = useState("");
  useEffect(() => {
    if (!instanceId) return undefined;
    let live = true;
    Promise.all([
      apiClient.get(`/instances/${instanceId}/learning/demos`),
      apiClient.get(`/instances/${instanceId}/learning`).catch(() => ({ data: { items: {} } })),
    ]).then(([demos, progress]) => {
      if (!live) return;
      setCatalog(demos.data);
      setItems(progress.data?.items || {});
    }).catch(() => { if (live) setError("Vendor demos could not be loaded."); });
    return () => { live = false; };
  }, [instanceId]);
  return { catalog, items, error };
}
