import { existsSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { runExploration } from '../../src/run.ts';

/**
 * Benchmark: the full agent (heuristic decider, fixed seed) against the Demo Shop.
 * With planted bugs it must find all five; on the fixed shop it must find nothing.
 */
const quiet = () => undefined;

describe('exploration benchmark', () => {
  it('finds every planted bug', async () => {
    const out = mkdtempSync(join(tmpdir(), 'xt-run-'));
    const result = await runExploration({ target: 'demo-shop', mode: 'full', decider: 'heuristic', seed: 5, outDir: out, env: { DEMO_SHOP_BUGS: 'on' }, log: quiet });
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
    expect(result.summary).toMatchObject({ charters: 6, findings: 6, confirmed: 6 });
  }, 300_000);

  it('reports nothing on the fixed shop', async () => {
    const out = mkdtempSync(join(tmpdir(), 'xt-run-'));
    const result = await runExploration({ target: 'demo-shop', mode: 'full', decider: 'heuristic', seed: 5, outDir: out, env: { DEMO_SHOP_BUGS: 'off' }, log: quiet });
    expect(result.findings.map((f) => f.title)).toEqual([]);
  }, 300_000);

  it('refuses to overwrite a folder that is not an Exploratest output', async () => {
    const out = mkdtempSync(join(tmpdir(), 'xt-run-'));
    writeFileSync(join(out, 'important.txt'), 'keep me');
    await expect(runExploration({ target: 'demo-shop', mode: 'short', decider: 'heuristic', outDir: out, log: quiet })).rejects.toThrow(/refusing to overwrite/);
    expect(existsSync(join(out, 'important.txt'))).toBe(true);
  });
});
