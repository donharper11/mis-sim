/* eslint-disable react/prop-types */
import { useState } from "react";

const pageSize = 3;

function cell(value) {
  if (value == null || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return String(value);
}

function csvCell(value) {
  // Treat text beginning with formula characters as text in spreadsheet apps.
  const prefix = typeof value === "string" && /^\s*[=+@-]/.test(value) ? "'" : "";
  return '"' + prefix + String(value ?? "").replaceAll('"', '""') + '"';
}

function download(rows, round, key) {
  const fields = [...new Set(rows.flatMap(Object.keys))];
  const values = [fields, ...rows.map(row => fields.map(field => row[field]))];
  const csv = values.map(line => line.map(csvCell).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `round-${round}-${key}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

export default function ScoreRecords({ row, round }) {
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const rows = row.details;
  const search = query.trim().toLowerCase();
  const matches = search ? rows.filter(record =>
    Object.values(record).some(value => cell(value).toLowerCase().includes(search))) : rows;
  const start = page * pageSize;
  const end = Math.min(start + pageSize, matches.length);

  return <section className="se-records" aria-label={row.name + " records"}>
    <div className="se-toolbar">
      <h4>Supporting records ({rows.length})</h4>
      {rows.length > 0 && <button className="cc-button cc-button--ghost" type="button"
        onClick={() => download(rows, round, row.key)}>Download all {rows.length} as CSV</button>}
    </div>
    {!rows.length && <p>No supporting records for this round.</p>}
    {rows.length > pageSize && <label>Find a record
      <input type="search" value={query} placeholder="Search all values"
        onChange={e => { setQuery(e.target.value); setPage(0); }} />
    </label>}
    {rows.length > pageSize && <div className="se-pages">
      <button type="button" className="cc-button cc-button--ghost" disabled={!page}
        onClick={() => setPage(page - 1)}>Previous</button>
      <span role="status">{matches.length ? `${start + 1}–${end} of ${matches.length}` : "No matches"}</span>
      <button type="button" className="cc-button cc-button--ghost" disabled={end >= matches.length}
        onClick={() => setPage(page + 1)}>Next</button>
    </div>}
    {matches.slice(start, end).map((record, i) =>
      <dl key={start + i}>
        {Object.entries(record).map(([label, value]) =>
          <div key={label}><dt>{label}</dt><dd>{cell(value)}</dd></div>)}
      </dl>
    )}
  </section>;
}
