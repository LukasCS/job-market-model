// Runs every named query of model/dashboard.malloy the way the page does: Malloy compiles the model and
// DuckDB-WASM (the WebAssembly build the browser loads) runs it on the Arrow files in site/data.
// Writes out/wasm.json. Exit code 0 when every query ran.
//
//   node tools/run_wasm.mjs
//   node tools/run_wasm.mjs --from http://127.0.0.1:8000/   (fetch the data files over HTTP, as the page does)
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
import {DuckDBWASMConnection} from '@malloydata/db-duckdb/wasm';
import {ROOT, runAll} from './malloy_runtime.mjs';
import {attachWarehouse, withoutExtensions} from '../web/warehouse_views.js';

const dataDir = path.join(ROOT, 'site', 'data');
const fromAt = process.argv.indexOf('--from');
const base = fromAt > 0 ? new URL('data/', process.argv[fromAt + 1]) : null;
const fetchBytes = async file => {
  const response = await fetch(new URL(file, base));
  if (!response.ok) throw new Error(`${file}: HTTP ${response.status}`);
  return new Uint8Array(await response.arrayBuffer());
};
const loadBytes = base ? fetchBytes : async file => new Uint8Array(fs.readFileSync(path.join(dataDir, file)));
const manifest = JSON.parse(new TextDecoder().decode(await loadBytes('manifest.json')));
// Malloy's Node class finds the DuckDB-WASM files with the pattern /^.*\/dist\//, which a Windows path
// (...\dist\...) never matches ("Unable to resolve @duckdb/duckdb-wasm dist path"). Same files, found with path.
// The worker goes in as a file:// URL: the worker package reads a bare D:\... path as a URL with scheme "d:".
const wasmDist = path.dirname(createRequire(import.meta.url).resolve('@duckdb/duckdb-wasm'));
class PortableConnection extends DuckDBWASMConnection {
  getBundles() {
    return {
      mvp: {mainModule: path.join(wasmDist, 'duckdb-mvp.wasm'), mainWorker: pathToFileURL(path.join(wasmDist, 'duckdb-node-mvp.worker.cjs')).href},
      eh: {mainModule: path.join(wasmDist, 'duckdb-eh.wasm'), mainWorker: pathToFileURL(path.join(wasmDist, 'duckdb-node-eh.worker.cjs')).href},
    };
  }
}
const Connection = withoutExtensions(PortableConnection);
const connection = new Connection({name: 'duckdb'});

const started = performance.now();
await attachWarehouse(connection, manifest, loadBytes);
const version = (await connection.runSQL('SELECT version() AS v')).rows[0].v;
const loadMs = Math.round(performance.now() - started);
const results = await runAll(connection);
await connection.close();

const out = {duckdb_wasm: version, load_ms: loadMs, over_http: Boolean(base), queries: {}};
console.log(`DuckDB-WASM ${version}: warehouse tables loaded${base ? ' over HTTP' : ''} in ${loadMs} ms`);
for (const [name, r] of Object.entries(results)) {
  out.queries[name] = {rows: r.rows, ms: r.ms};
  console.log(`${name}: ${r.rows.length} rows, ${r.ms} ms`);
}
fs.mkdirSync(path.join(ROOT, 'out'), {recursive: true});
fs.writeFileSync(path.join(ROOT, 'out', 'wasm.json'), JSON.stringify(out, null, 2) + '\n');
console.log('wrote out/wasm.json');
process.exit(0);
