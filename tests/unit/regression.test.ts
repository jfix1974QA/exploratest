import { describe, expect, it } from 'vitest';
import { listRegressionTests, loadRegressionCatalogue, TEST_ID } from '../../src/regression.ts';
import { IMPLEMENTATIONS, notAutomatedReason, SMOKE } from '../regression/scenarios/index.ts';

describe('regression catalogue', () => {
  const catalogue = loadRegressionCatalogue();
  const ids = new Set(catalogue.sections.flatMap((s) => s.scenarios.map((x) => x.id)));

  it('has all 30 sections and 646 scenarios, numbered in order', () => {
    expect(catalogue.sections.map((s) => s.id)).toEqual(Array.from({ length: 30 }, (_, i) => `REG-${String(i + 1).padStart(3, '0')}`));
    expect(ids.size).toBe(646);
    for (const s of catalogue.sections.filter((x) => x.id !== 'REG-030')) {
      expect(s.scenarios.map((x) => x.id)).toEqual(s.scenarios.map((_, i) => `${s.id}-${String(i + 1).padStart(2, '0')}`));
    }
    expect(catalogue.sections.at(-1)!.scenarios.every((x) => /^E2E-\d{3}$/.test(x.id) && x.expected)).toBe(true);
  });

  it('only implements and tags scenarios that exist in the catalogue', () => {
    expect(Object.keys(IMPLEMENTATIONS).filter((id) => !ids.has(id))).toEqual([]);
    for (const id of SMOKE) expect(IMPLEMENTATIONS[id], id).toBeTypeOf('function');
    expect(Object.keys(IMPLEMENTATIONS).length).toBeGreaterThan(100);
  });

  it('accepts only scenario ids, never file paths or Playwright options', () => {
    for (const ok of ['REG-001-01', 'REG-030-25', 'E2E-025']) expect(TEST_ID.test(ok), ok).toBe(true);
    for (const bad of ['REG-1-1', '../x.spec.ts:1', '--reporter=html', 'E2E-1', 'REG-001-01|.*']) expect(TEST_ID.test(bad), bad).toBe(false);
  });

  it('explains why a scenario is not automated, and never load-tests', async () => {
    const sections = await listRegressionTests();
    const notAutomated = sections.flatMap((s) => s.scenarios).filter((x) => !x.automated);
    expect(notAutomated.every((x) => x.reason && x.reason.length > 10)).toBe(true);
    expect(notAutomatedReason('REG-024', 'REG-024-14')).toContain('never runs load');
    expect('REG-024-14' in IMPLEMENTATIONS).toBe(false);
  });
});
