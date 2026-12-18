import { z } from 'zod';
import type { Action, DecideInput, Decider } from '../types.ts';

/** The subset of the OpenAI client used here, so tests can pass a fake. */
export type ChatClient = {
  chat: {
    completions: {
      create(args: {
        model: string;
        messages: { role: 'system' | 'user'; content: string }[];
        response_format: { type: 'json_object' };
      }): Promise<{ choices: { message: { content: string | null } }[] }>;
    };
  };
};

const actionSchema = z.discriminatedUnion('type', [
  z.object({ type: z.literal('click'), ref: z.number().int(), reason: z.string() }),
  z.object({ type: z.literal('fill'), ref: z.number().int(), value: z.string(), reason: z.string() }),
  z.object({ type: z.literal('goto'), path: z.string().startsWith('/'), reason: z.string() }),
  z.object({ type: z.literal('back'), reason: z.string() }),
  z.object({ type: z.literal('done'), reason: z.string() }),
]);

export const SYSTEM_PROMPT = `You are Exploratest, an expert exploratory software tester driving a real browser.
Follow the charter's mission. Think like a skilled tester: boundary values, invalid input, unusual orders of actions,
state changes (add, change, empty, refill), going back, repeating actions. Prefer actions likely to reveal bugs over
re-visiting the same pages. Deterministic oracles watch for server errors, script errors, broken links, accessibility
problems and wrong cart maths after every step, so you do not need to judge those yourself.
Rules: only use element refs from the current page; never enter real personal data, passwords or real card numbers;
stay on the site (goto only accepts paths starting with "/"); stop with "done" if a CAPTCHA appears.
Reply with ONE JSON object:
{"type":"click","ref":N,"reason":"..."} | {"type":"fill","ref":N,"value":"...","reason":"..."} |
{"type":"goto","path":"/...","reason":"..."} | {"type":"back","reason":"..."} | {"type":"done","reason":"..."}`;

export function buildUserPrompt(input: DecideInput): string {
  const { charter, observation: obs, history, inputs, stepsLeft, findings, persona } = input;
  const elements = obs.elements
    .map((e) => `[${e.ref}] ${e.role} "${e.name}"${e.inputType ? ` type=${e.inputType}` : ''}${e.value ? ` value="${e.value.slice(0, 40)}"` : ''}${e.form >= 0 ? ` form=${e.form}` : ''}${e.submits ? ' submits' : ''}${e.href ? ` → ${new URL(e.href).pathname}` : ''}`)
    .join('\n');
  const recent = history
    .slice(-12)
    .map((s) => `${s.index}. ${s.action.type}${'ref' in s.action ? ` [${s.action.ref}]` : ''}${'value' in s.action ? ` "${s.action.value}"` : ''}${'path' in s.action ? ` ${s.action.path}` : ''} on ${new URL(s.urlBefore).pathname} → ${new URL(s.urlAfter).pathname}${s.ok ? '' : ` FAILED: ${s.error}`}`)
    .join('\n');
  return `CHARTER: Explore ${charter.mission.explore} with ${charter.mission.with} to discover ${charter.mission.discover}.
Technique: ${charter.technique}.${persona ? ` Persona: ${persona}.` : ''}
Suggested test inputs by set:
${inputs.length ? inputs.map((g) => `  ${g.set}: ${JSON.stringify(g.values.slice(0, 15))}`).join('\n') : '  (none)'}
Steps left: ${stepsLeft}
Problems already found this session: ${findings.length ? findings.map((f) => f.title).join('; ') : 'none'}

RECENT STEPS:
${recent || '(none yet)'}

CURRENT PAGE: ${obs.url} — "${obs.title}"
Visible text: ${obs.text.slice(0, 800)}

INTERACTIVE ELEMENTS:
${elements || '(none)'}

Choose the next action.`;
}

/** LLM decider. Falls back to the given decider for a step when the model's reply is unusable. */
export class LlmDecider implements Decider {
  readonly name = 'llm';
  private client: ChatClient;
  private model: string;
  private fallback: Decider;
  private onFallback: (reason: string) => void;

  constructor(client: ChatClient, model: string, fallback: Decider, onFallback: (reason: string) => void = () => undefined) {
    this.client = client;
    this.model = model;
    this.fallback = fallback;
    this.onFallback = onFallback;
  }

  async decide(input: DecideInput): Promise<Action> {
    if (input.stepsLeft <= 0) return { type: 'done', reason: 'step budget used' };
    if (input.observation.status === 'blocked-captcha') return { type: 'done', reason: 'CAPTCHA shown: stopping as the profile requires' };
    try {
      const res = await this.client.chat.completions.create({
        model: this.model,
        messages: [
          { role: 'system', content: SYSTEM_PROMPT },
          { role: 'user', content: buildUserPrompt(input) },
        ],
        response_format: { type: 'json_object' },
      });
      const action = actionSchema.parse(JSON.parse(res.choices[0]?.message.content ?? ''));
      if ((action.type === 'click' || action.type === 'fill') && !input.observation.elements.some((e) => e.ref === action.ref)) {
        throw new Error(`model chose unknown ref ${action.ref}`);
      }
      return action;
    } catch (err) {
      this.onFallback((err as Error).message);
      return this.fallback.decide(input);
    }
  }
}
