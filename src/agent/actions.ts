import type { Page } from '@playwright/test';
import type { Action, Observation, Step } from './types.ts';

const ACTION_TIMEOUT = 5_000;
const LOAD_TIMEOUT = 15_000;

/** The Playwright statement that replays an action, for evidence and generated tests. */
export function codeFor(action: Action, obs: Observation): string {
  switch (action.type) {
    case 'click': {
      const el = obs.elements.find((e) => e.ref === action.ref);
      return el ? `await ${el.locator}.click();` : `// click on unknown element ${action.ref}`;
    }
    case 'fill': {
      const el = obs.elements.find((e) => e.ref === action.ref);
      return el ? `await ${el.locator}.fill(${JSON.stringify(action.value)});` : `// fill on unknown element ${action.ref}`;
    }
    case 'goto':
      return `await page.goto(${JSON.stringify(action.path)});`;
    case 'back':
      return 'await page.goBack();';
    case 'done':
      return `// done: ${action.reason.replace(/\n/g, ' ')}`;
  }
}

export async function execute(page: Page, action: Action, obs: Observation, index: number): Promise<Step> {
  const urlBefore = page.url();
  const step: Step = { index, action, code: codeFor(action, obs), urlBefore, urlAfter: urlBefore, ok: true };
  try {
    switch (action.type) {
      case 'click':
      case 'fill': {
        const el = obs.elements.find((e) => e.ref === action.ref);
        if (!el) throw new Error(`No element with ref ${action.ref} on the page`);
        const target = page.locator(`[data-xt-ref="${action.ref}"]`);
        if (action.type === 'click') await target.click({ timeout: ACTION_TIMEOUT });
        else await target.fill(action.value, { timeout: ACTION_TIMEOUT });
        break;
      }
      case 'goto':
        if (!action.path.startsWith('/') || action.path.startsWith('//')) throw new Error(`goto only accepts same-site paths, got "${action.path}"`);
        await page.goto(new URL(action.path, page.url()).toString(), { timeout: LOAD_TIMEOUT });
        break;
      case 'back':
        await page.goBack({ timeout: LOAD_TIMEOUT });
        break;
      case 'done':
        break;
    }
    await page.waitForLoadState('load', { timeout: LOAD_TIMEOUT }).catch(() => undefined);
  } catch (err) {
    step.ok = false;
    step.error = (err as Error).message.split('\n')[0];
  }
  step.urlAfter = page.url();
  return step;
}
