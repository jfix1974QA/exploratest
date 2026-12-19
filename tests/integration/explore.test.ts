import { existsSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { harvestRunDir } from '../../src/harvest.ts';
import { listRegressionTests, runRegression } from '../../src/regression.ts';
import { runExploration } from '../../src/run.ts';

/**
 * Benchmark: the full agent (heuristic decider, fixed seed) against the Demo Shop.
 * With planted bugs it must find all five; on the fixed shop it must find nothing.
 */
const quiet = () => undefined;
/** Generated regression tests go to a scratch pack, never into the repository. */
const pack = mkdtempSync(join(tmpdir(), 'xt-pack-'));
let buggyRunDir = '';

describe('exploration benchmark', () => {
  it('finds every planted bug', async () => {
    const out = mkdtempSync(join(tmpdir(), 'xt-run-'));
    const result = await runExploration({ target: 'demo-shop', mode: 'full', decider: 'heuristic', seed: 5, outDir: out, env: { DEMO_SHOP_BUGS: 'on', EXPLORATEST_REGRESSION_DIR: pack }, log: quiet });
    buggyRunDir = out;
    const keys = new Set(result.findings.map((f) => `${f.oracle}:${f.rule}`));
    expect([...keys].sort()).toEqual(
      [
        'accessibility:label', // B4
        'broken-links:404', // B5
        'cart-math:empty-cart-total-zero', // B1
        'cart-math:total-not-negative', // B1
        'http-5xx:POST 500', // B2
        'page-errors:TypeError: Cannot read properties of undefined (reading "")', // B3
      ].sort(),
    );
    expect(result.sessions.every((s) => s.status === 'completed')).toBe(true);
    for (const f of result.findings) {
      expect(existsSync(join(out, f.screenshot!))).toBe(true);
      // bugs that need interaction carry the steps that revealed them
      if (f.oracle === 'cart-math' || f.oracle === 'http-5xx') expect(f.steps.length).toBeGreaterThan(0);
    }
    for (const file of ['findings.json', 'summary.json', 'run.json']) expect(existsSync(join(out, file))).toBe(true);
    expect(result.summary).toMatchObject({ charters: 6, findings: 6, confirmed: 6, testsGenerated: 6 });
    // every bug became a regression test
    expect(result.regressionTests.map((r) => r.fingerprint).sort()).toEqual(result.findings.map((f) => f.fingerprint).sort());
    for (const r of result.regressionTests) expect(existsSync(join(pack, r.file)), r.file).toBe(true);
  }, 300_000);

  it('turns each bug into a regression test that fails while the bug is present and passes once it is fixed', async () => {
    expect(buggyRunDir).not.toBe('');
    const env = { ...process.env, EXPLORATEST_REGRESSION_DIR: pack };
    const tests = await listRegressionTests(process.cwd(), env);
    expect(tests).toHaveLength(6);
    expect(tests.every((t) => t.tags.includes('bug') && t.tags.includes('demo-shop'))).toBe(true);
    const ids = tests.map((t) => t.id);

    const buggy = await runRegression({ ids, outDir: mkdtempSync(join(tmpdir(), 'xt-reg-')), env: { ...env, DEMO_SHOP_BUGS: 'on' }, log: quiet });
    expect(buggy.summary).toMatchObject({ total: 6, failed: 6, passed: 0 });
    for (const r of buggy.tests) expect(r.error, r.title).toMatch(/Bug fp-[0-9a-f]{8} is still present/);

    const fixed = await runRegression({ ids, outDir: mkdtempSync(join(tmpdir(), 'xt-reg-')), env: { ...env, DEMO_SHOP_BUGS: 'off' }, log: quiet });
    expect(fixed.summary).toMatchObject({ total: 6, passed: 6, failed: 0 });

    // finding the same bugs again adds nothing: each bug has exactly one test
    const again = harvestRunDir(buggyRunDir, process.cwd(), env);
    expect(again).toMatchObject({ created: 0, existing: 6 });
  }, 300_000);

  it('reports nothing on the fixed shop', async () => {
    const out = mkdtempSync(join(tmpdir(), 'xt-run-'));
    const result = await runExploration({ target: 'demo-shop', mode: 'full', decider: 'heuristic', seed: 5, outDir: out, env: { DEMO_SHOP_BUGS: 'off', EXPLORATEST_REGRESSION_DIR: pack }, log: quiet });
    expect(result.findings.map((f) => f.title)).toEqual([]);
  }, 300_000);

  it('refuses to overwrite a folder that is not an Exploratest output', async () => {
    const out = mkdtempSync(join(tmpdir(), 'xt-run-'));
    writeFileSync(join(out, 'important.txt'), 'keep me');
    await expect(runExploration({ target: 'demo-shop', mode: 'short', decider: 'heuristic', outDir: out, env: { EXPLORATEST_REGRESSION_DIR: pack }, log: quiet })).rejects.toThrow(/refusing to overwrite/);
    expect(existsSync(join(out, 'important.txt'))).toBe(true);
  });
});
