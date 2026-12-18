import { mkdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import type { Browser } from '@playwright/test';
import { Annotation, END, START, StateGraph } from '@langchain/langgraph';
import type { InputGroup } from '../config/load.ts';
import type { Profile } from '../config/schema.ts';
import type { PlannedCharter } from '../planner.ts';
import { createOracles } from '../oracles/index.ts';
import { fingerprint, type Detection, type OracleContext } from '../oracles/types.ts';
import { execute } from './actions.ts';
import { authenticate, hostChecker, installHostGuard } from './guard.ts';
import { observe } from './observe.ts';
import type { Action, Decider, Finding, Observation, Step } from './types.ts';

export type SessionStatus = 'completed' | 'stopped-by-agent' | 'blocked-captcha' | 'error';

export type SessionResult = {
  charterId: string;
  decider: string;
  status: SessionStatus;
  error?: string;
  steps: Step[];
  findings: Finding[];
  blockedRequests: string[];
  durationMs: number;
  trace: string;
  har: string;
};

const SessionState = Annotation.Root({
  observation: Annotation<Observation | null>(),
  action: Annotation<Action | null>(),
  steps: Annotation<Step[]>(),
  findings: Annotation<Finding[]>(),
  stepsLeft: Annotation<number>(),
  status: Annotation<'running' | SessionStatus>(),
});
type State = typeof SessionState.State;

export type SessionOptions = {
  browser: Browser;
  profile: Profile;
  charter: PlannedCharter;
  decider: Decider;
  inputs: InputGroup[];
  outDir: string;
  persona?: string;
  env?: NodeJS.ProcessEnv;
  log?: (msg: string) => void;
};

/**
 * One exploratory session: a LangGraph loop of observe → decide → act → check until the
 * step budget is spent, the agent says done, or a CAPTCHA appears.
 */
export async function runSession(opts: SessionOptions): Promise<SessionResult> {
  const { browser, profile, charter, decider, inputs, persona, log = () => undefined } = opts;
  const started = Date.now();
  const dir = join(opts.outDir, 'sessions', charter.id);
  mkdirSync(join(dir, 'screenshots'), { recursive: true });
  const tracePath = join(dir, 'trace.zip');
  const harPath = join(dir, 'network.har');
  const rel = (p: string) => relative(opts.outDir, p).replace(/\\/g, '/');

  const isAllowedHost = hostChecker(profile.allowed_hosts);
  const blockedRequests: string[] = [];
  const context = await browser.newContext({ recordHar: { path: harPath, content: 'omit' }, ignoreHTTPSErrors: false });
  await installHostGuard(context, isAllowedHost, blockedRequests);
  await context.tracing.start({ screenshots: true, snapshots: true, sources: false });
  const page = await context.newPage();
  const ctx: OracleContext = { page, isAllowedHost };
  const oracles = createOracles(charter.oracles);
  oracles.forEach((o) => o.attach(ctx));
  const seen = new Set<string>();

  async function collect(steps: Step[]): Promise<Finding[]> {
    const detections: Detection[] = [];
    for (const o of oracles) detections.push(...(await o.check(ctx)));
    const out: Finding[] = [];
    for (const d of detections) {
      const fp = fingerprint(d);
      if (seen.has(fp)) continue;
      seen.add(fp);
      const shot = join(dir, 'screenshots', `${fp}.png`);
      await page.screenshot({ path: shot, fullPage: true }).catch(() => undefined);
      out.push({ ...d, fingerprint: fp, charterId: charter.id, steps: [...steps], screenshot: rel(shot), trace: rel(tracePath), occurrences: 1 });
      log(`  🐞 ${d.severity} ${d.title}`);
    }
    return out;
  }

  const graph = new StateGraph(SessionState)
    .addNode('observe', async (s: State) => {
      const observation = await observe(page);
      return { observation, status: observation.status === 'blocked-captcha' ? ('blocked-captcha' as const) : s.status };
    })
    .addNode('decide', async (s: State) => {
      const action = await decider.decide({ charter, persona, observation: s.observation!, history: s.steps, inputs, stepsLeft: s.stepsLeft, findings: s.findings });
      return { action, status: action.type === 'done' ? ('stopped-by-agent' as const) : s.status };
    })
    .addNode('act', async (s: State) => {
      const step = await execute(page, s.action!, s.observation!, s.steps.length + 1);
      log(`  ${step.index}. ${step.ok ? '✓' : '✗'} ${step.code}${step.ok ? '' : ` (${step.error})`}`);
      return { steps: [...s.steps, step], stepsLeft: s.stepsLeft - 1 };
    })
    .addNode('check', async (s: State) => {
      const found = await collect(s.steps);
      return { findings: [...s.findings, ...found], status: s.stepsLeft <= 0 ? ('completed' as const) : s.status };
    })
    .addEdge(START, 'observe')
    .addConditionalEdges('observe', (s: State) => (s.status === 'running' ? 'decide' : END))
    .addConditionalEdges('decide', (s: State) => (s.status === 'running' ? 'act' : END))
    .addEdge('act', 'check')
    .addConditionalEdges('check', (s: State) => (s.status === 'running' ? 'observe' : END))
    .compile();

  let final: Pick<State, 'steps' | 'findings' | 'status'> = { steps: [], findings: [], status: 'running' };
  let error: string | undefined;
  try {
    await authenticate(page, profile, opts.env);
    const start = charter.start_paths[0] ?? profile.start_path;
    await page.goto(new URL(start, profile.base_url).toString());
    const initialFindings = await collect([]);
    final = await graph.invoke(
      { observation: null, action: null, steps: [], findings: initialFindings, stepsLeft: charter.maxSteps, status: 'running' },
      { recursionLimit: charter.maxSteps * 4 + 10 },
    );
  } catch (err) {
    error = (err as Error).message;
    log(`  ⚠️ session error: ${error}`);
  } finally {
    await context.tracing.stop({ path: tracePath }).catch(() => undefined);
    await context.close();
  }

  return {
    charterId: charter.id,
    decider: decider.name,
    status: error ? 'error' : final.status === 'running' ? 'completed' : final.status,
    error,
    steps: final.steps,
    findings: final.findings,
    blockedRequests,
    durationMs: Date.now() - started,
    trace: rel(tracePath),
    har: rel(harPath),
  };
}
