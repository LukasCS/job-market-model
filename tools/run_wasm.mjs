// Runs every named query of model/dashboard.malloy the way the page does: Malloy compiles the model and
// DuckDB-WASM (the WebAssembly build the browser loads) runs it on the Parquet files in site/data.
// Writes out/wasm.json. Exit code 0 when every query ran.
//
//   node tools/run_wasm.mjs
import fs from 'node:fs';
import path from 'node:path';
import {DuckDBWASMConnection} from '@malloydata/db-duckdb/wasm';
import {ROOT, runAll} from './malloy_runtime.mjs';
import {attachWarehouse, withoutExtensions} from '../web/warehouse_views.js';

const dataDir = path.join(ROOT, 'site', 'data');
const manifest = JSON.parse(fs.readFileSync(path.join(dataDir, 'manifest.json'), 'utf8'));
const Connection = withoutExtensions(DuckDBWASMConnection);
const connection = new Connection({name: 'duckdb'});

const started = performance.now();
await attachWarehouse(connection, manifest, async file => new Uint8Array(fs.readFileSync(path.join(dataDir, file))));
const version = (await connection.runSQL('SELECT version() AS v')).rows[0].v;
const loadMs = Math.round(performance.now() - started);
const results = await runAll(connection);
await connection.close();

const out = {duckdb_wasm: version, load_ms: loadMs, queries: {}};
console.log(`DuckDB-WASM ${version}: warehouse tables loaded in ${loadMs} ms`);
for (const [name, r] of Object.entries(results)) {
  out.queries[name] = {rows: r.rows, ms: r.ms};
  console.log(`${name}: ${r.rows.length} rows, ${r.ms} ms`);
}
fs.mkdirSync(path.join(ROOT, 'out'), {recursive: true});
fs.writeFileSync(path.join(ROOT, 'out', 'wasm.json'), JSON.stringify(out, null, 2) + '\n');
console.log('wrote out/wasm.json');
process.exit(0);
