import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parse } from 'yaml';
import { z } from 'zod';
import { catalogSchema, inputSetsSchema, profileSchema, type Charter, type InputSets, type Profile } from './schema.ts';

export class ConfigError extends Error {}

/** Replaces ${VAR} and ${VAR:-default} with environment values. Unset without default → error. */
export function interpolateEnv(text: string, env: NodeJS.ProcessEnv = process.env): string {
  return text.replace(/\$\{([A-Z0-9_]+)(?::-([^}]*))?\}/g, (_, name: string, fallback: string | undefined) => {
    const value = env[name];
    if (value !== undefined && value !== '') return value;
    if (fallback !== undefined) return fallback;
    throw new ConfigError(`Environment variable ${name} is not set`);
  });
}

function parseWith<T>(schema: z.ZodType<T>, raw: unknown, source: string): T {
  const result = schema.safeParse(raw);
  if (!result.success) {
    const issues = result.error.issues.map((i) => `  - ${i.path.join('.') || '(root)'}: ${i.message}`).join('\n');
    throw new ConfigError(`Invalid ${source}:\n${issues}`);
  }
  return result.data;
}

export function loadProfile(target: string, root = process.cwd(), env: NodeJS.ProcessEnv = process.env): Profile {
  if (!/^[a-z0-9-]+$/.test(target)) throw new ConfigError(`Invalid target name "${target}"`);
  const file = join(root, 'targets', target, 'profile.yaml');
  let text: string;
  try {
    text = readFileSync(file, 'utf8');
  } catch {
    throw new ConfigError(`Target profile not found: ${file}`);
  }
  return parseWith(profileSchema, parse(interpolateEnv(text, env)), file);
}

export function loadCatalog(root = process.cwd()): { charters: Charter[]; inputs: InputSets } {
  const chartersFile = join(root, 'catalog', 'charters.yaml');
  const inputsFile = join(root, 'catalog', 'inputs.yaml');
  const { charters } = parseWith(catalogSchema, parse(readFileSync(chartersFile, 'utf8')), chartersFile);
  const inputs = parseWith(inputSetsSchema, parse(readFileSync(inputsFile, 'utf8')), inputsFile);

  const ids = new Set<string>();
  for (const c of charters) {
    if (ids.has(c.id)) throw new ConfigError(`Duplicate charter id "${c.id}" in ${chartersFile}`);
    ids.add(c.id);
    for (const set of c.inputs) {
      if (!set.startsWith('test_data.') && !(set in inputs)) {
        throw new ConfigError(`Charter "${c.id}" uses unknown input set "${set}"`);
      }
    }
  }
  return { charters, inputs };
}

export type InputGroup = { set: string; values: string[] };

/** Resolves a charter's input sets, keeping their names, including profile test data referenced as "test_data.<key>". */
export function resolveInputs(charter: Charter, inputs: InputSets, profile: Profile): InputGroup[] {
  return charter.inputs
    .map((set) => ({ set, values: set.startsWith('test_data.') ? (profile.test_data[set.slice('test_data.'.length)] ?? []) : (inputs[set] ?? []) }))
    .filter((g) => g.values.length > 0);
}
