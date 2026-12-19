import type { Page } from '@playwright/test';
import type { Observation, PageElement } from './types.ts';

const CAPTCHA_TEXT = /verify (that )?you are (a )?human|complete the captcha/i;

type Landmark = { role: 'main' | 'banner' | 'contentinfo' | 'navigation' | 'complementary'; name?: string };
type RawElement = Omit<PageElement, 'locator'> & { css: string; landmark?: Landmark };

/**
 * Lists the page's visible interactive elements with roles, accessible names and form membership.
 * Each element is tagged with data-xt-ref so actions can target it, and gets a replayable locator:
 * getByRole(role, { name, exact: true }) inside its page region (main content, header, footer or a named
 * navigation) when unique there, else on the page, otherwise a CSS fallback. Scoping keeps a replayed step
 * pointing at the same element when other parts of the page change, for example after a bug is fixed.
 */
export async function observe(page: Page): Promise<Observation> {
  const raw: RawElement[] = await page.evaluate(() => {
    const forms = Array.from(document.forms);
    const nodes = Array.from(document.querySelectorAll<HTMLElement>('a[href], button, input:not([type=hidden]), select, textarea'));
    const out: RawElement[] = [];
    const text = (s: string | null | undefined) => (s ?? '').replace(/\s+/g, ' ').trim();
    const cssEscape = (s: string) => (window.CSS && CSS.escape ? CSS.escape(s) : s.replace(/[^\w-]/g, '\\$&'));
    for (const el of nodes) {
      const rect = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      if (rect.width === 0 || rect.height === 0 || style.visibility === 'hidden' || style.display === 'none') continue;
      if ((el as HTMLInputElement).disabled) continue;
      const tag = el.tagName.toLowerCase();
      const type = tag === 'input' ? ((el as HTMLInputElement).type || 'text').toLowerCase() : undefined;
      let role: PageElement['role'];
      if (tag === 'a') role = 'link';
      else if (tag === 'button' || type === 'submit' || type === 'button' || type === 'reset' || type === 'image') role = 'button';
      else if (tag === 'select') role = 'combobox';
      else if (type === 'checkbox') role = 'checkbox';
      else if (type === 'radio') role = 'radio';
      else if (type === 'number') role = 'spinbutton';
      else role = 'textbox';
      const labels = (el as HTMLInputElement).labels;
      const labelled = el.getAttribute('aria-labelledby');
      const name =
        text(el.getAttribute('aria-label')) ||
        (labelled ? text(labelled.split(/\s+/).map((id) => document.getElementById(id)?.textContent).join(' ')) : '') ||
        (labels && labels.length ? text(Array.from(labels).map((l) => l.textContent).join(' ')) : '') ||
        (role === 'link' || role === 'button' ? text(el.textContent) || text((el as HTMLInputElement).value) : '') ||
        text(el.getAttribute('title')) ||
        text(el.getAttribute('placeholder'));
      const ref = out.length + 1;
      el.setAttribute('data-xt-ref', String(ref));
      const nav = el.closest('nav[aria-label]');
      const region = el.closest('main, [role=main], header, footer, aside');
      const regionTag = region?.tagName.toLowerCase();
      const landmark: Landmark | undefined = nav
        ? { role: 'navigation', name: text(nav.getAttribute('aria-label')) }
        : region?.getAttribute('role') === 'main' || regionTag === 'main'
          ? { role: 'main' }
          : regionTag === 'header'
            ? { role: 'banner' }
            : regionTag === 'footer'
              ? { role: 'contentinfo' }
              : regionTag === 'aside'
                ? { role: 'complementary' }
                : undefined;
      const formEl = (el as HTMLInputElement).form ?? el.closest('form');
      const id = el.getAttribute('id');
      const nameAttr = el.getAttribute('name');
      const formIndex = formEl ? forms.indexOf(formEl) : -1;
      const css = id
        ? `#${cssEscape(id)}`
        : nameAttr && formIndex >= 0
          ? `form >> nth=${formIndex} >> ${tag}[name="${nameAttr.replace(/"/g, '\\"')}"]`
          : `${tag} >> nth=${Array.from(document.querySelectorAll(tag)).indexOf(el)}`;
      out.push({
        ref,
        role,
        name,
        form: formIndex,
        inputType: type,
        value: tag === 'input' || tag === 'textarea' || tag === 'select' ? (el as HTMLInputElement).value : undefined,
        min: type === 'number' && el.getAttribute('min') !== null ? Number(el.getAttribute('min')) : undefined,
        max: type === 'number' && el.getAttribute('max') !== null ? Number(el.getAttribute('max')) : undefined,
        href: tag === 'a' ? (el as HTMLAnchorElement).href : undefined,
        submits: role === 'button' && formIndex >= 0 && (tag === 'button' ? ((el as HTMLButtonElement).type || 'submit') === 'submit' : type === 'submit' || type === 'image'),
        css,
        landmark,
      });
    }
    return out;
  });

  const elements: PageElement[] = [];
  for (const r of raw) {
    const { css, landmark, ...rest } = r;
    let locator = `page.locator(${JSON.stringify(css)})`;
    if (r.name) {
      const byRole = `getByRole(${JSON.stringify(r.role)}, { name: ${JSON.stringify(r.name)}, exact: true })`;
      const scope = landmark ? (landmark.name ? page.getByRole(landmark.role, { name: landmark.name, exact: true }) : page.getByRole(landmark.role)) : undefined;
      if (scope && (await scope.count()) === 1 && (await scope.getByRole(r.role, { name: r.name, exact: true }).count()) === 1) {
        const scopeCode = landmark!.name ? `page.getByRole(${JSON.stringify(landmark!.role)}, { name: ${JSON.stringify(landmark!.name)}, exact: true })` : `page.getByRole(${JSON.stringify(landmark!.role)})`;
        locator = `${scopeCode}.${byRole}`;
      } else if ((await page.getByRole(r.role, { name: r.name, exact: true }).count()) === 1) {
        locator = `page.${byRole}`;
      }
    }
    elements.push({ ...rest, locator });
  }

  const bodyText = await page.evaluate(() => document.body?.innerText ?? '');
  // Only a *visible* challenge counts: many storefronts load CAPTCHA scripts on every page without showing one.
  const challengeFrames = await page.locator('iframe[src*="captcha" i], iframe[src*="challenges.cloudflare.com"]').evaluateAll((frames) =>
    frames.filter((f) => {
      const r = f.getBoundingClientRect();
      return r.width > 30 && r.height > 30;
    }).length,
  );
  const blocked = challengeFrames > 0 || CAPTCHA_TEXT.test(bodyText);
  return {
    url: page.url(),
    title: await page.title(),
    status: blocked ? 'blocked-captcha' : 'ok',
    elements,
    text: bodyText.replace(/\s+/g, ' ').slice(0, 1500),
  };
}
