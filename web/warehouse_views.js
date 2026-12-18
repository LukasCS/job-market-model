// Puts the warehouse tables into a DuckDB-WASM database under their warehouse names (core.postings, ...),
// from the Arrow copies in site/data. The Malloy model then reads the same table names in the browser as
// on the DuckDB file. Used by the page (web/main.js) and by tools/run_wasm.mjs.
//
// manifest: the contents of site/data/manifest.json
// loadBytes(file): returns the bytes of site/data/<file> as a Uint8Array

export async function attachWarehouse(connection, manifest, loadBytes) {
  await connection.connecting;
  const schemas = new Set(Object.keys(manifest.tables).map(table => table.split('.')[0]));
  for (const schema of schemas) await connection.runSQL(`CREATE SCHEMA IF NOT EXISTS ${schema}`);
  for (const [table, info] of Object.entries(manifest.tables)) {
    const [schema, name] = table.split('.');
    await connection.connection.insertArrowFromIPCStream(await loadBytes(info.file), {schema, name, create: true});
    const counted = await connection.runSQL(`SELECT count(*) AS n FROM ${table}`);
    const n = Number(counted.rows[0].n);
    if (n !== info.rows) throw new Error(`${table}: ${n} rows in the browser, ${info.rows} in the warehouse`);
  }
}

// The page and the check need no DuckDB extension: Arrow import and the SQL Malloy writes are built in.
// DuckDB-WASM would otherwise download the json and icu extensions from extensions.duckdb.org on first use.
// Turning that off keeps the page working with no network beyond its own files. Malloy's setup also runs
// SET TimeZone='UTC', which needs icu; it is skipped, because the model groups only DATE columns
// (week_start, published_date), which have no time zone.
export function withoutExtensions(ConnectionClass) {
  return class extends ConnectionClass {
    async init() {
      await super.init();
      await this.connection.query('SET autoload_known_extensions = false');
      await this.connection.query('SET autoinstall_known_extensions = false');
    }
    async loadExtension() {}
    async runDuckDBQuery(sql, abortSignal) {
      if (/^SET TimeZone=/i.test(sql.trim())) return {rows: [], totalRows: 0};
      return super.runDuckDBQuery(sql, abortSignal);
    }
  };
}
