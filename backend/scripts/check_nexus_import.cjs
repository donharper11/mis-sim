// Run with Nexus api-server as the working directory and its local tsx executable.
// The generated exercise uses simple cells without embedded delimiters or newlines.
const fs = require("node:fs");
const path = require("node:path");
const { parseTabular } = require(path.resolve("src/services/tabularImport.ts"));

async function check(folder) {
  const tables = ["invoices", "payments", "receipt_history", "round_results"];
  if (fs.existsSync(path.join(folder, "events.csv")) || fs.existsSync(path.join(folder, "manifest.json"))) {
    tables.push("events");
  }
  for (const name of tables) {
    const filename = name + ".csv";
    const bytes = fs.readFileSync(path.join(folder, filename));
    const parsed = await parseTabular(bytes, { filename, maxRows: 10000, maxColumns: 100 });
    const [header, ...lines] = bytes.toString().trimEnd().split(/\r?\n/);
    if (header !== parsed.columns.map(c => c.name).join(",") || !lines.length || lines.length !== parsed.rowCount) {
      throw Error("Unexpected table shape in " + filename);
    }
    for (const col of parsed.columns) {
      if ((col.name.endsWith("_id") || col.name === "journal") && col.pgType !== "TEXT") {
        throw Error("Expected text for " + col.name);
      }
    }
    lines.forEach((line, i) => {
      const cells = line.split(",");
      if (cells.length !== parsed.columns.length) throw Error("Unexpected CSV layout");
      cells.forEach((cell, j) => {
        const value = parsed.rows[i][j];
        if (typeof value === "number" && cell && value === Number(cell)) return;
        const text = value instanceof Date ? value.toISOString().slice(0, 10) : String(value ?? "");
        if (text !== cell) throw Error(filename + " mismatch in row " + (i + 1) + ", " + parsed.columns[j].name);
      });
    });
    console.log(filename, parsed.rowCount, "rows verified");
  }
}
check(process.argv[2]).catch(error => { console.error(error.message); process.exitCode = 1; });
