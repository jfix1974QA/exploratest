/**
 * The regression pack, generated from catalog/regression.yaml.
 * Each scenario is one test titled "[ID] title", so it can be chosen by id (--grep "\[REG-007-01\]").
 * Automated scenarios run against the Demo Shop; the others are marked fixme with the reason they are not automated.
 * Tags: @reg-001 … per section, @critical for critical sections, @smoke for the pull-request gate.
 */
import { fileURLToPath } from 'node:url';
import { test } from '@playwright/test';
import { loadRegressionCatalogue } from '../../src/regression.ts';
import { IMPLEMENTATIONS, notAutomatedReason, SMOKE } from './scenarios/index.ts';

const root = fileURLToPath(new URL('../..', import.meta.url));

for (const section of loadRegressionCatalogue(root).sections) {
  const tag = [`@${section.id.toLowerCase()}`, ...(section.critical ? ['@critical'] : [])];
  test.describe(`${section.id} ${section.title}`, { tag }, () => {
    for (const scenario of section.scenarios) {
      const title = `[${scenario.id}] ${scenario.title}`;
      const details = { tag: [...(SMOKE.has(scenario.id) ? ['@smoke'] : []), ...(scenario.quarantined ? ['@quarantine'] : [])] };
      const run = IMPLEMENTATIONS[scenario.id];
      if (run) test(title, details, ({ page, context, request }) => run({ page, context, request }));
      else test.fixme(title, { ...details, annotation: { type: 'not-automated', description: notAutomatedReason(section.id, scenario.id) } }, () => {});
    }
  });
}
