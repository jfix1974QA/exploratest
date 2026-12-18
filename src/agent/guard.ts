import type { BrowserContext, Page } from '@playwright/test';
import type { Profile } from '../config/schema.ts';

export function hostChecker(allowedHosts: string[]): (url: string) => boolean {
  const allowed = new Set(allowedHosts.map((h) => h.toLowerCase()));
  return (url: string) => {
    try {
      return allowed.has(new URL(url).hostname.toLowerCase());
    } catch {
      return false;
    }
  };
}

/**
 * Safety net: the browser may load assets from anywhere (CDNs), but it may only *navigate to*
 * or *send data to* (non-GET) allowed hosts. Blocked requests are recorded.
 */
export async function installHostGuard(context: BrowserContext, isAllowed: (url: string) => boolean, blocked: string[]): Promise<void> {
  await context.route('**/*', async (route) => {
    const req = route.request();
    const url = req.url();
    if (url.startsWith('data:') || url.startsWith('blob:') || isAllowed(url)) return route.continue();
    if (req.isNavigationRequest() || req.method() !== 'GET') {
      blocked.push(`${req.method()} ${url}`);
      return route.abort('blockedbyclient');
    }
    return route.continue();
  });
}

export class AuthError extends Error {}

/** Gets past a storefront password page. The password is read from the environment, never from config. */
export async function authenticate(page: Page, profile: Profile, env: NodeJS.ProcessEnv = process.env): Promise<void> {
  const auth = profile.auth;
  if (auth.type === 'none') return;
  const password = env[auth.password_env];
  if (!password) throw new AuthError(`Set ${auth.password_env} to the storefront password for ${profile.name}`);
  await page.goto(new URL(auth.path, profile.base_url).toString());
  const field = page.locator('input[type="password"]').first();
  if ((await field.count()) === 0) return; // store is not password protected right now
  await field.fill(password);
  await Promise.all([page.waitForLoadState('load'), field.press('Enter')]);
  await page.waitForLoadState('load');
  if (new URL(page.url()).pathname.startsWith(auth.path) && (await page.locator('input[type="password"]').count()) > 0) {
    throw new AuthError(`Storefront password was not accepted for ${profile.name}`);
  }
}
