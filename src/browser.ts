import { spawn } from 'node:child_process';
import { chromium, type Browser, type LaunchOptions } from '@playwright/test';
import { ConfigError } from './config/load.ts';

export const INSTALL_COMMAND = 'npx playwright install chromium';

export class BrowserMissingError extends ConfigError {
  constructor() {
    super(
      `Playwright's Chromium browser is not installed for this version of Playwright. Run "${INSTALL_COMMAND}" in the Exploratest folder, then try again. ` +
        '(The Exploratest desktop launcher installs it automatically.)',
    );
  }
}

export function isBrowserMissing(err: unknown): boolean {
  return /Executable doesn't exist|browserType\.launch: .*(not found|Please run the following command)/i.test((err as Error)?.message ?? '');
}

/** Launches Chromium, turning Playwright's "executable doesn't exist" error into a clear one with the fix. */
export async function launchBrowser(options: LaunchOptions = {}): Promise<Browser> {
  try {
    return await chromium.launch(options);
  } catch (err) {
    if (isBrowserMissing(err)) throw new BrowserMissingError();
    throw err;
  }
}

/** True when the browser Exploratest needs can be launched. */
export async function browserAvailable(): Promise<boolean> {
  try {
    const browser = await launchBrowser();
    await browser.close();
    return true;
  } catch (err) {
    if (err instanceof BrowserMissingError) return false;
    throw err;
  }
}

/** Installs Playwright's Chromium (one-time download), showing its progress in this window. */
export function installBrowser(cwd = process.cwd()): Promise<void> {
  return new Promise((resolve, reject) => {
    // npx is a .cmd file on Windows, which needs a shell; the command line is fixed, never user input.
    const child = spawn(INSTALL_COMMAND, { cwd, stdio: 'inherit', shell: true });
    child.on('error', reject);
    child.on('exit', (code) => (code === 0 ? resolve() : reject(new Error(`"${INSTALL_COMMAND}" failed with exit code ${code}`))));
  });
}
