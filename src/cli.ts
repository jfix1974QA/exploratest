#!/usr/bin/env node
import { existsSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { ConfigError } from './config/load.ts';
import { runExploration, type DeciderChoice } from './run.ts';

const HELP = `Exploratest: agentic AI exploratory testing

Usage:
  exploratest explore [options]   Run exploratory sessions against a target
  exploratest harvest [options]   Turn findings into issues and regression tests (coming in v0.2)
  exploratest serve [--port 4500] Start the web app at http://127.0.0.1:4500
  exploratest app [--port 4500] [--browser default|chrome] [--no-open]
                                  Desktop launcher: start the web app if needed and open it in the browser
                                  (--browser defaults to EXPLORATEST_BROWSER, else the system default)

Explore options:
  --target <name>        Target profile in targets/<name>/profile.yaml (default: demo-shop)
  --mode <short|medium|full>  Exploration depth (default: short)
  --charter <id>         Only run this charter (repeatable)
  --decider <auto|heuristic|llm>  auto uses the LLM when OPENAI_API_KEY is set (default: auto)
  --seed <n>             Seed for reproducible heuristic runs (default: 1)
  --out <dir>            Output folder (default: exploratest-out)
  --headed               Show the browser
  --fail-on-findings     Exit with code 1 if anything was found
  --diff-base <sha>      Accepted for CI; risk ranking from the diff arrives in v0.3

Environment: OPENAI_API_KEY, EXPLORATEST_MODEL, EXPLORATEST_BASE_URL, SHOPIFY_STOREFRONT_PASSWORD (see README).
A .env file in the current folder is loaded automatically.`;

async function main(argv: string[]): Promise<number> {
  const [command, ...rest] = argv;
  if (!command || command === 'help' || command === '--help' || command === '-h') {
    console.log(HELP);
    return 0;
  }
  if (existsSync('.env')) process.loadEnvFile('.env');

  if (command === 'harvest') {
    console.log('harvest: regression-test generation and issue filing arrive in v0.2. Nothing to do yet.');
    return 0;
  }
  if (command === 'serve') {
    const { values } = parseArgs({ args: rest, options: { port: { type: 'string', default: '4500' } }, strict: true });
    const port = Number(values.port);
    if (!Number.isInteger(port) || port < 0 || port > 65535) throw new ConfigError('--port must be a number from 0 to 65535');
    const { startWebApp } = await import('./web/server.ts');
    const app = await startWebApp({ port });
    console.log(`Exploratest web app: ${app.url}  (Ctrl+C to stop)`);
    return new Promise<number>(() => undefined); // keep serving until the process is stopped
  }
  if (command === 'app') {
    const { values } = parseArgs({ args: rest, options: { port: { type: 'string', default: '4500' }, browser: { type: 'string' }, 'no-open': { type: 'boolean', default: false } }, strict: true });
    const port = Number(values.port);
    if (!Number.isInteger(port) || port < 1 || port > 65535) throw new ConfigError('--port must be a number from 1 to 65535');
    const { probe, openBrowser: open, BROWSERS } = await import('./web/launcher.ts');
    const browser = values.browser ?? process.env.EXPLORATEST_BROWSER ?? 'default';
    if (!(BROWSERS as readonly string[]).includes(browser)) throw new ConfigError(`--browser must be one of: ${BROWSERS.join(', ')}`);
    const openBrowser = (u: string) => open(u, browser as (typeof BROWSERS)[number]);
    const url = `http://127.0.0.1:${port}`;
    const state = await probe(url);
    if (state === 'other') throw new ConfigError(`Port ${port} is used by another program. Close it or start with --port <another port>.`);
    if (state === 'exploratest') {
      console.log(`Exploratest is already running at ${url}`);
      if (!values['no-open']) openBrowser(url);
      return 0;
    }
    const { browserAvailable, installBrowser } = await import('./browser.ts');
    if (!(await browserAvailable())) {
      console.log('Installing the browser Exploratest needs (one-time download, a few hundred MB)…');
      await installBrowser();
      if (!(await browserAvailable())) throw new ConfigError('The browser still could not be started after installing it. Run "npx playwright install chromium" in the Exploratest folder and check its output.');
    }
    const { startWebApp } = await import('./web/server.ts');
    const app = await startWebApp({ port });
    console.log(`Exploratest web app: ${app.url}\nKeep this window open while you use Exploratest. Close it to stop the app.`);
    if (!values['no-open']) openBrowser(app.url);
    return new Promise<number>(() => undefined);
  }
  if (command !== 'explore') {
    console.error(`Unknown command "${command}"\n\n${HELP}`);
    return 2;
  }

  const { values } = parseArgs({
    args: rest,
    options: {
      target: { type: 'string', default: 'demo-shop' },
      mode: { type: 'string', default: 'short' },
      charter: { type: 'string', multiple: true },
      decider: { type: 'string', default: 'auto' },
      seed: { type: 'string', default: '1' },
      out: { type: 'string', default: 'exploratest-out' },
      headed: { type: 'boolean', default: false },
      'fail-on-findings': { type: 'boolean', default: false },
      'diff-base': { type: 'string' },
    },
    strict: true,
  });
  const mode = values.mode;
  if (mode !== 'short' && mode !== 'medium' && mode !== 'full') throw new ConfigError(`--mode must be short, medium or full`);
  const decider = values.decider as DeciderChoice;
  if (!['auto', 'heuristic', 'llm'].includes(decider)) throw new ConfigError(`--decider must be auto, heuristic or llm`);
  const seed = Number(values.seed);
  if (!Number.isInteger(seed)) throw new ConfigError('--seed must be an integer');

  const result = await runExploration({ target: values.target, mode, charters: values.charter, decider, seed, outDir: values.out, headed: values.headed });

  console.log(`\n━━ ${result.summary.charters} charter(s), ${result.summary.findings} finding(s) ━━`);
  for (const f of result.findings) console.log(`  ${f.severity.padEnd(12)} ${f.fingerprint}  ${f.title}`);
  console.log(`\nEvidence and results: ${values.out}/ (findings.json, summary.json, run.json, sessions/*/trace.zip)`);
  const errored = result.sessions.filter((s) => s.status === 'error');
  if (errored.length) console.error(`⚠️ ${errored.length} session(s) ended with an error: ${errored.map((s) => `${s.charterId}: ${s.error}`).join('; ')}`);
  return values['fail-on-findings'] && result.findings.length ? 1 : 0;
}

main(process.argv.slice(2)).then(
  (code) => process.exit(code),
  (err: unknown) => {
    console.error(err instanceof ConfigError ? `Configuration error: ${err.message}` : err);
    process.exit(2);
  },
);
