/* eslint-disable react/prop-types */
import { useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";

// ROSTER-01: import a class list from CSV. Preview first (nothing is saved), then apply.
// New accounts get an initial password that is shown once here, to download and hand out.

const TEMPLATE = "student_id,name,email,team\nS-1001,Ana Lim,ana.lim@example.edu,Team 1\nS-1002,Ben Wu,ben.wu@example.edu,Team 1\n";

const ACTION_TEXT = {
  create: "New account",
  enroll: "Enroll existing account",
  move: "Change team",
  unchanged: "Already enrolled",
  error: "Needs fixing",
};

function download(name, text) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

function csvCell(value) {
  const text = String(value ?? "");
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export default function RosterImport({ sectionId, sectionLabel, disabledReason, onApplied }) {
  const [text, setText] = useState("");
  const [fileName, setFileName] = useState("");
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function runPreview(csv) {
    setBusy(true); setError(""); setResult(null);
    try {
      setPreview((await apiClient.post(`/instructor/sections/${sectionId}/roster-import/preview`, { csv })).data);
    } catch (requestError) {
      setPreview(null);
      setError(errorMessage(requestError, "The file could not be checked. Please try again."));
    } finally {
      setBusy(false);
    }
  }

  async function chooseFile(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const csv = await file.text();
    setText(csv); setFileName(file.name);
    await runPreview(csv);
  }

  async function apply() {
    setBusy(true); setError("");
    try {
      const data = (await apiClient.post(`/instructor/sections/${sectionId}/roster-import/apply`, { csv: text })).data;
      setResult(data); setPreview(null);
      onApplied?.();
    } catch (requestError) {
      setError(errorMessage(requestError, "The roster could not be imported. Nothing was changed."));
    } finally {
      setBusy(false);
    }
  }

  function downloadPasswords() {
    const rows = [["student_id", "name", "email", "team", "initial_password"], ...result.new_accounts.map((a) => [a.student_id, a.name, a.email, a.team, a.password])];
    download(`initial-passwords-${sectionLabel || sectionId}.csv`, rows.map((row) => row.map(csvCell).join(",")).join("\n") + "\n");
  }

  const counts = preview?.counts || {};
  return (
    <div className="roster-import">
      <div className="roster-import__intro">
        <h4>Import students from a CSV file</h4>
        <p className="muted-copy">Columns: <code>student_id</code>, <code>name</code>, <code>email</code>, and optionally <code>team</code>. Teams named in the file are created. You will see every row before anything is saved.</p>
      </div>
      {disabledReason ? <p className="muted-copy">{disabledReason}</p> : (
        <div className="setup-inline-form">
          <label className="roster-import__file">
            <span>{fileName ? `Choose another file (now: ${fileName})` : "Choose CSV file"}</span>
            <input type="file" accept=".csv,text/csv" onChange={chooseFile} disabled={busy} aria-label="Roster CSV file" />
          </label>
          <button type="button" className="roster-import__link" onClick={() => download("roster-template.csv", TEMPLATE)}>Download template</button>
        </div>
      )}
      {busy && <p className="muted-copy" role="status">Checking…</p>}
      {error && <p className="workspace-message workspace-message--error" role="alert">{error}</p>}

      {preview && (
        <div className="roster-import__preview" aria-label="Roster preview">
          <p className="roster-import__summary">
            {plural(counts.create || 0, "new account", "new accounts")} · {plural(counts.enroll || 0, "existing account", "existing accounts")} to enroll · {plural(counts.move || 0, "team change", "team changes")} · {counts.unchanged || 0} already enrolled · <strong className={counts.error ? "roster-import__bad" : ""}>{plural(counts.error || 0, "row needs", "rows need")} fixing</strong>
            {preview.teams_to_create.length > 0 && <> · new teams: {preview.teams_to_create.join(", ")}</>}
          </p>
          {preview.problems.map((problem) => <p key={problem} className="workspace-message workspace-message--error" role="alert">{problem}</p>)}
          <div className="setup-table-wrap">
            <table className="setup-table">
              <thead><tr><th>Line</th><th>Student</th><th>Email</th><th>Team</th><th>Result</th></tr></thead>
              <tbody>{preview.rows.map((row) => (
                <tr key={row.line} className={row.errors.length ? "roster-import__row--bad" : ""}>
                  <td>{row.line}</td>
                  <td>{row.name || "—"}<small>{row.student_id || "No student ID"}</small></td>
                  <td>{row.email || "—"}</td>
                  <td>{row.team || "—"}{row.action === "move" && row.current_team ? <small>now {row.current_team}</small> : null}</td>
                  <td>{row.errors.length ? <span className="roster-import__bad">{row.errors.join(" ")}</span> : ACTION_TEXT[row.action]}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
          <div className="setup-inline-form">
            <button type="button" className="btn-primary" onClick={apply} disabled={busy || !preview.can_apply}>
              {preview.can_apply ? `Import ${preview.rows.filter((r) => r.action !== "unchanged").length} students` : "Fix the file to import"}
            </button>
            {!preview.can_apply && !counts.error && !preview.problems.length && <span className="muted-copy">Everyone in this file is already enrolled as listed.</span>}
          </div>
        </div>
      )}

      {result && (
        <div className="roster-import__result" role="status">
          <p className="workspace-message workspace-message--ok">
            Imported: {plural(result.counts.create, "new account", "new accounts")}, {plural(result.counts.enroll, "existing account", "existing accounts")} enrolled, {plural(result.counts.move, "team change", "team changes")}.
          </p>
          {result.new_accounts.length > 0 && (
            <>
              <p><strong>Download the initial passwords now.</strong> They are shown only this once and cannot be looked up later.</p>
              <div className="setup-inline-form"><button type="button" className="btn-primary" onClick={downloadPasswords}>Download initial passwords (CSV)</button></div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
