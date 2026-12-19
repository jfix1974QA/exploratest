import { existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { basename, join, resolve } from 'node:path';
import OpenAI from 'openai';
import { launchBrowser } from './browser.ts';
import { loadCatalog, loadProfile, resolveInputs } from './config/load.ts';
import type { Mode } from './config/schema.ts';
import { HeuristicDecider, hashSeed } from './agent/deciders/heuristic.ts';
import { LlmDecider, type ChatClient } from './agent/deciders/llm.ts';
import { runSession, type SessionResult } from './agent/session.ts';
import type { Decider, Finding } from './agent/types.ts';
import { harvestFindings, type HarvestedTest } from './harvest.ts';
import { planCharters } from './planner.ts';

export type DeciderChoice = 'auto' | 'heuristic' | 'llm';

export type RunOptions = {
  target: string;
  mode: Mode;
  charters?: string[];
  decider?: DeciderChoice;
  seed?: number;
  outDir?: string;
  headed?: boolean;
  root?: string;
  env?: NodeJS.ProcessEnv;
  log?: (msg: string) => void;
  /** Turn every bug found into a regression test (default true). */
  harvest?: boolean;
};

export type RunSummary = { charters: number; findings: number; confirmed: number; testsGenerated: number };

export type RunResult = {
  target: string;
  mode: Mode;
  decider: string;
  seed: number;
  startedAt: string;
  finishedAt: string;
  summary: RunSummary;
  findings: Finding[];
  /** The regression test for each bug: newly generated, or already in the pack. */
  regressionTests: HarvestedTest[];
  sessions: Omit<SessionResult, 'findings'>[];
};

/** Refuses to wipe a folder that is not an earlier Exploratest output. */
function prepareOutDir(outDir: string): void {
  if (existsSync(outDir)) {
    const entries = readdirSync(outDir);
    if (entries.length && !entries.includes('run.json')) {
      throw new Error(`Output folder ${outDir} is not empty and is not an Exploratest output folder; refusing to overwrite it`);
    }
    rmSync(outDir, { recursive: true, force: true });
  }
  mkdirSync(outDir, { recursive: true });
}

function makeDecider(choice: DeciderChoice, seed: number, env: NodeJS.ProcessEnv, log: (m: string) => void, client?: ChatClient): Decider {
  const heuristic = new HeuristicDecider(seed);
  const useLlm = choice === 'llm' || (choice === 'auto' && !!env.OPENAI_API_KEY);
  if (!useLlm) return heuristic;
  if (!env.OPENAI_API_KEY) throw new Error('--decider llm needs OPENAI_API_KEY');
  const model = env.EXPLORATEST_MODEL;
  if (!model) throw new Error('Set EXPLORATEST_MODEL to the OpenAI model to use for exploration');
  return new LlmDecider(client ?? (new OpenAI({ apiKey: env.OPENAI_API_KEY }) as unknown as ChatClient), model, heuristic, (r) => log(`  ↪ LLM reply unusable (${r}); heuristic step used`));
}

export async function runExploration(opts: RunOptions, client?: ChatClient): Promise<RunResult> {
  const root = opts.root ?? process.cwd();
  const log = opts.log ?? ((m: string) => console.log(m));
  const outDir = resolve(root, opts.outDir ?? 'exploratest-out');
  const seed = opts.seed ?? 1;
  const startedAt = new Date().toISOString();

  // The built-in practice target starts itself unless EXPLORATEST_BASE_URL points somewhere else.
  let env = opts.env ?? process.env;
  let demoShop: { url: string; close: () => Promise<void> } | undefined;
  if (opts.target === 'demo-shop' && !env.EXPLORATEST_BASE_URL) {
    const { startDemoShop } = await import('../demo-shop/server.ts');
    demoShop = await startDemoShop({ port: 0, bugs: env.DEMO_SHOP_BUGS !== 'off' });
    env = { ...env, EXPLORATEST_BASE_URL: demoShop.url };
    log(`Started the local Demo Shop at ${demoShop.url}`);
  }
  try {
    return await explore(opts, root, env, log, outDir, seed, startedAt, client);
  } finally {
    await demoShop?.close();
  }
}

async function explore(
  opts: RunOptions,
  root: string,
  env: NodeJS.ProcessEnv,
  log: (m: string) => void,
  outDir: string,
  seed: number,
  startedAt: string,
  client?: ChatClient,
): Promise<RunResult> {

  const profile = loadProfile(opts.target, root, env);
  const { charters, inputs } = loadCatalog(root);
  const plan = planCharters(charters, profile, opts.mode, opts.charters);
  if (opts.charters?.length) {
    const unknown = opts.charters.filter((id) => !plan.some((c) => c.id === id));
    if (unknown.length) throw new Error(`Charter(s) not available for target ${opts.target}: ${unknown.join(', ')}`);
  }
  prepareOutDir(outDir);
  log(`Exploratest: ${plan.length} charter(s) against ${profile.name} (${profile.base_url}), mode ${opts.mode}`);

  const browser = await launchBrowser({ headless: !opts.headed });
  const sessions: SessionResult[] = [];
  let deciderName = 'heuristic';
  try {
    for (const charter of plan) {
      const decider = makeDecider(opts.decider ?? 'auto', hashSeed(seed, charter.id), env, log, client);
      deciderName = decider.name;
      const persona = profile.personas.length ? profile.personas[hashSeed(seed, charter.id, 'persona') % profile.personas.length] : undefined;
      log(`\n🧭 ${charter.id}: Explore ${charter.mission.explore} with ${charter.mission.with} to discover ${charter.mission.discover} [${decider.name}${persona ? `, ${persona}` : ''}]`);
      const result = await runSession({ browser, profile, charter, decider, inputs: resolveInputs(charter, inputs, profile), outDir, persona, env, log });
      writeFileSync(join(outDir, 'sessions', charter.id, 'session.json'), JSON.stringify(result, null, 2));
      log(`  → ${result.status}, ${result.steps.length} steps, ${result.findings.length} finding(s)`);
      sessions.push(result);
    }
  } finally {
    await browser.close();
  }

  // Merge findings across sessions by fingerprint.
  const byFp = new Map<string, Finding>();
  for (const f of sessions.flatMap((s) => s.findings)) {
    const existing = byFp.get(f.fingerprint);
    if (existing) existing.occurrences += 1;
    else byFp.set(f.fingerprint, { ...f });
  }
  const order = { 'sev-critical': 0, 'sev-high': 1, 'sev-medium': 2, 'sev-low': 3 } as const;
  const findings = [...byFp.values()].sort((a, b) => order[a.severity] - order[b.severity] || a.title.localeCompare(b.title));
  const harvested = opts.harvest === false ? { created: 0, tests: [] } : harvestFindings({ findings, target: opts.target, root, env, run: basename(outDir), log });
  const summary: RunSummary = {
    charters: sessions.length,
    findings: findings.length,
    confirmed: findings.filter((f) => f.deterministic).length,
    testsGenerated: harvested.created,
  };
  const result: RunResult = {
    target: opts.target,
    mode: opts.mode,
    decider: deciderName,
    seed,
    startedAt,
    finishedAt: new Date().toISOString(),
    summary,
    findings,
    regressionTests: harvested.tests,
    sessions: sessions.map(({ findings: _f, ...s }) => s),
  };
  writeFileSync(join(outDir, 'findings.json'), JSON.stringify(findings, null, 2));
  writeFileSync(join(outDir, 'summary.json'), JSON.stringify(summary, null, 2));
  writeFileSync(join(outDir, 'run.json'), JSON.stringify(result, null, 2));
  return result;
}
