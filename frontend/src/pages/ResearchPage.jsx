/* eslint-disable react/prop-types */
// Research: process walks. A learning view: students follow one order end to end,
// watch the data move through the firm's systems, then walk the floor and flag problems.
// The walk content comes from the case pack (GET .../learning/walks).
// Progress (flags, checked stops, current stop) is saved per student and process.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";
import { INITIAL_WALK, buildFrames, frameTiming, progressItem, progressOf, walkView } from "../learning/walkModel.js";
import UnitBriefs from "../components/UnitBriefs.jsx";

const TABS = [["units", "1 · Know the units"], ["map", "2 · The process"], ["walk", "3 · Walk the floor"]];
const SPEEDS = [["slow", "Slow"], ["medium", "Medium"], ["fast", "Fast"]];

function Icon({ d, size = 18, width = 2, color = "currentColor" }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
}

function Raw({ svg, ...props }) {
  return <g {...props} dangerouslySetInnerHTML={{ __html: svg }} />;
}

function Chip({ on, onClick, children, small }) {
  return <button type="button" className={`pw-chip${small ? " pw-chip--small" : ""}${on ? " pw-chip--on" : ""}`} aria-pressed={on} onClick={onClick}>{children}</button>;
}

function DataCycle({ ip, heading }) {
  return (
    <div className="pw-cycle">
      <div className="pw-cycle__head"><h2>{heading}: step {ip.n}, {ip.label}</h2><span>Laudon ch. 1: input → processing → output, with storage</span></div>
      <div className="pw-cycle__boxes">
        {ip.boxes.map((b) => (
          <div key={b.k} className="pw-cycle__box" style={{ borderColor: b.bd, borderTopColor: b.fg, background: b.bg, boxShadow: b.glow }}>
            <div className="pw-cycle__k" style={{ color: b.fg }}>{b.k}</div>
            <div className="pw-cycle__t">{b.t}</div>
          </div>
        ))}
      </div>
      <div className="pw-cycle__sys-label">The firm&apos;s systems at this step</div>
      <div className="pw-cycle__sys">
        {ip.sys.map((y) => (
          <div key={y.id} title={y.holds} className="pw-sys" style={{ borderColor: y.bd, background: y.bg, color: y.fg, opacity: y.op }}>
            <Icon d={y.icon} />
            <span><strong>{y.name}</strong> <span className="pw-muted">{y.pid}</span><br /><span className="pw-sys__tag">{y.tag}</span></span>
          </div>
        ))}
      </div>
    </div>
  );
}

function Scene({ v, scene, movers, onPin }) {
  return (
    <div className="pw-scene">
      <svg viewBox="0 0 1000 560" role="img" aria-label={v.sceneLabel} className="pw-scene__svg">
        <Raw svg={scene} />
        {v.goods.map((g) => (
          <g key={g.key} transform={`translate(${g.x} ${g.y})`} style={{ opacity: g.on ? 1 : 0, transition: "opacity .4s" }} dangerouslySetInnerHTML={{ __html: movers[g.kind] }} />
        ))}
        {v.lifts.map((l) => (
          <g key={l.id} style={{ transform: `translate(${l.x}px,${l.y}px)`, transition: `transform ${v.liftDur} ease-in-out` }}>
            <Raw svg={movers.forklift} />
            <Raw svg={movers.drum} transform="translate(-17 -7)" style={{ opacity: l.carry === "drum" ? 1 : 0 }} />
            <Raw svg={movers.crate} transform="translate(-19 -3)" style={{ opacity: l.carry === "crate" ? 1 : 0 }} />
          </g>
        ))}
        {v.truck && (
          <g style={{ transform: `translate(${v.truck.x}px,${v.truck.y}px) rotate(${v.truck.r}deg)`, transition: `transform ${v.truck.dur} linear` }}>
            <Raw svg={movers.truck} />
            <g style={{ opacity: v.truck.doors ? 1 : 0, transition: "opacity .6s" }}>
              <rect x="-54" y="-25" width="10" height="4" fill="#fff" stroke="#44546F" />
              <rect x="-54" y="21" width="10" height="4" fill="#fff" stroke="#44546F" />
            </g>
          </g>
        )}
        {v.segs.map((g, i) => (
          <g key={i}>
            <polyline points={g.pts} fill="none" stroke="#fff" strokeWidth="7" strokeLinejoin="round" strokeLinecap="round" opacity=".85" />
            <polyline points={g.pts} fill="none" stroke={g.stroke} strokeWidth={g.w} strokeDasharray="7 5" strokeLinejoin="round" strokeLinecap="round" />
          </g>
        ))}
      </svg>
      {v.hand.map((h, i) => <span key={i} className="pw-hand" title={h.title} aria-label={h.title} style={{ left: h.left, top: h.top }} />)}
      {v.pins.map((p) => (
        <button key={p.n} type="button" className="pw-pin" onClick={() => onPin(p.i)} aria-label={`Step ${p.n}: ${p.label}`} title={p.label} style={{ left: p.left, top: p.top, border: p.bd, background: p.bg, color: p.fg }}>{p.n}</button>
      ))}
      {v.badges.map((k) => <span key={k.n} className="pw-badge" title={k.title} style={{ left: k.left, top: k.top }}><Icon d={k.icon} size={12} width={2.4} /></span>)}
      <span aria-hidden="true" className="pw-token" style={{ left: v.tok.left, top: v.tok.top, transition: `left ${v.tok.dur} linear, top ${v.tok.dur} linear`, background: v.tok.bg }}>
        <Icon d={v.tok.path} color="#fff" />{v.tok.text}
      </span>
      {v.tiles.map((t) => (
        <div key={t.id} title={t.title} className="pw-tile" style={{ left: t.left, top: t.top, width: t.w, height: t.h, borderColor: t.bd, background: t.bg, boxShadow: t.glow }}>
          <div className="pw-tile__name" style={{ color: t.fg }}><Icon d={t.icon} size={14} />{t.name}</div>
          {t.lines.map((l, i) => (
            <span key={i} className="pw-tile__line" style={{ width: l.w, color: l.fg, fontWeight: l.wt, transition: `width ${l.dur} steps(${l.n}) ${l.delay}` }}>{l.t}</span>
          ))}
        </div>
      ))}
      <span aria-hidden="true" className="pw-fly" style={{ left: v.fly.left, top: v.fly.top, opacity: v.fly.op }}>
        <Icon d="M6 3h9l4 4v14H6z M15 3v4h4 M9 12h7 M9 16h5" size={14} />{v.fly.label}
      </span>
      <span aria-hidden="true" className="pw-out" style={{ left: v.out.left, top: v.out.top, opacity: v.out.op }}>Output: {v.out.t}</span>
    </div>
  );
}

function catalogFrom(data) {
  const processes = {};
  const scenes = {};
  const list = [];
  (data.processes || []).forEach((item) => {
    processes[item.id] = item.walk;
    scenes[item.id] = item.scene;
    list.push([item.id, item.name]);
  });
  return { processes, scenes, list, movers: data.movers || {} };
}

export default function ResearchPage({ learning, instanceId }) {
  const [catalog, setCatalog] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [armed, setArmed] = useState(false);
  const [W, setW] = useState(INITIAL_WALK);
  const [saveProblem, setSaveProblem] = useState(false);
  const wRef = useRef(W); wRef.current = W;
  const catalogRef = useRef(catalog); catalogRef.current = catalog;
  const timer = useRef(null);
  const set = useCallback((patch) => setW((cur) => ({ ...cur, ...patch })), []);
  const stopTimer = () => { clearTimeout(timer.current); timer.current = null; };
  useEffect(() => stopTimer, []);

  useEffect(() => {
    if (!instanceId) return undefined;
    let active = true;
    apiClient.get(`/instances/${instanceId}/learning/walks`)
      .then((response) => { if (active) setCatalog(catalogFrom(response.data)); })
      .catch((error) => { if (active) setLoadError(errorMessage(error, "Process walks could not be loaded.")); });
    return () => { active = false; };
  }, [instanceId]);

  useEffect(() => {
    if (!catalog || !catalog.list.length || armed) return;
    const items = learning?.items || {};
    const saved = {};
    catalog.list.forEach(([id]) => { if (items[progressItem(id)]) saved[id] = { at: 0, ...items[progressItem(id)] }; });
    const first = catalog.list[0][0];
    setW({ ...INITIAL_WALK, proc: first, saved, ...(saved[first] || {}) });
    setArmed(true);
  }, [catalog, learning, armed]);

  // Save flags, checks and stop for the current process, a moment after they change.
  const progressKey = JSON.stringify(progressOf(W));
  const lastSaved = useRef({});
  useEffect(() => {
    if (!instanceId || !armed) return undefined;
    const item = progressItem(W.proc);
    if (lastSaved.current[item] === undefined) { lastSaved.current[item] = JSON.stringify(progressOf({ ...INITIAL_WALK, ...(W.saved[W.proc] || {}) })); }
    if (lastSaved.current[item] === progressKey) return undefined;
    const handle = setTimeout(() => {
      apiClient.put(`/instances/${instanceId}/learning/${item}`, { state: JSON.parse(progressKey) })
        .then(() => { lastSaved.current[item] = progressKey; setSaveProblem(false); })
        .catch(() => setSaveProblem(true));
    }, 600);
    return () => clearTimeout(handle);
  }, [instanceId, armed, W.proc, W.saved, progressKey]);

  const v = useMemo(() => (armed && catalog ? walkView(W, catalog.processes) : null), [armed, catalog, W]);
  const n = v ? v.steps.length : 0;

  const play = () => {
    stopTimer();
    if (wRef.current.playing) { set({ playing: false, wp: null, ph: null }); return; }
    const current = catalogRef.current;
    const F = buildFrames(current.processes[wRef.current.proc]);
    const tick = (i) => {
      if (i >= F.length) { set({ playing: false, wp: null, ph: null }); return; }
      const { patch, wait } = frameTiming(F[i], wRef.current.speed);
      set(patch);
      timer.current = setTimeout(() => tick(i + 1), wait);
    };
    set({ playing: true, ...F[0].st, ph: null });
    timer.current = setTimeout(() => tick(0), 600);
  };
  const goStep = (i) => { stopTimer(); set({ at: Math.max(0, Math.min(n - 1, i)), playing: false, wp: null }); };
  const onPin = (i) => { if (W.tab === "walk") set({ stop: i }); else goStep(i); };
  const pickProc = (id) => {
    if (id === W.proc) return;
    stopTimer();
    setW((cur) => {
      const saved = { ...cur.saved, [cur.proc]: { at: cur.at, ...progressOf(cur) } };
      const next = saved[id] || { at: 0, stop: 0, flags: {}, checked: {} };
      return { ...cur, proc: id, saved, playing: false, wp: null, ph: null, sg: null, ...next };
    });
  };
  const toggleFlag = (spot) => setW((cur) => {
    const f = { ...cur.flags };
    if (f[spot]) delete f[spot]; else f[spot] = true;
    return { ...cur, flags: f };
  });
  if (loadError) {
    return <section className="controls-empty"><h2>Process walks could not be loaded</h2><p>{loadError}</p></section>;
  }
  if (!catalog) {
    return <div className="loading-state" aria-live="polite"><div className="loading-spinner" /><span>Loading…</span></div>;
  }
  if (!catalog.list.length) {
    return <section className="controls-empty"><h2>This case has no process walks</h2><p>Process walks are part of the case. This case does not include any yet.</p></section>;
  }
  if (!armed || !v) {
    return <div className="loading-state" aria-live="polite"><div className="loading-spinner" /><span>Loading…</span></div>;
  }
  const s = v.stop;

  return (
    <div className="pw-page">
      <UnitBriefs instanceId={instanceId} onWalk={(id) => { pickProc(id); document.querySelector(".pw-head")?.scrollIntoView({ behavior: "smooth", block: "start" }); }} />
      <header className="pw-head">
        <div className="pw-head__title"><h2>Process walk: {v.name}</h2><span className="pw-tag">Laudon ch. 2, 9</span></div>
        <p className="page-lede">{v.summary}</p>
      </header>

      <div role="group" aria-label="Process" className="pw-row">
        <span className="pw-label">Process</span>
        {catalog.list.map(([id, label]) => <Chip key={id} on={W.proc === id} onClick={() => pickProc(id)}>{label}</Chip>)}
        {saveProblem && <span className="pw-warn" role="status">Your progress is not saved yet. It will be saved when the connection is back.</span>}
      </div>

      <div role="tablist" aria-label="Process walk" className="page-tabs">
        {TABS.map(([id, label]) => (
          <button key={id} type="button" role="tab" aria-selected={W.tab === id} className={`page-tab${W.tab === id ? " page-tab--active" : ""}`} onClick={() => { stopTimer(); set({ tab: id, playing: false, wp: null }); }}>{label}</button>
        ))}
      </div>

      {W.tab === "units" && <>
        <div className="pw-row pw-muted-text"><span><strong>Starts when</strong> {v.trigger}</span><span><strong>Ends when</strong> {v.outcome}</span></div>
        <div className="pw-units">
          {v.units.map((u) => (
            <section key={u.code} className="pw-card pw-unit">
              <div className="pw-unit__bar" style={{ background: u.color }} />
              <div className="pw-unit__body">
                <div className="pw-unit__top"><strong><span className="pw-code">{u.code}</span> {u.name}</strong><span className="pw-muted">{u.staff} staff</span></div>
                <div className="pw-muted">{u.head}</div>
                <div>{u.role}</div>
                <div><span className="pw-muted">Takes in</span> {u.in.join(", ")}</div>
                <div><span className="pw-muted">Hands on</span> {u.out.join(", ")}</div>
                <div><span className="pw-muted">Works in today</span> {u.systems.join(" · ")}</div>
                <div><span className="pw-muted">Judged on</span> <strong>{u.judged.join(" · ")}</strong></div>
              </div>
            </section>
          ))}
        </div>
        <p className="pw-muted-text">No single unit owns this process. Each does its part and hands the order on: that is why a mistake in one unit shows up as a problem in another.</p>
      </>}

      {W.tab !== "units" && <>
        {W.tab === "map" && (
          <section className="pw-card pw-controls">
            <button type="button" className="btn-primary" onClick={play}>{W.playing ? "Pause" : "Play the order"}</button>
            <button type="button" className="btn-secondary" onClick={() => goStep(W.at - 1)} aria-label="Previous step">←</button>
            <button type="button" className="btn-secondary" onClick={() => goStep(W.at + 1)} aria-label="Next step">→</button>
            <span className="pw-nowrap"><strong>Day {v.day}</strong> of {v.total} · step {v.atN} of {v.nSteps}</span>
            <span aria-live="polite" className="pw-caption" style={{ borderLeftColor: v.tok.bg }}>
              {v.caption}
              {v.phase && <><br /><span className="pw-phase" style={{ color: v.phase.fg }}>{v.phase.text}</span></>}
            </span>
            <span className="pw-controls__meta">
              <span role="group" aria-label="Speed" className="pw-row pw-row--tight">Speed {SPEEDS.map(([id, label]) => <Chip key={id} small on={W.speed === id} onClick={() => set({ speed: id })}>{label}</Chip>)}</span>
              <span>{v.whoLine} · {v.nHand} hand-offs, all by email, paper or phone</span>
            </span>
          </section>
        )}
        {W.tab === "walk" && <>
          <p className="pw-muted-text">Visit each stop in order. Read what is there and flag anything that looks like a problem, then check the stop. Not everything is a problem. Click a numbered stop on the plan, or a step below.</p>
          <ol aria-label="Stops" className="pw-stops">
            {v.steps.map((x, i) => (
              <li key={x.n}><Chip small on={i === s.i} onClick={() => set({ stop: i })}><span style={{ color: i !== s.i && W.checked[x.n] ? "#216E4E" : undefined }}>{x.n}. {x.label}{W.checked[x.n] ? " ✓" : ""}</span></Chip></li>
            ))}
          </ol>
        </>}

        <div className="pw-split">
          <section className="pw-card pw-plan" aria-label="Floor plan">
            <div className="pw-plan__scroll"><Scene v={v} scene={catalog.scenes[W.proc]} movers={catalog.movers} onPin={onPin} /></div>
            <div className="pw-legend">
              <span><span className="pw-legend__diamond" />hand-off between units (hover for how)</span>
              <span>Ring and shirt colour = unit: {v.legend}</span>
              <span>Small badge = where that step’s data is stored (hover for the system)</span>
              <span>Bottom strip = the firm&apos;s systems: each lights up when a step uses it; red lines are where the mistake enters the data</span>
            </div>
          </section>

          {W.tab === "walk" && (
            <section className="pw-card pw-stop">
              <div>
                <div className="pw-small pw-muted">Stop {s.n} · {s.zone} · {s.unit}</div>
                <h2>{s.label}</h2>
                <div className="pw-muted-text">{s.who} · {s.system}</div>
                {s.handoff && <div className="pw-small pw-arrived">Arrived by: {s.handoff}</div>}
              </div>
              <div className="pw-doc">
                <div className="pw-doc__head"><span className="pw-doc__kind" style={{ background: s.kindBg }}>{s.kindLabel}</span><span>{s.title}</span></div>
                <div className="pw-doc__body">
                  {s.lines.map((l) => (
                    <div key={l.spot} className="pw-doc__item">
                      <button type="button" aria-pressed={l.flagged} className={`pw-line${l.flagged ? " pw-line--flagged" : ""}`} onClick={() => { if (!l.checked) toggleFlag(l.spot); }}>
                        <span>{l.t}</span><span className="pw-line__flag">{l.flagged ? "⚑" : ""}</span>
                      </button>
                      {l.checked && (
                        <div className="pw-verdict" style={{ background: l.vBg }}>
                          <strong style={{ color: l.vFg }}>{l.verdict}.</strong> {l.why}
                          {l.need && <div className="pw-small pw-muted-text">Points to the need: <strong>{l.need}</strong></div>}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
              <DataCycle ip={s.ip} heading="Data processing cycle" />
              <div className="pw-row">
                {!s.checked && <><button type="button" className="btn-primary" onClick={() => set({ checked: { ...W.checked, [s.n]: true } })}>Check this stop</button><span className="pw-small pw-muted">Click a line to flag it; click again to unflag.</span></>}
                {s.checked && s.hasNext && <button type="button" className="btn-primary" onClick={() => set({ stop: s.i + 1 })}>Next stop →</button>}
              </div>
            </section>
          )}
        </div>

        {W.tab === "map" && <>
          <section className="pw-card pw-pad"><DataCycle ip={v.ip} heading="Data processing cycle" /></section>
          <section className="pw-card pw-table-card">
            <div className="pw-table-scroll">
              <table className="detail-table pw-table">
                <thead><tr><th scope="col">#</th><th scope="col">Step</th><th scope="col">Unit</th><th scope="col">Who</th><th scope="col">Works in</th><th scope="col">Data lands in</th><th scope="col">Arrives by</th><th scope="col" className="pw-num">Days</th><th scope="col">Running total</th></tr></thead>
                <tbody>
                  {v.rows.map((r) => (
                    <tr key={r.n} className={`detail-table__row--open${r.on ? " pw-table__row--on" : ""}`} onClick={() => goStep(r.i)}>
                      <td><strong>{r.n}</strong></td><td><strong>{r.label}</strong></td><td style={{ color: r.uFg, fontWeight: 700 }}>{r.unit}</td><td>{r.who}</td>
                      <td className="pw-clip" title={r.system}>{r.system}</td><td className="pw-store">{r.store}</td><td className="pw-clip pw-arrived" title={r.handoff}>{r.handoff}</td>
                      <td className="pw-num">{r.days}</td><td>{r.cum}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>}

        {W.tab === "walk" && <>
          <div className="pw-split">
            <section className="pw-card pw-pad pw-score">
              <h2>Your walk so far</h2>
              <div className="pw-score__grid">
                <div><div className="pw-muted">Stops checked</div><div className="pw-score__n">{v.score.checked} <span>of {v.nSteps}</span></div></div>
                <div><div className="pw-muted">Problems spotted</div><div className="pw-score__n" style={{ color: "#216E4E" }}>{v.score.found} <span>of {v.score.possible}</span></div></div>
                <div><div className="pw-muted">Missed</div><div className="pw-score__n" style={{ color: "#AE2E24" }}>{v.score.missed}</div></div>
                <div><div className="pw-muted">False alarms</div><div className="pw-score__n" style={{ color: "#A54800" }}>{v.score.falseAl}</div></div>
              </div>
              <button type="button" className="pw-link" onClick={() => set({ flags: {}, checked: {}, stop: 0 })}>Start the walk again</button>
            </section>
            <section className="pw-card pw-pad pw-chain">
              <div className="pw-row pw-row--between"><h2>How one mistake travels</h2><span className="pw-small pw-muted">{v.nChain} of {v.chainTotal} links connected</span></div>
              {v.chain.map((c) => (
                <div key={c.key} className="pw-chain__link" style={{ borderLeftColor: c.bd, color: c.fg }}><strong className="pw-nowrap">{c.from} {c.mk} {c.to}</strong><span>{c.text}</span></div>
              ))}
            </section>
          </div>
          {v.note.length > 0 && (
            <section className="pw-card pw-pad">
              <h2 className="pw-h2">Field note: problems you spotted, by the unit whose need they point to</h2>
              <div className="pw-units">
                {v.note.map((g) => (
                  <div key={g.unit} className="pw-note" style={{ borderTopColor: g.color }}>
                    <strong className="pw-code">{g.unit}</strong>
                    {g.items.map((i) => <div key={i.step + i.need} className="pw-note__item"><strong>Step {i.step} · {i.need}</strong><br /><span className="pw-muted-text">{i.why}</span></div>)}
                  </div>
                ))}
              </div>
            </section>
          )}
        </>}
      </>}
    </div>
  );
}
