/**
 * Runtime for regression tests generated from exploration findings (see src/harvest.ts).
 *
 * A generated test replays the steps that revealed a bug, with the same oracle that found it watching,
 * and fails if the oracle reports the same problem (same fingerprint) again. So the test fails while the
 * bug is present and passes once it is fixed, and keeps it fixed.
 */
import { expect, test, type BrowserContext, type Page } from '@playwright/test';
import { authenticate, hostChecker, installHostGuard } from './agent/guard.ts';
import { loadProfile } from './config/load.ts';
import { createOracles } from './oracles/index.ts';
import { fingerprint, type Detection, type Severity } from './oracles/types.ts';

/** Re-exported so generated tests have a single import, wherever the pack folder is. */
export { test };

export type Bug = {
  fingerprint: string;
  title: string;
  target: string;
  oracle: string;
  rule: string;
  severity: Severity;
  /** Page the exploration session started on, relative to the target's base URL. */
  start: string;
  charter: string;
  run?: string;
  foundAt: string;
};

/** The target's base URL, for test.use({ baseURL }) so replayed page.goto("/path") steps resolve against it. */
export function targetBaseUrl(target: string): string {
  return loadProfile(target, process.cwd(), process.env).base_url;
}

/** Replays a bug's steps and fails if the bug's oracle reports it again. */
export async function expectBugFixed(fixtures: { page: Page; context: BrowserContext }, bug: Bug, replay: () => Promise<void>): Promise<void> {
  const { page, context } = fixtures;
  const env = process.env;
  const profile = loadProfile(bug.target, process.cwd(), env);
  const secret = profile.auth.type === 'storefront_password' ? profile.auth.password_env : undefined;
  test.skip(!!secret && !env[secret], `Set ${secret} to run tests against ${profile.name}.`);

  const isAllowedHost = hostChecker(profile.allowed_hosts);
  await installHostGuard(context, isAllowedHost, []);
  await authenticate(page, profile, env);
  const ctx = { page, isAllowedHost };
  const [oracle] = createOracles([bug.oracle]);
  oracle!.attach(ctx);

  const seen: Detection[] = [];
  await page.goto(bug.start);
  seen.push(...(await oracle!.check(ctx)));
  await replay();
  seen.push(...(await oracle!.check(ctx)));

  const again = seen.filter((d) => fingerprint(d) === bug.fingerprint);
  expect(again.map((d) => `${d.title}\n${d.detail}`), `Bug ${bug.fingerprint} is still present: ${bug.title}`).toEqual([]);
}
