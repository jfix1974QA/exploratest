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
  const sync = linkSelectAll([{ master: all, boxes }], () => onCount?.(boxes.filter((b) => b.checked).length));
  return { element: h('div', { class: 'choice select-all' }, all, h('label', { for: id }, h('span', { class: 'title' }, label))), sync };
}

/**
 * Links "select all" checkboxes to their boxes. Groups may overlap (one for everything, one per section):
 * after any change every master is brought up to date. Returns the update function.
 */
function linkSelectAll(groups, onChange) {
  const update = () => {
    for (const { master, boxes } of groups) {
      const ticked = boxes.filter((b) => b.checked).length;
      master.checked = ticked > 0 && ticked === boxes.length;
      master.indeterminate = ticked > 0 && ticked < boxes.length;
    }
    onChange?.();
  };
  for (const { master, boxes } of groups) {
    master.addEventListener('change', () => {
      for (const b of boxes) b.checked = master.checked;
      update();
    });
  }
  for (const b of new Set(groups.flatMap((g) => g.boxes))) b.addEventListener('change', update);
  return update;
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
  'not-automated': { label: 'Not automated yet', icon: '○', cls: 'outcome-skipped' },
};
const outcomeBadge = (o) => h('span', { class: `badge ${OUTCOME[o]?.cls ?? ''}` }, h('span', { 'aria-hidden': 'true' }, `${OUTCOME[o]?.icon ?? ''} `), OUTCOME[o]?.label ?? o);
const isRegression = (meta) => meta.options.kind === 'regression';
const regressionResultText = (s) => {
  const ran = s.total - (s.notAutomated ?? 0);
  return [`${s.passed} of ${ran} passed`, s.failed ? `${s.failed} failed` : '', s.flaky ? `${s.flaky} flaky` : '', s.notAutomated ? `${s.notAutomated} not automated yet` : ''].filter(Boolean).join(', ');
};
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
  let sections;
  try {
    sections = await api('/api/regression');
  } catch (err) {
    return render(title, h('h1', {}, title), h('p', { class: 'notice warning', role: 'alert' }, `Could not load the regression pack: ${err.message}`));
  }
  const scenarios = sections.flatMap((s) => s.scenarios);
  const automatedCount = scenarios.filter((t) => t.automated).length;
  if (!scenarios.length) return render(title, h('h1', {}, title), h('p', {}, 'The pack has no tests yet.'));

  const errorSummary = h('div', { class: 'error-summary', role: 'alert', tabindex: '-1', hidden: true });
  const showError = (content) => {
    errorSummary.hidden = false;
    setChildren(errorSummary, h('h2', {}, 'There is a problem'), h('ul', {}, h('li', {}, content)));
    errorSummary.focus();
  };

  // one checkbox per scenario; automated ones start ticked
  const boxOf = new Map(scenarios.map((t) => [t.id, h('input', { type: 'checkbox', name: 'test', id: `test-${t.id}`, value: t.id, checked: t.automated && !t.quarantined })]));
  const allBoxes = [...boxOf.values()];
  const everything = h('input', { type: 'checkbox', id: 'tests-all' });
  const count = h('p', { class: 'hint count', id: 'tests-count', 'aria-live': 'polite' });
  const sectionParts = sections.map((s) => {
    const boxes = s.scenarios.map((t) => boxOf.get(t.id));
    const master = h('input', { type: 'checkbox', id: `section-all-${s.id}` });
    const status = h('p', { class: 'hint section-count', id: `section-count-${s.id}` });
    const details = h(
      'details',
      { class: 'section-tests' },
      h('summary', {}, `Show the ${s.scenarios.length} tests in ${s.id}`),
      h(
        'ul',
        { class: 'scenario-list' },
        s.scenarios.map((t) =>
          h(
            'li',
            { class: 'choice' },
            boxOf.get(t.id),
            h(
              'label',
              { for: `test-${t.id}` },
              h('span', { class: 'title' }, `${t.number}. ${t.title}`),
              h(
                'span',
                { class: 'meta' },
                t.id,
                ' · ',
                t.automated ? h('span', { class: 'auto yes' }, h('span', { 'aria-hidden': 'true' }, '✓ '), 'Automated') : h('span', { class: 'auto no' }, h('span', { 'aria-hidden': 'true' }, '○ '), 'Not automated yet'),
                t.smoke ? ' · @smoke' : '',
                t.quarantined ? ' · quarantined' : '',
              ),
              t.expected ? h('span', { class: 'meta' }, `Expected result: ${t.expected}`) : null,
            ),
          ),
        ),
      ),
    );
    const automated = s.scenarios.filter((t) => t.automated).length;
    const element = h(
      'fieldset',
      { class: 'reg-section', 'aria-describedby': `section-count-${s.id}` },
      h('legend', {}, `${s.number}. ${s.id} – ${s.title}`, s.critical ? h('span', { class: 'badge sev-high critical' }, 'Critical') : null),
      s.note ? h('p', { class: 'hint' }, s.note) : null,
      h('div', { class: 'choice select-all' }, master, h('label', { for: master.id }, h('span', { class: 'title' }, `Select all ${s.scenarios.length} tests in section ${s.number}`))),
      status,
      details,
    );
    return { section: s, boxes, master, status, automated, details, element };
  });

  const update = linkSelectAll([{ master: everything, boxes: allBoxes }, ...sectionParts.map((p) => ({ master: p.master, boxes: p.boxes }))], () => {
    const ticked = allBoxes.filter((b) => b.checked);
    const tickedAutomated = ticked.filter((b) => scenarios.find((t) => t.id === b.value)?.automated).length;
    count.textContent = `${ticked.length} of ${scenarios.length} tests selected (${tickedAutomated} automated).`;
    for (const p of sectionParts) p.status.textContent = `${p.boxes.filter((b) => b.checked).length} of ${p.boxes.length} selected · ${p.automated} automated`;
  });

  const selectAutomated = h(
    'button',
    {
      type: 'button',
      class: 'button secondary',
      onclick: () => {
        for (const t of scenarios) boxOf.get(t.id).checked = t.automated && !t.quarantined;
        update();
        announce(`${automatedCount} automated tests selected.`);
      },
    },
    'Select automated tests only',
  );
  const toggleSections = h('button', { type: 'button', class: 'button secondary', 'aria-expanded': 'false' }, 'Show all tests');
  toggleSections.addEventListener('click', () => {
    const open = toggleSections.getAttribute('aria-expanded') !== 'true';
    for (const p of sectionParts) p.details.open = open;
    toggleSections.setAttribute('aria-expanded', String(open));
    toggleSections.textContent = open ? 'Hide all tests' : 'Show all tests';
  });
  const submitButton = () => h('button', { class: 'button', type: 'submit' }, 'Run selected tests');
  const submits = [submitButton(), submitButton()];

  async function onSubmit(event) {
    event.preventDefault();
    const chosen = allBoxes.filter((b) => b.checked).map((b) => b.value);
    if (!chosen.length) {
      return showError(h('a', { href: '#tests-all', onclick: (ev) => (ev.preventDefault(), everything.focus()) }, 'Select at least one test to run'));
    }
    for (const b of submits) (b.disabled = true), (b.textContent = 'Starting…');
    try {
      const run = await api('/api/runs', { method: 'POST', body: JSON.stringify({ kind: 'regression', tests: chosen }) });
      location.hash = `#/runs/${run.id}`;
    } catch (err) {
      for (const b of submits) (b.disabled = false), (b.textContent = 'Run selected tests');
      showError(err.message);
    }
  }

  render(
    title,
    h('h1', {}, title),
    h(
      'p',
      {},
      `${scenarios.length} test scenarios in ${sections.length} sections. ${automatedCount} are automated and run against the local Demo Shop; the others are listed for coverage and are reported as “Not automated yet”, with the reason, if you run them.`,
    ),
    errorSummary,
    h(
      'form',
      { novalidate: true, onsubmit: onSubmit, 'aria-label': 'Choose regression tests' },
      h('div', { class: 'choice select-all select-everything' }, everything, h('label', { for: 'tests-all' }, h('span', { class: 'title' }, `Select all ${scenarios.length} tests in all ${sections.length} sections`))),
      count,
      h('div', { class: 'actions' }, submits[0], selectAutomated, toggleSections),
      sectionParts.map((p) => p.element),
      h('div', { class: 'actions' }, submits[1]),
    ),
  );
  update();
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

function findingDetails(runId, f) {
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
    ),
    h('h3', {}, 'What happened'),
    h('pre', {}, f.detail),
    h('h3', {}, `Steps to reproduce (${f.steps.length})`),
    f.steps.length ? h('ol', { class: 'steps' }, f.steps.map((s) => h('li', {}, h('code', {}, s.code)))) : h('p', {}, 'Found on the first page, before any step.'),
    f.screenshot ? [h('h3', {}, 'Screenshot'), h('a', { href: file(f.screenshot) }, h('img', { src: file(f.screenshot), alt: `Full page screenshot taken when this problem was found: ${f.title}`, loading: 'lazy', width: '1280' }))] : null,
    f.trace ? h('p', {}, h('a', { href: file(f.trace), download: `${f.fingerprint}-trace.zip` }, 'Download the Playwright trace'), ' (open with npx playwright show-trace)') : null,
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
                h('thead', {}, h('tr', {}, ['Section', 'Test', 'Result', 'Duration', 'Notes'].map((c) => h('th', { scope: 'col' }, c)))),
                h(
                  'tbody',
                  {},
                  regression.tests.map((r) =>
                    h(
                      'tr',
                      {},
                      h('td', {}, r.section ?? ''),
                      h('th', { scope: 'row' }, r.title, h('span', { class: 'meta' }, r.id)),
                      h('td', {}, outcomeBadge(r.outcome)),
                      h('td', {}, r.outcome === 'not-automated' ? '—' : `${(r.durationMs / 1000).toFixed(1)} s`),
                      h('td', {}, r.error ? h('a', { href: `#/runs/${id}/finding/fail-${r.id}` }, 'See why it failed') : (r.reason ?? '')),
                    ),
                  ),
                ),
              ),
            ),
            failures.length
              ? [h('h2', {}, 'Failures'), failures.map((r) => h('details', { class: 'finding', id: `fail-${r.id}` }, h('summary', {}, outcomeBadge(r.outcome), h('span', {}, `${r.id} ${r.title}`)), h('pre', {}, r.error)))]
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
      meta.summary ? [h('dt', {}, 'Charters'), h('dd', {}, String(meta.summary.charters)), h('dt', {}, 'Findings'), h('dd', {}, String(meta.summary.findings))] : null,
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
            findings.map((f) => findingDetails(id, f)),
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
              h('thead', {}, h('tr', {}, ['Charter', 'Status', 'Steps', 'Duration'].map((c) => h('th', { scope: 'col' }, c)))),
              h(
                'tbody',
                {},
                result.sessions.map((s) =>
                  h('tr', {}, h('th', { scope: 'row' }, s.charterId), h('td', {}, s.status + (s.error ? `: ${s.error}` : '')), h('td', {}, String(s.steps.length)), h('td', {}, `${Math.round(s.durationMs / 1000)} s`)),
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
