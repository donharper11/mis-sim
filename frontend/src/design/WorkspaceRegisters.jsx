/* eslint-disable react/prop-types */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiClient } from "../api/client.js";
import { periodLabel } from "./periodLabel.js";
import { CompanyRecords } from "./CompanyHistory.jsx";
import Portfolio from "./WorkspacePortfolio.jsx";
import { ownerName, total } from "./Implementation.jsx";

function Scoped({ scope, instanceId, teamId, period, children }) {
  const [snapshot, store] = useState(null);
  const [failure, fail] = useState(false);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    fail(false);
    apiClient
      .get("/instances/" + instanceId + "/transformation/company-history", {
        signal: controller.signal,
        params: { team_id: teamId, through_round: period, scope },
      })
      .then(({ data }) => {
        if (
          data.scope !== scope ||
          data.requested_round !== period ||
          data.through_round > period ||
          !Array.isArray(data.tables)
        )
          throw Error();
        if (!controller.signal.aborted) store(data);
      })
      .catch(() => {
        if (!controller.signal.aborted) fail(true);
      });
    return () => controller.abort();
  }, [scope, instanceId, teamId, period, attempt]);
  if (failure)
    return (
      <p role="alert">
        Records unavailable. <button onClick={() => retry(attempt + 1)}>Retry</button>
      </p>
    );
  if (snapshot?.scope !== scope || snapshot.requested_round !== period)
    return <p role="status">Opening records…</p>;
  return children(snapshot);
}

function Original({ id, archive, props, period }) {
  const { names, implementations } = props.invoices;
  const book = implementations.books[id];
  return (
    <Scoped key={props.instanceId + ":" + props.teamId} {...props} period={period} scope={(archive ? "archive:" : "book:") + id}>
      {(snapshot) => (
        <div className="co-history">
          <h2>{book.title}</h2>
          <p>
            {ownerName(snapshot.owner, book, names)} · {archive ? "Standby copy" : "Active register"} ·{" "}
            {periodLabel(snapshot.through_round)}
          </p>
          <CompanyRecords {...props} initialSnapshot={snapshot} initialTable={"local_" + id} focus />
        </div>
      )}
    </Scoped>
  );
}

export function Registers({ props, period, target }) {
  const { names, implementations } = props.invoices;
  const [key, pick] = useState(target || "overview");
  const [group, id] = key.split(":");
  return (
    <div className="wd-business">
      <nav aria-label="Registers">
        <button aria-current={key === "overview" ? "page" : undefined} onClick={() => pick("overview")}>
          Overview
        </button>
        {Object.entries(implementations.books).map(([k, b]) => (
          <button key={k} aria-current={k === id ? "page" : undefined} onClick={() => pick("book:" + k)}>
            {b.title}
          </button>
        ))}
      </nav>
      <div className="wd-scroll">
        {key === "overview" ? (
          <>
            <h2>Company registers</h2>
            <p>{periodLabel(period)} · Authoritative records at close</p>
            {Object.entries(implementations.books).map(([k, b]) => (
              <div key={k} className="wd-paper">
                <div className="wd-between">
                  <h3>{b.title}</h3>
                  <strong>{ownerName(b.owner, b, names)}</strong>
                </div>
                <p>
                  {b.count} records · {total(b)}
                </p>
                <button className="wd-text" onClick={() => pick("book:" + k)}>
                  Open register ↗
                </button>
                {b.trial && (
                  <p>
                    {names[b.trial.product]} · Parallel run ·{" "}
                    {b.trial.issues.length ? b.trial.issues.length + " mapping errors" : "Reconciled"} ·{" "}
                    {b.trial.count} records
                  </p>
                )}
                {b.standby && (
                  <button className="wd-text" onClick={() => pick("archive:" + k)}>
                    Standby · {ownerName(b.standby.product, b, names)} ↗
                  </button>
                )}
              </div>
            ))}
            <Link to="/operations" className="wd-text">
              Plan a transfer in Operations ↗
            </Link>
          </>
        ) : (
          <Original key={key} id={id} archive={group === "archive"} {...{ props, period }} />
        )}
      </div>
    </div>
  );
}

export function ScopedProduct({ product, props, period, open }) {
  const { names, implementations } = props.invoices;
  const [tab, select] = useState("overview");
  const [query, search] = useState("");
  function choose(next, filter = "") {
    search(filter);
    select(next);
  }
  const books = Object.entries(implementations.books).filter(([, b]) => b.owner === product.key);
  return (
    <Scoped key={props.instanceId + ":" + props.teamId} {...props} scope={"product:" + product.key} period={period}>
      {(snapshot) => {
        const data = Object.fromEntries(snapshot.tables.map((t) => [t.key, t]));
        return (
          <div className="wd-business">
            <nav aria-label="Application sections">
              <button aria-current={tab === "overview" ? "page" : undefined} onClick={() => choose("overview")}>
                Overview
              </button>
              {books.map(([id, b]) => (
                <button key={id} onClick={() => open("registers", "book:" + id)}>
                  Active · {b.title} ↗
                </button>
              ))}
              {snapshot.tables.map((t) => (
                <button
                  key={t.key}
                  aria-current={tab === t.key ? "page" : undefined}
                  onClick={() => choose(t.key)}
                >
                  {t.label}
                </button>
              ))}
            </nav>
            <div className="wd-scroll">
              <div className="wd-sync">
                {snapshot.route === "delayed"
                  ? snapshot.through_round === 0 ? "Update interrupted · Inherited records" : "Update interrupted · Last successful copy"
                  : snapshot.route === "integration"
                    ? "Integrated feed"
                    : snapshot.route === "file"
                      ? "Quarterly file"
                      : "Company reports"}{" "}
                · {periodLabel(snapshot.through_round)}
              </div>
              {tab === "overview" ? (
                <Portfolio
                  plan={implementations}
                  product={product}
                  data={data}
                  period={snapshot.through_round}
                  systemNames={names}
                  choose={choose}
                  open={(_, k, q) => choose(k, q)}
                />
              ) : (
                <div className="co-history">
                  <h2>{data[tab].label}</h2>
                  <CompanyRecords
                    {...props}
                    key={tab + query}
                    initialSnapshot={snapshot}
                    initialTable={tab}
                    initialQuery={query}
                    focus
                  />
                </div>
              )}
            </div>
          </div>
        );
      }}
    </Scoped>
  );
}
