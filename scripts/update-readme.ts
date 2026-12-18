/**
 * Exploratest README updater.
 *
 * Runs in CI after every build on main. It:
 *   1. reads the Playwright JSON report and the exploration summary/showcase,
 *   2. appends a record to docs/build-history.json (the portfolio feed),
 *   3. writes shields.io endpoint badges to docs/badges/*.json,
 *   4. rewrites the marker sections of README.md.
 *
 * Every input is optional: missing files produce "n/a" values instead of failing the build.
 * Run with Node 22.6+ (native TypeScript type stripping): node scripts/update-readme.ts
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';

const env = process.env;
const paths = {
  readme: env.README_PATH ?? 'README.md',
  pwResults: env.PW_RESULTS ?? 'results/results.json',
  summary: env.EXPLORE_SUMMARY ?? 'exploratest-out/summary.json',
  showcase: env.EXPLORE_SHOWCASE ?? 'exploratest-out/showcase.json',
  history: env.BUILD_HISTORY ?? 'docs/build-history.json',
  badgeDir: env.BADGE_DIR ?? 'docs/badges',
};
const HISTORY_LIMIT = Number(env.HISTORY_LIMIT ?? 100);
const TABLE_ROWS = Number(env.TABLE_ROWS ?? 10);

type BuildRecord = {
  run: number;
  date: string;
  commit: string;
  branch: string;
  status: 'passed' | 'failed';
  tests: { total: number; passed: number; failed: number; flaky: number; skipped: number; passRate: number | null; durationSec: number };
  exploration: { charters: number | null; findings: number | null; confirmed: number | null; testsGenerated: number | null };
  reportUrl: string | null;
  runUrl: string | null;
};

type Showcase = {
  charter: { area: string; technique: string; goal: string; persona?: string; budget?: string; oracles?: string[] };
  reasoning: string[];
  finding: { severity: string; oracle: string; fingerprint: string; title: string; issueUrl?: string; deterministic?: boolean };
  test: string;
};

function readJson<T>(path: string): T | null {
  if (!existsSync(path)) return null;
  try {
    return JSON.parse(readFileSync(path, 'utf8')) as T;
  } catch (err) {
    console.warn(`⚠️  Could not parse ${path}: ${(err as Error).message}`);
    return null;
  }
}

function writeJson(path: string, data: unknown): void {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, JSON.stringify(data, null, 2) + '\n');
}

function replaceSection(doc: string, name: string, body: string): string {
  const start = `<!-- EXPLORATEST:${name}:START -->`;
  const end = `<!-- EXPLORATEST:${name}:END -->`;
  const i = doc.indexOf(start);
  const j = doc.indexOf(end);
  if (i === -1 || j === -1 || j < i) throw new Error(`README is missing the ${name} markers`);
  return doc.slice(0, i + start.length) + '\n' + body.trim() + '\n' + doc.slice(j);
}

// ---------- gather inputs ----------
const repo = env.GITHUB_REPOSITORY ?? 'your-user/exploratest';
const [owner, repoName] = repo.split('/');
const server = env.GITHUB_SERVER_URL ?? 'https://github.com';
// GitHub Pages hostnames are always lowercase
const pagesUrl = (env.PAGES_URL ?? `https://${owner!.toLowerCase()}.github.io/${repoName}`).replace(/\/$/, '');
const run = Number(env.GITHUB_RUN_NUMBER ?? 0);
const runUrl = env.GITHUB_RUN_ID ? `${server}/${repo}/actions/runs/${env.GITHUB_RUN_ID}` : null;

const pw = readJson<{ stats?: { expected?: number; unexpected?: number; flaky?: number; skipped?: number; duration?: number } }>(paths.pwResults);
const s = pw?.stats ?? {};
const passed = s.expected ?? 0;
const failed = s.unexpected ?? 0;
const flaky = s.flaky ?? 0;
const skipped = s.skipped ?? 0;
const total = passed + failed + flaky + skipped;
const executed = total - skipped;
const passRate = executed > 0 ? Math.round(((passed + flaky) / executed) * 1000) / 10 : null;

const summary = readJson<{ charters?: number; findings?: number; confirmed?: number; testsGenerated?: number }>(paths.summary);
const showcase = readJson<Showcase>(paths.showcase);

const record: BuildRecord = {
  run,
  date: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
  commit: (env.GITHUB_SHA ?? 'local').slice(0, 7),
  branch: env.GITHUB_REF_NAME ?? 'local',
  status: env.BUILD_STATUS === 'failed' || failed > 0 ? 'failed' : 'passed',
  tests: { total, passed, failed, flaky, skipped, passRate, durationSec: Math.round((s.duration ?? 0) / 1000) },
  exploration: {
    charters: summary?.charters ?? null,
    findings: summary?.findings ?? null,
    confirmed: summary?.confirmed ?? null,
    testsGenerated: summary?.testsGenerated ?? null,
  },
  reportUrl: run ? `${pagesUrl}/builds/${run}/` : null,
  runUrl,
};

// ---------- build history (portfolio feed) ----------
const history = (readJson<BuildRecord[]>(paths.history) ?? []).filter((b) => b.run !== record.run);
history.unshift(record);
writeJson(paths.history, history.slice(0, HISTORY_LIMIT));

// ---------- shields.io endpoint badges ----------
const color = (ok: boolean, warn = false) => (ok ? 'brightgreen' : warn ? 'yellow' : 'red');
writeJson(`${paths.badgeDir}/tests.json`, {
  schemaVersion: 1,
  label: 'regression',
  message: total ? `${passed + flaky}/${executed} passed` : 'no results',
  color: total ? color(failed === 0, flaky > 0) : 'lightgrey',
});
writeJson(`${paths.badgeDir}/findings.json`, {
  schemaVersion: 1,
  label: 'AI findings (last build)',
  message: String(record.exploration.findings ?? 'n/a'),
  color: record.exploration.findings ? 'orange' : 'blue',
});
writeJson(`${paths.badgeDir}/generated.json`, {
  schemaVersion: 1,
  label: 'AI-generated tests (total)',
  message: String(history.reduce((n, b) => n + (b.exploration.testsGenerated ?? 0), 0)),
  color: '8A2BE2',
});

// ---------- README sections ----------
const n = (v: number | null) => (v === null ? 'n/a' : String(v));
const pct = (v: number | null) => (v === null ? 'n/a' : `${v}%`);
const icon = (b: BuildRecord) => (b.status === 'passed' ? '✅ Passed' : '❌ Failed');
const raw = `https://raw.githubusercontent.com/${repo}/main/${paths.badgeDir}`;
const endpoint = (file: string) => `https://img.shields.io/endpoint?url=${encodeURIComponent(`${raw}/${file}`)}`;

const badges = [
  `[![CI](${server}/${repo}/actions/workflows/ci.yml/badge.svg?branch=main)](${server}/${repo}/actions/workflows/ci.yml)`,
  `[![Regression](${endpoint('tests.json')})](${pagesUrl}/builds/latest/)`,
  `[![AI findings](${endpoint('findings.json')})](${server}/${repo}/actions)`,
  `[![AI-generated tests](${endpoint('generated.json')})](tests/regression)`,
].join('\n');

const stats = `
| Build | Result | Regression tests | Pass rate | Flaky | AI charters | AI findings | Tests generated | Duration | Report |
|---|---|---|---|---|---|---|---|---|---|
| [#${record.run}](${record.runUrl ?? '#'}) | ${icon(record)} | ${record.tests.passed + record.tests.flaky}/${executed} | ${pct(record.tests.passRate)} | ${record.tests.flaky} | ${n(record.exploration.charters)} | ${n(record.exploration.findings)} | ${n(record.exploration.testsGenerated)} | ${record.tests.durationSec}s | [View](${record.reportUrl ?? '#'}) |
`;

const builds = [
  '| Build | Date (UTC) | Commit | Result | Tests passed | Pass rate | AI findings | Tests generated | Report |',
  '|---|---|---|---|---|---|---|---|---|',
  ...history.slice(0, TABLE_ROWS).map(
    (b) =>
      `| [#${b.run}](${b.runUrl ?? '#'}) | ${b.date.slice(0, 16).replace('T', ' ')} | \`${b.commit}\` | ${icon(b)} | ${b.tests.passed + b.tests.flaky}/${b.tests.total - b.tests.skipped} | ${pct(b.tests.passRate)} | ${n(b.exploration.findings)} | ${n(b.exploration.testsGenerated)} | [View](${b.reportUrl ?? '#'}) |`,
  ),
  '',
  `<sub>Showing the last ${Math.min(TABLE_ROWS, history.length)} of ${history.length} recorded builds. Full history: [\`docs/build-history.json\`](docs/build-history.json).</sub>`,
].join('\n');

let readme = readFileSync(paths.readme, 'utf8');
readme = replaceSection(readme, 'BADGES', badges);
readme = replaceSection(readme, 'STATS', stats);
readme = replaceSection(readme, 'BUILDS', builds);

if (showcase) {
  const c = showcase.charter;
  const f = showcase.finding;
  const meta = [c.persona && `Persona: \`${c.persona}\``, c.budget && `Budget: ${c.budget}`, c.oracles?.length && `Oracles: ${c.oracles.map((o) => `\`${o}\``).join(', ')}`]
    .filter(Boolean)
    .join(' · ');
  const example = `
**🧭 Charter** *(real example from build [#${record.run}](${record.runUrl ?? '#'}))*
> Explore **${c.area}** with **${c.technique}** to discover **${c.goal}**.
${meta ? `> ${meta}` : ''}

**🔍 Agent reasoning (abridged)**
\`\`\`text
${showcase.reasoning.join('\n')}
\`\`\`

**🐞 Finding**: \`${f.severity}\` · oracle \`${f.oracle}\` (${f.deterministic === false ? 'LLM judge, needs triage' : 'deterministic'}) · fingerprint \`${f.fingerprint}\`${f.issueUrl ? ` · [issue](${f.issueUrl})` : ''}
> ${f.title}

**🧪 Generated regression test**
\`\`\`ts
${showcase.test.trim()}
\`\`\`
`;
  readme = replaceSection(readme, 'AI-EXAMPLE', example);
}

readme = replaceSection(
  readme,
  'UPDATED',
  `<sub>Live sections last updated automatically by CI on ${record.date} (build #${record.run}, commit \`${record.commit}\`).</sub>`,
);
writeFileSync(paths.readme, readme);
console.log(`✅ README updated for build #${record.run}: ${record.status}, ${passed + flaky}/${executed} passed.`);
