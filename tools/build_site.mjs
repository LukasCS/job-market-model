// Builds the static page in site/: bundles web/main.js with Malloy, the Malloy renderer and the DuckDB-WASM
// client into site/app.js, copies the DuckDB-WASM files to site/duckdb/ and the model to site/model/.
// site/data/ (the warehouse tables) comes from warehouse/build.py and is committed.
//
//   node tools/build_site.mjs
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {build} from 'esbuild';
import {ROOT} from './malloy_runtime.mjs';

const require = createRequire(import.meta.url);
const site = path.join(ROOT, 'site');
const wasmDist = path.dirname(require.resolve('@duckdb/duckdb-wasm/dist/duckdb-eh.wasm'));
const malloyDuckdb = path.dirname(require.resolve('@malloydata/db-duckdb/package.json'));

const started = performance.now();
await build({
  entryPoints: [path.join(ROOT, 'web', 'main.js')],
  outfile: path.join(site, 'app.js'),
  bundle: true,
  format: 'esm',
  platform: 'browser',
  target: 'es2022',
  minify: true,
  sourcemap: false,
  legalComments: 'none',
  logLevel: 'warning',
  // The browser-only base class of Malloy's DuckDB-WASM connection, without the MotherDuck client.
  alias: {'malloy-duckdb-wasm-base': path.join(malloyDuckdb, 'dist', 'duckdb_wasm_connection.js')},
  // process.env.NODE_DEBUG: read at load time by the bundled util helper; a browser has no process object
  // (Chromium on Windows, 2026-12-19: "ReferenceError: process is not defined", the page never started).
  define: {'process.env.NODE_ENV': '"production"', 'process.env.NODE_DEBUG': 'undefined'},
});

fs.mkdirSync(path.join(site, 'duckdb'), {recursive: true});
for (const file of ['duckdb-eh.wasm', 'duckdb-browser-eh.worker.js']) {
  fs.copyFileSync(path.join(wasmDist, file), path.join(site, 'duckdb', file));
}
fs.mkdirSync(path.join(site, 'model'), {recursive: true});
for (const file of ['jobs.malloy', 'dashboard.malloy']) {
  fs.copyFileSync(path.join(ROOT, 'model', file), path.join(site, 'model', file));
}
const size = f => (fs.statSync(path.join(site, f)).size / 1e6).toFixed(1);
console.log(`site/app.js ${size('app.js')} MB, site/duckdb/duckdb-eh.wasm ${size('duckdb/duckdb-eh.wasm')} MB, ` +
  `built in ${((performance.now() - started) / 1000).toFixed(1)} s`);
