/**
 * Automated implementations of the regression catalogue (catalog/regression.yaml), keyed by scenario id.
 * They run against the Demo Shop. A scenario with no implementation here is reported as "Not automated yet".
 */
import { basketAndCheckout } from './basket-checkout.ts';
import type { Scenario } from './helpers.ts';
import { quality } from './quality.ts';
import { storefront } from './storefront.ts';

export const IMPLEMENTATIONS: Record<string, Scenario> = { ...storefront, ...basketAndCheckout, ...quality };

/** Quick, business-critical checks run on every pull request (tagged @smoke). */
export const SMOKE = new Set(['REG-001-01', 'REG-002-06', 'REG-007-01', 'REG-007-14', 'REG-013-01', 'REG-013-08', 'REG-011-30', 'E2E-001']);

const SECTION_REASONS: Record<string, string> = {
  'REG-004': 'the Demo Shop has no search',
  'REG-005': 'the Demo Shop has no filtering or sorting',
  'REG-008': 'the Demo Shop has no customer accounts',
  'REG-009': 'the Demo Shop has no customer accounts',
  'REG-010': 'the Demo Shop has no customer accounts',
  'REG-012': "the Demo Shop has no payment step; automate it on the Shopify store with Shopify's test payment gateway, never real cards",
  'REG-014': 'the Demo Shop has no delivery options',
  'REG-015': 'it needs Shopify admin access',
  'REG-017': 'the Demo Shop has no returns or refunds',
  'REG-019': 'checking emails needs a test inbox',
  'REG-020': 'it needs Shopify admin access',
  'REG-022': "it needs the Shopify Admin API (Shopify's database is never accessed directly)",
  'REG-025': 'only Chromium is installed; add Firefox and WebKit projects to cover other browsers',
  'REG-029': 'the Demo Shop has no analytics',
};

/** Why a scenario is not automated, shown in the results. */
export function notAutomatedReason(sectionId: string, scenarioId: string): string {
  if (/^REG-024-1[3-7]$/.test(scenarioId) || /^REG-024-1[0-2]$/.test(scenarioId)) {
    return 'Out of scope: Exploratest never runs load, stress, spike, soak or concurrency tests against a store. Use a dedicated performance tool against a test environment.';
  }
  const why = SECTION_REASONS[sectionId];
  return why ? `Not automated yet: ${why}.` : 'Not automated yet: the Demo Shop does not have this feature, or the test still needs writing.';
}
