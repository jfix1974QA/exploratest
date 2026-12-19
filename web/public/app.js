// Exploratest web app (no framework, no build step).
// All content is created with DOM APIs, never innerHTML: findings contain text from the site under test.

const main = document.getElementById('main');
const announcer = document.getElementById('announcer');
let liveEvents = null;
// Focus moves to the new heading only after in-app navigation, never on first load,
// so keyboard users still reach the skip link and navigation first (WCAG 2.4.1, 2.4.3).
let moveFocusOnRender = false;

/** h('a', { href: '#' }, 'text', child) → element. Attribute values are set as attributes or properties, never parsed as HTML. */
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'checked' || k === 'value' || k === 'disabled' || k === 'selected') el[k] = v;
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const c of children.flat(Infinity)) if (c !== null && c !== undefined && c !== false) el.append(c instanceof Node ? c : String(c));
  return el;
}

/** Replaces an element's children; arrays are flattened and empty values skipped. */
function setChildren(el, ...children) {
  el.replaceChildren(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
}

/**
 * A "Select all" checkbox for a group of checkboxes. It ticks or clears every box, and shows as
 * mixed (aria-checked="mixed") when only some are ticked. onCount runs with the number ticked.
 */
function selectAll(id, label, boxes, onCount) {
  const all = h('input', { type: 'checkbox', id });
  const sync = () => {
    const ticked = boxes.filter((b) => b.checked).length;
    all.checked = ticked > 0 && ticked === boxes.length;
    all.indeterminate = ticked > 0 && ticked < boxes.length;
    onCount?.(ticked);
  };
  all.addEventListener('change', () => {
    for (const b of boxes) b.checked = all.checked;
    sync();
  });
  for (const b of boxes) b.addEventListener('change', sync);
  return { element: h('div', { class: 'choice select-all' }, all, h('label', { for: id }, h('span', { class: 'title' }, label))), sync };
}

function announce(message) {
  announcer.textContent = '';
  // a short delay makes screen readers announce repeated identical messages too
  setTimeout(() => (announcer.textContent = message), 50);
}

async function api(path, options = {}) {
  const res = await fetch(path, { ...options, headers: { accept: 'application/json', ...(options.body ? { 'content-type': 'application/json' } : {}) } });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(body.error || `Request failed (${res.status})`), { status: res.status });
  return body;
}

const SEVERITY = {
  'sev-critical': { label: 'Critical', icon: '⛔' },
  'sev-high': { label: 'High', icon: '▲' },
  'sev-medium': { label: 'Medium', icon: '◆' },
  'sev-low': { label: 'Low', icon: '●' },
};
const STATUS = {
  running: { label: 'Running', icon: '⟳' },
  completed: { label: 'Completed', icon: '✓' },
  failed: { label: 'Failed', icon: '✗' },
};
const OUTCOME = {
  passed: { label: 'Passed', icon: '✓', cls: 'status-completed' },
  failed: { label: 'Failed', icon: '✗', cls: 'status-failed' },
  flaky: { label: 'Flaky', icon: '◆', cls: 'sev-medium' },
  skipped: { label: 'Skipped', icon: '–', cls: 'outcome-skipped' },
};
const outcomeBadge = (o) => h('span', { class: `badge ${OUTCOME[o]?.cls ?? ''}` }, h('span', { 'aria-hidden': 'true' }, `${OUTCOME[o]?.icon ?? ''} `), OUTCOME[o]?.label ?? o);
const isRegression = (meta) => meta.options.kind === 'regression';
/** A bug's history from the SQLite store, in words. */
const historyText = (b) =>
  [
    `Found by ${b.times_seen} run${b.times_seen === 1 ? '' : 's'}, last on ${formatDate(b.last_seen_at)}`,
    b.last_regression_outcome === 'failed' ? `Still present at the last regression run (${formatDate(b.last_regression_at)})` : null,
    b.last_regression_outcome === 'passed' ? `Fixed: passed at the last regression run (${formatDate(b.last_regression_at)})` : null,
  ]
    .filter(Boolean)
    .join(' · ');
const bugId = (title) => /^\[(fp-[0-9a-f]{8})\]/.exec(title)?.[1];
const bugTitle = (title) => title.replace(/^\[fp-[0-9a-f]{8}\]\s*/, '');
const severityOf = (tags) => tags.map((t) => `${t}`.replace(/^@/, '')).find((t) => SEVERITY[t]);
const regressionResultText = (s) => `${s.passed} of ${s.total} passed${s.failed ? `, ${s.failed} failed` : ''}${s.flaky ? `, ${s.flaky} flaky` : ''}`;
const severityBadge = (s) => h('span', { class: `badge ${s}` }, h('span', { 'aria-hidden': 'true' }, `${SEVERITY[s]?.icon ?? ''} `), SEVERITY[s]?.label ?? s);
const statusBadge = (s) => h('span', { class: `badge status-${s}` }, h('span', { 'aria-hidden': 'true' }, `${STATUS[s]?.icon ?? ''} `), STATUS[s]?.label ?? s);
const formatDate = (iso) => (iso ? new Date(iso).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' }) : '—');
const pathOf = (url) => {
  try {
    return new URL(url).pathname;
  } catch {
    return url;
  }
};
const tableWrap = (label, table) => h('div', { class: 'table-wrap', role: 'region', 'aria-label': label, tabindex: '0' }, table);

/** Swaps the main content, updates the title and current nav link, and moves focus to the new heading (WCAG 2.4.3). */
function render(title, ...content) {
  if (liveEvents) {
    liveEvents.close();
    liveEvents = null;
  }
  document.title = `${title} · Exploratest`;
  setChildren(main, content);
  const route = location.hash.startsWith('#/runs') ? 'runs' : location.hash.startsWith('#/regression') ? 'regression' : 'new';
  for (const a of document.querySelectorAll('[data-route]')) {
    if (a.dataset.route === route) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  }
  const heading = main.querySelector('h1');
  if (heading && moveFocusOnRender) {
    heading.setAttribute('tabindex', '-1');
    heading.focus();
  }
}

// ---------- New run ----------

async function newRunView() {
  render('Start a run', h('h1', {}, 'Start an exploration run'), h('p', {}, 'Loading targets…'));
  let targets;
  try {
    targets = await api('/api/targets');
  } catch (err) {
    return render('Start a run', h('h1', {}, 'Start an exploration run'), h('p', { class: 'notice warning', role: 'alert' }, `Could not load targets: ${err.message}`));
  }
  const usable = targets.filter((t) => !t.error);

  const errorSummary = h('div', { class: 'error-summary', role: 'alert', tabindex: '-1', hidden: true });
  const targetSelect = h(
    'select',
    { id: 'target', name: 'target', 'aria-describedby': 'target-hint' },
    usable.map((t) => h('option', { value: t.id }, t.name)),
  );
  const targetHint = h('p', { class: 'hint', id: 'target-hint' });
  const secretNotice = h('div', { class: 'notice warning', id: 'secret-notice', hidden: true });
  const modeFieldset = h('fieldset', { 'aria-describedby': 'mode-hint' });
  const chartersFieldset = h('fieldset', { 'aria-describedby': 'charters-hint' });
  const deciderSelect = h(
    'select',
    { id: 'decider', name: 'decider', 'aria-describedby': 'decider-hint' },
    h('option', { value: 'auto' }, 'Automatic (AI when an API key is configured)'),
    h('option', { value: 'heuristic' }, 'Heuristic (offline, no AI)'),
    h('option', { value: 'llm' }, 'AI (LLM) only'),
  );
  const seedError = h('p', { class: 'error-message', id: 'seed-error', hidden: true });
  const seedInput = h('input', { id: 'seed', name: 'seed', type: 'number', inputmode: 'numeric', min: '0', step: '1', value: '1', 'aria-describedby': 'seed-hint seed-error' });
  const submit = h('button', { class: 'button', type: 'submit' }, 'Start run');

  async function updateForTarget() {
    const t = usable.find((x) => x.id === targetSelect.value);
    if (!t) return;
    targetHint.textContent = `Tests ${t.baseUrl}. Areas: ${t.areas.join(', ')}.`;
    secretNotice.hidden = !t.needsSecret;
    secretNotice.textContent = t.needsSecret ? `This target needs the ${t.needsSecret} environment variable on the server. Set it in the .env file, then restart the web app.` : '';
    submit.disabled = !!t.needsSecret;
    setChildren(modeFieldset, 
      h('legend', {}, 'Depth'),
      h('p', { class: 'hint', id: 'mode-hint' }, 'How many approaches the planner picks when none are ticked, and how many steps each may take.'),
      ['short', 'medium', 'full'].map((m, i) =>
        h(
          'div',
          { class: 'choice' },
          h('input', { type: 'radio', name: 'mode', id: `mode-${m}`, value: m, checked: i === 0 }),
          h('label', { for: `mode-${m}` }, h('span', { class: 'title' }, m[0].toUpperCase() + m.slice(1)), `Up to ${t.budgets[m].charters} approaches, ${t.budgets[m].steps_per_charter} steps each`),
        ),
      ),
    );
    const legend = () => h('legend', {}, 'Exploratory testing approaches');
    setChildren(chartersFieldset, legend(), h('p', { class: 'hint', id: 'charters-hint' }, 'Loading approaches…'));
    try {
      const charters = await api(`/api/charters?target=${encodeURIComponent(t.id)}`);
      const boxes = charters.map((c) => h('input', { type: 'checkbox', name: 'charter', id: `charter-${c.id}`, value: c.id }));
      const count = h('p', { class: 'hint count', id: 'charters-count', 'aria-live': 'polite' });
      const budget = () => t.budgets[document.querySelector('input[name="mode"]:checked')?.value ?? 'short'];
      const showCount = (n) => {
        count.textContent = n
          ? `${n} of ${boxes.length} ticked. ${n === 1 ? 'It runs' : `All ${n} run`}, up to ${budget().steps_per_charter} steps each.`
          : `None ticked: the planner picks up to ${budget().charters} by priority.`;
      };
      const all = selectAll('charters-all', `Select all ${boxes.length} approaches`, boxes, showCount);
      modeFieldset.onchange = () => all.sync();
      setChildren(
        chartersFieldset,
        legend(),
        h('p', { class: 'hint', id: 'charters-hint' }, 'Tick the approaches to run. Every ticked approach runs, whatever the depth. Leave them all unticked to let the planner choose by priority.'),
        all.element,
        charters.map((c, i) =>
          h(
            'div',
            { class: 'choice' },
            boxes[i],
            h('label', { for: `charter-${c.id}` }, h('span', { class: 'title' }, `${i + 1}. ${c.title}`), `Explore ${c.mission.explore} with ${c.mission.with} to discover ${c.mission.discover}.`),
          ),
        ),
        count,
      );
      all.sync();
    } catch (err) {
      setChildren(chartersFieldset, legend(), h('p', { class: 'hint', id: 'charters-hint' }, `Could not load approaches: ${err.message}`));
    }
  }

  function showErrors(errors) {
    errorSummary.hidden = !errors.length;
    setChildren(errorSummary, 
      h('h2', {}, 'There is a problem'),
      h('ul', {}, errors.map((e) => h('li', {}, e.field ? h('a', { href: `#${e.field}`, onclick: (ev) => (ev.preventDefault(), document.getElementById(e.field)?.focus()) }, e.message) : e.message))),
    );
    if (errors.length) errorSummary.focus();
  }

  async function onSubmit(event) {
    event.preventDefault();
    const seedText = seedInput.value.trim();
    const seed = Number(seedText);
    const errors = [];
    const seedValid = seedText !== '' && Number.isInteger(seed) && seed >= 0;
    seedInput.setAttribute('aria-invalid', String(!seedValid));
    seedError.hidden = seedValid;
    seedError.textContent = seedValid ? '' : 'Enter a whole number of 0 or more';
    if (!seedValid) errors.push({ field: 'seed', message: 'Seed must be a whole number of 0 or more' });
    if (errors.length) {
      seedInput.closest('details').open = true;
      return showErrors(errors);
    }
    const body = {
      kind: 'explore',
      target: targetSelect.value,
      mode: document.querySelector('input[name="mode"]:checked')?.value ?? 'short',
      charters: [...document.querySelectorAll('input[name="charter"]:checked')].map((c) => c.value),
      decider: deciderSelect.value,
      seed,
    };
    if (!body.charters.length) delete body.charters;
    submit.disabled = true;
    submit.textContent = 'Starting…';
    try {
      const run = await api('/api/runs', { method: 'POST', body: JSON.stringify(body) });
      location.hash = `#/runs/${run.id}`;
    } catch (err) {
      submit.disabled = false;
      submit.textContent = 'Start run';
      showErrors([{ message: err.message }]);
    }
  }

  targetSelect.addEventListener('change', updateForTarget);
  render(
    'Start a run',
    h('h1', {}, 'Start an exploration run'),
    h('p', {}, 'Choose a target and depth. The agent explores the site, and deterministic checks decide what counts as a bug.'),
    errorSummary,
    targets.filter((t) => t.error).map((t) => h('p', { class: 'notice warning' }, `Target "${t.id}" has a configuration problem: ${t.error}`)),
    h(
      'form',
      { novalidate: true, onsubmit: onSubmit },
      h('div', { class: 'field' }, h('label', { for: 'target' }, 'Target'), targetHint, targetSelect),
      secretNotice,
      modeFieldset,
      chartersFieldset,
      h(
        'details',
        {},
        h('summary', {}, 'Advanced options'),
        h('div', { class: 'field' }, h('label', { for: 'decider' }, 'Decision maker'), h('p', { class: 'hint', id: 'decider-hint' }, 'Who chooses each next step.'), deciderSelect),
        h('div', { class: 'field' }, h('label', { for: 'seed' }, 'Seed'), h('p', { class: 'hint', id: 'seed-hint' }, 'The same seed repeats the same heuristic run.'), seedError, seedInput),
      ),
      submit,
    ),
  );
  await updateForTarget();
}

// ---------- Regression pack ----------

async function regressionView() {
  const title = 'Regression pack';
  render(title, h('h1', {}, title), h('p', { role: 'status' }, 'Loading the regression pack…'));
  let tests;
  try {
    tests = await api('/api/regression');
  } catch (err) {
    return render(title, h('h1', {}, title), h('p', { class: 'notice warning', role: 'alert' }, `Could not load the regression pack: ${err.message}`));
  }
  const intro = h(
    'p',
    {},
    'Every bug an exploration run finds becomes a pytest regression test here. Each test replays the steps that revealed its bug and fails while the bug is still there, so once a bug is fixed it stays fixed. Demo Shop tests run against its fixed version.',
  );
  if (!tests.length) {
    return render(
      title,
      h('h1', {}, title),
      intro,
      h('p', { class: 'notice' }, 'No bugs have been found yet, so the pack is empty. ', h('a', { href: '#/new' }, 'Start an exploration run'), ': every bug it finds is added here as a regression test.'),
    );
  }

  const errorSummary = h('div', { class: 'error-summary', role: 'alert', tabindex: '-1', hidden: true });
  const showError = (content) => {
    errorSummary.hidden = false;
    setChildren(errorSummary, h('h2', {}, 'There is a problem'), h('ul', {}, h('li', {}, content)));
    errorSummary.focus();
  };
  const boxes = tests.map((t) => h('input', { type: 'checkbox', name: 'test', id: `test-${t.id.replace(/[^\w-]/g, '-')}`, value: t.id, checked: !t.quarantined }));
  const count = h('p', { class: 'hint count', id: 'tests-count', 'aria-live': 'polite' });
  const all = selectAll('tests-all', `Select all ${tests.length} tests`, boxes, (n) => (count.textContent = `${n} of ${tests.length} tests selected.`));
  const submit = h('button', { class: 'button', type: 'submit' }, 'Run selected tests');

  async function onSubmit(event) {
    event.preventDefault();
    const chosen = boxes.filter((b) => b.checked).map((b) => b.value);
    if (!chosen.length) {
      return showError(h('a', { href: '#tests-all', onclick: (ev) => (ev.preventDefault(), document.getElementById('tests-all').focus()) }, 'Select at least one test to run'));
    }
    submit.disabled = true;
    submit.textContent = 'Starting…';
    try {
      const run = await api('/api/runs', { method: 'POST', body: JSON.stringify({ kind: 'regression', tests: chosen }) });
      location.hash = `#/runs/${run.id}`;
    } catch (err) {
      submit.disabled = false;
      submit.textContent = 'Run selected tests';
      showError(err.message);
    }
  }

  const quarantined = tests.filter((t) => t.quarantined).length;
  render(
    title,
    h('h1', {}, title),
    intro,
    errorSummary,
    h(
      'form',
      { novalidate: true, onsubmit: onSubmit },
      h(
        'fieldset',
        { 'aria-describedby': 'tests-hint' },
        h('legend', {}, `Tests (${tests.length})`),
        h('p', { class: 'hint', id: 'tests-hint' }, quarantined ? `Tick the tests to run. ${quarantined} quarantined (unstable) test${quarantined === 1 ? ' is' : 's are'} not ticked by default.` : 'Tick the tests to run.'),
        all.element,
        tests.map((t, i) =>
          h(
            'div',
            { class: 'choice' },
            boxes[i],
            h(
              'label',
              { for: boxes[i].id },
              h('span', { class: 'title' }, bugTitle(t.title), t.quarantined ? ' (quarantined)' : ''),
              h(
                'span',
                { class: 'meta' },
                severityOf(t.tags) ? [severityBadge(severityOf(t.tags)), ' '] : null,
                [bugId(t.title) ? `Bug ${bugId(t.title)}` : t.suite, t.file].filter(Boolean).join(' · '),
              ),
              t.history ? h('span', { class: 'meta history' }, historyText(t.history)) : null,
              t.tags.length ? h('span', { class: 'tags' }, t.tags.filter((tag) => !tag.startsWith('sev-')).map((tag) => h('span', { class: 'tag' }, `@${tag}`))) : null,
            ),
          ),
        ),
        count,
      ),
      submit,
    ),
  );
  all.sync();
}

// ---------- Runs list ----------

async function runsView() {
  render('Runs', h('h1', {}, 'Runs'), h('p', {}, 'Loading runs…'));
  let runs;
  try {
    runs = await api('/api/runs');
  } catch (err) {
    return render('Runs', h('h1', {}, 'Runs'), h('p', { class: 'notice warning', role: 'alert' }, `Could not load runs: ${err.message}`));
  }
  if (!runs.length) {
    return render('Runs', h('h1', {}, 'Runs'), h('p', {}, 'No runs yet. ', h('a', { href: '#/new' }, 'Start your first run'), '.'));
  }
  render(
    'Runs',
    h('h1', {}, 'Runs'),
    tableWrap(
      'Runs table',
      h(
        'table',
        {},
        h('caption', {}, `${runs.length} run${runs.length === 1 ? '' : 's'}, newest first`),
        h('thead', {}, h('tr', {}, ['Run', 'Type', 'Target', 'Depth', 'Status', 'Result', 'Started'].map((c) => h('th', { scope: 'col' }, c)))),
        h(
          'tbody',
          {},
          runs.map((r) =>
            h(
              'tr',
              {},
              h('th', { scope: 'row' }, h('a', { href: `#/runs/${r.id}` }, r.id)),
              h('td', {}, isRegression(r) ? 'Regression pack' : 'Exploration'),
              h('td', {}, r.options.target ?? 'Demo Shop'),
              h('td', {}, r.options.mode ?? '—'),
              h('td', {}, statusBadge(r.status)),
              h('td', {}, !r.summary ? '—' : isRegression(r) ? regressionResultText(r.summary) : `${r.summary.findings} finding${r.summary.findings === 1 ? '' : 's'}`),
              h('td', {}, formatDate(r.startedAt)),
            ),
          ),
        ),
      ),
    ),
  );
}

// ---------- Run detail ----------

const VERDICT = { 'as-expected': 'As expected', unexpected: 'Unexpected', unclear: 'Unclear' };

// One step of the testing loop: the opportunity analysed, the action, and actual compared with expected behaviour.
function stepItem(s) {
  const e = s.evaluation;
  return h(
    'li',
    {},
    h('code', {}, s.code),
    s.opportunity ? h('span', { class: 'meta' }, `Opportunity: ${s.opportunity}`) : null,
    s.action.expected ? h('span', { class: 'meta' }, `Expected: ${s.action.expected}`) : null,
    e ? h('span', { class: `meta verdict-${e.verdict}` }, `Actual (${VERDICT[e.verdict] ?? e.verdict}, judged by ${e.by === 'ai' ? 'AI' : 'rules'}): ${e.actual}`) : null,
  );
}

function findingDetails(runId, f, regressionTest) {
  const file = (p) => `/api/runs/${encodeURIComponent(runId)}/files/${p.split('/').map(encodeURIComponent).join('/')}`;
  return h(
    'details',
    { class: 'finding', id: f.fingerprint },
    h('summary', {}, severityBadge(f.severity), h('span', {}, f.title)),
    h(
      'dl',
      { class: 'summary' },
      h('dt', {}, 'Fingerprint'),
      h('dd', {}, h('code', {}, f.fingerprint)),
      h('dt', {}, 'Found by'),
      h('dd', {}, `${f.oracle} (${f.deterministic ? 'deterministic check' : 'AI judgement, needs review'})`),
      h('dt', {}, 'Charter'),
      h('dd', {}, f.charterId),
      h('dt', {}, 'Page'),
      h('dd', {}, pathOf(f.url)),
      h('dt', {}, 'Seen'),
      h('dd', {}, `${f.occurrences} time${f.occurrences === 1 ? '' : 's'}`),
      regressionTest
        ? [
            h('dt', {}, 'Regression test'),
            h('dd', {}, h('code', {}, regressionTest.file), regressionTest.status === 'created' ? ' (added to the pack by this run)' : ' (already in the pack)', ' · ', h('a', { href: '#/regression' }, 'Open the regression pack')),
          ]
        : null,
    ),
    h('h3', {}, 'What happened'),
    h('pre', {}, f.detail),
    h('h3', {}, `Steps to reproduce (${f.steps.length})`),
    f.steps.length ? h('ol', { class: 'steps' }, f.steps.map(stepItem)) : h('p', {}, 'Found on the first page, before any step.'),
    f.screenshot ? [h('h3', {}, 'Screenshot'), h('a', { href: file(f.screenshot) }, h('img', { src: file(f.screenshot), alt: `Full page screenshot taken when this problem was found: ${f.title}`, loading: 'lazy', width: '1280' }))] : null,
    f.trace ? h('p', {}, h('a', { href: file(f.trace), download: `${f.fingerprint}-trace.zip` }, 'Download the Playwright trace'), ' (open with: uv run playwright show-trace)') : null,
  );
}

async function runView(id) {
  render(`Run ${id}`, h('h1', {}, `Run ${id}`), h('p', {}, 'Loading run…'));
  let data;
  try {
    data = await api(`/api/runs/${encodeURIComponent(id)}`);
  } catch (err) {
    return render('Run not found', h('h1', {}, 'Run not found'), h('p', {}, err.message, ' ', h('a', { href: '#/runs' }, 'Back to all runs'), '.'));
  }
  const { meta, result, regression } = data;
  const log = h('pre', { class: 'log', role: 'log', 'aria-label': 'Run log', tabindex: '0' });
  const findings = result?.findings ?? [];

  if (isRegression(meta)) {
    const failures = (regression?.tests ?? []).filter((r) => r.error);
    render(
      `Run ${id}`,
      h('h1', {}, `Run ${id}`),
      h(
        'dl',
        { class: 'summary' },
        h('dt', {}, 'Type'),
        h('dd', {}, 'Regression pack'),
        h('dt', {}, 'Status'),
        h('dd', { id: 'run-status' }, statusBadge(meta.status)),
        h('dt', {}, 'Tests selected'),
        h('dd', {}, String(meta.options.tests.length)),
        h('dt', {}, 'Started'),
        h('dd', {}, formatDate(meta.startedAt)),
        h('dt', {}, 'Finished'),
        h('dd', {}, formatDate(meta.finishedAt)),
        meta.summary ? [h('dt', {}, 'Result'), h('dd', {}, regressionResultText(meta.summary))] : null,
      ),
      meta.error ? h('p', { class: 'notice warning', role: 'alert' }, `This run failed: ${meta.error}`) : null,
      meta.status === 'running' ? h('p', { class: 'notice' }, 'The tests are running. The log updates live, and results appear here when they finish.') : null,
      regression
        ? [
            h('h2', {}, `Results (${regression.tests.length})`),
            tableWrap(
              'Regression results table',
              h(
                'table',
                {},
                h('caption', {}, 'Result of each selected test'),
                h('thead', {}, h('tr', {}, ['Test', 'Result', 'Duration'].map((c) => h('th', { scope: 'col' }, c)))),
                h(
                  'tbody',
                  {},
                  regression.tests.map((r) =>
                    h('tr', {}, h('th', { scope: 'row' }, r.title, h('span', { class: 'meta' }, r.id)), h('td', {}, outcomeBadge(r.outcome)), h('td', {}, `${(r.durationMs / 1000).toFixed(1)} s`)),
                  ),
                ),
              ),
            ),
            failures.length
              ? [h('h2', {}, 'Failures'), failures.map((r) => h('details', { class: 'finding' }, h('summary', {}, outcomeBadge(r.outcome), h('span', {}, r.title)), h('pre', {}, r.error)))]
              : null,
          ]
        : null,
      h('h2', {}, 'Log'),
      log,
    );
  } else render(
    `Run ${id}`,
    h('h1', {}, `Run ${id}`),
    h(
      'dl',
      { class: 'summary' },
      h('dt', {}, 'Status'),
      h('dd', { id: 'run-status' }, statusBadge(meta.status)),
      h('dt', {}, 'Target'),
      h('dd', {}, meta.options.target),
      h('dt', {}, 'Depth'),
      h('dd', {}, meta.options.mode),
      h('dt', {}, 'Decision maker'),
      h('dd', {}, result?.decider ?? meta.options.decider),
      h('dt', {}, 'Started'),
      h('dd', {}, formatDate(meta.startedAt)),
      h('dt', {}, 'Finished'),
      h('dd', {}, formatDate(meta.finishedAt)),
      meta.summary
        ? [
            h('dt', {}, 'Charters'),
            h('dd', {}, String(meta.summary.charters)),
            h('dt', {}, 'Findings'),
            h('dd', {}, String(meta.summary.findings)),
            h('dt', {}, 'Regression tests added'),
            h('dd', { id: 'tests-added' }, String(meta.summary.testsGenerated ?? 0)),
          ]
        : null,
    ),
    meta.error ? h('p', { class: 'notice warning', role: 'alert' }, `This run failed: ${meta.error}`) : null,
    meta.status === 'running'
      ? h('p', { class: 'notice' }, 'This run is in progress. The log updates live, and findings appear here when it finishes. New findings are announced as they are found.')
      : null,
    h('h2', {}, `Findings (${findings.length})`),
    meta.status === 'running'
      ? h('p', {}, 'Findings will be listed when the run finishes.')
      : findings.length
        ? [
            tableWrap(
              'Findings table',
              h(
                'table',
                {},
                h('caption', {}, 'Problems found, most severe first. Select a problem to see its evidence.'),
                h('thead', {}, h('tr', {}, ['Severity', 'Problem', 'Found by', 'Page'].map((c) => h('th', { scope: 'col' }, c)))),
                h(
                  'tbody',
                  {},
                  findings.map((f) =>
                    h(
                      'tr',
                      {},
                      h('td', {}, severityBadge(f.severity)),
                      h('th', { scope: 'row' }, h('a', { href: `#/runs/${id}/finding/${f.fingerprint}` }, f.title)),
                      h('td', {}, f.oracle),
                      h('td', {}, pathOf(f.url)),
                    ),
                  ),
                ),
              ),
            ),
            h('h2', {}, 'Evidence'),
            findings.map((f) => findingDetails(id, f, result?.regressionTests?.find((r) => r.fingerprint === f.fingerprint))),
          ]
        : h('p', {}, 'No problems were found in this run.'),
    result
      ? [
          h('h2', {}, 'Sessions'),
          tableWrap(
            'Sessions table',
            h(
              'table',
              {},
              h('caption', {}, 'One exploratory session per charter'),
              h('thead', {}, h('tr', {}, ['Charter', 'Status', 'Why it stopped', 'Steps', 'Duration', 'Session log'].map((c) => h('th', { scope: 'col' }, c)))),
              h(
                'tbody',
                {},
                result.sessions.map((s) =>
                  h(
                    'tr',
                    {},
                    h('th', { scope: 'row' }, s.charterId),
                    h('td', {}, s.status),
                    h('td', {}, s.stopReason || s.error || ''),
                    h('td', {}, String(s.steps.length)),
                    h('td', {}, `${Math.round(s.durationMs / 1000)} s`),
                    h('td', {}, s.log ? h('a', { href: `/api/runs/${encodeURIComponent(id)}/files/${s.log.split('/').map(encodeURIComponent).join('/')}`, download: `${s.charterId}-session.log` }, h('span', { class: 'visually-hidden' }, `${s.charterId} `), 'Download') : '—'),
                  ),
                ),
              ),
            ),
          ),
        ]
      : null,
    h('h2', {}, 'Log'),
    log,
  );

  liveEvents = new EventSource(`/api/runs/${encodeURIComponent(id)}/events`);
  const events = liveEvents;
  events.onmessage = (e) => {
    const line = JSON.parse(e.data);
    log.append(line + '\n');
    log.scrollTop = log.scrollHeight;
    if (meta.status === 'running' && line.includes('🐞')) announce(`New finding: ${line.replace('🐞', '').trim()}`);
  };
  events.addEventListener('end', () => {
    events.close();
    if (meta.status === 'running') {
      announce('The run has finished. Showing results.');
      runView(id);
    }
  });
}

// ---------- Router ----------

function route() {
  const hash = location.hash || '#/new';
  const findingMatch = /^#\/runs\/([^/]+)\/finding\/([\w-]+)$/.exec(hash);
  const runMatch = /^#\/runs\/([^/]+)$/.exec(hash);
  if (findingMatch) {
    // Open and focus a finding's evidence without leaving the run page.
    const el = document.getElementById(findingMatch[2]);
    if (el) {
      el.open = true;
      el.querySelector('summary').focus();
      el.scrollIntoView({ block: 'start' });
      return;
    }
    return runView(findingMatch[1]).then(() => route());
  }
  if (runMatch) return runView(decodeURIComponent(runMatch[1]));
  if (hash === '#/runs') return runsView();
  if (hash === '#/regression') return regressionView();
  return newRunView();
}

window.addEventListener('hashchange', () => {
  // In-page anchors such as the skip link (#main) are not routes.
  if (!location.hash.startsWith('#/')) return;
  moveFocusOnRender = true;
  route();
});
route();
