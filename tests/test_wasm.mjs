// The page runs the model on DuckDB-WASM from the Arrow copies in site/data. This test runs it that way
// (tools/run_wasm.mjs) and on the DuckDB file (tools/run_model.mjs), and requires the same results.
//   node --test tests/test_wasm.mjs
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const run = script => execFileSync(process.execPath, [script], {cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe']});
const read = file => JSON.parse(fs.readFileSync(path.join(ROOT, 'out', file), 'utf8'));

test('every query gives the same rows on DuckDB-WASM as on the DuckDB file', {timeout: 300_000}, () => {
  run('tools/run_model.mjs');
  run('tools/run_wasm.mjs');
  const native = read('native.json');
  const wasm = read('wasm.json').queries;
  assert.deepEqual(Object.keys(wasm), Object.keys(native));
  for (const name of Object.keys(native)) assert.deepEqual(wasm[name].rows, native[name].rows, name);
});

test('the browser copy of each table has the row count of the warehouse', () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'site', 'data', 'manifest.json'), 'utf8'));
  assert.equal(manifest.tables['core.postings'].rows, 318);
  assert.equal(manifest.tables['core.posting_skills'].rows, 839);
  for (const info of Object.values(manifest.tables)) assert.ok(fs.existsSync(path.join(ROOT, 'site', 'data', info.file)), info.file);
});
