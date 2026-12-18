import { spawn } from 'node:child_process';

/** The command that opens a URL in the default browser on this platform. */
export function browserCommand(url: string, platform: NodeJS.Platform = process.platform): { command: string; args: string[] } {
  if (!/^https?:\/\//.test(url)) throw new Error(`Refusing to open non-web URL: ${url}`);
  if (platform === 'win32') return { command: 'rundll32', args: ['url.dll,FileProtocolHandler', url] };
  if (platform === 'darwin') return { command: 'open', args: [url] };
  return { command: 'xdg-open', args: [url] };
}

export function openBrowser(url: string): void {
  const { command, args } = browserCommand(url);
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
