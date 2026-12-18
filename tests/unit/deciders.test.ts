import { describe, expect, it } from 'vitest';
import { boundaryValues, charterKeywords, groupsForField, hashSeed, HeuristicDecider, rng, validValue } from '../../src/agent/deciders/heuristic.ts';
import { buildUserPrompt, LlmDecider, type ChatClient } from '../../src/agent/deciders/llm.ts';
import type { DecideInput, Observation, PageElement } from '../../src/agent/types.ts';
import { loadCatalog, loadProfile } from '../../src/config/load.ts';
import { planCharters } from '../../src/planner.ts';

const charter = planCharters(loadCatalog().charters, loadProfile('demo-shop', process.cwd(), {}), 'full', ['discount-lifecycle'])[0]!;
const el = (p: Partial<PageElement> & Pick<PageElement, 'ref' | 'role' | 'name'>): PageElement => ({ form: -1, locator: `page.locator('#e${p.ref}')`, ...p });
const groups = [
  { set: 'test_data.discount_codes', values: ['SAVE10'] },
  { set: 'discount_codes_generic', values: ['', 'INVALID'] },
  { set: 'boundary_numbers', values: ['0', '-1', '11'] },
  { set: 'emails', values: ['not-an-email'] },
];

const cartPage: Observation = {
  url: 'http://shop.test/cart',
  title: 'Cart',
  status: 'ok',
  text: '',
  elements: [
    el({ ref: 1, role: 'link', name: 'Home', href: 'http://shop.test/' }),
    el({ ref: 2, role: 'textbox', name: 'Discount code', form: 0, inputType: 'text' }),
    el({ ref: 3, role: 'button', name: 'Apply', form: 0, submits: true }),
  ],
};
const input = (over: Partial<DecideInput> = {}): DecideInput => ({ charter, observation: cartPage, history: [], inputs: groups, stepsLeft: 10, findings: [], ...over });

describe('heuristic helpers', () => {
  it('seeded random is reproducible', () => {
    const a = rng(42);
    const b = rng(42);
    expect([a(), a(), a()]).toEqual([b(), b(), b()]);
    expect(hashSeed(1, 'x')).toBe(hashSeed(1, 'x'));
    expect(hashSeed(1, 'x')).not.toBe(hashSeed(2, 'x'));
  });

  it('derives boundary values from min and max', () => {
    expect(boundaryValues(el({ ref: 1, role: 'spinbutton', name: 'Qty', min: 1, max: 10 }))).toEqual(['0', '1', '10', '11']);
    expect(boundaryValues(el({ ref: 1, role: 'spinbutton', name: 'Qty', min: 0 }))).toEqual(['0', '-1']);
    expect(boundaryValues(el({ ref: 1, role: 'textbox', name: 'Code' }))).toEqual([]);
  });

  it('matches input sets to fields by name, type and numbers', () => {
    const sets = (e: PageElement) => groupsForField(e, groups).map((g) => g.set);
    expect(sets(el({ ref: 1, role: 'textbox', name: 'Discount code' }))).toEqual(['test_data.discount_codes', 'discount_codes_generic']);
    expect(sets(el({ ref: 1, role: 'textbox', name: 'Your address', inputType: 'email' }))).toEqual(['emails']);
    expect(sets(el({ ref: 1, role: 'spinbutton', name: 'Quantity', inputType: 'number' }))).toEqual(['boundary_numbers']);
  });

  it('prefers profile test data as the valid value', () => {
    expect(validValue(el({ ref: 1, role: 'textbox', name: 'Discount code' }), groups)).toBe('SAVE10');
    expect(validValue(el({ ref: 1, role: 'textbox', name: 'Email', inputType: 'email' }), [])).toBe('buyer@example.test');
    expect(validValue(el({ ref: 1, role: 'spinbutton', name: 'Qty', min: 2 }), [])).toBe('2');
  });

  it('extracts charter keywords', () => {
    expect(charterKeywords(charter)).toEqual(expect.arrayContaining(['discount', 'code', 'cart']));
  });
});

describe('HeuristicDecider', () => {
  it('fills a form and then submits it', async () => {
    const d = new HeuristicDecider(7);
    // with inputs available, a form on the page is chosen most of the time; try seeds until it is
    let first = await d.decide(input());
    for (let seed = 8; first.type !== 'fill' && seed < 50; seed++) first = await new HeuristicDecider(seed).decide(input());
    expect(first).toMatchObject({ type: 'fill', ref: 2 });
  });

  it('queues the submit after the fill on the same page', async () => {
    for (let seed = 1; seed < 50; seed++) {
      const d = new HeuristicDecider(seed);
      const a = await d.decide(input());
      if (a.type !== 'fill') continue;
      expect(await d.decide(input())).toMatchObject({ type: 'click', ref: 3 });
      return;
    }
    throw new Error('no seed produced a form fill');
  });

  it('stops when the budget is used or a CAPTCHA appears', async () => {
    expect((await new HeuristicDecider(1).decide(input({ stepsLeft: 0 }))).type).toBe('done');
    expect((await new HeuristicDecider(1).decide(input({ observation: { ...cartPage, status: 'blocked-captcha' } }))).type).toBe('done');
  });

  it('only navigates to same-site links or charter start paths', async () => {
    const page = { ...cartPage, elements: [el({ ref: 1, role: 'link', name: 'Out', href: 'https://elsewhere.test/' }), el({ ref: 2, role: 'link', name: 'Home', href: 'http://shop.test/' })] };
    for (let seed = 1; seed < 30; seed++) {
      const a = await new HeuristicDecider(seed).decide(input({ observation: page, inputs: [] }));
      if (a.type === 'click') expect(a.ref).toBe(2);
      else expect(a).toMatchObject({ type: 'goto' });
    }
  });
});

describe('LlmDecider', () => {
  const fake = (content: string | (() => never)): ChatClient => ({
    chat: { completions: { create: async () => ({ choices: [{ message: { content: typeof content === 'function' ? content() : content } }] }) } },
  });
  const fallback = { name: 'fallback', decide: async () => ({ type: 'back' as const, reason: 'fallback' }) };

  it('uses a valid model action', async () => {
    const d = new LlmDecider(fake('{"type":"fill","ref":2,"value":"SAVE10","reason":"valid code"}'), 'm', fallback);
    expect(await d.decide(input())).toEqual({ type: 'fill', ref: 2, value: 'SAVE10', reason: 'valid code' });
  });

  it('falls back on invalid JSON, unknown refs, off-site paths and API errors', async () => {
    const reasons: string[] = [];
    for (const client of [
      fake('not json'),
      fake('{"type":"click","ref":99,"reason":"x"}'),
      fake('{"type":"goto","path":"https://evil.test","reason":"x"}'),
      fake(() => {
        throw new Error('rate limited');
      }),
    ]) {
      const d = new LlmDecider(client, 'm', fallback, (r) => reasons.push(r));
      expect(await d.decide(input())).toEqual({ type: 'back', reason: 'fallback' });
    }
    expect(reasons).toHaveLength(4);
    expect(reasons[3]).toBe('rate limited');
  });

  it('never calls the model when the budget is used or a CAPTCHA appears', async () => {
    const d = new LlmDecider(fake(() => { throw new Error('should not be called'); }), 'm', fallback);
    expect((await d.decide(input({ stepsLeft: 0 }))).type).toBe('done');
    expect((await d.decide(input({ observation: { ...cartPage, status: 'blocked-captcha' } }))).type).toBe('done');
  });

  it('builds a prompt with the charter, inputs and elements', () => {
    const prompt = buildUserPrompt(input());
    expect(prompt).toContain('Explore discount codes');
    expect(prompt).toContain('test_data.discount_codes: ["SAVE10"]');
    expect(prompt).toContain('[2] textbox "Discount code"');
    expect(prompt).toContain('[3] button "Apply" form=0 submits');
  });
});
