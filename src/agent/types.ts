import type { InputGroup } from '../config/load.ts';
import type { PlannedCharter } from '../planner.ts';
import type { Detection } from '../oracles/types.ts';

export type ElementRole = 'link' | 'button' | 'textbox' | 'spinbutton' | 'checkbox' | 'radio' | 'combobox';

export type PageElement = {
  ref: number;
  role: ElementRole;
  name: string;
  /** Index of the containing form on the page, or -1. */
  form: number;
  /** For inputs: the HTML input type (text, email, number…). */
  inputType?: string;
  value?: string;
  /** For number inputs: the min and max attributes, used for boundary-value analysis. */
  min?: number;
  max?: number;
  href?: string;
  /** Whether this element submits its form. */
  submits?: boolean;
  /** Replayable Playwright locator expression, e.g. page.getByRole('button', { name: 'Apply', exact: true }). */
  locator: string;
};

export type Observation = {
  url: string;
  title: string;
  status: 'ok' | 'blocked-captcha';
  elements: PageElement[];
  /** First part of the visible text, for the LLM decider. */
  text: string;
};

export type Action =
  | { type: 'click'; ref: number; reason: string }
  | { type: 'fill'; ref: number; value: string; reason: string }
  | { type: 'goto'; path: string; reason: string }
  | { type: 'back'; reason: string }
  | { type: 'done'; reason: string };

export type Step = {
  index: number;
  action: Action;
  /** Replayable Playwright statement for this step. */
  code: string;
  urlBefore: string;
  urlAfter: string;
  ok: boolean;
  error?: string;
};

export type Finding = Detection & {
  fingerprint: string;
  charterId: string;
  /** Steps up to and including the one that revealed the problem. */
  steps: Step[];
  screenshot?: string;
  trace?: string;
  occurrences: number;
};

export type DecideInput = {
  charter: PlannedCharter;
  persona?: string;
  observation: Observation;
  history: Step[];
  inputs: InputGroup[];
  stepsLeft: number;
  findings: Finding[];
};

export interface Decider {
  readonly name: string;
  decide(input: DecideInput): Promise<Action>;
}
