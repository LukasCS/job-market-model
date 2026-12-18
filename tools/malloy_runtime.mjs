// Shared by tools/run_model.mjs and tools/run_wasm.mjs: a Malloy runtime that reads model files from disk,
// the list of named queries in model/dashboard.malloy, and a plain form of each result for comparing.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {Runtime, API} from '@malloydata/malloy';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const DASHBOARD = pathToFileURL(path.join(ROOT, 'model', 'dashboard.malloy'));

const urlReader = {
  readURL: async url => fs.readFileSync(fileURLToPath(url), 'utf8'),
};

export function makeRuntime(connection) {
  return new Runtime({urlReader, connections: {lookupConnection: async () => connection}});
}

// Names of the `query:` statements in model/dashboard.malloy, in file order.
export function queryNames() {
  const text = fs.readFileSync(fileURLToPath(DASHBOARD), 'utf8');
  return [...text.matchAll(/^query:\s+([a-z_]+)\s+is/gm)].map(m => m[1]);
}

// Turns a result into plain rows: numbers as numbers, dates as YYYY-MM-DD, nested results as arrays.
export function plain(value) {
  if (value === null || value === undefined) return null;
  if (typeof value === 'bigint') return Number(value);
  if (value instanceof Date) return value.toISOString().slice(0, 10);
  if (Array.isArray(value)) return value.map(plain);
  if (typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, plain(v)]));
  }
  if (typeof value === 'string' && /^-?\d+$/.test(value) && value.length < 16) return Number(value);
  return value;
}

export async function runAll(connection, names = queryNames()) {
  const runtime = makeRuntime(connection);
  const model = runtime.loadModel(DASHBOARD);
  const out = {};
  for (const name of names) {
    const started = performance.now();
    const result = await model.loadQueryByName(name).run({rowLimit: 100000});
    out[name] = {
      rows: plain(result.data.toObject()),
      sql: result.sql,
      ms: Math.round((performance.now() - started) * 10) / 10,
      wrapped: API.util.wrapResult(result),
    };
  }
  return out;
}
