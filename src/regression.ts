/**
 * The regression pack: the scenario catalogue in catalog/regression.yaml, turned into Playwright tests by
 * tests/regression/catalogue.spec.ts. Scenarios with an implementation in tests/regression/scenarios/ run
 * against the Demo Shop; the rest are reported as "Not automated yet" with the reason.
 */
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { parse } from 'yaml';
import { z } from 'zod';

export const REGRESSION_SPEC = 'tests/regression/catalogue.spec.ts';
/** A scenario id: REG-001-01 … or E2E-001 … */
export const TEST_ID = /^(REG-\d{3}-\d{2}|E2E-\d{3})$/;

const catalogueSchema = z.object({
  sections: z
    .array(
      z.object({
        id: z.string().regex(/^REG-\d{3}$/),
        title: z.string().min(1),
        critical: z.boolean().optional(),
        note: z.string().optional(),
        scenarios: z.array(z.object({ id: z.string().regex(TEST_ID), title: z.string().min(1), expected: z.string().optional(), quarantined: z.boolean().optional() })).min(1),
      }),
    )
    .min(1),
});
export type RegressionCatalogue = z.infer<typeof catalogueSchema>;

export type RegressionScenario = { id: string; number: number; title: string; expected?: string; automated: boolean; smoke: boolean; quarantined: boolean; reason?: string };
export type RegressionSection = { id: string; number: number; title: string; critical: boolean; note?: string; scenarios: RegressionScenario[] };
export type TestOutcome = 'passed' | 'failed' | 'flaky' | 'skipped' | 'not-automated';
export type RegressionTestResult = { id: string; title: string; section: string; outcome: TestOutcome; durationMs: number; error?: string; reason?: string };
export type RegressionSummary = { total: number; passed: number; failed: number; flaky: number; skipped: number; notAutomated: number };
export type RegressionResult = { summary: RegressionSummary; tests: RegressionTestResult[] };

export function loadRegressionCatalogue(root = process.cwd()): RegressionCatalogue {
  const catalogue = catalogueSchema.parse(parse(readFileSync(join(root, 'catalog', 'regression.yaml'), 'utf8')));
  const ids = catalogue.sections.flatMap((s) => [s.id, ...s.scenarios.map((x) => x.id)]);
  const dupes = ids.filter((id, i) => ids.indexOf(id) !== i);
  if (dupes.length) throw new Error(`Duplicate ids in catalog/regression.yaml: ${[...new Set(dupes)].join(', ')}`);
  return catalogue;
}

/** Every section and scenario, with whether each one is automated. */
export async function listRegressionTests(root = process.cwd()): Promise<RegressionSection[]> {
  const { IMPLEMENTATIONS, SMOKE, notAutomatedReason } = await import('../tests/regression/scenarios/index.ts');
  return loadRegressionCatalogue(root).sections.map((s, i) => ({
    id: s.id,
    number: i + 1,
    title: s.title,
    critical: !!s.critical,
    ...(s.note ? { note: s.note } : {}),
    scenarios: s.scenarios.map((x, j) => {
      const automated = x.id in IMPLEMENTATIONS;
      return {
        id: x.id,
        number: j + 1,
        title: x.title,
        ...(x.expected ? { expected: x.expected } : {}),
        automated,
        smoke: SMOKE.has(x.id),
        quarantined: !!x.quarantined,
        ...(automated ? {} : { reason: notAutomatedReason(s.id, x.id) }),
      };
    }),
  }));
}

const playwrightCli = (root: string) => createRequire(join(root, 'package.json')).resolve('@playwright/test/cli');
const stripAnsi = (s: string) => s.replace(/\u001b\[[0-9;]*m/g, '');
const escapeRegExp = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

type JsonTest = { status?: string; annotations?: { type: string; description?: string }[]; results?: { duration: number; status: string; error?: { message?: string }; annotations?: { type: string; description?: string }[] }[] };
type JsonSpec = { title: string; tests: JsonTest[] };
type JsonSuite = { title: string; specs?: JsonSpec[]; suites?: JsonSuite[] };

function* specsOf(suites: JsonSuite[], section = ''): Generator<{ spec: JsonSpec; section: string }> {
  for (const s of suites) {
    const id = /^(REG-\d{3})\b/.exec(s.title)?.[1] ?? section;
    for (const spec of s.specs ?? []) yield { spec, section: id };
    yield* specsOf(s.suites ?? [], id);
  }
}

function runPlaywright(root: string, args: string[], env: NodeJS.ProcessEnv, onLine: (line: string) => void): Promise<number | null> {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [playwrightCli(root), 'test', ...args], { cwd: root, env: { ...env, FORCE_COLOR: '0', CI: '' }, windowsHide: true });
    let pending = '';
    const feed = (chunk: Buffer) => {
      pending += chunk.toString();
      const lines = pending.split(/\r?\n/);
      pending = lines.pop() ?? '';
      for (const l of lines) if (l.trim()) onLine(stripAnsi(l));
    };
    child.stdout.on('data', feed);
    child.stderr.on('data', feed);
    child.on('error', reject);
    child.on('close', (code) => {
      if (pending.trim()) onLine(stripAnsi(pending));
      resolve(code);
    });
  });
}

/** Runs the chosen scenarios and writes regression.json (plus Playwright's results.json and test-results/) to outDir. */
export async function runRegression(opts: { ids: string[]; outDir: string; root?: string; env?: NodeJS.ProcessEnv; log?: (line: string) => void }): Promise<RegressionResult> {
  const root = opts.root ?? process.cwd();
  const log = opts.log ?? console.log;
  if (!opts.ids.length) throw new Error('Choose at least one test to run.');
  for (const id of opts.ids) if (!TEST_ID.test(id)) throw new Error(`Not a regression test id: ${id}`);
  mkdirSync(opts.outDir, { recursive: true });
  const jsonFile = join(opts.outDir, 'results.json');
  log(`Running ${opts.ids.length} regression test(s)…`);
  const grep = `\\[(${opts.ids.map(escapeRegExp).join('|')})\\]`;
  const code = await runPlaywright(
    root,
    [REGRESSION_SPEC, '--grep', grep, '--reporter=list,json', '--output', join(opts.outDir, 'test-results')],
    { ...(opts.env ?? process.env), PLAYWRIGHT_JSON_OUTPUT_FILE: jsonFile, PLAYWRIGHT_JSON_OUTPUT_NAME: jsonFile },
    log,
  );
  if (!existsSync(jsonFile)) throw new Error(`Playwright did not produce results (exit code ${code}). See the log above.`);
  const report = JSON.parse(readFileSync(jsonFile, 'utf8')) as { suites?: JsonSuite[]; errors?: { message?: string }[] };
  for (const e of report.errors ?? []) log(`Error: ${stripAnsi(e.message ?? '')}`);

  const tests: RegressionTestResult[] = [...specsOf(report.suites ?? [])].flatMap(({ spec, section }) =>
    spec.tests.map((t) => {
      const m = /^\[([^\]]+)\]\s*(.*)$/.exec(spec.title);
      const results = t.results ?? [];
      const annotations = [...(t.annotations ?? []), ...results.flatMap((r) => r.annotations ?? [])];
      const notAutomated = annotations.find((a) => a.type === 'not-automated');
      const outcome: TestOutcome =
        t.status === 'skipped' ? (notAutomated ? 'not-automated' : 'skipped') : t.status === 'flaky' ? 'flaky' : t.status === 'expected' ? 'passed' : 'failed';
      const error = outcome === 'failed' ? stripAnsi(results.find((r) => r.error)?.error?.message ?? 'Failed') : undefined;
      return {
        id: m?.[1] ?? spec.title,
        title: m?.[2] ?? spec.title,
        section,
        outcome,
        durationMs: results.at(-1)?.duration ?? 0,
        ...(error ? { error } : {}),
        ...(notAutomated?.description ? { reason: notAutomated.description } : {}),
      };
    }),
  );
  const order = new Map(opts.ids.map((id, i) => [id, i]));
  tests.sort((a, b) => (order.get(a.id) ?? 0) - (order.get(b.id) ?? 0));
  const count = (o: TestOutcome) => tests.filter((t) => t.outcome === o).length;
  const summary: RegressionSummary = { total: tests.length, passed: count('passed'), failed: count('failed'), flaky: count('flaky'), skipped: count('skipped'), notAutomated: count('not-automated') };
  if (!tests.length) throw new Error('The regression pack could not run. See the log for details.');
  const result = { summary, tests };
  writeFileSync(join(opts.outDir, 'regression.json'), JSON.stringify(result, null, 2));
  log(`Regression pack: ${summary.passed} passed, ${summary.failed} failed, ${summary.flaky} flaky, ${summary.notAutomated} not automated yet.`);
  return result;
}
