import { AxeBuilder } from '@axe-core/playwright';
import type { Detection, Oracle, OracleContext, Severity } from './types.ts';

/** Collects events between checks and hands them over once. */
abstract class BufferedOracle implements Oracle {
  abstract readonly id: string;
  protected buffer: Detection[] = [];
  abstract attach(ctx: OracleContext): void;
  async check(): Promise<Detection[]> {
    const out = this.buffer;
    this.buffer = [];
    return out;
  }
}

/** Short, stable rule key from an error message: digits and quoted values removed. */
const ruleOf = (msg: string) =>
  msg
    .split('\n')[0]!
    .replace(/(["'`]).*?\1/g, '""')
    .replace(/\d+/g, 'n')
    .slice(0, 120);

export class ConsoleErrorsOracle extends BufferedOracle {
  readonly id = 'console-errors';
  attach({ page }: OracleContext) {
    page.on('console', (msg) => {
      if (msg.type() !== 'error') return;
      const text = msg.text();
      // Failed resource loads are reported by the http-5xx and broken-links oracles instead.
      if (text.startsWith('Failed to load resource')) return;
      this.buffer.push({ oracle: this.id, rule: ruleOf(text), severity: 'sev-low', title: `Console error: ${text.slice(0, 80)}`, detail: text, url: page.url(), deterministic: true });
    });
  }
}

export class PageErrorsOracle extends BufferedOracle {
  readonly id = 'page-errors';
  attach({ page }: OracleContext) {
    page.on('pageerror', (err) => {
      this.buffer.push({
        oracle: this.id,
        rule: ruleOf(`${err.name}: ${err.message}`),
        severity: 'sev-medium',
        title: `Uncaught ${err.name}: ${err.message.slice(0, 80)}`,
        detail: err.stack ?? err.message,
        url: page.url(),
        deterministic: true,
      });
    });
  }
}

export class Http5xxOracle extends BufferedOracle {
  readonly id = 'http-5xx';
  attach({ page, isAllowedHost }: OracleContext) {
    page.on('response', (res) => {
      if (res.status() < 500 || !isAllowedHost(res.url())) return;
      const req = res.request();
      this.buffer.push({
        oracle: this.id,
        rule: `${req.method()} ${res.status()}`,
        severity: 'sev-high',
        title: `Server error ${res.status()} on ${req.method()} ${new URL(res.url()).pathname}`,
        detail: `${req.method()} ${res.url()} → ${res.status()} ${res.statusText()}${req.postData() ? `\nRequest body: ${req.postData()!.slice(0, 500)}` : ''}`,
        url: res.url(),
        deterministic: true,
      });
    });
  }
}

export class BrokenLinksOracle extends BufferedOracle {
  readonly id = 'broken-links';
  attach({ page, isAllowedHost }: OracleContext) {
    page.on('response', (res) => {
      const req = res.request();
      if (![404, 410].includes(res.status()) || !req.isNavigationRequest() || !isAllowedHost(res.url())) return;
      const referrer = req.headers()['referer'] ?? 'unknown page';
      this.buffer.push({
        oracle: this.id,
        rule: `${res.status()}`,
        severity: 'sev-medium',
        title: `Broken link: ${new URL(res.url()).pathname} returns ${res.status()}`,
        detail: `Navigation to ${res.url()} returned ${res.status()}. Linked from ${referrer}.`,
        url: res.url(),
        deterministic: true,
      });
    });
  }
}

const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const IMPACT: Record<string, Severity | undefined> = { critical: 'sev-high', serious: 'sev-medium' };

/** WCAG 2.2 AA scan with axe, once per distinct page path. Only serious and critical issues are reported. */
export class AccessibilityOracle implements Oracle {
  readonly id = 'accessibility';
  private scanned = new Set<string>();
  attach() {}
  async check({ page, isAllowedHost }: OracleContext): Promise<Detection[]> {
    const url = page.url();
    if (!isAllowedHost(url)) return [];
    const key = new URL(url).pathname;
    if (this.scanned.has(key)) return [];
    this.scanned.add(key);
    const results = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
    return results.violations.flatMap((v) => {
      const severity = IMPACT[v.impact ?? ''];
      if (!severity) return [];
      return [
        {
          oracle: this.id,
          rule: v.id,
          severity,
          title: `Accessibility (${v.impact}): ${v.help}`,
          detail: `${v.description}\nWCAG: ${v.tags.filter((t) => t.startsWith('wcag')).join(', ')}\nHelp: ${v.helpUrl}\nElements:\n${v.nodes
            .slice(0, 5)
            .map((n) => `  ${n.target.join(' ')}: ${n.failureSummary?.replace(/\n/g, ' ') ?? ''}`)
            .join('\n')}`,
          url,
          deterministic: true,
          // The same element on every page (header, footer) is one problem, not one per page.
          // axe's CSS selectors vary between pages, so key on the elements' own HTML instead.
          locationKey: v.nodes.map((n) => n.html.replace(/\s+/g, ' ').trim()).sort().join(','),
        },
      ];
    });
  }
}

type CartJs = {
  item_count: number;
  items: { final_line_price: number }[];
  items_subtotal_price: number;
  total_price: number;
  cart_level_discount_applications?: { total_allocated_amount: number }[];
};

/**
 * Cart arithmetic invariants, read from /cart.js (Shopify's Ajax Cart API shape; the Demo Shop mirrors it).
 * Each broken invariant is reported once per session.
 */
export class CartMathOracle implements Oracle {
  readonly id = 'cart-math';
  private reported = new Set<string>();
  private unavailable = false;
  attach() {}

  static invariants(cart: CartJs): { rule: string; message: string }[] {
    const broken: { rule: string; message: string }[] = [];
    const fmt = (p: number) => (p / 100).toFixed(2);
    const linesSum = cart.items.reduce((n, i) => n + i.final_line_price, 0);
    if (cart.items_subtotal_price !== linesSum) {
      broken.push({ rule: 'subtotal-equals-lines', message: `Subtotal ${fmt(cart.items_subtotal_price)} ≠ sum of line totals ${fmt(linesSum)}` });
    }
    const discounts = (cart.cart_level_discount_applications ?? []).reduce((n, d) => n + d.total_allocated_amount, 0);
    if (cart.total_price !== cart.items_subtotal_price - discounts) {
      broken.push({ rule: 'total-equals-subtotal-minus-discounts', message: `Total ${fmt(cart.total_price)} ≠ subtotal ${fmt(cart.items_subtotal_price)} − discounts ${fmt(discounts)}` });
    }
    if (cart.total_price < 0) broken.push({ rule: 'total-not-negative', message: `Total is negative: ${fmt(cart.total_price)}` });
    if (cart.item_count === 0 && cart.total_price !== 0) {
      broken.push({ rule: 'empty-cart-total-zero', message: `Cart is empty but total is ${fmt(cart.total_price)}` });
    }
    return broken;
  }

  async check({ page, isAllowedHost }: OracleContext): Promise<Detection[]> {
    if (this.unavailable || !isAllowedHost(page.url())) return [];
    const cartUrl = new URL('/cart.js', page.url()).toString();
    let cart: CartJs;
    try {
      const res = await page.request.get(cartUrl, { headers: { accept: 'application/json' } });
      if (!res.ok()) throw new Error(`status ${res.status()}`);
      cart = (await res.json()) as CartJs;
      if (!Array.isArray(cart.items) || typeof cart.total_price !== 'number') throw new Error('unexpected shape');
    } catch {
      this.unavailable = true; // target has no cart API; stay silent rather than report noise
      return [];
    }
    return CartMathOracle.invariants(cart)
      .filter((b) => !this.reported.has(b.rule))
      .map((b) => {
        this.reported.add(b.rule);
        return {
          oracle: this.id,
          rule: b.rule,
          severity: 'sev-high' as const,
          title: `Cart maths: ${b.message}`,
          detail: `${b.message}\nCart state (/cart.js): ${JSON.stringify(cart)}`,
          url: page.url(),
          deterministic: true,
        };
      });
  }
}

const FACTORIES: Record<string, () => Oracle> = {
  'console-errors': () => new ConsoleErrorsOracle(),
  'page-errors': () => new PageErrorsOracle(),
  'http-5xx': () => new Http5xxOracle(),
  'broken-links': () => new BrokenLinksOracle(),
  accessibility: () => new AccessibilityOracle(),
  'cart-math': () => new CartMathOracle(),
};
export const ORACLE_IDS = Object.keys(FACTORIES);

export function createOracles(ids: string[]): Oracle[] {
  return ids.map((id) => {
    const make = FACTORIES[id];
    if (!make) throw new Error(`Unknown oracle "${id}". Known: ${ORACLE_IDS.join(', ')}`);
    return make();
  });
}
