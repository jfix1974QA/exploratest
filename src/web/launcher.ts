import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { join } from 'node:path';

export const BROWSERS = ['default', 'chrome'] as const;
export type BrowserChoice = (typeof BROWSERS)[number];

/** Where Google Chrome is installed, or undefined when it is not found. */
export function findChrome(platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env, exists: (p: string) => boolean = existsSync): string | undefined {
  const candidates =
    platform === 'win32'
      ? [env.ProgramFiles, env['ProgramFiles(x86)'], env.LOCALAPPDATA].filter((d): d is string => !!d).map((d) => join(d, 'Google', 'Chrome', 'Application', 'chrome.exe'))
      : platform === 'darwin'
        ? ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
        : ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/opt/google/chrome/chrome'];
  return candidates.find((p) => exists(p));
}

/** The command that opens a URL: in Chrome when asked for and found, otherwise in the default browser. */
export function browserCommand(url: string, platform: NodeJS.Platform = process.platform, chromePath?: string): { command: string; args: string[] } {
  if (!/^https?:\/\//.test(url)) throw new Error(`Refusing to open non-web URL: ${url}`);
  if (chromePath) return { command: chromePath, args: [url] };
  if (platform === 'win32') return { command: 'rundll32', args: ['url.dll,FileProtocolHandler', url] };
  if (platform === 'darwin') return { command: 'open', args: [url] };
  return { command: 'xdg-open', args: [url] };
}

export function openBrowser(url: string, browser: BrowserChoice = 'default'): void {
  const chromePath = browser === 'chrome' ? findChrome() : undefined;
  if (browser === 'chrome' && !chromePath) console.log('Google Chrome was not found, so Exploratest opens in your default browser.');
  const { command, args } = browserCommand(url, process.platform, chromePath);
  const child = spawn(command, args, { detached: true, stdio: 'ignore', windowsHide: true });
  child.on('error', () => console.log(`Open ${url} in your browser.`));
  child.unref();
}

export type PortState = 'exploratest' | 'other' | 'free';

/** Is Exploratest already serving at this URL, is something else there, or is the port free? */
export async function probe(url: string, timeoutMs = 1500): Promise<PortState> {
  try {
    const res = await fetch(`${url}/api/targets`, { signal: AbortSignal.timeout(timeoutMs) });
    if (!res.ok) return 'other';
    const body: unknown = await res.json().catch(() => null);
    return Array.isArray(body) && body.every((t) => typeof t === 'object' && t !== null && 'id' in t) ? 'exploratest' : 'other';
  } catch (err) {
    const code = (err as { cause?: { code?: string } }).cause?.code;
    return code === 'ECONNREFUSED' ? 'free' : 'other';
  }
}
