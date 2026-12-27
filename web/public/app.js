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

// Counts page changes. A page that is still loading when the user moves on must never draw over the new page.
let navigation = 0;
const STALE = new Promise(() => {}); // never settles: the old page's code stops where it awaited

async function api(path, options = {}) {
  const startedOn = navigation;
  const res = await fetch(path, { ...options, headers: { accept: 'application/json', ...(options.body ? { 'content-type': 'application/json' } : {}) } });
  const body = await res.json().catch(() => ({}));
  if (startedOn !== navigation) return STALE;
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
/** The target(s) a run tested, such as "Shopify QA store · shopify-store" or "Demo Shop (local) · demo-shop". */
const targetText = (meta) => (meta.targetLabels ?? [meta.options?.target ?? 'Unknown target']).join(', ');
const bugTitle = (title) => title.replace(/^\[fp-[0-9a-f]{8}\]\s*/, '');
/** A test case around a bug, rather than the bug's own test. */
const isAround = (t) => !!t.aroundOf || t.id.includes('_around_');
const kindText = (t) => (isAround(t) ? 'Test case around the bug' : 'Bug');
const kindBadge = (t) => h('span', { class: `kind ${isAround(t) ? 'kind-around' : 'kind-bug'}` }, kindText(t));
/** What a test case around a bug does differently, such as "Refresh, then go back, after the steps"; for a bug, its title. */
const caseTitle = (t) => (isAround(t) ? bugTitle(t.title).replace(/^.* — around: /s, '') : bugTitle(t.title));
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
  const route = location.hash.startsWith('#/runs') ? 'runs' : location.hash.startsWith('#/regression') ? 'regression' : location.hash.startsWith('#/schedules') ? 'schedules' : location.hash.startsWith('#/reports') ? 'reports' : 'new';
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

// The five groups of exploratory testing approaches, in the order they are shown (CATEGORIES in config.py).
const CATEGORY_ORDER = ['functional', 'boundary', 'navigation', 'resilience', 'security'];
/** The five approach categories, as the New run page names them (config.CATEGORIES). */
const CATEGORY_NAMES = {
  functional: 'Functional exploration',
  boundary: 'Boundary and negative testing',
  navigation: 'Navigation and usability',
  resilience: 'Resilience and integration',
  security: 'Security and data integrity',
  other: 'Other tests',
};
const byCategory = (charters) => [...charters].sort((a, b) => CATEGORY_ORDER.indexOf(a.category) - CATEGORY_ORDER.indexOf(b.category) || a.number - b.number);

/** The approaches as one fieldset per category, numbered from 1 in the order shown. item(charter, index) draws one approach. */
function categoryGroups(charters, item) {
  return CATEGORY_ORDER.filter((cat) => charters.some((c) => c.category === cat)).map((cat) => {
    const members = charters.map((c, i) => [c, i]).filter(([c]) => c.category === cat);
    return h('fieldset', { class: 'category' }, h('legend', {}, members[0][0].categoryName), members.map(([c, i]) => item(c, i)));
  });
}

/** Targets in the order New run and Regression pack list them: ParaBank first, then the rest as they come. */
const bankFirst = (list, id) => [...list].sort((a, b) => (id(b) === 'parabank') - (id(a) === 'parabank'));

/** Why a target cannot run. It stays in every list, so it never looks as if it was removed. */
const targetProblem = (t) => `Its settings could not be loaded. If Exploratest was just updated, close its window and start it again. Details: ${t.error}`;

// ---------- New run ----------

async function newRunView() {
  render('Start a run', h('h1', {}, 'Start an exploration run'), h('p', {}, 'Loading targets…'));
  let targets;
  try {
    targets = await api('/api/targets');
  } catch (err) {
    return render('Start a run', h('h1', {}, 'Start an exploration run'), h('p', { class: 'notice warning', role: 'alert' }, `Could not load targets: ${err.message}`));
  }
  const listed = bankFirst(targets, (t) => t.id);
  const usable = listed.filter((t) => !t.error);
  const first = usable.find((t) => !t.needsSecret) ?? usable[0]; // selected at the start: the first that can run

  const errorSummary = h('div', { class: 'error-summary', role: 'alert', tabindex: '-1', hidden: true });
  // the target as one option per site, like Depth: the Demo Shop, ParaBank or the Shopify store
  const targetRadios = listed.map((t) => h('input', { type: 'radio', name: 'target', id: `target-${t.id}`, value: t.id, checked: t === first, disabled: !!t.error }));
  const targetFieldset = h(
    'fieldset',
    { 'aria-describedby': 'target-hint' },
    h('legend', {}, 'Target'),
    h('p', { class: 'hint', id: 'target-hint' }, 'The site to explore.'),
    listed.map((t, i) =>
      h(
        'div',
        { class: 'choice' },
        targetRadios[i],
        h('label', { for: `target-${t.id}` }, h('span', { class: 'title' }, `${t.name} · ${t.id}`), t.error ? targetProblem(t) : `Tests ${t.baseUrl}. Areas: ${t.areas.join(', ')}.`),
      ),
    ),
  );
  const targetSelect = { get value() { return targetRadios.find((r) => r.checked)?.value ?? ''; } };
  const secretNotice = h('div', { class: 'notice warning', id: 'secret-notice', hidden: true });
  const aiNotice = h('p', { class: 'notice', id: 'ai-notice', hidden: true });
  const modeFieldset = h('fieldset', { 'aria-describedby': 'mode-hint' });
  const chartersFieldset = h('fieldset', { 'aria-describedby': 'charters-hint' });
  const packNotes = h('div', { id: 'pack-notes' });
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
  let tickedCharters = () => []; // the approaches ticked, set when a target's list has loaded

  async function updateForTarget() {
    const t = usable.find((x) => x.id === targetSelect.value);
    if (!t) return;
    secretNotice.hidden = !t.needsSecret;
    secretNotice.textContent = t.needsSecret ? secretMessage(t.needsSecret) : '';
    submit.disabled = !!t.needsSecret;
    aiNotice.hidden = !t.ai;
    aiNotice.textContent = t.ai ? aiMessage(t.ai) : '';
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
    const legend = (text = 'Exploratory testing approaches') => h('legend', {}, text);
    tickedCharters = () => [];
    setChildren(chartersFieldset, legend(), h('p', { class: 'hint', id: 'charters-hint' }, 'Loading approaches…'));
    setChildren(packNotes);
    try {
      const query = `?target=${encodeURIComponent(t.id)}`;
      const [list, pack] = await Promise.all([api(`/api/charters${query}`), api(`/api/test-pack${query}`)]);
      const charters = byCategory(list);
      if (targetSelect.value !== t.id) return; // another target was chosen while this one's list was loading
      const written = pack.sections.length ? packTests(pack) : null; // a written pack's tests stand in for the plain list
      const boxes = written?.boxes ?? charters.map((c) => h('input', { type: 'checkbox', name: 'charter', id: `charter-${c.id}`, value: c.id }));
      tickedCharters = written?.ticked ?? (() => boxes.filter((b) => b.checked).map((b) => b.value));
      const count = h('p', { class: 'hint count', id: 'charters-count', 'aria-live': 'polite' });
      const budget = () => t.budgets[document.querySelector('input[name="mode"]:checked')?.value ?? 'short'];
      const showCount = (n) => {
        const approaches = tickedCharters().length;
        count.textContent = n && written
          ? `${n} of ${boxes.length} ticked. They use ${approaches} of the agent's approaches, up to ${budget().steps_per_charter} steps each.`
          : n
          ? `${n} of ${boxes.length} ticked. ${n === 1 ? 'It runs' : `All ${n} run`}, up to ${budget().steps_per_charter} steps each.`
          : `None ticked: the planner picks up to ${budget().charters} by priority.`;
      };
      const all = selectAll('charters-all', written ? `Select all ${boxes.length} tests` : `Select all ${boxes.length} approaches`, boxes, showCount);
      modeFieldset.onchange = () => all.sync();
      if (written) {
        setChildren(
          chartersFieldset,
          legend('Exploratory tests'),
          h('p', { class: 'hint', id: 'charters-hint' }, 'Tick the tests to run. Every approach they use runs, whatever the depth. Leave them all unticked to let the AI plan the run, or to go by priority when no AI is used.'),
          all.element,
          written.groups,
          count,
        );
        setChildren(packNotes, written.notes);
        return all.sync();
      }
      setChildren(
        chartersFieldset,
        legend(),
        h('p', { class: 'hint', id: 'charters-hint' }, 'Tick the approaches to run. Every ticked approach runs, whatever the depth. Leave them all unticked to let the AI plan the run, or to go by priority when no AI is used.'),
        all.element,
        categoryGroups(charters, (c, i) =>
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
      if (targetSelect.value !== t.id) return;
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
      charters: tickedCharters(),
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

  targetFieldset.addEventListener('change', updateForTarget);
  render(
    'Start a run',
    h('h1', {}, 'Start an exploration run'),
    h('p', {}, 'Choose a target and depth. The agent explores the site, and deterministic checks decide what counts as a bug. To run explorations automatically, ', h('a', { href: '#/schedules/new' }, 'add a schedule'), '.'),
    errorSummary,
    h(
      'form',
      { novalidate: true, onsubmit: onSubmit },
      targetFieldset,
      secretNotice,
      aiNotice,
      modeFieldset,
      chartersFieldset,
      packNotes,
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

/** What a target needs in .env before it can run. */
const secretMessage = (names) => {
  const several = names.includes(' and ');
  return `This target needs the ${names} environment variable${several ? 's' : ''} on the server. Set ${several ? 'them' : 'it'} in the .env file, then restart the web app.`;
};

/** Which AI reasons for a target that has its own, and what it needs when it is off. */
const aiMessage = (ai) =>
  ai.ready
    ? `${ai.name} (${ai.model}) plans each step, states a hypothesis and compares the result with the test pack. Each run is charged to your ${ai.name} API account.`
    : `${ai.name} is off, so built-in rules choose the steps. To turn it on, set ${ai.key} in the .env file, then restart the web app.`;

/** A bordered grid of text. rows: arrays of cells; the first cell of each is its heading. */
const grid = (label, caption, columns, rows) =>
  tableWrap(
    label,
    h(
      'table',
      { class: 'grid' },
      h('caption', {}, caption),
      h('thead', {}, h('tr', {}, columns.map((c) => h('th', { scope: 'col' }, c)))),
      h('tbody', {}, rows.map(([first, ...rest]) => h('tr', {}, h('th', { scope: 'row' }, first), rest.map((c) => (c instanceof Node && c.tagName === 'TD' ? c : h('td', {}, c)))))),
    ),
  );

/**
 * A target's exploratory test pack as New run's list, laid out like the approaches: in each testing category, the tests the
 * agent can run, numbered, with a line on what should happen. The steps, and the tests done by hand, open below them.
 */
function packTests(pack) {
  const tests = pack.sections.flatMap((s) => s.tests);
  const inCategory = (cat) => tests.filter((t) => t.type === CATEGORY_NAMES[cat].split(' ')[0]);
  const runnable = CATEGORY_ORDER.flatMap((cat) => inCategory(cat).filter((t) => t.charters.length));
  const boxOf = new Map(runnable.map((t) => [t.id, h('input', { type: 'checkbox', name: 'pack-test', id: `pack-test-${t.id}`, value: t.id })]));
  const groups = CATEGORY_ORDER.map((cat) => {
    const name = CATEGORY_NAMES[cat];
    const members = inCategory(cat);
    const byHand = members.filter((t) => !t.charters.length).length;
    return h(
      'fieldset',
      { class: 'category' },
      h('legend', {}, name),
      runnable
        .map((t, i) => [t, i + 1])
        .filter(([t]) => members.includes(t))
        .map(([t, number]) => h('div', { class: 'choice' }, boxOf.get(t.id), h('label', { for: `pack-test-${t.id}` }, h('span', { class: 'title' }, `${number}. ${t.test}`), t.expected))),
      h(
        'details',
        {},
        h('summary', {}, `Steps, and ${byHand} test${byHand === 1 ? '' : 's'} to do by hand`),
        grid(
          `${name}: steps and expected results`,
          `${name}: all ${members.length} tests`,
          ['ID', 'Test case', 'Steps', 'Expected result', 'Priority', 'Run by'],
          members.map((t) => [t.id, t.test, h('td', { class: 'steps-cell' }, h('ol', {}, t.steps.map((step) => h('li', {}, step)))), h('td', { class: 'steps-cell' }, t.expected), t.priority, t.runBy]),
        ),
      ),
    );
  });
  const notes = [
    h(
      'details',
      { id: 'pack-charters' },
      h('summary', {}, 'Objectives, risk areas and charters'),
      pack.sections.map((s) => [
        h('h3', {}, `${s.number}. ${s.title}`),
        h('p', {}, h('strong', {}, 'Objective: '), s.objective),
        h('p', {}, h('strong', {}, 'Risk areas: '), `${s.risks.join('; ')}.`),
        s.missions.map((m) => h('p', {}, h('strong', {}, `Charter: ${m.title}${m.priority ? ` (${m.priority} priority)` : ''}: `), m.mission)),
      ]),
    ),
    h(
      'details',
      { id: 'pack-reference' },
      h('summary', {}, 'Execution template, defect classification and exit criteria'),
      pack.reference.map((r) => [h('h3', {}, r.title), r.rows.length ? grid(`${r.title} table`, r.title, r.columns, r.rows) : h('ul', {}, r.items.map((i) => h('li', {}, i)))]),
    ),
  ];
  const ticked = () => [...new Set(runnable.filter((t) => boxOf.get(t.id).checked).flatMap((t) => t.charters))];
  return { groups, notes, boxes: [...boxOf.values()], ticked };
}

// ---------- Regression pack ----------

/** The pack's versions: what each added or retired, with its archive to download. */
const packVersions = (pack) =>
  pack.versions.length
    ? [
        h('h2', {}, 'Pack versions'),
        h(
          'p',
          {},
          `A new version is created when defects are added, and when defects are retired because they and their tests have passed every run for a week (at least ${pack.passesToRetire} runs over ${pack.daysToRetire} days). The version before each change is archived, so its tests can be brought back.`,
        ),
        tableWrap(
          'Pack versions table',
          h(
            'table',
            {},
            h('caption', {}, `Versions of the ${pack.targetLabel} regression pack, newest first`),
            h('thead', {}, h('tr', {}, ['Version', 'Created', 'Change', 'Contents', 'Archive'].map((c) => h('th', { scope: 'col' }, c)))),
            h(
              'tbody',
              {},
              [...pack.versions].reverse().map((v) =>
                h(
                  'tr',
                  {},
                  h('th', { scope: 'row' }, v.version),
                  h('td', {}, formatDate(v.createdAt)),
                  h(
                    'td',
                    {},
                    v.summary,
                    [['Added', v.added], ['Retired', v.retired]].map(([word, defects]) => (defects ?? []).map((d) => h('span', { class: 'meta' }, `${word}: ${d.title} (${d.fingerprint})`))),
                  ),
                  h('td', {}, `${v.defects} defect${v.defects === 1 ? '' : 's'}, ${v.tests} test${v.tests === 1 ? '' : 's'}`),
                  h('td', {}, v.archive ? h('a', { href: `/api/regression/archive/${v.target}/${v.archive.split('/').pop()}`, download: '' }, `Download version ${v.version}`) : 'Current version'),
                ),
              ),
            ),
          ),
        ),
      ]
    : null;

/** Tests that earlier runs used and the pack no longer has: tick defects to add them back by hand. */
function archivedTests(archived, { target }) {
  const heading = h('h2', {}, 'Add tests from earlier runs');
  if (!archived.length) return [heading, h('p', { id: 'archived-none' }, 'Nothing to add: every test from earlier versions of the pack is in it now. Tests that are retired from the pack will be listed here.')];
  const boxes = archived.map((a) => h('input', { type: 'checkbox', name: 'archived', id: `archived-${a.id.replace(/[^\w-]/g, '-')}`, value: a.id }));
  const count = h('p', { class: 'hint count', 'aria-live': 'polite' });
  const all = selectAll('archived-all', `Select all ${archived.length} defect${archived.length === 1 ? '' : 's'}`, boxes, (n) => (count.textContent = `${n} of ${archived.length} selected.`));
  const error = h('p', { class: 'error-message', role: 'alert' });
  const submit = h('button', { class: 'button', type: 'submit' }, 'Add selected tests to the pack');
  async function onSubmit(event) {
    event.preventDefault();
    const defects = boxes.filter((b) => b.checked).map((b) => b.value);
    if (!defects.length) {
      error.textContent = 'Tick at least one defect to add its tests.';
      return boxes[0].focus();
    }
    submit.disabled = true;
    try {
      const v = await api('/api/regression/restore', { method: 'POST', body: JSON.stringify({ target, defects }) });
      moveFocusOnRender = true;
      await regressionView(`${v.summary}. The pack is now version ${v.version}.`);
    } catch (err) {
      submit.disabled = false;
      error.textContent = err.message;
    }
  }
  all.sync();
  return [
    heading,
    h(
      'form',
      { novalidate: true, onsubmit: onSubmit },
      h(
        'fieldset',
        { 'aria-describedby': 'archived-hint' },
        h('legend', {}, `Tests no longer in the pack (${archived.length} defect${archived.length === 1 ? '' : 's'})`),
        h('p', { class: 'hint', id: 'archived-hint' }, `Tick the defects to add back. Each comes with its own test and the tests around it, and the pack gets a new version. Its week of passing runs starts again.`),
        all.element,
        archived.map((a, i) =>
          h(
            'div',
            { class: 'choice' },
            boxes[i],
            h(
              'label',
              { for: boxes[i].id },
              h('span', { class: 'title' }, a.defect.title),
              h(
                'span',
                { class: 'meta' },
                a.severity ? [severityBadge(a.severity), ' '] : null,
                [`Bug ${a.defect.fingerprint}`, `${a.tests} test${a.tests === 1 ? '' : 's'} from version ${a.version}`, a.retiredIn ? `Retired in version ${a.retiredIn}` : null].filter(Boolean).join(' · '),
              ),
              a.lastRunAt ? h('span', { class: 'meta' }, `Last run ${formatDate(a.lastRunAt)}: ${a.lastOutcome}`) : null,
            ),
          ),
        ),
        count,
      ),
      error,
      submit,
    ),
  ];
}

let chosenPack = null; // the target whose pack is shown, kept while the app is open

/** One regression pack for each target: choose a target to see and run its pack. */
async function regressionView(message) {
  const title = 'Regression pack';
  render(title, h('h1', {}, title), h('p', { role: 'status' }, 'Loading the regression pack…'));
  let allTests, packs, allArchived;
  try {
    [allTests, packs, allArchived] = await Promise.all([api('/api/regression'), api('/api/regression/packs'), api('/api/regression/archived')]);
  } catch (err) {
    return render(title, h('h1', {}, title), h('p', { class: 'notice warning', role: 'alert' }, `Could not load the regression pack: ${err.message}`));
  }
  const intro = h(
    'p',
    {},
    'Each target has its own regression pack. Every bug an exploration run finds becomes a pytest regression test in its target\'s pack. Each test replays the steps that revealed its bug and fails while the bug is still there, so you can see when it is fixed. Demo Shop tests run against its fixed version.',
  );
  const testsOf = (p) => allTests.filter((t) => t.target === p.target);
  packs = bankFirst(packs, (p) => p.target);
  if (!packs.some((p) => p.target === chosenPack)) chosenPack = (packs.find((p) => testsOf(p).length) ?? packs[0])?.target;
  const body = h('div', { id: 'pack' });
  const show = () => showPack(body, packs.find((p) => p.target === chosenPack), allTests.filter((t) => t.target === chosenPack), allArchived.filter((a) => a.defect.target === chosenPack));
  render(
    title,
    h('h1', {}, title),
    intro,
    message ? h('p', { class: 'notice', role: 'status', id: 'pack-message' }, message) : null,
    h('p', {}, 'To run a pack automatically, for example every night, ', h('a', { href: '#/schedules/new' }, 'add a schedule'), '.'),
    h(
      'fieldset',
      { onchange: (ev) => ((chosenPack = ev.target.value), show()) },
      h('legend', {}, 'Target'),
      packs.map((p) => {
        const n = testsOf(p).length;
        return h(
          'div',
          { class: 'choice' },
          h('input', { type: 'radio', name: 'pack-target', id: `pack-${p.target}`, value: p.target, checked: p.target === chosenPack }),
          h('label', { for: `pack-${p.target}` }, h('span', { class: 'title' }, p.targetLabel), p.version ? `Version ${p.version}, ${n} test${n === 1 ? '' : 's'}` : 'No bugs found yet'),
        );
      }),
    ),
    body,
  );
  show();
}

/** Fills the page with one target's pack: its tests to run, tests to add back, and its versions. */
function showPack(body, pack, tests, archived) {
  if (!pack) return;
  const heading = h('h2', {}, `${pack.targetLabel} pack`);
  if (!tests.length) {
    return setChildren(body, [
      heading,
      h('p', { class: 'notice' }, pack.versions.length ? 'The pack is empty: every defect in it has been retired. ' : 'No bugs have been found yet, so the pack is empty. ', h('a', { href: '#/new' }, 'Start an exploration run'), ': every bug it finds is added here as a regression test.'),
      pack.versions.length ? archivedTests(archived, pack) : null,
      packVersions(pack),
    ]);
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
  // numbered in the order shown: by category, then by approach
  const inOrder = [...CATEGORY_ORDER, 'other'].flatMap((cat) => {
    const members = tests.filter((t) => t.category === cat);
    return [...new Set(members.map((t) => t.approach))].flatMap((approach) => members.filter((t) => t.approach === approach));
  });
  const numberOf = new Map(inOrder.map((t, i) => [t, i + 1]));
  setChildren(body, [
    heading,
    h('p', { id: 'pack-version' }, 'Current version: ', h('strong', {}, pack.version), '.'),
    errorSummary,
    h(
      'form',
      { novalidate: true, onsubmit: onSubmit },
      h(
        'fieldset',
        { 'aria-describedby': 'tests-hint' },
        h('legend', {}, `Tests (${tests.length})`),
        h('p', { class: 'hint', id: 'tests-hint' }, quarantined ? `Tick the tests to run. ${quarantined} quarantined (unstable) test${quarantined === 1 ? ' is' : 's are'} not ticked by default.` : 'Tick the tests to run.'),
        h(
          'p',
          { class: 'hint', id: 'kinds' },
          kindBadge({ id: '' }),
          ` The test that repeats the bug's own steps (${tests.filter((t) => !isAround(t)).length}). `,
          kindBadge({ id: '', aroundOf: 'bug' }),
          ` An extra test case raised from the bug above it, to check what the bug or its fix may affect (${tests.filter(isAround).length}).`,
        ),
        all.element,
        // grouped by the approach that found each bug, in the five categories of the New run page
        // all five always show, as on the New run page; "Other tests" only when a test's approach is unknown
        [...CATEGORY_ORDER, 'other']
          .filter((cat) => cat !== 'other' || tests.some((t) => t.category === cat))
          .map((cat) => {
            const members = tests.map((t, i) => [t, i]).filter(([t]) => t.category === cat);
            const approaches = [...new Set(members.map(([t]) => t.approach ?? 'Other tests'))];
            return h(
              'fieldset',
              { class: 'category' },
              h('legend', {}, `${CATEGORY_NAMES[cat]} (${members.length} test${members.length === 1 ? '' : 's'})`),
              members.length ? null : h('p', { class: 'hint' }, 'No bugs found by these approaches yet, so no tests.'),
              approaches.map((approach) => {
                const own = members.filter(([t]) => (t.approach ?? 'Other tests') === approach);
                return h(
                  'fieldset',
                  { class: 'pack-section' },
                  h('legend', {}, `${approach} (${own.length} test${own.length === 1 ? '' : 's'})`),
                  own.map(([t, i]) =>
                    h(
                      'div',
                      { class: `choice${isAround(t) ? ' around' : ''}` },
                      boxes[i],
                      h(
                        'label',
                        { for: boxes[i].id },
                        kindBadge(t),
                        ' ',
                        h('span', { class: 'title' }, `${numberOf.get(t)}. ${caseTitle(t)}`, t.quarantined ? ' (quarantined)' : ''),
                        h('span', { class: 'meta' }, severityOf(t.tags) ? [severityBadge(severityOf(t.tags)), ' '] : null, bugId(t.title) ? `${isAround(t) ? 'Raised around bug' : 'Bug'} ${bugId(t.title)}` : t.suite),
                      ),
                    ),
                  ),
                  h(
                    'details',
                    {},
                    h('summary', {}, 'History and test files'),
                    grid(
                      `${approach}, ${CATEGORY_NAMES[cat]}: history and test files`,
                      `${approach}: history and test files`,
                      ['No.', 'Type', 'Test', 'History', `Passing for (${pack.daysToRetire} days and at least ${pack.passesToRetire} runs retire it, with its related tests)`, 'File', 'Tags'],
                      own.map(([t]) => [
                        String(numberOf.get(t)),
                        kindText(t),
                        bugTitle(t.title),
                        h('td', { class: 'history' }, t.history ? historyText(t.history) : '—'),
                        t.passingStreak === undefined ? '—' : `${Math.min(t.passingStreak.days, pack.daysToRetire)} of ${pack.daysToRetire} days, ${t.passingStreak.passes} run${t.passingStreak.passes === 1 ? '' : 's'}`,
                        h('td', {}, h('code', {}, t.file)),
                        t.tags.filter((tag) => !tag.startsWith('sev-')).map((tag) => `@${tag}`).join(', ') || '—',
                      ]),
                    ),
                  ),
                );
              }),
            );
          }),
        count,
      ),
      submit,
    ),
    archivedTests(archived, pack),
    packVersions(pack),
  ]);
  all.sync();
}

// ---------- Schedules ----------

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const localZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone || 'local time';
const scheduleWhat = (r) =>
  r.kind === 'regression'
    ? r.tests?.length
      ? `Regression: ${r.tests.length} selected test${r.tests.length === 1 ? '' : 's'}`
      : r.target
        ? `Regression: the whole ${r.target} pack`
        : 'Regression: every target\'s whole pack'
    : `Exploration of ${r.target}, ${r.mode}${r.charters?.length ? `, ${r.charters.length} approach${r.charters.length === 1 ? '' : 'es'}` : ''}`;
const startedBy = (meta) => (meta.trigger?.type === 'schedule' ? `Schedule: ${meta.trigger.name}` : meta.trigger?.scheduleId ? `By hand, from schedule: ${meta.trigger.name}` : 'By hand');

async function schedulesView() {
  const title = 'Schedules';
  render(title, h('h1', {}, title), h('p', { role: 'status' }, 'Loading schedules…'));
  let schedules;
  try {
    schedules = await api('/api/schedules');
  } catch (err) {
    return render(title, h('h1', {}, title), h('p', { class: 'notice warning', role: 'alert' }, `Could not load schedules: ${err.message}`));
  }
  const errorSummary = h('div', { class: 'error-summary', role: 'alert', tabindex: '-1', hidden: true });
  const showError = (message) => {
    errorSummary.hidden = false;
    setChildren(errorSummary, h('h2', {}, 'There is a problem'), h('ul', {}, h('li', {}, message)));
    errorSummary.focus();
  };

  async function act(s, action) {
    if (action === 'delete' && !confirm(`Delete the schedule "${s.name}"? This cannot be undone.`)) return;
    try {
      const res = await api(`/api/schedules/${s.id}/${action}`, { method: 'POST', body: '{}' });
      if (action === 'run') {
        location.hash = `#/runs/${res.id}`;
        return;
      }
      await schedulesView();
      announce({ pause: `Paused ${s.name}.`, resume: `Resumed ${s.name}.`, delete: `Deleted ${s.name}.` }[action]);
      main.querySelector('h1')?.focus();
    } catch (err) {
      showError(err.message);
    }
  }
  const hidden = (text) => h('span', { class: 'visually-hidden' }, ` ${text}`);
  const lastRun = (s) =>
    !s.lastRunAt
      ? 'Not yet'
      : s.lastRunId
        ? h('a', { href: `#/runs/${s.lastRunId}` }, formatDate(s.lastRunAt))
        : formatDate(s.lastRunAt);

  render(
    title,
    h('h1', {}, title),
    h(
      'p',
      {},
      'Run explorations and the regression pack automatically, on the days and at the times you choose. You can still start any run by hand from ',
      h('a', { href: '#/new' }, 'New run'),
      ' or ',
      h('a', { href: '#/regression' }, 'Regression pack'),
      ', or with Run now below.',
    ),
    h(
      'p',
      { class: 'notice' },
      `Scheduled runs start while Exploratest is running, so keep the app open. Times are in this computer's time zone (${localZone()}). One run happens at a time: a run that is due while another is going waits, then starts. Runs missed while the app was closed are not made up.`,
    ),
    errorSummary,
    h('p', {}, h('a', { class: 'button', href: '#/schedules/new' }, 'Add a schedule')),
    !schedules.length
      ? h('p', {}, 'No schedules yet.')
      : tableWrap(
          'Schedules table',
          h(
            'table',
            {},
            h('caption', {}, `${schedules.length} schedule${schedules.length === 1 ? '' : 's'}`),
            h('thead', {}, h('tr', {}, ['Schedule', 'Runs', 'When', 'Next run', 'Last run', 'Status', 'Actions'].map((c) => h('th', { scope: 'col' }, c)))),
            h(
              'tbody',
              {},
              schedules.map((s) =>
                h(
                  'tr',
                  {},
                  h('th', { scope: 'row' }, s.name),
                  h('td', {}, scheduleWhat(s.run)),
                  h('td', {}, s.when),
                  h('td', {}, s.queued ? 'Waiting for the current run to finish' : s.enabled ? formatDate(s.nextRunAt) : '—'),
                  h('td', {}, lastRun(s)),
                  h('td', {}, s.enabled ? 'Active' : 'Paused'),
                  h(
                    'td',
                    {},
                    h(
                      'div',
                      { class: 'actions' },
                      h('button', { class: 'button go', type: 'button', onclick: () => act(s, 'run') }, 'Run now', hidden(s.name)),
                      h('button', { class: 'button', type: 'button', onclick: () => act(s, s.enabled ? 'pause' : 'resume') }, s.enabled ? 'Pause' : 'Resume', hidden(s.name)),
                      h('a', { class: 'button', href: `#/schedules/${s.id}` }, 'Edit', hidden(s.name)),
                      h('button', { class: 'button danger', type: 'button', onclick: () => act(s, 'delete') }, 'Delete', hidden(s.name)),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
  );
}

async function scheduleFormView(id) {
  const title = id ? 'Edit schedule' : 'Add a schedule';
  render(title, h('h1', {}, title), h('p', { role: 'status' }, 'Loading…'));
  let targets, pack, existing;
  try {
    [targets, pack] = await Promise.all([api('/api/targets'), api('/api/regression')]);
    if (id) {
      existing = (await api('/api/schedules')).find((s) => String(s.id) === String(id));
      if (!existing) throw new Error('This schedule no longer exists.');
    }
  } catch (err) {
    return render(title, h('h1', {}, title), h('p', { class: 'notice warning', role: 'alert' }, err.message, ' ', h('a', { href: '#/schedules' }, 'Back to schedules'), '.'));
  }
  const usable = targets.filter((t) => !t.error);
  const run = existing?.run ?? { kind: 'explore', target: usable[0]?.id, mode: 'short', decider: 'auto' };
  const errorSummary = h('div', { class: 'error-summary', role: 'alert', tabindex: '-1', hidden: true });
  const fieldError = (fid) => h('p', { class: 'error-message', id: `${fid}-error`, hidden: true });

  // Name
  const nameError = fieldError('s-name');
  const nameInput = h('input', { type: 'text', id: 's-name', name: 'name', value: existing?.name ?? '', maxlength: '80', autocomplete: 'off', 'aria-describedby': 's-name-hint s-name-error' });

  // What to run
  const kindRadio = (kind, label, hint) =>
    h('div', { class: 'choice' }, h('input', { type: 'radio', name: 's-kind', id: `s-kind-${kind}`, value: kind, checked: run.kind === kind }), h('label', { for: `s-kind-${kind}` }, h('span', { class: 'title' }, label), hint));

  // Exploration settings
  const targetSelect = h('select', { id: 's-target' }, targets.map((t) => h('option', { value: t.id, selected: t.id === run.target, disabled: !!t.error }, t.error ? `${t.name} (settings could not be loaded)` : t.name)));
  const modeFieldset = h('fieldset', {});
  const chartersFieldset = h('fieldset', { 'aria-describedby': 's-charters-hint' });
  const deciderSelect = h(
    'select',
    { id: 's-decider' },
    [['auto', 'Automatic (AI when an API key is configured)'], ['heuristic', 'Heuristic (offline, no AI)'], ['llm', 'AI (LLM) only']].map(([v, l]) => h('option', { value: v, selected: v === (run.decider ?? 'auto') }, l)),
  );
  const seedError = fieldError('s-seed');
  const seedInput = h('input', { type: 'text', id: 's-seed', inputmode: 'numeric', value: run.seed ?? '', 'aria-describedby': 's-seed-hint s-seed-error', autocomplete: 'off' });
  async function updateExploration() {
    const t = usable.find((x) => x.id === targetSelect.value);
    if (!t) {
      const broken = targets.find((x) => x.id === targetSelect.value);
      if (broken) setChildren(chartersFieldset, h('legend', {}, 'Exploratory testing approaches'), h('p', { class: 'hint', id: 's-charters-hint' }, targetProblem(broken)));
      return;
    }
    const mode = modeFieldset.querySelector('input:checked')?.value ?? run.mode ?? 'short';
    setChildren(
      modeFieldset,
      h('legend', {}, 'Depth'),
      ['short', 'medium', 'full'].map((m) =>
        h(
          'div',
          { class: 'choice' },
          h('input', { type: 'radio', name: 's-mode', id: `s-mode-${m}`, value: m, checked: m === mode }),
          h('label', { for: `s-mode-${m}` }, h('span', { class: 'title' }, m[0].toUpperCase() + m.slice(1)), `Up to ${t.budgets[m].charters} approaches, ${t.budgets[m].steps_per_charter} steps or ${t.budgets[m].minutes_per_charter} minutes each`),
        ),
      ),
    );
    const legend = () => h('legend', {}, 'Exploratory testing approaches');
    setChildren(chartersFieldset, legend(), h('p', { class: 'hint', id: 's-charters-hint' }, 'Loading approaches…'));
    try {
      const charters = byCategory(await api(`/api/charters?target=${encodeURIComponent(t.id)}`));
      if (targetSelect.value !== t.id) return; // another target was chosen while this one's list was loading
      const chosen = new Set(t.id === run.target ? (run.charters ?? []) : []);
      const boxes = charters.map((c) => h('input', { type: 'checkbox', name: 's-charter', id: `s-charter-${c.id}`, value: c.id, checked: chosen.has(c.id) }));
      const all = selectAll('s-charters-all', `Select all ${boxes.length} approaches`, boxes);
      setChildren(
        chartersFieldset,
        legend(),
        h('p', { class: 'hint', id: 's-charters-hint' }, 'Tick the approaches to run, or leave them all unticked to let the AI plan the run, or to go by priority when no AI is used.'),
        all.element,
        categoryGroups(charters, (c, i) => h('div', { class: 'choice' }, boxes[i], h('label', { for: boxes[i].id }, h('span', { class: 'title' }, `${i + 1}. ${c.title}`)))),
      );
      all.sync();
    } catch (err) {
      if (targetSelect.value !== t.id) return;
      setChildren(chartersFieldset, legend(), h('p', { class: 'hint', id: 's-charters-hint' }, `Could not load approaches: ${err.message}`));
    }
  }
  targetSelect.addEventListener('change', updateExploration);
  const exploreSection = h(
    'div',
    { id: 's-explore' },
    h('div', { class: 'field' }, h('label', { for: 's-target' }, 'Target'), targetSelect),
    modeFieldset,
    chartersFieldset,
    h('div', { class: 'field' }, h('label', { for: 's-decider' }, 'Decision maker'), deciderSelect),
    h(
      'div',
      { class: 'field' },
      h('label', { for: 's-seed' }, 'Seed (optional)'),
      h('p', { class: 'hint', id: 's-seed-hint' }, 'Leave blank to use a new seed every run, so each scheduled run explores differently. Enter a number to repeat the same heuristic run each time.'),
      seedError,
      seedInput,
    ),
  );

  // Regression settings
  const selected = new Set(run.kind === 'regression' ? (run.tests ?? []) : []);
  const testBoxes = pack.map((t) => h('input', { type: 'checkbox', name: 's-test', id: `s-test-${t.id.replace(/[^\w-]/g, '-')}`, value: t.id, checked: selected.has(t.id) }));
  const testsChoice = (value, label, hint) =>
    h(
      'div',
      { class: 'choice' },
      h('input', { type: 'radio', name: 's-tests', id: `s-tests-${value}`, value, checked: value === (selected.size ? 'some' : (run.kind === 'regression' && run.target) || 'all') }),
      h('label', { for: `s-tests-${value}` }, h('span', { class: 'title' }, label), hint),
    );
  const testList = h(
    'div',
    { id: 's-test-list' },
    pack.map((t, i) => h('div', { class: `choice${isAround(t) ? ' around' : ''}` }, testBoxes[i], h('label', { for: testBoxes[i].id }, kindBadge(t), ' ', h('span', { class: 'title' }, bugTitle(t.title)), h('span', { class: 'meta' }, t.file)))),
  );
  const regressionSection = h(
    'fieldset',
    { id: 's-regression', 'aria-describedby': 's-tests-hint' },
    h('legend', {}, 'Tests'),
    h('p', { class: 'hint', id: 's-tests-hint' }, 'Each target has its own pack, which grows as exploration finds bugs.'),
    testsChoice('all', 'Every target\'s regression pack', 'Every test in the packs when the run starts, so new tests are included automatically. Quarantined tests are left out.'),
    targets.map((t) => testsChoice(t.id, `Only the ${t.name} pack`, `Every test in the ${t.id} pack when the run starts.`)),
    pack.length ? [testsChoice('some', 'Only the tests I tick', null), testList] : h('p', { class: 'hint' }, 'The pack is empty for now.'),
  );
  const syncTests = () => (testList.hidden = !document.getElementById('s-tests-some')?.checked);
  regressionSection.addEventListener('change', syncTests);

  // When
  const dayBoxes = DAYS.map((d, i) => h('input', { type: 'checkbox', name: 's-day', id: `s-day-${i}`, value: String(i), checked: existing ? existing.days.includes(i) : true }));
  const days = selectAll('s-days-all', 'Every day', dayBoxes);
  const daysError = fieldError('s-days');
  const timesError = fieldError('s-times');
  const timesInput = h('input', { type: 'text', id: 's-times', value: existing?.times.join(', ') ?? '02:00', autocomplete: 'off', 'aria-describedby': 's-times-hint s-times-error' });
  const enabledBox = h('input', { type: 'checkbox', id: 's-enabled', checked: existing ? existing.enabled : true });
  const submit = h('button', { class: 'button', type: 'submit' }, 'Save schedule');

  const kindNow = () => document.querySelector('input[name="s-kind"]:checked')?.value ?? 'explore';
  const syncKind = () => {
    exploreSection.hidden = kindNow() !== 'explore';
    regressionSection.hidden = kindNow() !== 'regression';
  };

  function setError(input, errorEl, message) {
    input?.setAttribute('aria-invalid', String(!!message));
    errorEl.hidden = !message;
    errorEl.textContent = message ?? '';
  }

  function showErrors(errors) {
    errorSummary.hidden = !errors.length;
    setChildren(
      errorSummary,
      h('h2', {}, 'There is a problem'),
      h('ul', {}, errors.map((e) => h('li', {}, e.field ? h('a', { href: `#${e.field}`, onclick: (ev) => (ev.preventDefault(), document.getElementById(e.field)?.focus()) }, e.message) : e.message))),
    );
    if (errors.length) errorSummary.focus();
  }

  async function onSubmit(event) {
    event.preventDefault();
    const errors = [];
    const name = nameInput.value.trim();
    setError(nameInput, nameError, name ? null : 'Enter a name for the schedule');
    if (!name) errors.push({ field: 's-name', message: 'Enter a name for the schedule' });
    const chosenDays = dayBoxes.filter((b) => b.checked).map((b) => Number(b.value));
    setError(null, daysError, chosenDays.length ? null : 'Choose at least one day');
    if (!chosenDays.length) errors.push({ field: 's-days-all', message: 'Choose at least one day' });
    const times = timesInput.value.split(',').map((x) => x.trim()).filter(Boolean);
    const badTime = times.find((x) => !/^([01]?\d|2[0-3]):[0-5]\d$/.test(x));
    const timesMessage = !times.length ? 'Enter at least one time, such as 02:00' : badTime ? `"${badTime}" is not a 24-hour time such as 06:00 or 18:30` : null;
    setError(timesInput, timesError, timesMessage);
    if (timesMessage) errors.push({ field: 's-times', message: timesMessage });
    let body;
    if (kindNow() === 'explore') {
      const seedText = seedInput.value.trim();
      const seedOk = seedText === '' || /^\d+$/.test(seedText);
      setError(seedInput, seedError, seedOk ? null : 'Enter a whole number of 0 or more, or leave it blank');
      if (!seedOk) errors.push({ field: 's-seed', message: 'Seed must be a whole number of 0 or more, or blank' });
      const charters = [...chartersFieldset.querySelectorAll('input[name="s-charter"]:checked')].map((c) => c.value);
      body = {
        kind: 'explore',
        target: targetSelect.value,
        mode: modeFieldset.querySelector('input:checked')?.value ?? 'short',
        decider: deciderSelect.value,
        ...(charters.length ? { charters } : {}),
        ...(seedText !== '' ? { seed: Number(seedText) } : {}),
      };
    } else {
      const some = document.getElementById('s-tests-some')?.checked;
      const tests = testBoxes.filter((b) => b.checked).map((b) => b.value);
      if (some && !tests.length) errors.push({ field: testBoxes[0]?.id, message: 'Tick at least one test, or choose a whole regression pack' });
      const whole = document.querySelector('input[name="s-tests"]:checked')?.value ?? 'all';
      body = { kind: 'regression', ...(some ? { tests } : whole !== 'all' ? { target: whole } : {}) };
    }
    if (errors.length) return showErrors(errors);
    submit.disabled = true;
    submit.textContent = 'Saving…';
    try {
      await api(id ? `/api/schedules/${id}` : '/api/schedules', { method: 'POST', body: JSON.stringify({ name, enabled: enabledBox.checked, run: body, days: chosenDays, times }) });
      location.hash = '#/schedules';
      announce(`Schedule ${name} saved.`);
    } catch (err) {
      submit.disabled = false;
      submit.textContent = 'Save schedule';
      showErrors([{ message: err.message }]);
    }
  }

  render(
    title,
    h('h1', {}, title),
    h('p', {}, `Times are in this computer's time zone (${localZone()}). Scheduled runs start while Exploratest is running.`),
    errorSummary,
    h(
      'form',
      { novalidate: true, onsubmit: onSubmit },
      h('div', { class: 'field' }, h('label', { for: 's-name' }, 'Name'), h('p', { class: 'hint', id: 's-name-hint' }, 'For example: Nightly regression pack.'), nameError, nameInput),
      h(
        'fieldset',
        { onchange: syncKind },
        h('legend', {}, 'What to run'),
        kindRadio('explore', 'Exploration', 'The AI agent explores a target and turns every bug it finds into a regression test.'),
        kindRadio('regression', 'Regression pack', 'Re-runs the tests for bugs found earlier. Each fails while its bug is still there.'),
      ),
      exploreSection,
      regressionSection,
      h(
        'fieldset',
        { 'aria-describedby': 's-days-error' },
        h('legend', {}, 'Days'),
        daysError,
        days.element,
        DAYS.map((d, i) => h('div', { class: 'choice' }, dayBoxes[i], h('label', { for: dayBoxes[i].id }, d))),
      ),
      h(
        'div',
        { class: 'field' },
        h('label', { for: 's-times' }, 'Times'),
        h('p', { class: 'hint', id: 's-times-hint' }, 'One or more 24-hour times, separated by commas. For example: 06:00, 12:30, 18:00.'),
        timesError,
        timesInput,
      ),
      h('div', { class: 'choice' }, enabledBox, h('label', { for: 's-enabled' }, h('span', { class: 'title' }, 'Active'), 'Untick to save the schedule paused.')),
      h('div', { class: 'form-actions' }, submit, h('a', { href: '#/schedules' }, 'Cancel')),
    ),
  );
  days.sync();
  syncKind();
  syncTests();
  await updateExploration();
}

// ---------- Runs list ----------

const RUNS_PER_PAGE = 25;
const runsPage = (n) => (n > 1 ? `#/runs?page=${n}` : '#/runs');

/** Links to the pages of a list: previous, the first, last and nearby pages, and next. Nothing when there is only one page. */
function pagination(label, page, pages, href) {
  if (pages < 2) return null;
  const shown = Array.from({ length: pages }, (_, i) => i + 1).filter((n) => n === 1 || n === pages || Math.abs(n - page) <= 1);
  return h(
    'nav',
    { class: 'pagination', 'aria-label': label },
    h(
      'ul',
      {},
      page > 1 ? h('li', {}, h('a', { href: href(page - 1), rel: 'prev' }, 'Previous', h('span', { class: 'visually-hidden' }, ' page'))) : null,
      shown.flatMap((n, i) => [
        i && n - shown[i - 1] > 1 ? h('li', { 'aria-hidden': 'true' }, '…') : null,
        h('li', {}, h('a', { href: href(n), 'aria-current': n === page ? 'page' : null }, h('span', { class: 'visually-hidden' }, 'Page '), String(n))),
      ]),
      page < pages ? h('li', {}, h('a', { href: href(page + 1), rel: 'next' }, 'Next', h('span', { class: 'visually-hidden' }, ' page'))) : null,
    ),
  );
}

/** The runs, newest first, 25 to a page. */
async function runsView(wanted = 1) {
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
  const pages = Math.ceil(runs.length / RUNS_PER_PAGE);
  const page = Math.min(Math.max(wanted, 1), pages);
  const from = (page - 1) * RUNS_PER_PAGE;
  const shown = runs.slice(from, from + RUNS_PER_PAGE);
  render(
    pages > 1 ? `Runs (page ${page} of ${pages})` : 'Runs',
    h('h1', {}, 'Runs'),
    tableWrap(
      'Runs table',
      h(
        'table',
        {},
        h('caption', {}, pages > 1 ? `Runs ${from + 1} to ${from + shown.length} of ${runs.length}, newest first` : `${runs.length} run${runs.length === 1 ? '' : 's'}, newest first`),
        h('thead', {}, h('tr', {}, ['Run', 'Type', 'Target', 'Depth', 'Status', 'Result', 'Started', 'Started by'].map((c) => h('th', { scope: 'col' }, c)))),
        h(
          'tbody',
          {},
          shown.map((r) =>
            h(
              'tr',
              {},
              h('th', { scope: 'row' }, h('a', { href: `#/runs/${r.id}` }, r.id)),
              h('td', {}, isRegression(r) ? 'Regression pack' : 'Exploration'),
              h('td', {}, targetText(r)),
              h('td', {}, r.options.mode ?? '—'),
              h('td', {}, statusBadge(r.status)),
              h('td', {}, !r.summary ? '—' : isRegression(r) ? regressionResultText(r.summary) : `${r.summary.findings} finding${r.summary.findings === 1 ? '' : 's'}`),
              h('td', {}, formatDate(r.startedAt)),
              h('td', {}, startedBy(r)),
            ),
          ),
        ),
      ),
    ),
    pagination('Pages of runs', page, pages, runsPage),
  );
}

// ---------- Run detail ----------

const HYPOTHESIS = { confirmed: 'problem seen', 'ruled-out': 'ruled out', unclear: 'unclear' };
const PACK_RESULT = { met: 'met', 'not-met': 'not met', 'not-tested': 'not tested by this step' };
const VERDICT = { 'as-expected': 'As expected', unexpected: 'Unexpected', unclear: 'Unclear' };

// One step of the testing loop: the opportunity analysed, the action, and actual compared with expected behaviour.
function stepItem(s) {
  const e = s.evaluation;
  return h(
    'li',
    {},
    h('code', {}, s.code),
    s.opportunity ? h('span', { class: 'meta' }, `Opportunity: ${s.opportunity}`) : null,
    s.hypothesis ? h('span', { class: 'meta' }, `Hypothesis${e?.hypothesis ? ` (${HYPOTHESIS[e.hypothesis]})` : ''}: ${s.hypothesis.statement}`) : null,
    s.action.expected ? h('span', { class: 'meta' }, `Expected: ${s.action.expected}`) : null,
    e ? h('span', { class: `meta verdict-${e.verdict}` }, `Actual (${VERDICT[e.verdict] ?? e.verdict}, judged by ${e.by === 'ai' ? 'AI' : 'rules'}): ${e.actual}`) : null,
    s.hypothesis?.testId ? h('span', { class: 'meta' }, `Test pack ${s.hypothesis.testId}, expected result${e?.packTest ? ` (${PACK_RESULT[e.packTest]})` : ''}: ${s.hypothesis.expectedResult}`) : null,
    s.signals?.length ? h('span', { class: 'meta' }, `Unusual: ${s.signals.join('; ')}`) : null,
  );
}

// Evidence lines (network, console) as a labelled block, or nothing.
function evidenceBlock(title, lines) {
  return lines?.length ? [h('h3', {}, title), h('pre', {}, lines.join('\n'))] : null;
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
      f.businessRule ? [h('dt', {}, 'Business rule broken'), h('dd', {}, f.businessRule)] : null,
      f.expected ? [h('dt', {}, 'Expected'), h('dd', {}, f.expected)] : null,
      f.actual ? [h('dt', {}, 'Actual'), h('dd', {}, f.actual)] : null,
      f.state?.data && Object.keys(f.state.data).length
        ? [h('dt', {}, 'Application state'), h('dd', {}, Object.entries(f.state.data).map(([k, v]) => `${k}: ${v}`).join('; '))]
        : null,
      regressionTest
        ? [
            h('dt', {}, 'Regression test'),
            h('dd', {}, h('code', {}, regressionTest.file), regressionTest.status === 'created' ? ' (added to the pack by this run)' : ' (already in the pack)', ' · ', h('a', { href: '#/regression' }, 'Open the regression pack')),
            regressionTest.aroundFile
              ? [
                  h('dt', {}, 'Tests around it'),
                  h('dd', {}, h('code', {}, regressionTest.aroundFile), regressionTest.around ? ` (${regressionTest.around} added by this run: neighbouring values, repeated, refresh and back, every check)` : ' (already in the pack)'),
                ]
              : null,
          ]
        : null,
    ),
    h('h3', {}, 'What happened'),
    h('pre', {}, f.detail),
    h('h3', {}, `Steps to reproduce (${f.steps.length})`),
    f.steps.length ? h('ol', { class: 'steps' }, f.steps.map(stepItem)) : h('p', {}, 'Found on the first page, before any step.'),
    f.screenshot ? [h('h3', {}, 'Screenshot'), h('a', { href: file(f.screenshot) }, h('img', { src: file(f.screenshot), alt: `Full page screenshot taken when this problem was found: ${f.title}`, loading: 'lazy', width: '1280' }))] : null,
    evidenceBlock('Network during the step', f.network),
    evidenceBlock('Console during the step', f.console),
    f.trace ? h('p', {}, h('a', { href: file(f.trace), download: `${f.fingerprint}-trace.zip` }, 'Download the Playwright trace'), ' (open with: uv run playwright show-trace)') : null,
    f.candidate ? h('p', {}, h('a', { href: file(f.candidate), download: `${f.fingerprint}-defect.md` }, 'Download the defect candidate report'), ' (Markdown, ready to file)') : null,
  );
}

/** Who really chose the steps: when an AI cannot be reached, the offline rules do them instead. */
function exploredBy(result) {
  if (!result) return null;
  const ai = { claude: 'Claude', llm: 'OpenAI' }[result.decider];
  if (!ai) return result.decider;
  const steps = result.sessions.flatMap((s) => s.steps);
  const byAi = steps.filter((s) => s.hypothesis || s.evaluation?.by === 'ai').length;
  if (!steps.length) return `${ai} (no session could start)`;
  if (byAi === steps.length) return ai;
  return byAi ? `${ai} (${byAi} of ${steps.length} steps), then offline rules` : `Offline rules: ${ai} was not available (see the log)`;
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
        h('dt', {}, 'Target'),
        h('dd', {}, targetText(meta)),
        h('dt', {}, 'Status'),
        h('dd', { id: 'run-status' }, statusBadge(meta.status)),
        h('dt', {}, 'Started by'),
        h('dd', {}, startedBy(meta)),
        h('dt', {}, 'Tests selected'),
        h('dd', {}, String(meta.options.tests.length)),
        Object.keys(regression?.packVersions ?? {}).length ? [h('dt', {}, 'Pack version'), h('dd', {}, Object.entries(regression.packVersions).map(([t, v]) => `${t} ${v}`).join(', '))] : null,
        h('dt', {}, 'Started'),
        h('dd', {}, formatDate(meta.startedAt)),
        h('dt', {}, 'Finished'),
        h('dd', {}, formatDate(meta.finishedAt)),
        meta.summary ? [h('dt', {}, 'Result'), h('dd', {}, regressionResultText(meta.summary))] : null,
      ),
      meta.error ? h('p', { class: 'notice warning', role: 'alert' }, `This run failed: ${meta.error}`) : null,
      meta.status === 'running' ? h('p', { class: 'notice' }, 'The tests are running. The log updates live, and results appear here when they finish.') : null,
      regression?.retired?.length
        ? h(
            'div',
            { class: 'notice' },
            h('p', {}, `${regression.retired.length} defect${regression.retired.length === 1 ? ' and its' : 's and their'} tests have passed every run for a week, so this run retired them. New pack version: ${Object.entries(regression.newPackVersions).map(([t, v]) => `${t} ${v}`).join(', ')}. `, h('a', { href: '#/regression' }, 'Open the regression pack')),
            h('ul', {}, regression.retired.map((d) => h('li', {}, `${d.title} (${d.target}, ${d.fingerprint})`))),
          )
        : null,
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
                    h('tr', {}, h('th', { scope: 'row' }, kindBadge(r), ' ', r.title, h('span', { class: 'meta' }, r.id)), h('td', {}, outcomeBadge(r.outcome)), h('td', {}, `${(r.durationMs / 1000).toFixed(1)} s`)),
                  ),
                ),
              ),
            ),
            failures.length
              ? [h('h2', {}, 'Failures'), failures.map((r) => h('details', { class: 'finding' }, h('summary', {}, outcomeBadge(r.outcome), ' ', kindBadge(r), ' ', h('span', {}, r.title)), h('pre', {}, r.error)))]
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
      h('dt', {}, 'Started by'),
      h('dd', {}, startedBy(meta)),
      h('dt', {}, 'Target'),
      h('dd', {}, targetText(meta)),
      h('dt', {}, 'Depth'),
      h('dd', {}, meta.options.mode),
      h('dt', {}, 'Decision maker'),
      h('dd', { id: 'run-explored-by' }, exploredBy(result) ?? meta.options.decider),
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
    result?.plan?.some((p) => p.by === 'ai')
      ? [
          h('h2', {}, 'Plan'),
          tableWrap(
            'Plan table',
            h(
              'table',
              { id: 'run-plan' },
              h('caption', {}, 'The approaches in the order they ran, and why the AI chose each'),
              h('thead', {}, h('tr', {}, ['Order', 'Approach', 'Chosen by', 'Why'].map((c) => h('th', { scope: 'col' }, c)))),
              h(
                'tbody',
                {},
                result.plan.map((p, i) => h('tr', {}, h('th', { scope: 'row' }, String(i + 1)), h('td', {}, p.title), h('td', {}, { ai: 'AI', priority: 'Priority', person: 'You' }[p.by]), h('td', {}, p.reason))),
              ),
            ),
          ),
        ]
      : null,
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
  let scrolling = false; // one scroll for each drawn frame: measuring the page for every line made long logs take half a minute
  events.onmessage = (e) => {
    const line = JSON.parse(e.data);
    log.append(line + '\n');
    if (!scrolling) {
      scrolling = true;
      requestAnimationFrame(() => {
        scrolling = false;
        log.scrollTop = log.scrollHeight;
      });
    }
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
    navigation += 1;
    return runView(findingMatch[1]).then(() => route());
  }
  navigation += 1; // a new page: drop the results of anything the previous page was still loading
  if (runMatch) return runView(decodeURIComponent(runMatch[1]));
  const runsMatch = /^#\/runs(?:\?page=(\d+))?$/.exec(hash);
  if (runsMatch) return runsView(Number(runsMatch[1] ?? 1));
  if (hash === '#/regression') return regressionView();
  if (hash === '#/schedules') return schedulesView();
  // The QA reports are their own pages (the same as on GitHub Pages), served at /qa-reports/.
  if (hash.startsWith('#/reports')) return location.replace('/qa-reports/');
  const scheduleMatch = /^#\/schedules\/(new|\d+)$/.exec(hash);
  if (scheduleMatch) return scheduleFormView(scheduleMatch[1] === 'new' ? null : scheduleMatch[1]);
  return newRunView();
}

window.addEventListener('hashchange', () => {
  // In-page anchors such as the skip link (#main) are not routes.
  if (!location.hash.startsWith('#/')) return;
  moveFocusOnRender = true;
  route();
});
route();
