import { z } from 'zod';

const budget = z.object({
  charters: z.number().int().positive(),
  steps_per_charter: z.number().int().positive(),
});

export const profileSchema = z
  .object({
    name: z.string().min(1),
    base_url: z.string().refine((v) => URL.canParse(v), 'base_url must be a valid URL'),
    allowed_hosts: z.array(z.string().min(1)).min(1),
    start_path: z.string().startsWith('/').default('/'),
    auth: z
      .discriminatedUnion('type', [
        z.object({ type: z.literal('none') }),
        z.object({
          type: z.literal('storefront_password'),
          password_env: z.string().min(1),
          path: z.string().startsWith('/').default('/password'),
        }),
      ])
      .default({ type: 'none' }),
    areas: z.array(z.string()).min(1),
    security_tests: z.enum(['none', 'passive_only', 'active']),
    load_tests: z.boolean(),
    captcha_policy: z.literal('stop_and_flag'),
    payments: z.enum(['none', 'test_mode_only']),
    personas: z.array(z.string()).default([]),
    oracles: z.array(z.string()).min(1),
    test_data: z.record(z.string(), z.array(z.string())).default({}),
    budgets: z.object({ short: budget, medium: budget, full: budget }),
  })
  .superRefine((p, ctx) => {
    const host = new URL(p.base_url).hostname;
    if (!p.allowed_hosts.includes(host)) {
      ctx.addIssue({ code: 'custom', path: ['allowed_hosts'], message: `base_url host "${host}" must be listed in allowed_hosts` });
    }
  });
export type Profile = z.infer<typeof profileSchema>;
export type Mode = keyof Profile['budgets'];

export const charterSchema = z.object({
  id: z.string().regex(/^[a-z0-9-]+$/, 'id must be kebab-case'),
  title: z.string().min(1),
  area: z.string().min(1),
  technique: z.string().min(1),
  mission: z.object({ explore: z.string(), with: z.string(), discover: z.string() }),
  start_paths: z.array(z.string().startsWith('/')).default(['/']),
  inputs: z.array(z.string()).default([]),
  oracles: z.array(z.string()).min(1),
  priority: z.number().int().min(1).max(5),
});
export type Charter = z.infer<typeof charterSchema>;

export const catalogSchema = z.object({
  charters: z.array(charterSchema).min(1),
});

export const inputSetsSchema = z.record(z.string(), z.array(z.string()).min(1));
export type InputSets = z.infer<typeof inputSetsSchema>;
