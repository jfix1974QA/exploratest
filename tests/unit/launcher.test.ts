import { spawn, type ChildProcess } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { startDemoShop } from '../../demo-shop/server.ts';
import { packIco } from '../../scripts/make-icon.ts';
import { isBrowserMissing } from '../../src/browser.ts';
import { browserCommand, findChrome, probe } from '../../src/web/launcher.ts';
import { startWebApp } from '../../src/web/server.ts';

/** A port that is free right now. */
async function freePort(): Promise<number> {
  return new Promise((resolve) => {
    const s = createServer().listen(0, '127.0.0.1', () => {
      const port = (s.address() as { port: number }).port;
      s.close(() => resolve(port));
    });
  });
}

/** Runs the CLI and resolves with its output once it exits, or once `until` appears in stdout. */
function runCli(args: string[], until?: string, extraEnv: Record<string, string> = {}): Promise<{ code: number | null; out: string; child: ChildProcess }> {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, ['src/cli.ts', ...args], { cwd: process.cwd(), env: { ...process.env, DEMO_SHOP_BUGS: 'off', ...extraEnv } });
    let out = '';
    const onData = (d: Buffer) => {
      out += d.toString();
      if (until && out.includes(until)) resolve({ code: null, out, child });
    };
    child.stdout.on('data', onData);
    child.stderr.on('data', onData);
    child.on('error', reject);
    child.on('exit', (code) => resolve({ code, out, child }));
    setTimeout(() => reject(new Error(`CLI timed out. Output so far:\n${out}`)), 30_000);
  });
}

describe('missing browser', () => {
  it('is recognised from Playwright\'s error', () => {
    expect(isBrowserMissing(new Error("browserType.launch: Executable doesn't exist at C:\\x\\chrome-headless-shell.exe"))).toBe(true);
    expect(isBrowserMissing(new Error('net::ERR_CONNECTION_REFUSED'))).toBe(false);
  });

  it('gives a clear message with the fix instead of a crash', async () => {
    // An empty browsers folder reproduces "Playwright was just installed or updated".
    const emptyBrowsers = mkdtempSync(join(tmpdir(), 'xt-nobrowser-'));
    const out = mkdtempSync(join(tmpdir(), 'xt-out-'));
    const result = await runCli(['explore', '--target', 'demo-shop', '--mode', 'short', '--decider', 'heuristic', '--out', out], undefined, { PLAYWRIGHT_BROWSERS_PATH: emptyBrowsers });
    expect(result.code).toBe(2);
    expect(result.out).toContain('Configuration error: Playwright\'s Chromium browser is not installed');
    expect(result.out).toContain('npx playwright install chromium');
  });
});

describe('browserCommand', () => {
  it('uses the platform launcher', () => {
    expect(browserCommand('http://127.0.0.1:4500', 'win32')).toEqual({ command: 'rundll32', args: ['url.dll,FileProtocolHandler', 'http://127.0.0.1:4500'] });
    expect(browserCommand('http://127.0.0.1:4500', 'darwin').command).toBe('open');
    expect(browserCommand('http://127.0.0.1:4500', 'linux').command).toBe('xdg-open');
  });
  it('opens Chrome directly when its path is known', () => {
    const chrome = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
    expect(browserCommand('http://127.0.0.1:4500', 'win32', chrome)).toEqual({ command: chrome, args: ['http://127.0.0.1:4500'] });
  });
  it('finds Chrome in the standard install folders, or reports it missing', () => {
    const env = { ProgramFiles: 'C:\\PF', 'ProgramFiles(x86)': 'C:\\PF86', LOCALAPPDATA: 'C:\\Users\\u\\AppData\\Local' };
    const onlyUser = (p: string) => p.startsWith('C:\\Users');
    expect(findChrome('win32', env, onlyUser)).toBe(join('C:\\Users\\u\\AppData\\Local', 'Google', 'Chrome', 'Application', 'chrome.exe'));
    expect(findChrome('win32', env, () => false)).toBeUndefined();
    expect(findChrome('darwin', {}, () => true)).toBe('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
  });
  it('refuses anything that is not a web URL', () => {
    for (const bad of ['file:///C:/Windows/system32/calc.exe', 'javascript:alert(1)', 'C:\\Windows\\notepad.exe', '']) {
      expect(() => browserCommand(bad, 'win32'), bad).toThrow(/non-web URL/);
    }
  });
});

describe('packIco', () => {
  it('writes a valid icon directory with PNG images', () => {
    const png = (n: number) => Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), Buffer.alloc(n)]);
    const ico = packIco([{ size: 16, png: png(10) }, { size: 256, png: png(20) }]);
    expect(ico.readUInt16LE(2)).toBe(1); // icon
    expect(ico.readUInt16LE(4)).toBe(2); // two images
    expect(ico[6]).toBe(16);
    expect(ico[6 + 16]).toBe(0); // 256 is stored as 0
    const firstOffset = ico.readUInt32LE(6 + 12);
    expect(firstOffset).toBe(6 + 32);
    expect(ico.subarray(firstOffset, firstOffset + 8).toString('hex')).toBe('89504e470d0a1a0a');
    expect(ico.readUInt32LE(6 + 16 + 12)).toBe(firstOffset + 18);
    expect(ico.length).toBe(6 + 32 + 18 + 28);
  });
  it('rejects sizes Windows cannot store', () => {
    expect(() => packIco([{ size: 300, png: Buffer.alloc(1) }])).toThrow(/outside/);
  });
});

describe('launcher', () => {
  let web: Awaited<ReturnType<typeof startWebApp>>;
  let shop: Awaited<ReturnType<typeof startDemoShop>>;
  beforeAll(async () => {
    web = await startWebApp({ port: 0, runsDir: mkdtempSync(join(tmpdir(), 'xt-launch-')) });
    shop = await startDemoShop({ port: 0, bugs: false });
  });
  afterAll(async () => {
    await web.close();
    await shop.close();
  });

  it('probe tells Exploratest, another program and a free port apart', async () => {
    expect(await probe(web.url)).toBe('exploratest');
    expect(await probe(shop.url)).toBe('other');
    expect(await probe(`http://127.0.0.1:${await freePort()}`)).toBe('free');
  });

  it('app reuses a running Exploratest instead of starting a second one', async () => {
    const port = new URL(web.url).port;
    const { code, out } = await runCli(['app', '--port', port, '--no-open']);
    expect(code).toBe(0);
    expect(out).toContain(`already running at http://127.0.0.1:${port}`);
  });

  it('app rejects an unknown browser', async () => {
    const { code, out } = await runCli(['app', '--browser', 'netscape', '--no-open']);
    expect(code).toBe(2);
    expect(out).toContain('--browser must be one of: default, chrome');
  });

  it('app refuses a port used by another program', async () => {
    const { code, out } = await runCli(['app', '--port', new URL(shop.url).port, '--no-open']);
    expect(code).toBe(2);
    expect(out).toContain('is used by another program');
  });

  it('app starts the web app on a free port', async () => {
    const port = await freePort();
    const { child, out } = await runCli(['app', '--port', String(port), '--no-open'], 'Exploratest web app:');
    try {
      expect(out).toContain(`http://127.0.0.1:${port}`);
      expect(await probe(`http://127.0.0.1:${port}`)).toBe('exploratest');
    } finally {
      child.kill();
    }
  });
});
