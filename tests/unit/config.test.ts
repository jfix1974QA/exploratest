import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ConfigError, interpolateEnv, loadCatalog, loadProfile, resolveInputs } from '../../src/config/load.ts';
import { planCharters } from '../../src/planner.ts';

describe('interpolateEnv', () => {
  it('substitutes variables and defaults', () => {
    expect(interpolateEnv('a ${X} b ${Y:-dflt}', { X: '1' })).toBe('a 1 b dflt');
    expect(interpolateEnv('${Y:-dflt}', { Y: 'set' })).toBe('set');
  });
  it('throws for a missing variable without default', () => {
    expect(() => interpolateEnv('${MISSING_VAR}', {})).toThrow(ConfigError);
  });
});

describe('real catalogue and profiles', () => {
  it('catalogue loads and every input set resolves', () => {
    const { charters, inputs } = loadCatalog();
    expect(charters.length).toBeGreaterThanOrEqual(6);
    const profile = loadProfile('demo-shop', process.cwd(), {});
    for (const c of charters) expect(resolveInputs(c, inputs, profile).every((g) => g.values.length > 0)).toBe(true);
    const discount = charters.find((c) => c.id === 'discount-lifecycle')!;
    expect(resolveInputs(discount, inputs, profile)).toContainEqual({ set: 'test_data.discount_codes', values: ['SAVE10'] });
  });

  it('demo-shop profile loads with defaults', () => {
    const p = loadProfile('demo-shop', process.cwd(), {});
    expect(p.base_url).toBe('http://127.0.0.1:4400');
    expect(p.auth).toEqual({ type: 'none' });
  });

  it('shopify profile uses storefront password auth and passive security only', () => {
    const p = loadProfile('shopify-store', process.cwd(), {});
    expect(p.auth).toEqual({ type: 'storefront_password', password_env: 'SHOPIFY_STOREFRONT_PASSWORD', path: '/password' });
    expect(p.security_tests).toBe('passive_only');
    expect(p.load_tests).toBe(false);
  });

  it('rejects unknown or unsafe target names', () => {
    expect(() => loadProfile('nope', process.cwd(), {})).toThrow(/not found/);
    expect(() => loadProfile('../etc', process.cwd(), {})).toThrow(/Invalid target/);
  });
});

describe('profile validation', () => {
  function profileDir(yaml: string) {
    const root = mkdtempSync(join(tmpdir(), 'xt-'));
    mkdirSync(join(root, 'targets', 't'), { recursive: true });
    writeFileSync(join(root, 'targets', 't', 'profile.yaml'), yaml);
    return root;
  }
  const base = `name: T
base_url: https://shop.example.test
areas: [cart]
security_tests: none
load_tests: false
captcha_policy: stop_and_flag
payments: none
oracles: [http-5xx]
budgets: { short: { charters: 1, steps_per_charter: 5 }, medium: { charters: 1, steps_per_charter: 5 }, full: { charters: 1, steps_per_charter: 5 } }
`;
  it('requires the base_url host to be allowed', () => {
    const root = profileDir(base + 'allowed_hosts: [other.example.test]\n');
    expect(() => loadProfile('t', root, {})).toThrow(/must be listed in allowed_hosts/);
  });
  it('rejects a CAPTCHA policy other than stop_and_flag', () => {
    const root = profileDir(base.replace('stop_and_flag', 'bypass') + 'allowed_hosts: [shop.example.test]\n');
    expect(() => loadProfile('t', root, {})).toThrow(/captcha_policy/);
  });
});

describe('planner', () => {
  const { charters } = loadCatalog();
  const demo = loadProfile('demo-shop', process.cwd(), {});

  it('orders by priority and respects the mode budget', () => {
    const plan = planCharters(charters, demo, 'short');
    expect(plan).toHaveLength(2);
    expect(plan.map((c) => c.id)).toEqual(['cart-quantity-boundaries', 'discount-lifecycle']);
    expect(plan.every((c) => c.maxSteps === 20)).toBe(true);
  });

  it('only includes areas and oracles the target supports', () => {
    const shopify = loadProfile('shopify-store', process.cwd(), {});
    const plan = planCharters(charters, shopify, 'full');
    expect(plan.some((c) => c.area === 'checkout')).toBe(false);
    for (const c of plan) expect(c.oracles.every((o) => shopify.oracles.includes(o))).toBe(true);
  });

  it('can restrict to named charters', () => {
    expect(planCharters(charters, demo, 'full', ['accessibility-sweep']).map((c) => c.id)).toEqual(['accessibility-sweep']);
  });

  it('runs every charter picked by name, whatever the depth, within its step budget', () => {
    const all = charters.filter((c) => demo.areas.includes(c.area)).map((c) => c.id);
    const plan = planCharters(charters, demo, 'short', all);
    expect(plan.length).toBe(all.length);
    expect(plan.length).toBeGreaterThan(demo.budgets.short.charters);
    expect(plan.every((c) => c.maxSteps === demo.budgets.short.steps_per_charter)).toBe(true);
  });
});
