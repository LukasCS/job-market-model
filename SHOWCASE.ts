  {
    slug: 'job-market-model',
    row: 69,
    skill: 'Looker',
    name: 'Job Market Model',
    tagline: 'A Malloy semantic model of real LatAm tech job postings, running in the browser on DuckDB.',
    summary: [
      'The model sits on the DuckDB warehouse that the LatAm Tech Job Report builds from 318 real Get on Board postings: sources joined to countries and skills, dimensions, measures, nested views and a dashboard. Posting counts and salary averages stay right across the one-to-many skills join.',
      'On the live page Malloy compiles the model to SQL in the tab and DuckDB-WASM runs it, with the SQL shown for every query and a box for writing new ones. 698 values are checked against plain SQL, and the same model is written as LookML, not run because Looker is paid.',
    ],
    kinds: ['tool'],
    stack: ['Malloy', 'DuckDB', 'DuckDB-WASM', 'SQL', 'LookML', 'Python'],
    live: { url: 'https://lukascs.github.io/job-market-model/', label: 'Open the dashboard', embed: true },
    checks: ['8 of 8 checks in one command: warehouse rebuilt with row 17\'s pipeline, 698 Malloy values equal plain SQL, 11 of 11 queries identical on DuckDB-WASM and the DuckDB file.', 'Page checked in Chromium on Windows 11; Looker not run (paid).'],
    shots: [
      { file: 'job-market-model-1', alt: 'Dashboard drawn from a real DuckDB-WASM run: 318 postings, 90 companies, postings per week and the top 10 skills, SQL first at 98.' },
      { file: 'job-market-model-2', alt: 'Country profiles: each country with its five top skills and its work modes, from two nested Malloy views.' },
    ],
  },
