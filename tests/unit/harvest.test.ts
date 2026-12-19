import { existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { Finding, Step } from '../../src/agent/types.ts';
import { harvestFindings, stepCode, testSource } from '../../src/harvest.ts';

const step = (code: string, ok = true): Step => ({ index: 1, action: { type: 'back', reason: '' }, code, urlBefore: 'http://127.0.0.1:4400/', urlAfter: 'http://127.0.0.1:4400/', ok });

const finding = (over: Partial<Finding> = {}): Finding => ({
  oracle: 'broken-links',
  rule: '404',
  severity: 'sev-medium',
  title: 'Broken link: /shipping returns 404',
  detail: 'Navigation to /shipping returned 404.',
  url: 'http://127.0.0.1:4400/shipping',
  deterministic: true,
  fingerprint: 'fp-1a2b3c4d',
  charterId: 'landmark-navigation',
  steps: [step('await page.getByRole("contentinfo").getByRole("link", { name: "Shipping", exact: true }).click();')],
  occurrences: 1,
  ...over,
});

describe('generated regression tests', () => {
  it('keeps replayable Playwright steps as code', () => {
    for (const code of ['await page.goto("/cart");', 'await page.goBack();', 'await page.getByRole("button", { name: "Apply", exact: true }).click();', 'await page.locator("#qty").fill("11");']) {
      expect(stepCode(step(code))).toBe(code);
    }
  });

  it('never turns anything else into code, whatever the site under test put in its labels', () => {
    for (const code of [
      'await page.getByRole("button", { name: "x" }).click(); require("child_process").exec("calc");',
      'process.exit(1);',
      'await page.getByRole("link", { name: "a" }).click(',
      'await page.goto("/")\nprocess.exit(1);',
    ]) {
      expect(stepCode(step(code)), code).toMatch(/^\/\/ step 1 not replayable: /);
    }
    expect(stepCode(step('await page.goto("/x");', false))).toMatch(/^\/\/ step 1 failed during exploration/);
  });

  it('writes a readable test that replays the steps and checks the bug with its oracle', () => {
    const src = testSource(finding({ title: 'Evil */ title\nwith a newline' }), 'demo-shop', '../../../src/regression-runtime.ts', 'run-1');
    expect(src).toContain("import { expectBugFixed, targetBaseUrl, test, type Bug } from '../../../src/regression-runtime.ts';");
    expect(src).toContain('test("[fp-1a2b3c4d] Evil */ title with a newline", { tag: ["@bug","@demo-shop","@sev-medium","@broken-links"] }');
    expect(src).toContain('    await page.getByRole("contentinfo").getByRole("link", { name: "Shipping", exact: true }).click();');
    expect(src).toContain(' * Bug: Evil *\\/ title with a newline'); // cannot close the header comment early
    expect(src).toContain('"start": "/"');
  });

  it('adds one test per bug and never overwrites an existing one', () => {
    const pack = mkdtempSync(join(tmpdir(), 'xt-harvest-'));
    const env = { EXPLORATEST_REGRESSION_DIR: pack };
    const first = harvestFindings({ findings: [finding(), finding({ fingerprint: 'fp-99999999', deterministic: false })], target: 'demo-shop', root: process.cwd(), env });
    expect(first).toMatchObject({ created: 1, existing: 0 }); // judgement calls (not deterministic) are not turned into tests
    const file = join(pack, 'found', 'demo-shop', 'fp-1a2b3c4d.spec.ts');
    expect(existsSync(file)).toBe(true);
    writeFileSync(file, '// reviewed by a person\n' + readFileSync(file, 'utf8'));
    const again = harvestFindings({ findings: [finding()], target: 'demo-shop', root: process.cwd(), env });
    expect(again).toMatchObject({ created: 0, existing: 1 });
    expect(readFileSync(file, 'utf8')).toMatch(/^\/\/ reviewed by a person/);
  });
});
