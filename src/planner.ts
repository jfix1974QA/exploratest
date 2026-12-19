import type { Charter, Mode, Profile } from './config/schema.ts';

export type PlannedCharter = Charter & { maxSteps: number };

/**
 * v0.1 planner: picks charters whose area the target supports and whose oracles the target enables,
 * highest priority first, up to the mode's budget. Charters picked by name (`only`) all run: the budget
 * then limits only the steps per charter. (Risk ranking from the git diff comes in v0.3.)
 */
export function planCharters(charters: Charter[], profile: Profile, mode: Mode, only?: string[]): PlannedCharter[] {
  const budget = profile.budgets[mode];
  const enabled = new Set(profile.oracles);
  return charters
    .filter((c) => profile.areas.includes(c.area))
    .filter((c) => !only?.length || only.includes(c.id))
    .map((c) => ({ ...c, oracles: c.oracles.filter((o) => enabled.has(o)) }))
    .filter((c) => c.oracles.length > 0)
    .sort((a, b) => b.priority - a.priority || a.id.localeCompare(b.id))
    .slice(0, only?.length ? undefined : budget.charters)
    .map((c) => ({ ...c, maxSteps: budget.steps_per_charter }));
}
