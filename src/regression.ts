/**
 * The regression pack: one Playwright test per bug found while exploring (written by src/harvest.ts to
 * tests/regression/found/, or EXPLORATEST_REGRESSION_DIR). Playwright's config uses the same folder as testDir.
 * Lists the tests and runs a chosen subset, using Playwright's own runner and config.
 */
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

/** A test's id: its file inside the pack and the line it starts on, e.g. found/demo-shop/fp-1a2b3c4d.spec.ts:24 */
export const TEST_ID = /^(?!.*\.\.)[\w\-./]+\.(spec|test)\.[cm]?[jt]sx?:\d{1,6}$/;

export type RegressionTest = { id: string; file: string; line: number; suite: string; title: string; tags: string[]; quarantined: boolean };
export type TestOutcome = 'passed' | 'failed' | 'flaky' | 'skipped';
export type RegressionTestResult = { id: string; title: string; outcome: TestOutcome; durationMs: number; error?: string };
export type RegressionSummary = { total: number; passed: number; failed: number; flaky: number; skipped: number };
export type RegressionResult = { summary: RegressionSummary; tests: RegressionTestResult[] };

const playwrightCli = (root: string) => createRequire(join(root, 'package.json')).resolve('@playwright/test/cli');
const stripAnsi = (s: string) => s.replace(/\u001b\[[0-9;]*m/g, '');
const withoutTags = (title: string) => title.replace(/\s*@[\w-]+/g, '').trim();

type JsonSpec = { title: string; file: string; line: number; tags?: string[]; tests: { status?: string; results?: { duration: number; status: string; error?: { message?: string } }[] }[] };
type JsonSuite = { title: string; file: string; specs?: JsonSpec[]; suites?: JsonSuite[] };

function* specsOf(suites: JsonSuite[], parents: string[] = []): Generator<{ spec: JsonSpec; suite: string }> {
  for (const s of suites) {
    // the top-level suite of a file is titled with the file name, which is not a describe block
    const names = s.title && s.title !== s.file && !/\.(spec|test)\.[cm]?[jt]sx?$/.test(s.title) ? [...parents, withoutTags(s.title)] : parents;
    for (const spec of s.specs ?? []) yield { spec, suite: names.join(' › ') };
    yield* specsOf(s.suites ?? [], names);
  }
}

function runPlaywright(root: string, args: string[], env: NodeJS.ProcessEnv, onLine?: (line: string) => void): Promise<{ code: number | null; stdout: string }> {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [playwrightCli(root), 'test', ...args], { cwd: root, env: { ...env, FORCE_COLOR: '0', CI: '' }, windowsHide: true });
    let stdout = '';
    let pending = '';
    const feed = (chunk: Buffer, keep: boolean) => {
      const text = chunk.toString();
      if (keep) stdout += text;
      if (!onLine) return;
      pending += text;
      const lines = pending.split(/\r?\n/);
      pending = lines.pop() ?? '';
      for (const l of lines) if (l.trim()) onLine(stripAnsi(l));
    };
    child.stdout.on('data', (d: Buffer) => feed(d, true));
    child.stderr.on('data', (d: Buffer) => feed(d, false));
    child.on('error', reject);
    child.on('close', (code) => {
      if (onLine && pending.trim()) onLine(stripAnsi(pending));
      resolve({ code, stdout });
    });
  });
}

/** Every test in the regression pack, in file order. */
export async function listRegressionTests(root = process.cwd(), env: NodeJS.ProcessEnv = process.env): Promise<RegressionTest[]> {
  const { code, stdout } = await runPlaywright(root, ['--list', '--reporter=json'], env);
  let report: { suites?: JsonSuite[]; errors?: { message?: string }[] };
  try {
    report = JSON.parse(stdout.slice(stdout.indexOf('{')));
  } catch {
    throw new Error(`Could not list the regression pack (Playwright exited with ${code}).`);
  }
  const errors = (report.errors ?? []).filter((e) => !/No tests found/i.test(e.message ?? ''));
  if (errors.length) throw new Error(`The regression pack has errors: ${stripAnsi(errors[0]?.message ?? '').split('\n')[0]}`);
  return [...specsOf(report.suites ?? [])].map(({ spec, suite }) => {
    const file = spec.file.replace(/\\/g, '/');
    const tags = (spec.tags ?? []).map((t) => t.replace(/^@/, ''));
    return { id: `${file}:${spec.line}`, file, line: spec.line, suite, title: withoutTags(spec.title), tags, quarantined: file.startsWith('quarantine/') || tags.includes('quarantine') };
  });
}

/** Runs the chosen tests and writes regression.json (plus Playwright's results.json and test-results/) to outDir. */
export async function runRegression(opts: { ids: string[]; outDir: string; root?: string; env?: NodeJS.ProcessEnv; log?: (line: string) => void }): Promise<RegressionResult> {
  const root = opts.root ?? process.cwd();
  const log = opts.log ?? console.log;
  if (!opts.ids.length) throw new Error('Choose at least one test to run.');
  for (const id of opts.ids) if (!TEST_ID.test(id)) throw new Error(`Not a regression test id: ${id}`);
  mkdirSync(opts.outDir, { recursive: true });
  const jsonFile = join(opts.outDir, 'results.json');
  log(`Running ${opts.ids.length} regression test(s)…`);
  const { code } = await runPlaywright(
    root,
    [...opts.ids, '--reporter=list,json', '--output', join(opts.outDir, 'test-results')],
    { ...(opts.env ?? process.env), PLAYWRIGHT_JSON_OUTPUT_FILE: jsonFile, PLAYWRIGHT_JSON_OUTPUT_NAME: jsonFile },
    log,
  );
  if (!existsSync(jsonFile)) throw new Error(`Playwright did not produce results (exit code ${code}). See the log above.`);
  const report = JSON.parse(readFileSync(jsonFile, 'utf8')) as { suites?: JsonSuite[]; errors?: { message?: string }[] };
  if (report.errors?.length) for (const e of report.errors) log(`Error: ${stripAnsi(e.message ?? '')}`);

  const tests: RegressionTestResult[] = [...specsOf(report.suites ?? [])].flatMap(({ spec }) =>
    spec.tests.map((t) => {
      const results = t.results ?? [];
      const last = results.at(-1);
      const outcome: TestOutcome = t.status === 'skipped' ? 'skipped' : t.status === 'flaky' ? 'flaky' : t.status === 'expected' ? 'passed' : 'failed';
      const error = outcome === 'failed' ? stripAnsi(results.find((r) => r.error)?.error?.message ?? 'Failed') : undefined;
      return { id: `${spec.file.replace(/\\/g, '/')}:${spec.line}`, title: withoutTags(spec.title), outcome, durationMs: last?.duration ?? 0, ...(error ? { error } : {}) };
    }),
  );
  const count = (o: TestOutcome) => tests.filter((t) => t.outcome === o).length;
  const summary: RegressionSummary = { total: tests.length, passed: count('passed'), failed: count('failed'), flaky: count('flaky'), skipped: count('skipped') };
  if (!tests.length && report.errors?.length) throw new Error('The regression pack could not run. See the log for details.');
  const result = { summary, tests };
  writeFileSync(join(opts.outDir, 'regression.json'), JSON.stringify(result, null, 2));
  log(`Regression pack: ${summary.passed} passed, ${summary.failed} failed, ${summary.flaky} flaky, ${summary.skipped} skipped.`);
  return result;
}
