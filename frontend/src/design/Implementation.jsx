/* eslint-disable react/prop-types */
import ImplementationResults from "./ImplementationResults.jsx";
import { useState } from "react";
import { periodLabel } from "./periodLabel.js";
import { cash } from "./WorkspaceFinance.jsx";

const actions = {
  test: "Run parallel test",
  deploy: "Deploy",
  activate: "Deploy",
  cancel: "Cancel test",
  rollback: "Roll back",
  retire: "Retire standby",
};
const fee = (c) => cash(c.fee_cents) + " · " + c.minutes + " min";
export const total = (s) =>
  s.unit.endsWith("milli") ? (s.total / 1000).toLocaleString("en-US") + " units" : cash(s.total);
export const ownerName = (key, book, names) => (key === "legacy" ? book.inherited : names[key] || key);

function HostPicker({ hosting, names, value, change, disabled }) {
  const hosts = Object.keys(hosting.hosts);
  return (
    <label>
      Hosting platform{" "}
      <select disabled={disabled || !hosts.length} value={value} onChange={(e) => change(e.target.value)}>
        <option value="">{hosts.length ? "Choose a host" : "Bring a server or cloud platform online first"}</option>
        {hosts.map((h) => <option key={h} value={h}>{names[h] || h}</option>)}
      </select>
    </label>
  );
}

function defaultHost(hosting) {
  const hosts = Object.keys(hosting?.hosts || {});
  return hosts.length === 1 ? hosts[0] : "";
}

function Book({ hosting, id, book, names, pending, send, round, disabled, last }) {
  const { trial, standby, source, mapped, sample, targets } = book;
  const [selected, pick] = useState(pending?.target || trial?.product || "");
  const [mapping, map] = useState(pending?.choice === "test" ? pending.mapping : trial?.mapping || {});
  const target = targets.find((r) => r.product === selected) || targets[0];
  const needsHost = hosting && target?.product === "custom_erp";
  const tested = hosting?.bindings["trial:" + id];
  const [host, setHost] = useState(pending?.host || tested || defaultHost(hosting));
  const name = (key) => ownerName(key, book, names);
  const ready = target && target.ready <= round;
  const status = pending
    ? "Planned"
    : standby
      ? "Standby"
      : trial
        ? trial.issues.length
          ? "Check mapping"
          : "Test passed"
        : ready
          ? "Ready to test"
          : target
            ? "Implementing"
            : "In use";
  const complete = mapped.every((f) => mapping[f]);
  const button = (choice, destination, blocked = false) => (
    <button
      type="button"
      disabled={disabled || blocked}
      onClick={() => send(id, destination, choice, choice === "test" ? mapping : {}, choice === "test" && needsHost ? host : undefined)}
    >
      {actions[choice]} · {fee(book.costs[choice])}
    </button>
  );
  return (
    <details className="ap-reference im-book">
      <summary>
        {book.title} · {name(book.owner)} <span>{status}</span>
      </summary>
      <p>
        {book.count} records · {total(book)} {id === "employees" ? "quarterly employment cost" : ""}
      </p>
      {hosting?.workloads[id] && <p>Hosted on {name(hosting.workloads[id])}</p>}
      {tested && <p>Tested on {name(tested)}</p>}
      {pending?.host && <p>Planned host · {name(pending.host)}</p>}
      {pending ? (
        <p>
          {actions[pending.choice]} · {name(pending.target)} · {fee(book.costs[pending.choice])} · Round {round}{" "}
          <button disabled={disabled} onClick={() => send(id, pending.target, null)}>
            Clear plan
          </button>
        </p>
      ) : standby ? (
        <>
          <p>
            {name(standby.product)} has been on standby since {periodLabel(standby.round)}. Rollback moves current
            records back. Retirement ends this option and preserves the historical reports.
          </p>
          {standby.product === "legacy" && book.contract_cents > 0 && (
            <p>Retiring this register ends {cash(book.contract_cents)} in outside services per quarter, starting at close.</p>
          )}
          <div className="ap-controls">
            {button("rollback", standby.product)}
            {button("retire", standby.product)}
          </div>
        </>
      ) : !target ? (
        <p>
          {book.compatible?.length === 0
            ? "No other eligible system remains."
            : "Compatible systems in Applications include " + (book.compatible || []).map(name).join(", ") + "."}
        </p>
      ) : (
        <>
          <label>
            Destination{" "}
            <select
              value={target.product}
              disabled={disabled || !!trial}
              onChange={(e) => {
                pick(e.target.value);
                map({});
              }}
            >
              {targets.map((r) => (
                <option key={r.product} value={r.product}>
                  {name(r.product)} · Round {r.ready}
                </option>
              ))}
            </select>
          </label>
          {!ready ? (
            <p>Implementation in progress. Testing opens in round {target.ready}.</p>
          ) : (
            <>
              {trial && (
                <div className="im-check">
                  <strong>
                    {periodLabel(trial.round)} · {trial.issues.length ? "Comparison failed" : "Reconciled"} ·{" "}
                    {trial.count} records · {total(trial)}
                  </strong>
                  {trial.issues.map((i) => (
                    <p key={i.field}>
                      {i.reference} · {i.field} received {i.selected}. Use {i.expected} and repeat the test.
                    </p>
                  ))}
                  {!trial.count && <p>No open records. The test checked the field definitions only.</p>}
                </div>
              )}
              {!trial || trial.issues.length > 0 ? (
                <>
                  <p>
                    Match each new field to the existing business record. The importer converts dollars to cents
                    and units to thousandths where required. References and dates carry forward.
                  </p>
                  {needsHost && <HostPicker {...{ hosting, names, disabled }} value={host} change={setHost} />}
                  {mapped.map((field) => (
                    <div key={field} className="im-field">
                      <label>
                        {target.fields[field]}
                        <select
                          disabled={disabled}
                          value={mapping[field] || ""}
                          onChange={(e) => map({ ...mapping, [field]: e.target.value })}
                        >
                          <option value="">Choose source field</option>
                          {Object.entries(source)
                            .sort((a, b) => a[1].localeCompare(b[1]))
                            .map(([key, label]) => (
                              <option key={key} value={key}>
                                {label}
                              </option>
                            ))}
                        </select>
                      </label>
                      {sample.length > 0 && mapping[field] && (
                        <small>Sample · {sample[0][source[mapping[field]]]}</small>
                      )}
                    </div>
                  ))}
                  {last && <p>Testing requires a later round for deployment.</p>}
                  {button("test", target.product, !complete || last || (needsHost && !host))}
                </>
              ) : (
                <>
                  {book.preview.length > 0 && (
                    <table>
                      <thead>
                        <tr>
                          <th>{name(book.owner)}</th>
                          <th>{name(target.product)}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {mapped.map((f) => (
                          <tr key={f}>
                            <td>
                              {source[f]}
                              <br />
                              {sample[0][source[f]]}
                            </td>
                            <td>
                              {target.fields[f]}
                              <br />
                              {book.preview[0][target.fields[f]]}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                  <p>
                    Deploy for Round {round}. {name(book.owner)} will remain on standby.
                  </p>
                  {button("deploy", target.product)}
                </>
              )}
              {trial && button("cancel", target.product)}
            </>
          )}
        </>
      )}
      {book.retired.length > 0 && <p>Retired · {book.retired.map(name).join(", ")}</p>}
    </details>
  );
}

export default function Implementation({ live, submit, saving, status }) {
  const { names, implementations: plan } = live.invoices;
  const disabled = live.locked || saving;
  const [hosts, setHosts] = useState({});
  const send = (module, target, choice, mapping = {}, host) =>
    submit({ module, target, choice, mapping, ...(host ? { host } : {}) }, "implementation");
  return (
    <section className="im-section">
      <h2>System implementation</h2>
      <p>
        Test each register before deploying it. The current system keeps processing transactions during testing.
        Plans take effect at round close.
      </p>
      {live.invoices.register?.delivery?.dispatch && (
        <p>Deploy inventory with orders or supplier invoices in the same ERP to share records directly.
          Custom ERP modules must also share a host. Separate systems need an integration platform for automatic exchange.</p>
      )}
      {Object.entries(plan.books).map(([id, book]) => (
        <Book
          key={id}
          hosting={plan.hosting}
          {...{ id, book, names, disabled, send }}
          pending={plan.pending.find((c) => c.module === id)}
          round={live.round}
          last={live.round >= live.totalRounds}
        />
      ))}
      {plan.services.length > 0 && (
        <details className="ap-reference">
          <summary>Applications and IT services · {plan.services.length}</summary>
          <p>
            These tools use existing company records. They do not replace a register. Deploy each tool when its
            implementation is complete.
          </p>
          {plan.services.map((service) => {
            const needsHost = plan.hosting?.databases.includes(service.product);
            const pending = plan.pending.find((c) => c.module === "service" && c.target === service.product);
            const host = needsHost ? pending?.host ?? hosts[service.product] ?? defaultHost(plan.hosting) : "";
            const activeHost = plan.hosting?.workloads[service.product];
            return (
              <div key={service.product} className="im-service">
                <strong>{names[service.product]}</strong>
                {activeHost && <span>Hosted on {names[activeHost]}</span>}
                {pending && host && <span>Planned host · {names[host]}</span>}
                {needsHost && !pending && !service.active && service.ready <= live.round && (
                  <HostPicker hosting={plan.hosting} {...{ names, disabled }} value={host}
                    change={(h) => setHosts({ ...hosts, [service.product]: h })} />
                )}
                {service.active ? (
                  "Deployed in round " + service.active
                ) : service.ready > live.round ? (
                  "Ready in round " + service.ready
                ) : (
                  <button
                    disabled={disabled || (needsHost && !pending && !host)}
                    onClick={() => send("service", service.product, pending ? null : "activate", {}, pending ? undefined : host)}
                  >
                    {pending ? "Clear plan" : "Deploy"} · {fee(service)}
                  </button>
                )}
              </div>
            );
          })}
        </details>
      )}
      <ImplementationResults rows={plan.outcomes || []} history={plan.history} names={names} actions={actions} />
      {plan.history.length > 0 && (
        <details className="ap-reference">
          <summary>Implementation history</summary>
          {[...plan.history].reverse().map((r) => (
            <div key={r.round + r.module + r.target} className="im-service">
              <strong>
                {periodLabel(r.round)} · {plan.books[r.module]?.title || "Service"} · {actions[r.action]}
              </strong>
              <span>
                {ownerName(r.target, plan.books[r.module], names)} · {fee(r)}{" "}
                {r.count != null && " · " + r.count + " records · " + total(r)}{" "}
                {r.issues > 0 && " · Mapping failed"}
              </span>
            </div>
          ))}
        </details>
      )}
      <div role="status">{status}</div>
    </section>
  );
}
