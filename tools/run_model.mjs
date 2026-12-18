// Runs every named query of model/dashboard.malloy with Malloy on the DuckDB file data/warehouse.duckdb
// (built by warehouse/build.py) and writes the results to out/native.json.
//
//   node tools/run_model.mjs            print one line per query
//   node tools/run_model.mjs --sql      also print the SQL Malloy wrote for each query
import fs from 'node:fs';
import path from 'node:path';
import {DuckDBConnection} from '@malloydata/db-duckdb';
import {ROOT, runAll} from './malloy_runtime.mjs';

const db = path.join(ROOT, 'data', 'warehouse.duckdb');
if (!fs.existsSync(db)) {
  console.error('data/warehouse.duckdb is missing; run: python warehouse/build.py');
  process.exit(2);
}
const connection = new DuckDBConnection({
  name: 'duckdb', databasePath: db, readOnly: true,
  // No network: the model reads only the local file, so DuckDB does not try to download httpfs.
  enableExternalAccess: false,
});
const results = await runAll(connection);
await connection.close();

const out = {};
for (const [name, r] of Object.entries(results)) {
  out[name] = {rows: r.rows, sql: r.sql, ms: r.ms};
  console.log(`${name}: ${r.rows.length} rows, ${r.ms} ms`);
  if (process.argv.includes('--sql')) console.log(r.sql + '\n');
}
fs.mkdirSync(path.join(ROOT, 'out'), {recursive: true});
fs.writeFileSync(path.join(ROOT, 'out', 'native.json'), JSON.stringify(out, null, 2) + '\n');
console.log('wrote out/native.json');
