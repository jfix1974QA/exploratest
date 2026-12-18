import type { InputGroup } from '../../config/load.ts';
import type { Action, DecideInput, Decider, PageElement } from '../types.ts';

/** Small seeded PRNG (mulberry32) so offline runs are reproducible. */
export function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function hashSeed(...parts: (string | number)[]): number {
  let h = 2166136261;
  for (const ch of parts.join('|')) {
    h ^= ch.charCodeAt(0);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

const STOP_WORDS = new Set(['with', 'and', 'the', 'while', 'every', 'each', 'into', 'from', 'that', 'this', 'tour', 'values', 'invalid', 'unusual', 'discover']);

/** Words from the charter's area and mission, used to favour forms that matter to it ("discount", "quantity"…). */
export function charterKeywords(charter: DecideInput['charter']): string[] {
  const text = `${charter.area} ${charter.mission.explore} ${charter.mission.with}`.toLowerCase();
  const words = text.match(/[a-z]{4,}/g) ?? [];
  // crude singular form so "codes" matches "code" and "quantities" matches "quantity"
  const stems = words.filter((w) => !STOP_WORDS.has(w)).map((w) => w.replace(/ies$/, 'y').replace(/s$/, ''));
  return [...new Set(stems)];
}

const VALID_VALUE_RATE = 0.35;
const NUMERIC = /^\s*-?(\d+(\.\d+)?|\.\d+)(e\d+)?\s*$/i;
const FILLABLE = new Set(['textbox', 'spinbutton']);

/** Classic boundary-value analysis from a number field's min/max: just outside, on, and zero. */
export function boundaryValues(el: PageElement): string[] {
  if (el.role !== 'spinbutton') return [];
  const out = new Set<number>([0]);
  if (el.min !== undefined && Number.isFinite(el.min)) [el.min - 1, el.min].forEach((n) => out.add(n));
  if (el.max !== undefined && Number.isFinite(el.max)) [el.max, el.max + 1].forEach((n) => out.add(n));
  return [...out].map(String);
}

const singular = (w: string) => w.replace(/ies$/, 'y').replace(/s$/, '');
const words = (s: string) => (s.toLowerCase().match(/[a-z]{3,}/g) ?? []).map(singular);

/** Input groups that suit a field: by name ("discount_codes" ↔ "Discount code"), by type (emails ↔ type=email), numbers ↔ number fields. */
export function groupsForField(el: PageElement, groups: InputGroup[]): InputGroup[] {
  const fieldWords = new Set([...words(el.name), ...(el.inputType ? [singular(el.inputType)] : [])]);
  const named = groups.filter((g) => words(g.set.replace(/^test_data\./, '')).some((w) => fieldWords.has(w)));
  if (named.length) return named;
  if (el.role === 'spinbutton') return groups.filter((g) => g.values.filter((v) => NUMERIC.test(v)).length >= g.values.length / 2);
  return groups;
}

/** A value the application should accept: profile test data first, otherwise a sensible default. */
export function validValue(el: PageElement, groups: InputGroup[]): string {
  const testData = groupsForField(el, groups).find((g) => g.set.startsWith('test_data.'));
  if (testData) return testData.values[0]!;
  if (el.role === 'spinbutton') return el.min !== undefined && el.min > 1 ? String(el.min) : '1';
  if (el.inputType === 'email' || /e-?mail/i.test(el.name)) return 'buyer@example.test';
  if (/name/i.test(el.name)) return 'Test Buyer';
  return el.value || 'Test';
}

/**
 * Offline decider: no LLM, seeded randomness guided by the charter.
 * Each form submission puts one exploratory input from the charter's input sets into one field
 * and sensible defaults everywhere else, so the session still gets deep into flows.
 */
export class HeuristicDecider implements Decider {
  readonly name = 'heuristic';
  private random: () => number;
  private queue: { url: string; action: Action }[] = [];
  private visitedLinks = new Set<string>();
  private submissions = new Map<string, number>();

  constructor(seed: number) {
    this.random = rng(seed);
  }

  private pick<T>(items: T[]): T {
    return items[Math.floor(this.random() * items.length)]!;
  }

  private weightedPick<T>(items: T[], weight: (t: T) => number): T {
    const total = items.reduce((n, i) => n + weight(i), 0);
    let r = this.random() * total;
    for (const i of items) {
      r -= weight(i);
      if (r <= 0) return i;
    }
    return items[items.length - 1]!;
  }

  async decide({ observation: obs, inputs, stepsLeft, charter }: DecideInput): Promise<Action> {
    if (stepsLeft <= 0) return { type: 'done', reason: 'step budget used' };
    if (obs.status === 'blocked-captcha') return { type: 'done', reason: 'CAPTCHA shown: stopping as the profile requires' };

    while (this.queue.length && this.queue[0]!.url !== obs.url) this.queue.shift(); // page changed: plan is stale
    const queued = this.queue.shift();
    if (queued) return queued.action;

    const page = new URL(obs.url);
    const keywords = charterKeywords(charter);
    const relevance = (text: string) => keywords.filter((k) => text.toLowerCase().includes(k)).length;
    const forms = new Map<number, PageElement[]>();
    for (const el of obs.elements) if (el.form >= 0) forms.set(el.form, [...(forms.get(el.form) ?? []), el]);
    const usableForms = [...forms.entries()].filter(([, els]) => els.some((e) => e.submits));
    const relevantForms = usableForms.filter(([, els]) => relevance(els.map((e) => e.name).join(' ')) > 0);
    const pForm = inputs.length ? 0.7 : 0.25;

    // On a page with nothing relevant to the charter, head back to where the charter's work is.
    if (inputs.length && !relevantForms.length && this.random() < 0.25) {
      return { type: 'goto', path: this.pick(charter.start_paths), reason: 'nothing relevant here; return to a charter start page' };
    }

    if (usableForms.length && this.random() < pForm) {
      // A form is identified by its fields, so a site-wide form (e.g. a footer newsletter) counts as one form everywhere.
      const signature = (els: PageElement[]) => els.map((e) => `${e.role}:${e.name}`).join('|');
      const weight = ([, els]: [number, PageElement[]]) =>
        (1 + 4 * relevance(els.map((e) => e.name).join(' '))) / (1 + (this.submissions.get(signature(els)) ?? 0));
      const [, els] = this.weightedPick(usableForms, weight);
      this.submissions.set(signature(els), (this.submissions.get(signature(els)) ?? 0) + 1);
      const fields = els.filter((e) => FILLABLE.has(e.role));
      const target = fields.length ? this.pick(fields) : undefined;
      const actions: Action[] = fields.map((f) => {
        // Mix valid and exploratory values, like a tester: the flow must get deep enough for state bugs to appear.
        if (f !== target || this.random() < VALID_VALUE_RATE) {
          return { type: 'fill', ref: f.ref, value: validValue(f, inputs), reason: 'valid value so the flow can continue' };
        }
        const pool = groupsForField(f, inputs).flatMap((g) => g.values);
        const bounds = boundaryValues(f);
        const value = bounds.length && (!pool.length || this.random() < 0.5) ? this.pick(bounds) : pool.length ? this.pick(pool) : validValue(f, inputs);
        return { type: 'fill', ref: f.ref, value, reason: `${charter.technique}: try "${value}" in "${f.name || 'unnamed field'}"` };
      });
      const submit = this.pick(els.filter((e) => e.submits));
      actions.push({ type: 'click', ref: submit.ref, reason: `submit "${submit.name || 'form'}"` });
      this.queue = actions.slice(1).map((action) => ({ url: obs.url, action }));
      return actions[0]!;
    }

    const links = obs.elements.filter((e) => e.role === 'link' && e.href && new URL(e.href).origin === page.origin);
    const fresh = links.filter((l) => !this.visitedLinks.has(l.href!.split('#')[0]!));
    if (this.random() < 0.1 || !links.length) {
      return { type: 'goto', path: this.pick(charter.start_paths), reason: 'return to a charter start page' };
    }
    const candidates = fresh.length ? fresh : links;
    const link = this.weightedPick(candidates, (l) => 1 + 3 * relevance(`${l.name} ${new URL(l.href!).pathname}`));
    this.visitedLinks.add(link.href!.split('#')[0]!);
    return { type: 'click', ref: link.ref, reason: fresh.length ? `visit unexplored link "${link.name}"` : `revisit "${link.name}"` };
  }
}
