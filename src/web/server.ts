/**
 * Exploratest web app: start exploration runs, watch them live and review findings in the browser.
 * Binds to 127.0.0.1 only. Secrets (API keys, storefront passwords) stay in the server's environment
 * and are never sent to or accepted from the browser.
 */
import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { extname, join, resolve, sep } from 'node:path';
import { randomBytes } from 'node:crypto';
import { z } from 'zod';
import { ConfigError, loadCatalog, loadProfile } from '../config/load.ts';
import { planCharters } from '../planner.ts';
import { listRegressionTests, runRegression, TEST_ID, type RegressionResult, type RegressionSummary } from '../regression.ts';
import { runExploration, type RunResult } from '../run.ts';

const STATIC_FILES: Record<string, { file: string; type: string }> = {
  '/': { file: 'index.html', type: 'text/html; charset=utf-8' },
  '/app.js': { file: 'app.js', type: 'text/javascript; charset=utf-8' },
  '/styles.css': { file: 'styles.css', type: 'text/css; charset=utf-8' },
  '/favicon.svg': { file: 'favicon.svg', type: 'image/svg+xml' },
};
const EVIDENCE_TYPES: Record<string, string> = { '.png': 'image/png', '.zip': 'application/zip', '.har': 'application/json', '.json': 'application/json' };
const SECURITY_HEADERS = {
  'content-security-policy': "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'no-referrer',
  'x-frame-options': 'DENY',
};
const RUN_ID = /^\d{8}-\d{6}-[0-9a-f]{4}$/;
const MAX_LOG_LINES = 5000;

const exploreRunSchema = z.object({
  kind: z.literal('explore'),
  target: z.string().regex(/^[a-z0-9-]+$/),
  mode: z.enum(['short', 'medium', 'full']),
  charters: z.array(z.string().regex(/^[a-z0-9-]+$/)).max(50).optional(),
  decider: z.enum(['auto', 'heuristic', 'llm']).default('auto'),
  seed: z.number().int().min(0).max(2 ** 31).default(1),
});
const regressionRunSchema = z.object({
  kind: z.literal('regression'),
  tests: z.array(z.string().regex(TEST_ID)).min(1, 'Choose at least one test').max(2000),
});
/** A request without a kind is an exploration run (the original API). */
export const startRunSchema = z.preprocess(
  (v) => (v && typeof v === 'object' && !('kind' in v) ? { ...v, kind: 'explore' } : v),
  z.discriminatedUnion('kind', [exploreRunSchema, regressionRunSchema]),
);
export type StartRun = z.infer<typeof startRunSchema>;

export type RunMeta = {
  id: string;
  status: 'running' | 'completed' | 'failed';
  options: StartRun;
  startedAt: string;
  finishedAt?: string;
  error?: string;
  summary?: RunResult['summary'] | RegressionSummary;
};

type ActiveRun = { meta: RunMeta; log: string[]; listeners: Set<ServerResponse> };

export type WebAppOptions = { port?: number; root?: string; runsDir?: string; env?: NodeJS.ProcessEnv; publicDir?: string };

export function newRunId(now = new Date()): string {
  const p = (n: number) => String(n).padStart(2, '0');
  return `${now.getFullYear()}${p(now.getMonth() + 1)}${p(now.getDate())}-${p(now.getHours())}${p(now.getMinutes())}${p(now.getSeconds())}-${randomBytes(2).toString('hex')}`;
}

/** Resolves a path inside base, or null if it would escape it. */
export function safeJoin(base: string, relativePath: string): string | null {
  const root = resolve(base);
  const full = resolve(root, relativePath);
  return full === root || !full.startsWith(root + sep) ? null : full;
}

export function startWebApp(opts: WebAppOptions = {}) {
  const root = opts.root ?? process.cwd();
  const runsDir = resolve(root, opts.runsDir ?? 'exploratest-runs');
  const publicDir = opts.publicDir ?? resolve(root, 'web', 'public');
  const env = opts.env ?? process.env;
  mkdirSync(runsDir, { recursive: true });
  let active: ActiveRun | undefined;
  let origin = '';

  const json = (res: ServerResponse, status: number, body: unknown) => {
    res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...SECURITY_HEADERS }).end(JSON.stringify(body));
  };
  const fail = (res: ServerResponse, status: number, message: string) => json(res, status, { error: message });

  function readMeta(id: string): RunMeta | undefined {
    if (active?.meta.id === id) return active.meta;
    const file = join(runsDir, id, 'meta.json');
    return existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as RunMeta) : undefined;
  }

  function listRuns(): RunMeta[] {
    const ids = readdirSync(runsDir).filter((d) => RUN_ID.test(d));
    const metas = ids.map(readMeta).filter((m): m is RunMeta => !!m);
    if (active && !metas.some((m) => m.id === active!.meta.id)) metas.push(active.meta);
    return metas.sort((a, b) => b.id.localeCompare(a.id));
  }

  function listTargets() {
    const dir = join(root, 'targets');
    return readdirSync(dir)
      .filter((d) => existsSync(join(dir, d, 'profile.yaml')))
      .map((id) => {
        try {
          const p = loadProfile(id, root, env);
          const needsSecret = p.auth.type === 'storefront_password' && !env[p.auth.password_env] ? p.auth.password_env : undefined;
          return { id, name: p.name, baseUrl: p.base_url, areas: p.areas, budgets: p.budgets, needsSecret };
        } catch (err) {
          return { id, name: id, error: (err as Error).message };
        }
      });
  }

  function emit(run: ActiveRun, line: string) {
    run.log.push(line);
    if (run.log.length > MAX_LOG_LINES) run.log.splice(0, run.log.length - MAX_LOG_LINES);
    for (const res of run.listeners) res.write(`data: ${JSON.stringify(line)}\n\n`);
  }

  function finish(run: ActiveRun, patch: Partial<RunMeta>) {
    Object.assign(run.meta, patch, { finishedAt: new Date().toISOString() });
    const dir = join(runsDir, run.meta.id);
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, 'meta.json'), JSON.stringify(run.meta, null, 2));
    writeFileSync(join(dir, 'log.txt'), run.log.join('\n'));
    for (const res of run.listeners) res.write(`event: end\ndata: ${JSON.stringify(run.meta.status)}\n\n`), res.end();
    run.listeners.clear();
    active = undefined;
  }

  function startRun(input: StartRun): RunMeta {
    const id = newRunId();
    const run: ActiveRun = { meta: { id, status: 'running', options: input, startedAt: new Date().toISOString() }, log: [], listeners: new Set() };
    active = run;
    const outDir = join(runsDir, id);
    const log = (m: string) => emit(run, m);
    const work: Promise<{ summary: NonNullable<RunMeta['summary']> }> =
      input.kind === 'regression'
        ? runRegression({ ids: input.tests, outDir, root, env, log })
        : runExploration({ target: input.target, mode: input.mode, charters: input.charters, decider: input.decider, seed: input.seed, outDir, root, env, log });
    work.then(
      (result) => finish(run, { status: 'completed', summary: result.summary }),
      (err: unknown) => {
        emit(run, `Run failed: ${(err as Error).message}`);
        finish(run, { status: 'failed', error: err instanceof ConfigError ? err.message : (err as Error).message });
      },
    );
    return run.meta;
  }

  async function readJsonBody(req: IncomingMessage): Promise<unknown> {
    let data = '';
    for await (const chunk of req) {
      data += chunk;
      if (data.length > 100_000) throw new Error('Request body too large');
    }
    return JSON.parse(data || '{}');
  }

  /** State-changing requests must be JSON from this app's own origin (blocks cross-site form posts). */
  function sameOriginJson(req: IncomingMessage): string | null {
    if (!(req.headers['content-type'] ?? '').startsWith('application/json')) return 'Content-Type must be application/json';
    const o = req.headers.origin;
    if (o && o !== origin && o !== origin.replace('127.0.0.1', 'localhost')) return 'Cross-origin requests are not allowed';
    return null;
  }

  async function handle(req: IncomingMessage, res: ServerResponse) {
    const url = new URL(req.url ?? '/', 'http://localhost');
    const path = url.pathname;
    const method = req.method ?? 'GET';

    if (method === 'GET' && STATIC_FILES[path]) {
      const { file, type } = STATIC_FILES[path]!;
      res.writeHead(200, { 'content-type': type, 'cache-control': 'no-cache', ...SECURITY_HEADERS }).end(readFileSync(join(publicDir, file)));
      return;
    }
    if (method === 'GET' && path === '/api/targets') return json(res, 200, listTargets());
    if (method === 'GET' && path === '/api/regression') {
      try {
        return json(res, 200, await listRegressionTests(root));
      } catch (err) {
        return fail(res, 500, (err as Error).message);
      }
    }

    if (method === 'GET' && path === '/api/charters') {
      const target = url.searchParams.get('target') ?? '';
      try {
        const profile = loadProfile(target, root, env);
        const catalog = loadCatalog(root).charters;
        const plan = planCharters(catalog, profile, 'full', catalog.map((c) => c.id)); // every charter the target supports
        return json(res, 200, plan.map((c) => ({ id: c.id, title: c.title, area: c.area, technique: c.technique, mission: c.mission, priority: c.priority })));
      } catch (err) {
        return fail(res, 400, (err as Error).message);
      }
    }

    if (path === '/api/runs' && method === 'GET') return json(res, 200, listRuns());
    if (path === '/api/runs' && method === 'POST') {
      const bad = sameOriginJson(req);
      if (bad) return fail(res, 403, bad);
      if (active) return fail(res, 409, 'A run is already in progress. Wait for it to finish.');
      let body: unknown;
      try {
        body = await readJsonBody(req);
      } catch (err) {
        return fail(res, 400, (err as Error).message);
      }
      const parsed = startRunSchema.safeParse(body);
      if (!parsed.success) return fail(res, 400, parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`).join('; '));
      try {
        if (parsed.data.kind === 'explore') loadProfile(parsed.data.target, root, env); // validate before starting
        else {
          const known = new Set((await listRegressionTests(root)).flatMap((s) => s.scenarios.map((t) => t.id)));
          const unknown = parsed.data.tests.filter((id) => !known.has(id));
          if (unknown.length) return fail(res, 400, `Not in the regression pack: ${unknown.join(', ')}`);
          if (active) return fail(res, 409, 'A run is already in progress. Wait for it to finish.'); // listing takes a moment
        }
      } catch (err) {
        return fail(res, 400, (err as Error).message);
      }
      return json(res, 202, startRun(parsed.data));
    }

    const runMatch = /^\/api\/runs\/([^/]+)(\/events|\/files\/(.+))?$/.exec(path);
    if (runMatch && method === 'GET') {
      const id = runMatch[1]!;
      if (!RUN_ID.test(id)) return fail(res, 404, 'Run not found');
      const meta = readMeta(id);
      if (!meta) return fail(res, 404, 'Run not found');
      const dir = join(runsDir, id);

      if (runMatch[2] === '/events') {
        res.writeHead(200, { 'content-type': 'text/event-stream', 'cache-control': 'no-store', connection: 'keep-alive', ...SECURITY_HEADERS });
        const lines = active?.meta.id === id ? active.log : existsSync(join(dir, 'log.txt')) ? readFileSync(join(dir, 'log.txt'), 'utf8').split('\n') : [];
        for (const line of lines) res.write(`data: ${JSON.stringify(line)}\n\n`);
        if (active?.meta.id === id) {
          active.listeners.add(res);
          req.on('close', () => active?.listeners.delete(res));
        } else {
          res.write(`event: end\ndata: ${JSON.stringify(meta.status)}\n\n`);
          res.end();
        }
        return;
      }

      if (runMatch[3]) {
        const file = safeJoin(dir, decodeURIComponent(runMatch[3]));
        const type = file ? EVIDENCE_TYPES[extname(file).toLowerCase()] : undefined;
        if (!file || !type || !existsSync(file) || !statSync(file).isFile()) return fail(res, 404, 'File not found');
        res.writeHead(200, { 'content-type': type, 'cache-control': 'no-store', ...SECURITY_HEADERS, ...(type === 'application/zip' ? { 'content-disposition': 'attachment' } : {}) }).end(readFileSync(file));
        return;
      }

      const resultFile = join(dir, 'run.json');
      const result = existsSync(resultFile) ? (JSON.parse(readFileSync(resultFile, 'utf8')) as RunResult) : undefined;
      const regressionFile = join(dir, 'regression.json');
      const regression = existsSync(regressionFile) ? (JSON.parse(readFileSync(regressionFile, 'utf8')) as RegressionResult) : undefined;
      return json(res, 200, { meta, result, regression });
    }

    return fail(res, 404, 'Not found');
  }

  const server = createServer((req, res) => {
    handle(req, res).catch((err: unknown) => {
      console.error(err);
      if (!res.headersSent) fail(res, 500, 'Internal error');
      else res.end();
    });
  });

  return new Promise<{ url: string; close: () => Promise<void>; isIdle: () => boolean }>((done) => {
    server.listen(opts.port ?? 4500, '127.0.0.1', () => {
      const addr = server.address();
      origin = `http://127.0.0.1:${typeof addr === 'object' && addr ? addr.port : opts.port}`;
      done({
        url: origin,
        isIdle: () => !active,
        close: () =>
          new Promise<void>((r) => {
            server.closeAllConnections();
            server.close(() => r());
          }),
      });
    });
  });
}
