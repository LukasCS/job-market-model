// The page: Malloy compiles the Job Market Model in the browser and DuckDB-WASM runs it on the warehouse
// tables (Arrow copies in data/). Every number on the page is computed in this tab; there is no server.
import {Runtime, API} from '@malloydata/malloy';
import {DuckDBWASMConnection} from 'malloy-duckdb-wasm-base';
import {MalloyRenderer} from '@malloydata/render';
import {attachWarehouse, withoutExtensions} from './warehouse_views.js';

const here = new URL('.', location.href);
const at = file => new URL(file, here).href;

// DuckDB-WASM loads its WebAssembly and its worker from this site (copied from @duckdb/duckdb-wasm at build).
class PageConnection extends withoutExtensions(DuckDBWASMConnection) {
  getBundles() {
    const eh = {mainModule: at('duckdb/duckdb-eh.wasm'), mainWorker: at('duckdb/duckdb-browser-eh.worker.js')};
    // Only the "eh" build is shipped (WebAssembly exceptions: every current browser has them).
    return {mvp: eh, eh};
  }
}

const QUERIES = [
  ['job_market_dashboard', 'Dashboard', 'Headline numbers with five nested views, drawn by the Malloy renderer as a dashboard.'],
  ['weekly', 'Weeks', 'Postings per week with companies, salaries and the remote share.'],
  ['country_ranking', 'Countries', 'Countries by postings. Most companies on Get on Board are Chilean.'],
  ['skills_top', 'Skills', 'The 15 skills asked for most, counted in postings; the share is of all 318 postings.'],
  ['seniority_salary', 'Salary by level', 'Postings that state a salary, by seniority, in US dollars a month.'],
  ['roles', 'Roles', 'Role families with remote share and salary.'],
  ['work_modes', 'Work mode', 'Remote, hybrid and on site.'],
  ['country_profiles', 'Country profiles (nested)', 'Each country with its five top skills and its work modes: two nested views.'],
  ['skills_by_month', 'Skills by month (nested)', 'The eight top skills with their postings per month.'],
  ['join_fanout_check', 'Join check', 'Posting measures with the one-to-many skills join in the query: still 318 postings, not 839.'],
  ['pipeline_set_aside', 'Rows set aside', 'Rows row 17\'s pipeline left out, with the reason.'],
];

const $ = id => document.getElementById(id);
const status = text => { $('status').textContent = text; };
const renderer = new MalloyRenderer();
let model;

function showResult(result, target) {
  target.replaceChildren();
  const viz = renderer.createViz();
  viz.setResult(API.util.wrapResult(result));
  viz.render(target);
}

async function runNamed(name) {
  const [, label, note] = QUERIES.find(q => q[0] === name);
  for (const b of document.querySelectorAll('#tabs button')) b.classList.toggle('sel', b.dataset.q === name);
  $('title').textContent = label;
  $('note').textContent = note;
  const started = performance.now();
  const result = await model.loadQueryByName(name).run({rowLimit: 100000});
  const ms = performance.now() - started;
  $('timing').textContent = `Compiled and run in this tab in ${ms.toFixed(0)} ms, ${result.data.rowCount} rows.`;
  $('sql').textContent = result.sql;
  showResult(result, $('result'));
  history.replaceState(null, '', `#${name}`);
}

async function runOwn() {
  $('own-error').textContent = '';
  try {
    const started = performance.now();
    const result = await model.loadQuery(`run: ${$('own').value}`).run({rowLimit: 1000});
    $('own-timing').textContent = `${(performance.now() - started).toFixed(0)} ms, ${result.data.rowCount} rows.`;
    $('own-sql').textContent = result.sql;
    showResult(result, $('own-result'));
  } catch (e) {
    $('own-error').textContent = String(e.message || e);
  }
}

async function main() {
  const fetchText = async url => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
    return r.text();
  };
  status('Loading DuckDB-WASM ...');
  const started = performance.now();
  const manifest = JSON.parse(await fetchText(at('data/manifest.json')));
  const connection = new PageConnection({name: 'duckdb'});
  await attachWarehouse(connection, manifest, async file => {
    const r = await fetch(at(`data/${file}`));
    if (!r.ok) throw new Error(`data/${file}: HTTP ${r.status}`);
    return new Uint8Array(await r.arrayBuffer());
  });
  const version = (await connection.runSQL('SELECT version() AS v')).rows[0].v;
  const rows = Object.entries(manifest.tables).map(([t, i]) => `${t} ${i.rows}`).join(', ');
  status(`DuckDB-WASM ${version} running in this tab. Warehouse tables loaded in ` +
    `${(performance.now() - started).toFixed(0)} ms: ${rows}.`);

  const runtime = new Runtime({
    urlReader: {readURL: async url => fetchText(url.toString())},
    connections: {lookupConnection: async () => connection},
  });
  model = runtime.loadModel(new URL(at('model/dashboard.malloy')));
  $('model-src').textContent = await fetchText(at('model/jobs.malloy'));

  for (const [name, label] of QUERIES) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.dataset.q = name;
    b.addEventListener('click', () => runNamed(name).catch(fail));
    $('tabs').append(b);
  }
  $('own-run').addEventListener('click', () => runOwn());
  const first = QUERIES.some(q => q[0] === location.hash.slice(1)) ? location.hash.slice(1) : QUERIES[0][0];
  await runNamed(first);
  document.body.dataset.ready = 'yes';
}

function fail(e) {
  status(`Failed: ${e.message || e}`);
  document.body.dataset.ready = 'failed';
  console.error(e);
}

main().catch(fail);
