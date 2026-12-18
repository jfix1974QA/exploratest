import { createHash } from 'node:crypto';
import type { Page } from '@playwright/test';

export type Severity = 'sev-critical' | 'sev-high' | 'sev-medium' | 'sev-low';

/** A problem detected by an oracle, before session context (steps, evidence) is attached. */
export type Detection = {
  oracle: string;
  /** Stable sub-key for deduplication, e.g. axe rule id or invariant name. */
  rule: string;
  severity: Severity;
  title: string;
  detail: string;
  url: string;
  deterministic: boolean;
  /** Overrides the page path in the fingerprint, for problems that are not page-specific (e.g. a site-wide footer element). */
  locationKey?: string;
};

export type OracleContext = {
  page: Page;
  isAllowedHost: (url: string) => boolean;
};

export interface Oracle {
  readonly id: string;
  /** Subscribe to page events. Called once per session, before exploring. */
  attach(ctx: OracleContext): void;
  /** Return detections since the last call. Called after every action. */
  check(ctx: OracleContext): Promise<Detection[]>;
}

/** Path with volatile parts (numbers, ids, query strings) removed, so the same bug on /products/1 and /products/2 dedupes. */
export function normalizePath(url: string): string {
  try {
    const u = new URL(url);
    return u.pathname.replace(/[0-9a-f]{8}-[0-9a-f-]{27,}/gi, ':id').replace(/\d+/g, ':n');
  } catch {
    return url;
  }
}

export function fingerprint(d: Pick<Detection, 'oracle' | 'rule' | 'url' | 'locationKey'>): string {
  const key = `${d.oracle}|${d.rule}|${d.locationKey ?? normalizePath(d.url)}`;
  return 'fp-' + createHash('sha1').update(key).digest('hex').slice(0, 8);
}
