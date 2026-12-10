/* eslint-disable react/prop-types */
// Data hub explanations. Students read where the case data lives, what is
// stuck, and what each governance rule would mean. Content comes from the
// case pack (GET .../learning/data-hub). Nothing here is a score, and nothing
// is written into the team result (design/12 D2).
import { useEffect, useRef, useState } from "react";
import { apiClient } from "../api/client.js";

const TABS = [
  ["records", "Records"],
  ["place", "Where it lives"],
  ["rules", "Rules"],
];

function savedOf(raw) {
  const tab = TABS.some(([id]) => id === raw?.tab) ? raw.tab : "records";
  return { tab };
}

export default function DataHubPage({ instanceId }) {
  const { catalog, items, error } = useHubCatalog(instanceId);
  if (error) return <section className="controls-empty"><h2>The data hub could not be loaded</h2><p>{error}</p></section>;
  if (!catalog) return <div className="loading-state" aria-live="polite"><div className="loading-spinner" /><span>Loading…</span></div>;
  if (!catalog.entities?.length) return <section className="controls-empty"><h2>This case has no data-hub explanation</h2><p>The query console and the supplier clean-up are separate and are not on this page.</p></section>;
  return <HubView catalog={catalog} instanceId={instanceId} saved={items?.["data.hub"]} />;
}

function HubView({ catalog, instanceId, saved }) {
  const [state, setState] = useState(() => savedOf(saved));
  const [saveProblem, setSaveProblem] = useState(false);
  const progressKey = JSON.stringify(state);
  const lastSaved = useRef(null);

  useEffect(() => {
    if (!instanceId) return undefined;
    if (lastSaved.current === null) lastSaved.current = JSON.stringify(savedOf(saved));
    if (lastSaved.current === progressKey) return undefined;
    const handle = setTimeout(() => {
      apiClient.put(`/instances/${instanceId}/learning/data.hub`, { state: JSON.parse(progressKey) })
        .then(() => { lastSaved.current = progressKey; setSaveProblem(false); })
        .catch(() => setSaveProblem(true));
    }, 600);
    return () => clearTimeout(handle);
  }, [instanceId, saved, progressKey]);

  return (
    <div className="dh">
      <header className="pw-head">
        <div className="pw-head__title"><h2>Data hub</h2><span className="pw-tag">Laudon ch. 6</span></div>
        <p className="page-lede">{catalog.lede}</p>
      </header>
      {saveProblem && <p className="pw-warn" role="status">Your place in the page is not saved yet. It will be saved when the connection is back.</p>}
      <div role="tablist" aria-label="Data hub sections" className="dh-tabs">
        {TABS.map(([id, label]) => (
          <button key={id} type="button" role="tab" aria-selected={state.tab === id} className={state.tab === id ? "dh-tab dh-tab--on" : "dh-tab"} onClick={() => setState({ tab: id })}>{label}</button>
        ))}
      </div>
      {state.tab === "records" && (
        <section className="dh-cards" aria-label="Data records">
          {catalog.entities.map((entity) => (
            <article key={entity.id} className="dh-card">
              <h3><span className="dh-code">{entity.unit}</span> {entity.name}</h3>
              <p className="dh-where">{entity.where}</p>
              <p className="dh-symptom"><strong>Symptom: </strong>{entity.symptom}</p>
            </article>
          ))}
        </section>
      )}
      {state.tab === "place" && (
        <div className="dh-split">
          <section className="dh-panel" aria-label="Data stores">
            <h3>Where the data is kept</h3>
            <div className="dh-stores">
              {catalog.stores.map((store) => (
                <article key={store.name} className="dh-store">
                  <div className="dh-glyph" style={{ background: store.color }}>{store.glyph}</div>
                  <div>
                    <strong>{store.name}</strong>
                    <div className={`dh-tone dh-tone--${store.tone}`}>{store.status}</div>
                  </div>
                  <p>{store.note}</p>
                </article>
              ))}
            </div>
            <h3>What this data can unlock</h3>
            <div className="dh-unlocks">
              {catalog.unlocks.map((item) => (
                <article key={item.name} className={`dh-unlock dh-unlock--${item.tone}`}>
                  <span>{item.state}</span>
                  <div><strong>{item.name}</strong><p>{item.need}</p></div>
                </article>
              ))}
            </div>
          </section>
          <section className="dh-panel" aria-label="Data flows">
            <h3>Data flows</h3>
            {catalog.flows.map((flow) => (
              <article key={flow.name} className="dh-flow">
                <div><strong>{flow.name}</strong><span className={`dh-tone dh-tone--${flow.tone}`}>{flow.status}</span></div>
                <p>{flow.note}</p>
              </article>
            ))}
          </section>
        </div>
      )}
      {state.tab === "rules" && (
        <section className="dh-panel" aria-label="Governance rules">
          <p className="dh-note">Each rule is a choice the firm can make later. This page only explains it. It does not turn the rule on, and it does not change the team result.</p>
          {catalog.rules.map((rule) => (
            <article key={rule.id} className="dh-rule">
              <h3>{rule.name}</h3>
              <p>{rule.effect}</p>
              <p className="dh-cost">{rule.cost}</p>
            </article>
          ))}
        </section>
      )}
    </div>
  );
}

export function useHubCatalog(instanceId) {
  const [catalog, setCatalog] = useState(null);
  const [items, setItems] = useState({});
  const [error, setError] = useState("");
  useEffect(() => {
    if (!instanceId) return undefined;
    let live = true;
    Promise.all([
      apiClient.get(`/instances/${instanceId}/learning/data-hub`),
      apiClient.get(`/instances/${instanceId}/learning`).catch(() => ({ data: { items: {} } })),
    ]).then(([hub, progress]) => {
      if (!live) return;
      setCatalog(hub.data);
      setItems(progress.data?.items || {});
    }).catch(() => { if (live) setError("The data hub could not be loaded."); });
    return () => { live = false; };
  }, [instanceId]);
  return { catalog, items, error };
}
