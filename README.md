<div align="center">

# 🧭 Exploratest

### Autonomous AI exploratory testing that turns every bug it finds into a regression test.

*AI agents explore your web app like a skilled tester, prove each bug with evidence, file it, and leave a growing regression suite behind after every build.*

![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge&logo=playwright&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI%20API-412991?style=for-the-badge&logo=openai&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Allure](https://img.shields.io/badge/Allure%20Report-FF6F00?style=for-the-badge&logoColor=white)
![AI-Assisted Test Generation](https://img.shields.io/badge/AI--Assisted-Test%20Generation-8A2BE2?style=for-the-badge&logo=openai&logoColor=white)
![API Testing](https://img.shields.io/badge/API-Testing-FF6C37?style=for-the-badge&logo=postman&logoColor=white)
![UI Testing](https://img.shields.io/badge/UI-Testing-0A66C2?style=for-the-badge&logo=googlechrome&logoColor=white)
![CI/CD](https://img.shields.io/badge/CI%2FCD-Automated-success?style=for-the-badge&logo=git&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)

<!-- EXPLORATEST:BADGES:START -->
_Live build badges appear here after the first CI run._
<!-- EXPLORATEST:BADGES:END -->

</div>

---

## 📊 Latest build at a glance

> This section is **rewritten automatically by CI** after every build on `main`. Do not edit between the markers.

<!-- EXPLORATEST:STATS:START -->
_No builds yet. Stats appear here after the first CI run on `main`._
<!-- EXPLORATEST:STATS:END -->

---

## 📑 Contents

- [Overview](#-overview)
- [Key features](#-key-features)
- [Web app](#-web-app)
- [Scheduled and manual runs](#-scheduled-and-manual-runs)
- [QA reports](#-qa-reports)
- [The exploratory testing loop](#-the-exploratory-testing-loop)
  - [What the agent can do](#what-the-agent-can-do)
- [Architecture](#-architecture)
- [Tech stack](#-tech-stack)
- [The AI element](#-the-ai-element)
- [Test strategy](#-test-strategy)
- [CI/CD pipeline](#-cicd-pipeline)
- [Build history & portfolio feed](#-build-history--portfolio-feed)
- [Targets](#-targets)
- [Project structure](#-project-structure)
- [How Exploratest is tested](#-how-exploratest-is-tested)
- [Getting started](#-getting-started)
- [Configuration](#-configuration)
- [Safety & ethics](#-safety--ethics)
- [Roadmap](#-roadmap)
- [License](#-license)

---

## 🔎 Overview

Scripted automation only checks what someone thought to write down. **Exploratory testing** finds the bugs nobody predicted, but it is manual, hard to repeat, and its findings rarely become automated tests.

**Exploratest automates exploratory testing with AI agents** and closes the loop:

1. **Plan:** pick exploratory *charters* from a catalogue of proven techniques (tours, heuristics, boundary values, personas), ranked by risk and by what changed in the latest commit.
2. **Explore:** an agent runs the [exploratory testing loop](#-the-exploratory-testing-loop): the AI analyses the application, chooses a test action and the behaviour it expects, and Playwright carries it out in a real browser.
3. **Judge:** after every action, deterministic checks run first (console errors, 5xx, accessibility, business invariants), then the AI compares the actual behaviour with the expected behaviour.
4. **Prove:** every finding is turned into a **deterministic pytest + Playwright test** that reproduces it.
5. **Report:** the bug is filed in the issue tracker with a trace, screenshots, HAR and the repro test, deduplicated by fingerprint.
6. **Regress:** stable, human-approved tests are promoted into the **regression pack**, which gates future merges.

> **Principle:** *Agents explore; code decides.* An LLM never alone decides that something is a bug without evidence, and no finding counts without a deterministic reproduction.

---

## ✨ Key features

| Feature | Description |
|---|---|
| ⏰ **Scheduled and manual runs** | Start exploration and regression runs by hand, or schedule them on chosen days at any number of times a day, from the web app or the command line |
| 🔁 **Exploratory testing loop** | Analyse → generate test action → Playwright executes → AI evaluates expected vs actual → record findings, until a step or time budget or another stopping condition is reached |
| 🧭 **Charter-driven exploration** | Session-based exploratory testing with missions, time and step budgets, and personas |
| 📚 **Heuristic catalogue** | Whittaker tours, SFDIPOT, FEW HICCUPPS and RCRCRC encoded as data (`catalog/*.yaml`) |
| 🎯 **Risk-based planning** | Prioritises recently changed code, historically buggy areas, money and authentication flows |
| 🖥️ **UI testing** | Playwright across Chromium, Firefox and WebKit, plus mobile viewports |
| 🔌 **API testing** | Schema-driven fuzzing, contract checks, authorisation probes (IDOR), idempotency |
| ♿ **Accessibility** | axe-core scans and keyboard-only sessions |
| ⚡ **Performance** | Lighthouse budgets on key pages |
| 🌐 **Network chaos** | Throttling, dropped and malformed responses via Playwright route interception |
| 🧪 **AI-assisted test generation** | Findings and explored journeys become deterministic pytest + Playwright regression tests |
| 🐞 **Automatic defect filing** | Deduplicated issues with full evidence and confidence labels |
| 🔁 **Self-growing regression pack** | Every bug an exploration run finds becomes a pytest test that fails while the bug is present; nothing else goes in the pack |
| 🖥️ **Accessible web app** | Start runs, watch them live and review evidence in the browser, built to WCAG 2.2 AA |
| 🛒 **Built-in Demo Shop** | A local practice target with five planted bugs, used to prove the agent finds real problems and reports no false ones |
| 📋 **QA reports with charts** | Exploratory and regression execution reports, test scripts and scenarios, and a defect and QA summary, as web pages in the app, on GitHub Pages and in the repository |
| 📈 **Live reporting** | Auto-updated README, per-build HTML reports, and a JSON feed for portfolio sites |

---

## 💻 Web app

`uv run exploratest serve` starts the Exploratest web app at **http://127.0.0.1:4500**. Choose a target and depth, tick the exploratory testing approaches to run (one at a time or **Select all**), follow the live log, and review each finding with its reproduction steps (each with its testing opportunity, expected and actual behaviour), screenshot and Playwright trace. AI-judged findings are marked *needs review*.

The **Regression pack** page lists one test for **every bug the exploration runs have found**, and nothing else. Tick the tests you want (or **Select all**) and run them; each test's result, duration and failure message appear on the run page. Each finding on a run page links to its regression test.

The **Schedules** page runs explorations and the regression pack automatically, on chosen days at as many times a day as you like (see [Scheduled and manual runs](#-scheduled-and-manual-runs)).

The **Reports** link opens the four QA report pages, with charts, for the runs in the app (see [QA reports](#-qa-reports)).

| Start a run by hand | Review findings and evidence |
|---|---|
| ![Start a run form with target, depth and a checkbox for each exploratory testing approach, plus Select all](docs/screenshots/web-new-run.png) | ![Run results with a findings table, evidence, steps to reproduce and a screenshot](docs/screenshots/web-run.png) |

| Choose regression tests to run |
|---|
| ![Regression pack page with a checkbox for each test, its tags, and Select all](docs/screenshots/web-regression.png) |

**Accessibility (WCAG 2.2 AA), verified by automated tests on every build:**
- axe-core scans of every view report **zero violations** in both **light and dark** colour schemes
- Fully **keyboard operable**: skip link, visible focus, logical order; focus moves to the new heading after navigation but never on first load
- Form errors use an **error summary** that links to each invalid field, with `aria-invalid` and described-by messages
- Status and severity use **text and symbols**, never colour alone; text contrast ≥ 4.5:1; targets at least 44 px
- Live progress and new findings are **announced to screen readers**; the page **reflows at 320 px** without horizontal scrolling
- Respects `prefers-color-scheme` and `prefers-reduced-motion`

### Desktop launcher

<img src="assets/exploratest.png" alt="Exploratest icon: a white compass needle on a blue circle" width="64" align="right">

On Windows, create an **Exploratest** shortcut with its own icon on your desktop:

```powershell
.\scripts\create-desktop-shortcut.ps1              # desktop only
.\scripts\create-desktop-shortcut.ps1 -StartMenu   # desktop and Start menu
.\scripts\create-desktop-shortcut.ps1 -Remove      # remove the shortcut(s)
```

Double-click it to start Exploratest and open it in **Google Chrome** (if Chrome is not installed, your default browser is used; create the shortcut with `-Browser default` to always use the default browser). If it is already running, the shortcut just opens it again instead of starting a second copy. The app runs in a minimised window; close that window to stop it. On any platform, `uv run exploratest app` does the same from a terminal.

**Security:** listens on 127.0.0.1 only; strict Content Security Policy and no framing; state-changing requests must be same-origin JSON; evidence downloads are confined to the run folder; one run at a time. API keys and storefront passwords stay in the server's environment and never reach the browser.

---

## ⏰ Scheduled and manual runs

Both kinds of run can be started **by hand at any time**, or **scheduled** to run automatically on chosen days, at as many times a day as you like.

| | Exploration runs | Regression runs |
|---|---|---|
| **By hand** | **New run** page, or `uv run exploratest explore` | **Regression pack** page, or `uv run exploratest regression` |
| **On a schedule** | **Schedules** page, or `uv run exploratest schedule add --run explore …` | **Schedules** page, or `uv run exploratest schedule add --run regression …` |
| **Run a schedule now** | **Run now** on the Schedules page | **Run now** on the Schedules page |

**A schedule** has a name, what to run, the days of the week, and one or more times of day:

- **Exploration:** target, depth, the approaches to run (or let the planner choose), and the decision maker. Leave the seed blank to explore differently on every run, or fix it to repeat the same heuristic run.
- **Regression:** the **whole pack**, read when the run starts, so tests for newly found bugs are included automatically (quarantined tests are left out), or only the tests you tick.
- **When:** any days (every day, weekdays, or chosen days) at any number of 24-hour times, for example *weekdays at 06:00, 12:30 and 18:00*.

**How scheduled runs behave**

- Schedules are kept in the SQLite database (`exploratest.db`), with each one's last run and status.
- They run while the web app is running: `uv run exploratest serve`, or the desktop shortcut. Times use the computer's local time zone.
- **One run at a time.** A run that falls due while another is going waits in a queue, then starts when the app is free. Several schedules due at the same minute run one after another.
- Runs missed while the app was closed are not made up when it starts again.
- **Pause** keeps a schedule without running it; **Resume** starts it again. **Edit** changes it; **Delete** removes it after you confirm.
- Every run shows who started it: *By hand*, or *Schedule: name*. The Runs page and each run page show this. A scheduled regression run with an empty pack is skipped, and the schedule says so.

| Schedules |
|---|
| ![Schedules page listing a regression schedule for weekdays at 06:00 and 18:30, its next run, and Run now, Pause, Edit and Delete buttons](docs/screenshots/web-schedules.png) |

**From the command line**

```bash
uv run exploratest schedule add --name "Regression twice a day" --run regression --at 06:00 --at 18:00
uv run exploratest schedule add --name "Weekday exploration" --run explore --target demo-shop --mode medium --days weekdays --at 09:30 --at 14:00
uv run exploratest schedule add --name "One bug, three times a week" --run regression --test "found/demo-shop/test_fp_701dbfcd.py::test_fp_701dbfcd" --days mon,wed,fri --at 07:00
uv run exploratest schedule list            # each schedule, when it runs next, and its last run
uv run exploratest schedule pause 2         # also: resume 2, remove 2
```

**In CI**, GitHub Actions runs the pipeline on a schedule too (`schedule:` in `.github/workflows/ci.yml`). The regression pack runs at 02:00 and 14:00 UTC; the full exploration runs at 02:00. Add more `cron` lines for more runs, and use **Run workflow** (`workflow_dispatch`) to start one by hand.

---

## 📋 QA reports

Four QA reports **for each target**, as web pages with an index: **[jfix1974qa.github.io/exploratest/qa-reports](https://jfix1974qa.github.io/exploratest/qa-reports/)** on GitHub Pages, the **Reports** link in the web app (`/qa-reports/`), and the [`reports/`](reports/index.html) folder. All three show the same pages, laid out like the [shopify-automation QA reports](https://jfix1974qa.github.io/shopify-automation/qa-reports/): figures in tiles, charts in cards with their data beneath, colour-coded badges, folded tables, and a card for every test case and defect. A Markdown copy of each report ([`reports/README.md`](reports/README.md)) reads on GitHub too.

| Page | What it shows |
|---|---|
| **Index** | Each target's own figures and reports: sessions, regression tests, passed, failed, defects and the QA verdict, with a link to each report and to the latest Allure report |
| **1. Exploratory automation execution report** | Execution of the AI exploratory sessions: figures, a donut of session results and pass rate, results by approach category (table and charts, with time), results per run, step results (actual against expected), bugs by severity, coverage of the approaches and areas with an approach traceability table, the slowest sessions, failed sessions, sessions stopped early, the regression tests each run added (and the tests around each bug), and the environment |
| **2. Regression automation execution report** | Execution of the regression pack: figures, a donut of the latest run, results by test type (bug tests and the tests around each bug) and by severity, results and pass rate per run, coverage by check with a defect traceability table (bug test result and the tests around it), the slowest, failed and skipped tests, each test's history, and the environment |
| **3. Test scripts and scenarios** | Every test case: a folded index, then a card for each regression script and each exploratory scenario (grouped by approach category), with its result badge, test steps, expected result, the steps executed in this run (Playwright code and actual result), the actual result, and for a regression script the tests around its bug |
| **4. Defect and QA summary** | The QA verdict and 8 quality gates (met or not met), defects by severity (with what each severity means), by area and by check, found and fixed over time, the defect register, then a card for every defect: severity and status badges, priority, type, area, environment, preconditions, steps to reproduce, expected and actual, screenshot evidence, the check's output, impact, possible cause, recommendation and acceptance criteria for closure. Ends with observations that are not defects, recommendations and scope |

**Separate for each target.** The Demo Shop and the Shopify store each have their own set of the four reports, in `reports/<target>/`, built only from that target's runs, tests, defects and [regression pack](#pack-versions-and-retired-defects). A regression run that covered both packs is divided between them. Choose the target at the top of the index to see its figures and reports. *All targets* on every report page goes back there.

**How the numbers are worked out:**
- **Exploratory sessions.** A session *passes* only when it finishes and finds no bug, and *fails* when it finds one. A session that got stuck or met a CAPTCHA before finding anything is *incomplete*: it says nothing about the approach, and the approach is not counted as covered.
- **Regression tests.** A test *fails* while its bug is present. A defect counts as **fixed** only when its test has failed, now passes, and no later exploration has found the bug again. A test that has never failed has not shown it can catch the bug, so that defect stays open. Tests around a bug are reported beside it but never decide whether the bug is fixed.
- **Pass rates** are over tests and sessions with a result: skipped tests, and sessions that were incomplete or stopped with an error, are shown but not counted.
- **QA verdict.** When fewer than half of the latest run's sessions finished and no serious defect is open, the verdict is *Not enough evidence*. The Demo Shop is a *practice target* and gets no release verdict: explorations test its version with planted bugs, and regression tests its fixed version.
- **Possible causes** are typical for the kind of check that found the bug, and say so. Nothing is presented as an investigated root cause.
- **Shopify's own scripts.** Console errors that come only from the platform's analytics, wallet and login scripts are observations, not defects. The store cannot change them, and this tool causes some of them by blocking the analytics they send.
- **AI-judged findings.** These are listed as *needs review* until a tester confirms them.

**Charts:**
- **Light and dark.** Charts follow the reader's light or dark colour scheme.
- **Accessible.** Every chart has a text description and its data in a table beneath it, and colour is never the only cue.
- **Colour-blind safe.** The colours are checked for colour-vision deficiency.

**How the reports are kept up to date:**
- **Web app.** The report pages are rebuilt after every run in the app.
- **CI.** Every build of `main` and every scheduled build runs `exploratest report`. That adds the build's runs to `reports/data/history.json`, so the trends carry across builds, commits the updated reports, and publishes the pages to GitHub Pages under `qa-reports/`, beside the Allure report.
- **By hand:**
  ```bash
  uv run exploratest report                       # from the web app's runs and the CLI's output folders
  uv run exploratest report results exploratest-out --out reports
  uv run python scripts/sample_reports.py         # rebuild reports/ from fresh Demo Shop runs
  ```

The reports in the repository start from the sample release cycle in `scripts/sample_reports.py`. It runs three explorations of the buggy Demo Shop, which find 6 bugs and build a pack of 37 tests: 6 bug tests and 31 tests around them. Against the buggy shop all 6 bug tests fail, and so do most of the tests around them (about 22 of 31), which shows how far each bug reaches. Against the fixed shop all 6 bug tests pass, so every defect is verified fixed, and 30 of the 31 tests around them pass (one is skipped because the page no longer offers its step). Finally an exploration of the fixed shop finds nothing.

| Defect and QA summary page |
|---|
| ![Defect and QA summary page: the QA verdict, the quality gates chart and table, with the navigation to the other reports](docs/screenshots/web-reports.png) |

---

## 🔁 The exploratory testing loop

Every charter runs as one **session**: a LangGraph loop of five stages, repeated until a stopping condition is reached.
Playwright gives the AI the ability to interact with the website; the AI decides what to test, what should happen, and whether it did.

```mermaid
flowchart TB
    A["<b>1. AI analyses application</b><br/>Observes the page and application state, notes risks,<br/>follows up unusual behaviour, identifies the next testing opportunity"]
    G["<b>2. Generate test action</b><br/>Selects an exploratory test action and states the expected behaviour"]
    E["<b>3. Playwright executes</b><br/>Interacts with the application"]
    V["<b>4. AI evaluates results</b><br/>Compares actual behaviour with expected behaviour and business rules"]
    R["<b>5. Record findings</b><br/>Defect candidates: reproduction steps, screenshots, logs, network"]
    S{{"Stopping condition reached?"}}
    A --> G --> E --> V --> R --> S
    S -- no --> A
    S -- yes --> END(["Session ends"])
```

| Stage | What happens | With an OpenAI key | Without a key (offline, reproducible) | Code |
|---|---|---|---|---|
| **1. Analyse** | Reads the page (interactive elements by role and name, visible text) and the application state behind it, notes the page's risky areas, and identifies the most valuable next thing to test for the charter. A lead (earlier unusual behaviour) on this page comes first | The model names the opportunity: an untested feature, input, state change or risky area | Rules: untested inputs on this page first, then pages not yet visited, then state changes (back, repeat, change amounts) | `analysis.py`: `LlmAnalyser`, `RuleAnalyser` |
| **2. Generate test action** | Chooses one action (click, fill, go to a page, go back, or stop) that pursues the opportunity, and states the behaviour a correct application would show | The model returns the action and its `expected` behaviour as JSON | The seeded heuristic decider (boundary values, invalid input, charter-matched input sets) chooses by its own strategy; the expected behaviour comes from rules, e.g. *"Opens /about without errors."* | `deciders.py`, `analysis.expected_for` |
| **3. Playwright executes** | Carries the action out in a real browser, with locators scoped to page regions, and records it as replayable Python Playwright code | Same | Same | `browser_agent.py` |
| **4. Evaluate results** | The deterministic checks run (console errors, page errors, HTTP 5xx, broken links, axe, cart maths), then the actual behaviour is compared with the expected behaviour and the target's business rules: **as expected**, **unexpected** or **unclear**. Unusual behaviour no check reports becomes a lead | The model compares the page and state before and after with the expectation and the business rules, and may report a bug the checks cannot see (wrong data, lost input, misleading message), naming the rule it breaks | Rules compare facts the browser reports: what the checks found (and which business rule that breaks), failed or slow requests, where a link led, what a field holds | `oracles.py`, `analysis.py`: `LlmEvaluator`, `RuleEvaluator` |
| **5. Record findings** | Each new problem becomes a **defect candidate**: a fingerprint, the business rule broken, expected and actual, a full-page screenshot, the steps that reproduce it, the network requests and console messages of the step, the application state, the Playwright trace and the network log (HAR), written as a Markdown report ready to file. Every stage is written to the session log | Same | Same | `session.py` |

### What the agent can do

| # | Ability | How | Where to see it | Code |
|---|---|---|---|---|
| 1 | **Observe the page and the application state** | Every turn reads the page's interactive elements (role, name, value, limits, links) and visible text, and the state behind it: cookie names (never values), `localStorage` keys, and the target's state endpoints (`state:` in the profile, e.g. the basket from `/cart.js`) | Session log `observe` and `state` lines; *Application state* on each finding | `investigation.read_state`, `browser_agent.observe` |
| 2 | **Identify risks and unusual behaviour** | Risks: quantity and amount inputs, discounts, payment and order controls, destructive actions, prices next to editable inputs. Unusual behaviour: an unexpected or unclear verdict, failed requests, 4xx answers, requests slower than 3 s, console warnings, a basket that changes on navigation alone | Session log `risks` and `unusual` lines; *Unusual* on each step | `investigation.page_risks`, `unusual_behaviour`, `EvidenceRecorder` |
| 3 | **Choose an exploratory action** | The analyse stage names the opportunity; the decider picks a click, fill, go to or back, with boundary values and charter input sets, and states the expected behaviour | *Opportunity* and *Expected* on each step | `analysis.py`, `deciders.py` |
| 4 | **Execute it with Playwright** | A real Chromium browser; locators scoped to page regions; every step recorded as replayable Python Playwright code; other hosts blocked | The Playwright code of each step; the trace | `browser_agent.execute` |
| 5 | **Compare with the business rules** | Each target profile lists its business rules in plain words, and which checks verify each one. A deterministic finding names the rule it breaks; the OpenAI evaluator judges every step against all the rules, including those no check covers (clear error messages, a basket kept across refreshes, one order only) | *Business rule broken* on each finding | `config.BusinessRule`, `analysis.py` |
| 6 | **Capture screenshots, logs and network evidence** | Every step's network requests (method, path, status, time) and console messages are kept; each finding gets a full-page screenshot, the step's network and console lines, the application state, the Playwright trace, the HAR and the session log | The finding page in the web app; the defect candidate | `investigation.EvidenceRecorder`, `session.py` |
| 7 | **Decide what to investigate next** | Unusual behaviour no check reports becomes a **lead**: the page it happened on and the field behind it. When the agent is back on that page, the analyse stage follows the lead first, and the decider tries values not yet tried in that field (2 tries a lead, 3 leads at most). A problem already reported is not a lead: it is a defect candidate | Session log `unusual … → lead` and `Investigate unusual behaviour …` lines | `investigation.Lead`, `take_lead`, `deciders.HeuristicDecider` |
| 8 | **Produce a defect candidate with reproduction steps** | `sessions/<charter>/defects/<fingerprint>.md`: ID, severity, status (confirmed by a check, or AI judgement needing review), page, business rule broken, expected and actual, a table of steps to reproduce (plain words, Playwright code, expected, actual), details, and links to all the evidence. Deterministic candidates also become pytest regression tests | *Download the defect candidate report* on each finding in the web app | `investigation.defect_candidate` |

The business rules for the Demo Shop and the Shopify store are in their `profile.yaml`:

```yaml
state:
  cart: /cart.js
business_rules:
  - { id: total-never-negative, rule: "A basket total is never negative.", checked_by: ["cart-math:total-not-negative"] }
  - { id: no-server-errors, rule: "Customers never meet a server error: invalid input gets a clear message instead.", checked_by: [http-5xx] }
  - { id: basket-kept, rule: "The basket keeps its items, quantities and discounts across refreshes and navigation." }
  # … 11 rules in all; a rule without checked_by is judged by the OpenAI evaluator only
```

**Stopping conditions.** A session ends when the first of these happens. The reason is shown in the web app, the run log and the Allure report.

| Status | Stopping condition |
|---|---|
| `completed` | Step budget used (`steps_per_charter` in the target profile) |
| `out-of-time` | Time budget used (`minutes_per_charter`) |
| `stopped-by-agent` | The AI decided the charter was covered |
| `stuck` | 5 actions in a row could not be done, after loading the page again up to 3 times to clear what was in the way |
| `blocked-captcha` | A CAPTCHA appeared: testing never bypasses bot protection |
| `error` | The session failed; the run goes on with the next charter |

**Two kinds of finding.**
- **Deterministic findings** come from the checks. They are reproducible, so each one is turned into a pytest regression test automatically.
- **AI-judged findings** (oracle `ai-judge`) come from the evaluate stage. They are labelled *AI judgement, needs review*, include the expected and actual behaviour, and **never** enter the regression pack automatically: a human confirms them first. When a check already explains a problem, the AI does not report it again.

**Fallbacks.** If an OpenAI reply is unusable (an API error, invalid JSON, an unknown element, an off-site link), that stage uses its offline rules for that step and the run log says so. Offline runs (no API key) use rules for every stage and are fully reproducible with `--seed`. With a key, each step makes three model calls: analyse, generate and evaluate.

**Where to see each turn of the loop**

- **Web app:** each reproduction step shows its *Opportunity*, *Expected*, *Actual* (with the verdict, and whether AI or rules judged it) and any *Unusual* behaviour. Each finding shows the business rule broken, expected and actual, the application state, the network and console lines of the step, and a download of the defect candidate report. The Sessions table shows why each session stopped and links to its session log.
- **Allure report:** every step is one turn of the loop, with *Analyse*, *Generate test action*, *Playwright executes*, *Evaluate results* and *Record findings* as sub-steps, and expected, actual and verdict as parameters. The session log is attached.
- **Session log:** `sessions/<charter>/session.log` in the run folder, one line per stage:

```text
[    0.5s] step   1 observe  state: cart: 0 item(s) in 0 line(s), subtotal 0.00, total 0.00
[    0.5s] step   1 risks    email input: validation and injection ("email"); prices shown next to editable inputs: calculation integrity
[    0.5s] step   1 analyse  http://127.0.0.1:4400/ — Untested input on / ("unnamed field"): use landmark / garbage collector's tour with boundary, invalid and unusual values.
[    0.5s] step   1 generate click: visit unexplored link "About" — expected: Opens /about without errors.
[    0.5s] step   1 execute  ok page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
[    0.7s] step   1 evaluate unexpected (rules): Uncaught TypeError: Cannot read properties of undefined (reading 'render') — The deterministic checks reported a problem after this step.
[    0.8s] step   1 record   defect candidate fp-09d9869d sev-medium Uncaught TypeError: Cannot read properties of undefined (reading 'render'); breaks: Pages work without script errors; sessions/landmark-navigation/defects/fp-09d9869d.md
[    3.5s] step  11 unusual  unclear: GET /shipping answered 404 → lead: investigate /newsletter
[    4.1s] step  14 state    cart changed: 1 item(s) in 1 line(s), subtotal 35.00, total 35.00 → 1 item(s) in 1 line(s), subtotal 35.00, total 25.00
[   13.8s] step  60 stop     Step budget used (60 steps).
```

This excerpt is shortened, with lines from more than one session of an offline run (the `unusual` and `state` lines come from other charters). In offline runs the rules' analysis is mostly advice: the seeded decider keeps its own strategy so benchmark runs stay reproducible (here it chose a link rather than the input the analysis pointed at), but it does follow a lead to the field behind unusual behaviour. With an OpenAI key, the decider is given the opportunity and pursues it.

---

## 🏗️ Architecture

### System overview

```mermaid
flowchart TB
    subgraph Inputs
        CAT[Test catalogue<br/>catalog/*.yaml]
        PROF[Target profile<br/>targets/*/profile.yaml]
        MAP[App map<br/>crawler + OpenAPI]
        DIFF[Git diff]
    end

    subgraph Orchestrator["LangGraph orchestrator"]
        PLAN[Planner<br/>risk-ranked charters]
        Q[(Charter queue)]
        subgraph Session["Exploratory testing loop (one session per charter)"]
            OBS[1. Analyse<br/>next testing opportunity]
            DEC[2. Generate test action<br/>+ expected behaviour]
            ACT[3. Playwright executes]
            ORA[4. Evaluate<br/>checks → AI expected vs actual]
            REC[5. Record findings]
        end
    end

    LLM[[LLM API]]
    PW[Playwright<br/>UI · API · chaos]
    AUT[(Application under test)]

    subgraph Outputs
        EVD[Evidence<br/>trace · HAR · screenshots · video]
        MIN[Repro minimiser + dedupe]
        BUG[Defect tracker]
        REG[Regression pack]
        REP[Reports · README · portfolio feed]
    end

    MEM[(Memory &<br/>coverage store)]

    CAT & PROF & MAP & DIFF --> PLAN --> Q --> OBS
    OBS --> DEC --> ACT --> ORA --> REC
    REC -- no stopping condition --> OBS
    ACT <--> PW <--> AUT
    PLAN -.-> LLM
    OBS -.-> LLM
    DEC -.-> LLM
    ORA -.-> LLM
    REC -- finding --> EVD --> MIN
    MIN --> BUG
    MIN --> REG
    MIN --> REP
    REP --> MEM --> PLAN
```

### Components

| Component | Responsibility |
|---|---|
| **Catalogue** | Every exploratory technique as data: technique, applicable areas, inputs, oracle |
| **Target profile** | Per-target rules: allowed hosts, personas, invariants, permitted test types, seed and reset scripts |
| **App mapper** | Crawls screens, forms, roles and endpoints into a state graph |
| **Planner** | Matches map nodes with catalogue entries, ranks by risk, writes charters with budgets |
| **Executors** | UI agent, API agent, accessibility and performance agent, chaos agent, each with persona support |
| **Oracles** | Deterministic checks (console, network, axe, Lighthouse, business invariants) plus a confidence-scored LLM judge |
| **Repro minimiser** | Shrinks a failing trace into the shortest deterministic pytest test |
| **Dedupe** | Fingerprints findings (error signature + location + oracle) so each bug is filed once |
| **Reporter** | Files issues, opens regression-test PRs, publishes reports and the build feed |
| **Memory** | Charters run, states visited, bugs found; drives coverage-gap targeting |

---

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Language | **Python** 3.12+ (managed with uv, typed with pydantic and mypy) |
| Browser automation | **Playwright** for Python: gives the AI the ability to interact with the website (it reads each page, then clicks, types and navigates for the agent), plus tracing, HAR capture and route interception |
| AI reasoning and decisions | **OpenAI API** (JSON-mode chat completions, validated with pydantic; offline heuristic fallback) |
| Agent workflow | **LangGraph**: a `StateGraph` session loop of observe → decide → act → check |
| Test execution | **pytest**: the regression pack, the unit and integration suites, and the plugin that runs them from the CLI and web app |
| Test history and findings | **SQLite**: every run, finding, bug and regression result, with each bug's history across builds |
| Test reporting | **Allure**: exploration sessions (steps, screenshots, traces) and regression results in one report |
| Accessibility | axe-core (injected into the page by Playwright) |
| Performance | Lighthouse CI |
| API fuzzing | Schemathesis (OpenAPI-driven), `fast-check` (property-based testing) |
| Security | OWASP ZAP (passive on third-party platforms, active only on owned targets) |
| Load | k6 (owned targets only) |
| Test data | `@faker-js/faker`, Big List of Naughty Strings |
| LLM observability | Langfuse |
| Reporting | Allure, auto-generated README, JSON build feed |
| Web app | Python standard-library server, vanilla JavaScript UI, server-sent events for live progress |
| Unit & integration tests | pytest, Playwright, axe-core, ruff, mypy |
| CI/CD | **GitHub Actions** + GitHub Pages |
| Defect tracking | GitLab issues (self-hosted CE) via REST API |

---

## 🤖 The AI element

AI is used in **five places**. Three of them are stages of the [exploratory testing loop](#-the-exploratory-testing-loop), which runs today; each has offline rules as a fallback, and guardrails so the output is trustworthy.

| Where | What the AI does | Guardrail |
|---|---|---|
| **1. Planning** *(roadmap)* | Turns the app map, git diff and catalogue into risk-ranked charters (*"Explore X with Y to discover Z"*) | Fixed catalogue; budgets per session; allowed-host list |
| **2. Analysis** (loop stage 1) | Reads the page and what has been tried, and identifies the next testing opportunity | Bounded by the charter's mission and its step and time budgets |
| **3. Test action generation** (loop stage 2) | Chooses the next action, like a human tester, and states the behaviour it expects | Action allow-list; only elements on the page; stays on allowed hosts; never enters real credentials; stops on CAPTCHA |
| **4. Evaluation** (loop stage 4) | Compares actual behaviour with expected behaviour and judges subjective problems: wrong data, misleading messages, broken flows (FEW HICCUPPS) | Deterministic checks run first and take precedence; AI findings are labelled *needs review* and never enter the regression pack without a human |
| **5. Test generation** | Converts findings into deterministic pytest + Playwright tests | Only deterministic findings; one test per fingerprint; never overwrites a reviewed test; new tests arrive as a PR |

### Example from the project

> The block below is **replaced automatically** with a real showcase from the latest exploration run (`exploratest-out/showcase.json`). Until the first run it shows the format, using an **illustrative example** from the Shopify target.

<!-- EXPLORATEST:AI-EXAMPLE:START -->
**🧭 Charter** *(illustrative example)*
> Explore **cart discounts** with **boundary quantities and stacked codes** to discover **incorrect totals**.
> Persona: `bargain-hunter` · Budget: 40 steps / 10 min · Oracles: `cart-math`, `console`, `network`

**🔍 Agent reasoning (abridged)**
```text
[analyse]  Cart: 1 × "Canvas Tote" £20.00, discount field untested. SAVE10 is a fixed £10 discount:
           does it survive the cart dropping below the minimum spend?
[generate] fill "Discount code" = "SAVE10", click "Apply"      expected: subtotal £10.00
[evaluate] as expected
[generate] fill "Quantity" = "0"                                expected: cart empties, discount removed
[evaluate] unexpected: cart empty, but the banner still says "SAVE10 applied −£10.00"
[generate] go to /products/canvas-tote, click "Add to cart"     expected: subtotal £20.00 (below min spend)
[evaluate] cart-math check: expected £20.00, actual £10.00 → ❌ INVARIANT VIOLATION
[record]   finding fp-3c91a2, screenshot, trace, 6 reproduction steps
```

**🐞 Finding**: `sev-high` · oracle `cart-math` (deterministic) · fingerprint `fp-3c91a2`
> Discount below its minimum spend stays applied after the cart is emptied and refilled.

**🧪 Generated regression test**
```python
BUG = Bug(
    fingerprint="fp-3c91a2",
    title="Discount below its minimum spend stays applied after the cart is emptied and refilled",
    target="shopify-store",
    oracle="cart-math",
    rule="discount-min-spend",
    severity="sev-high",
    start="/products/canvas-tote",
)


@pytest.mark.bug(fingerprint="fp-3c91a2", severity="sev-high", oracle="cart-math", target="shopify-store")
def test_fp_3c91a2() -> None:
    with bug_replay(BUG) as page:
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.goto("/products/canvas-tote")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
```
<!-- EXPLORATEST:AI-EXAMPLE:END -->

---

## 🧪 Test strategy

### Objectives
- Find **high-impact defects that scripted tests miss**, especially in money, authentication and state-heavy flows.
- Turn every confirmed defect into a **deterministic regression test**.
- Grow regression coverage **continuously**, guided by measured coverage gaps.
- Keep the pipeline **trustworthy**: low false-positive rate, no flaky gates.

### Approach
| Technique | How Exploratest applies it |
|---|---|
| **Session-based test management** | Each charter is a time- and step-boxed session with notes, evidence and a debrief summary |
| **Risk-based testing** | Charters ranked by change impact (git diff), defect history and business criticality |
| **Touring heuristics** | Money, landmark, FedEx, saboteur, antisocial, obsessive-compulsive tours and more |
| **Coverage model (SFDIPOT)** | Structure, Function, Data, Interfaces, Platform, Operations, Time |
| **Oracle heuristics (FEW HICCUPPS)** | Used by the LLM judge to recognise inconsistencies |
| **Regression focus (RCRCRC)** | Recent, Core, Risky, Configuration-sensitive, Repaired, Chronic |
| **Persona-based testing** | Novice, power user, admin, attacker or fraudster, screen-reader user |
| **Boundary values & equivalence classes** | Generated inputs, naughty strings, property-based data |

### Exploratory testing approaches

Exploratest has 20 exploratory testing approaches. Each is a charter in [`catalog/charters.yaml`](catalog/charters.yaml), numbered by its place in that file. An approach runs on a target only if the target's profile includes its area, and every session also gets the AI evaluator's expected-versus-actual judgement.

| # | Approach | What it explores | Runs on | Checked today |
|---|---|---|---|---|
| 1 | **Cart quantity boundaries** | Explore cart line quantities with boundary and invalid numbers to discover crashes or wrong totals. | Both | ✅ |
| 2 | **Discount code lifecycle** | Explore discount codes with valid and invalid codes while changing and emptying the cart to discover incorrect totals or stale discounts. | Both | ✅ |
| 3 | **Checkout form inputs** | Explore the checkout form with unusual names and emails to discover crashes, injection or unclear errors. | Demo Shop | ✅ |
| 4 | **Landmark tour of every page** | Explore every reachable page and link with systematic navigation to discover broken links, script errors and server errors. | Both | ✅ |
| 5 | **Accessibility sweep** | Explore each page and form with automated accessibility scans to discover missing labels, contrast and ARIA problems. | Both | ✅ |
| 6 | **Newsletter sign-up** | Explore the footer newsletter form with invalid and edge-case emails to discover crashes or missing validation. | Both | ✅ |
| 7 | **Basket persistence** | Does the basket survive refreshes, browser restarts and login/logout? | Both | ◐ refreshes and revisits; browser restarts and login/logout planned |
| 8 | **Multiple browser sessions** | What happens when the same customer changes their basket in two tabs? | Both | ◐ one tab today; a second tab is planned |
| 9 | **Stock race conditions** | Can two customers purchase the final available item? | Demo Shop | ◐ one customer today; a second concurrent customer is planned |
| 10 | **Interrupted checkout** | What happens if the browser closes, connection drops or checkout is refreshed? | Demo Shop | ◐ refreshes and abandoned steps; dropped connections planned (network chaos) |
| 11 | **Back-button behaviour** | Can users return through checkout without losing data or creating duplicate orders? | Demo Shop | ◐ the agent uses the back button and errors and cart maths are checked; lost-data and duplicate-order checks planned |
| 12 | **Price calculation integrity** | Do subtotals, tax, shipping and discounts remain mathematically consistent? | Both | ◐ the cart maths check verifies lines, subtotal, discounts and total; tax and shipping checks planned |
| 13 | **Product variant switching** | Do price, stock, images and SKU update correctly when variants change? | Shopify | ◐ errors checked; variant-consistency check planned |
| 14 | **Session expiry** | What happens when a customer session expires during checkout? | Demo Shop | ◐ forced session expiry planned |
| 15 | **API/UI consistency** | Does the displayed basket match the underlying API or stored order data? | Both | ◐ the cart maths check verifies the stored basket (/cart.js) adds up; comparing it with the page is planned |
| 16 | **Error recovery** | Can users recover from failed payments, validation errors and server errors? | Both | ◐ validation and server errors checked; failed payments need a test payment gateway (planned) |
| 17 | **Mobile usability** | Do menus, forms, product pages and checkout work on smaller screens? | Shopify | ◐ desktop viewport today; mobile viewports planned |
| 18 | **Privacy and consent** | Are cookies, marketing consent and customer data handled correctly? | Shopify | ◐ errors and accessibility checked; a consent and cookie check is planned |
| 19 | **Search resilience** | How does search behave with misspellings, unusual characters and extremely long queries? | Shopify | ✅ with its own search queries |
| 20 | **Duplicate order prevention** | Can repeated clicks or refreshes accidentally create duplicate orders? | Demo Shop | ◐ errors checked; a duplicate-order check is planned |

✅ the approach's question is covered by deterministic checks. ◐ the session explores the question with one desktop browser and the checks that exist today; the rest needs the capability named, on the [roadmap](#-roadmap).

**Where each approach runs:**
- **Checkout approaches (3, 9, 10, 11, 14, 20)** run on the Demo Shop only. Shopify's checkout is hosted by Shopify itself, which is out of scope.
- **Shopify-only approaches (13, 17, 18, 19)** need features the Demo Shop doesn't have: variants, search, a consent banner and a mobile layout.

### The five testing categories

The AI exploratory testing framework organises the 20 approaches into five main testing categories. Each charter's `category` says which one it belongs to, and the web app's New run page groups the approaches under these headings.

| Category | Covers | Approaches |
|---|---|---|
| **1. Functional exploration** | Cart, discounts, checkout, newsletter, product pages and customer accounts. | 2 Discount code lifecycle, 6 Newsletter sign-up, 7 Basket persistence, 13 Product variant switching |
| **2. Boundary and negative testing** | Invalid inputs, extreme quantities, unusual characters, missing data and unexpected combinations. | 1 Cart quantity boundaries, 3 Checkout form inputs, 19 Search resilience |
| **3. Navigation and usability** | Page traversal, accessibility, mobile behaviour, browser compatibility and broken links. | 4 Landmark tour of every page, 5 Accessibility sweep, 11 Back-button behaviour, 17 Mobile usability |
| **4. Resilience and integration** | API/UI consistency, interrupted transactions, session expiry, stock conflicts and error recovery. | 8 Multiple browser sessions, 9 Stock race conditions, 10 Interrupted checkout, 14 Session expiry, 15 API/UI consistency, 16 Error recovery |
| **5. Security and data integrity** | Injection probes, privacy, customer data, pricing accuracy and duplicate transactions. | 12 Price calculation integrity, 18 Privacy and consent, 20 Duplicate order prevention |

**Gaps in the categories:** customer accounts (functional) and browser compatibility (navigation) have no approach yet; the agent runs Chromium only today.

### Test types
| Type | Tools | Gate? |
|---|---|---|
| UI functional (exploratory + regression) | Playwright | Regression: ✅ blocks merge |
| API functional, contract and authorisation | Playwright API, Schemathesis | Regression: ✅ |
| Accessibility (WCAG 2.2 AA) | axe-core, keyboard sessions | Critical violations: ✅ |
| Performance budgets | Lighthouse CI | ⚠️ warn |
| Visual | Playwright screenshots | ⚠️ warn |
| Security (owned targets) | OWASP ZAP, authorisation probes | Nightly |
| Resilience / network chaos | Playwright routing | Nightly |
| Load (owned targets) | k6 | Release only |

### ✅ In scope
- **Shopify storefront (phase 1):** theme (Liquid, JS, CSS), installed apps, product and variant data, cart, discounts, gift cards, shipping zones, taxes, markets and currencies, customer accounts, search and filters, checkout using **test payment modes only**, accessibility, mobile layouts, SEO basics.
- Cross-browser (Chromium, Firefox, WebKit) and mobile viewports.
- Automatic defect filing and regression-pack generation.

### ❌ Out of scope
- **Shopify's own platform:** hosted checkout internals, infrastructure, APIs beyond our store. No load testing, active security scanning or fuzzing of Shopify endpoints.
- **Bypassing CAPTCHAs or bot protection**, on any target.
- **Production environments** and **real customer, payment or personal data**.
- **Real payments.** Only gateway test modes and published test card numbers.
- Native mobile apps (planned later via Appium or Maestro).
- Formal certification (PCI DSS, SOC 2) and penetration testing beyond automated scanning.
- Unit testing of application code (owned by development teams).

### Entry & exit criteria
| | Criteria |
|---|---|
| **Entry** | Target deployed to an isolated environment, seed data loaded, profile configured, regression pack green on the base build |
| **Exit (per build)** | Regression pack passes; no open `sev-critical` deterministic findings; exploration budget consumed; report published |
| **Exit (per release)** | All `sev-high` and above triaged; accessibility critical violations = 0; performance budgets met |

### Oracles
1. **Deterministic** (auto-filed): console errors, HTTP 5xx, unhandled exceptions, axe violations, performance budgets, broken links, **business invariants** (e.g. `subtotal = Σ(price × qty) − discounts`, `balance = opening + Σ transactions`, *no money created by a transfer*).
2. **Differential:** previous build, another browser, another role.
3. **LLM judge** (`needs-triage`): subjective quality issues, always with cited evidence.

### Defect management
- Each finding is **fingerprinted** and searched before filing. A repeat adds a comment with the new evidence instead of a duplicate issue.
- Issues include steps, expected vs actual, environment, oracle and confidence, a **trace, HAR, screenshots and video**, and the **repro test**.
- Labels: `exploratest`, `sev-*`, `area-*`, `oracle-*`, `fp-<hash>`, `needs-triage` or `confirmed`. Security findings are **confidential**.
- When an issue is closed, its repro test re-runs automatically and the issue **reopens** if the test still fails.

### Regression pack: every bug becomes a test
```text
exploration run ─▶ bug found (fingerprint fp-1a2b3c4d) ─▶ tests/regression/found/<target>/test_fp_1a2b3c4d.py
                                                                 │
              replays the agent's steps, then re-runs the oracle that found the bug
                                                                 │
                         bug still there ─▶ ✗ fails      bug fixed ─▶ ✓ passes; retired after 3 passing runs in a row
```
- **Only found bugs go in the pack**, with [tests around each one](#tests-around-each-defect). Every deterministic finding from a run is turned into a test automatically at the end of the run (`uv run exploratest harvest --in <run folder>` does the same for an earlier run). There are no hand-written tests in it.
- **One test per bug.** Tests are named by the bug's fingerprint, so finding the same bug again adds nothing, and a test you have reviewed or edited is never overwritten.
- **Faithful replays.** The test replays the steps the agent actually took (as readable Python Playwright code) and asks the same oracle (console, page errors, HTTP 5xx, broken links, axe, cart maths) whether the bug is back. Locators are scoped to page regions so a fix elsewhere on the page does not break the replay.
- **Verified both ways:** an integration test explores the Demo Shop with its 5 planted bugs, generates the 6 tests, and checks that all 6 **fail** with the bugs on and all 6 **pass** on the fixed shop.
- Demo Shop tests run against its fixed version (the bugs are "fixed"); set `DEMO_SHOP_BUGS=on` to watch them fail. In CI, new tests arrive as a pull request for review.
- **History in SQLite.** Every run is recorded in `exploratest.db`: when each bug was first and last seen, how often, and its regression test's latest result, so the Regression pack page shows whether a bug is still open or fixed.

A generated test looks like this:

```python
from exploratest.regression_runtime import Bug, bug_replay

BUG = Bug(
    fingerprint="fp-b69492be",
    title="Broken link: /shipping returns 404",
    target="demo-shop",
    oracle="broken-links",
    rule="404",
    severity="sev-medium",
    start="/",
    charter="landmark-navigation",
    # ...plus the run it came from and when it was found
)


@pytest.mark.bug(fingerprint="fp-b69492be", severity="sev-medium", oracle="broken-links", target="demo-shop")
def test_fp_b69492be() -> None:
    with bug_replay(BUG) as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
```

#### Tests around each defect

A bug rarely lives alone, and a fix can break what is next to it. So beside each bug's test, the harvest writes `test_<fingerprint>_around.py`: tests for what the bug, or its fix, may affect. Each changes one thing about the steps that revealed the bug.

| Test | What it changes | Checks watching | Why |
|---|---|---|---|
| **Neighbouring values** (up to 4) | The value that triggered the bug, replaced by its neighbours: numbers on either side, zero and negative (`999999` → `999998`, `1000000`, `0`, `-1`); text in other shapes (`SAVE10` → `save10`, `" SAVE10 "`, `SAVE10SAVE10`, empty) | The bug's check | The same fault often covers a range, and a fix for one value can miss the next |
| **Repeated** | The steps done twice in a row | The bug's check | State left by the first pass (a stale discount, a cart line) is where fixes break |
| **Refresh and back** | The page reloaded, then the browser's back button, after the steps | The bug's check | Totals and messages must survive a reload and history navigation |
| **Every check** | Nothing: the same steps | Every check of the target (server errors, script errors, console, broken links, accessibility, cart maths) | A fix in one place can cause a different problem on the same path |

- The trigger is the last exploratory value the agent entered (not one of its valid filler values). A bug with no value to vary gets the other tests; a bug found on the first page gets *refresh and back* and *every check*.
- A test **fails** if any problem shows up, not only the original bug. A variant the page no longer offers (a button that has gone) is **skipped** after 5 seconds, never passed.
- They are tagged `@around` (bug tests are `@bug`), named `[fp-…] <bug> — around: <what changed>` on the Regression pack page and in Allure, and counted in the exploratory execution report.
- Bugs harvested before these tests existed get them the next time they are harvested: `uv run exploratest harvest --in <run folder>`.
- **Verified both ways:** on the Demo Shop's 4 interaction bugs, all 30 tests (4 bug tests, 26 around them) pass on the fixed shop. With the bugs on, the around tests found more of the same faults: quantities `999998` and `1000000` also give the server error first found with `999999`. The benchmark checks that no test around a bug fails on the fixed shop.

#### Pack versions and retired defects

Each target has its own regression pack (the Demo Shop's is `demo-shop`, the Shopify store's is `shopify-store`), with its own version number, archive and passing counts: a change to one never touches the other. Two business rules version them:

1. **A new defect is added:** the previous pack is archived, and a new version is created with the defect and its tests.
2. **A defect and its tests have passed 3 regression runs in a row:** they are removed, the previous pack is archived, and a new version is created without them.

| Change | Version | Example |
|---|---|---|
| Defects retired | First number goes up | `1.4.0` → `2.0.0` |
| Defects added | Second number goes up | `1.3.0` → `1.4.0` |
| Only tests around a defect already in the pack added | Third number goes up | `1.4.0` → `1.4.1` |

- **Where it is kept.** `tests/regression/found/<target>/pack.json` lists every version of that target's pack: what was added or retired, when, and by which run. `tests/regression/archive/<target>/regression-pack-<target>-v<version>.zip` is the whole pack as it was.
- **Adding tests back by hand.** *Add tests from earlier runs* on the Regression pack page lists every defect that earlier versions had and the pack no longer does. Tick the ones you want and they go back in with all their tests, as a new version (`1.4.0` → `1.5.0`). On the command line: `uv run exploratest pack --archived`, then `uv run exploratest pack --add demo-shop/fp-b69492be`. The count of passing runs starts again, so a defect added back is retired after 3 more passes in a row.
- **What counts as a pass.** The bug's own test passed and no test around it failed. A test around it that was *skipped*, because the page no longer offers that variant, does not stop the defect being retired. A failure starts the count again.
- **Part runs.** A run with only some of a defect's tests does not count towards the three, but a failure in it starts the count again.
- **A bug that comes back.** If an exploration finds a retired defect again, it is added again as a new version, and its count starts from zero.
- **Schedules** that run chosen tests leave out any that have been retired.
- **Running one pack.** Choose the target on the Regression pack page, choose its pack in a schedule, or use `uv run exploratest regression --target demo-shop`. A schedule or command with no target runs every pack; each pack's results and versions are still kept apart.
- **Where to see it.** The Regression pack page (choose a target: current version, each defect's count, and every version with its archive to download), the regression execution report, and `uv run exploratest pack`.
- **In CI** the run history is not kept between builds, so CI adds defects as new versions but does not retire them. Retiring happens where the history database is: the web app and command line.

### Metrics
Defects found (by severity and oracle) · false-positive rate · regression tests promoted · pack pass rate · flaky rate · catalogue coverage · mean time to repro.

---

## 🚀 CI/CD pipeline

Powered by **GitHub Actions** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

```mermaid
flowchart LR
    B[build] --> R[regression<br/><b>hard gate</b>]
    R --> E[explore<br/>non-blocking]
    E --> H[harvest<br/>issues + test PR]
    R --> P[publish<br/>Pages report]
    E --> P
    P --> U[update README,<br/>QA reports + build feed]
```

| Trigger | Regression | Exploration | Harvest |
|---|---|---|---|
| **Pull request** | Smoke + affected areas | Short (≈10–15 min), changed areas only | ✗ |
| **Push to `main`** | Full pack | Medium | ✅ |
| **Schedule, 02:00 UTC** | Full pack | **Full catalogue**, all personas + chaos | ✅ |
| **Schedule, 14:00 UTC** | Full pack | ✗ | ✗ |
| **Manual (`workflow_dispatch`)** | Configurable | Configurable | Optional |

**Quality gates**
- 🚫 **Blocking:** regression pack failures, critical accessibility violations.
- ⚠️ **Non-blocking:** AI exploration (non-deterministic by nature). It *feeds* the pack instead.

**Artifacts per build:** Playwright HTML report, traces, HAR files, screenshots, videos, `findings.json`, candidate tests. Retained for 14 days and published to GitHub Pages.

---

## 📈 Build history & portfolio feed

Every build on `main` is recorded automatically. The table below and the JSON feed are **updated by CI**.

<!-- EXPLORATEST:BUILDS:START -->
_No builds recorded yet._
<!-- EXPLORATEST:BUILDS:END -->

### Show results on your portfolio site

Each build appends a record to [`docs/build-history.json`](docs/build-history.json) (also served from GitHub Pages). A portfolio site can fetch it directly:

```html
<div id="exploratest-builds"></div>
<script>
  fetch('https://raw.githubusercontent.com/<user>/exploratest/main/docs/build-history.json')
    .then(r => r.json())
    .then(builds => {
      document.getElementById('exploratest-builds').innerHTML = builds.slice(0, 10).map(b =>
        `<p><a href="${b.reportUrl}">Build #${b.run}</a>: ${b.status.toUpperCase()},
         ${b.tests.passed}/${b.tests.total} passed, ${b.exploration.findings} findings,
         ${b.exploration.testsGenerated} tests generated</p>`).join('');
    });
</script>
```

**Record schema**
```jsonc
{
  "run": 128,                       // GitHub run number
  "date": "2026-12-18T21:04:11Z",
  "commit": "a1b2c3d",
  "branch": "main",
  "status": "passed",               // passed | failed
  "tests": { "total": 214, "passed": 212, "failed": 0, "flaky": 2, "skipped": 0, "passRate": 99.1, "durationSec": 386 },
  "exploration": { "charters": 18, "findings": 3, "confirmed": 2, "testsGenerated": 5 },
  "reportUrl": "https://<user>.github.io/exploratest/builds/128/",
  "runUrl": "https://github.com/<user>/exploratest/actions/runs/123456789"
}
```

---

## 🎯 Targets

| Phase | Target | Profile | Highlights |
|---|---|---|---|
| **0** | Demo Shop (built in, local) | `targets/demo-shop/profile.yaml` | Practice target with 5 planted bugs (cart maths, HTTP 500, script error, missing label, broken link); starts automatically |
| **1** | Shopify QA store (`james-qa-shop.myshopify.com`, password-protected) | `targets/shopify-store/profile.yaml` | Cart and discount maths, checkout in test mode, markets and currencies, app conflicts, accessibility |

---

## 🗂️ Project structure

```text
exploratest/
├── .github/workflows/ci.yml      # CI/CD pipeline
├── catalog/
│   ├── charters.yaml             # exploratory charters (tours, heuristics, missions)
│   └── inputs.yaml               # boundary numbers, naughty strings, emails, codes…
├── targets/
│   ├── demo-shop/profile.yaml    # built-in practice target
│   └── shopify-store/profile.yaml
├── src/exploratest/
│   ├── cli.py                    # exploratest explore | harvest | regression | pack | schedule | report | history | serve | app | demo-shop
│   ├── run.py                    # plans charters, runs sessions, merges findings, records the run
│   ├── config.py                 # pydantic models and loaders for catalogue and profiles
│   ├── session.py                # LangGraph testing loop: analyse → generate → execute → evaluate → record
│   ├── analysis.py               # analyse and evaluate stages (OpenAI, with offline rules), expected behaviour
│   ├── investigation.py          # application state, risks, unusual behaviour, leads, evidence, defect candidates
│   ├── browser_agent.py          # observation, replayable locators, actions, host guard, sign-in
│   ├── deciders.py               # generate stage: heuristic (offline, seeded) and OpenAI deciders
│   ├── oracles.py                # console, page errors, HTTP 5xx, broken links, axe, cart maths
│   ├── harvest.py                # bug → pytest regression test
│   ├── pack.py                   # regression pack versions, archives, and retiring defects that keep passing
│   ├── regression.py             # runs the regression pack with pytest
│   ├── regression_runtime.py     # bug_replay(): what each generated test uses
│   ├── pytest_plugin.py          # reports the pack's tests and results to the CLI and web app
│   ├── store.py                  # SQLite history of runs, findings, bugs and regression results, and the schedules
│   ├── schedules.py              # schedules: days, times, due-time maths and the scheduler
│   ├── reports.py                # the four QA reports: data, Markdown for GitHub, history across builds
│   ├── report_site.py            # the reports as HTML pages (GitHub Pages and the app's /qa-reports/)
│   ├── charts.py                 # accessible SVG charts (light and dark) for the reports
│   ├── allure_results.py         # exploration sessions as Allure results
│   ├── demo_shop.py              # local storefront with planted bugs
│   └── web/                      # web app server (server.py) and desktop launcher (launcher.py)
├── web/public/                   # web app UI (HTML, CSS, JavaScript)
├── pyproject.toml                # dependencies (uv), pytest, ruff and mypy settings
├── tests/
│   ├── unit/                     # fast tests (config, oracles, deciders, guards, demo shop)
│   ├── integration/              # agent benchmark and web app accessibility tests
│   └── regression/found/         # regression pack: one generated test per bug found (by target)
├── reports/                      # QA reports (HTML pages + Markdown, SVG charts), test scripts, evidence and history
├── scripts/
│   ├── update_readme.py          # rewrites the live sections of this README
│   ├── sample_reports.py         # rebuilds reports/ from a sample release cycle on the Demo Shop
│   └── create-desktop-shortcut.ps1
├── assets/                       # exploratest.ico (Windows icon) and exploratest.png
└── docs/                         # build-history feed, badges, screenshots
```

## 🔬 How Exploratest is tested

| Suite | Command | What it proves |
|---|---|---|
| Lint and types | `uv run ruff check` and `uv run mypy` | Style, common bugs and security lint; static types across the package |
| Unit | `uv run pytest tests/unit` | Config validation, planner, every oracle against real browser scenarios, deciders, the analyse and evaluate stages (including OpenAI fallbacks with a fake client), Allure results per loop stage, schedule validation, next-run times and the scheduler queue, report figures (pass rates, coverage, defect status), the Markdown reports and well-formed SVG charts, host guard, CAPTCHA detection, demo shop behaviour |
| Integration: agent benchmark | `uv run pytest tests/integration` | A full seeded run finds **all 5 planted bugs** in the Demo Shop, its 6 generated tests fail with the bugs on and pass with them fixed, and the fixed shop gives **no** findings (no false positives) |
| Integration: testing loop | `uv run pytest tests/integration` | With a scripted OpenAI client, the AI runs every stage of the loop: it names opportunities and states expected behaviour, and its evaluation records an AI-judged finding for review that does **not** become a regression test. A session stops when its time budget is used |
| Integration: schedules | `uv run pytest tests/integration` | The API checks schedules (times, days, targets, tests) and blocks cross-site requests; two schedules due at the same minute both run, one after the other, and record their runs; Run now starts a schedule by hand; the Schedules pages pass axe in light and dark mode, show an error summary, and reflow at 320 px |
| Integration: reports | `uv run pytest tests/integration` | The Reports page shows all four reports with their charts in light and dark mode; each chart's data opens as a table; the pages pass axe and reflow at 320 px |
| Integration: web app | `uv run pytest tests/integration` | axe WCAG 2.2 AA scans of every view in light and dark mode, keyboard-only run from skip link to results, error summary, 320 px reflow, API security (cross-origin, path traversal, one run at a time) |
| Regression pack | `uv run exploratest regression` | One test per bug found by exploration; each fails while its bug is present |

---

## ⚙️ Getting started

### Prerequisites
- [uv](https://docs.astral.sh/uv/) (it installs Python 3.13 for you)
- *(Optional)* an OpenAI API key for the AI decider. Without one, Exploratest uses its offline heuristic decider.
- *(Optional)* GitLab instance and token for defect filing (v0.2)

### Install
```bash
git clone https://github.com/<user>/exploratest.git
cd exploratest
uv sync
uv run playwright install chromium
cp .env.example .env   # optional: add your keys
```

### Run
```bash
uv run exploratest serve                                         # web app at http://127.0.0.1:4500
uv run exploratest explore --target demo-shop --mode full        # explore the built-in Demo Shop from the command line
uv run exploratest explore --target shopify-store --mode short   # explore the Shopify QA store (needs SHOPIFY_STOREFRONT_PASSWORD)
uv run exploratest regression                                    # run the regression pack (results also in Allure)
uv run exploratest schedule add --name "Nightly pack" --run regression --at 02:00   # schedule a run (see Scheduled and manual runs)
uv run exploratest history                                       # bugs found so far, from SQLite
uv run pytest                                                    # unit + integration tests
allure serve exploratest-out/allure-results                      # view an exploration run in Allure (needs the Allure CLI)
```

Results are written to `exploratest-out/` (CLI) or `exploratest-runs/<run id>/` (web app): `findings.json`, `summary.json`, `run.json`, `allure-results/` and, per session, `trace.zip`, `network.har` and screenshots.

### Environment variables
| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | Enables the AI decider (`--decider auto` uses it when set) |
| `EXPLORATEST_MODEL` | OpenAI model name for the AI decider (required with an API key) |
| `SHOPIFY_STOREFRONT_PASSWORD` | Storefront password for the Shopify QA store. **Never commit it.** |
| `EXPLORATEST_BASE_URL` | Point the demo-shop target or the regression pack at another URL |
| `DEMO_SHOP_BUGS` | `off` starts the Demo Shop without its planted bugs |
| `EXPLORATEST_DB` | Where the SQLite history is kept (default `exploratest.db` in the project folder) |
| `GITLAB_URL`, `GITLAB_TOKEN`, `GITLAB_PROJECT_ID` | Defect filing (v0.2) |

### Troubleshooting
**"Executable doesn't exist … playwright install"**: Playwright's browser is missing, usually after Playwright was updated. Run `uv run playwright install chromium` in the project folder. The desktop launcher (`uv run exploratest app`) checks for the browser and installs it automatically.

A `.env` file in the project folder is loaded automatically. In CI, secrets are **GitHub Actions secrets** and `EXPLORATEST_MODEL` is a repository variable.

---

## 🔧 Configuration

```yaml
# targets/shopify-store/profile.yaml
name: Shopify QA store
base_url: ${SHOPIFY_BASE_URL:-https://james-qa-shop.myshopify.com}
allowed_hosts: [james-qa-shop.myshopify.com]
auth:
  type: storefront_password
  password_env: SHOPIFY_STOREFRONT_PASSWORD   # read at runtime, never stored
areas: [cart, discounts, navigation, accessibility, forms, products, search, privacy, mobile]
security_tests: passive_only     # never scan or fuzz Shopify itself
load_tests: false
captcha_policy: stop_and_flag    # never bypass
payments: test_mode_only
oracles: [http-5xx, page-errors, console-errors, broken-links, accessibility, cart-math]
budgets:                         # stopping conditions for each session of the testing loop
  short: { charters: 2, steps_per_charter: 15, minutes_per_charter: 5 }
  medium: { charters: 4, steps_per_charter: 25, minutes_per_charter: 10 }
  full: { charters: 99, steps_per_charter: 50, minutes_per_charter: 20 }
state:                           # application state the agent observes after every step
  cart: /cart.js
business_rules:                  # what the agent judges behaviour against (11 rules; see the testing loop)
  - { id: total-never-negative, rule: "A basket total is never negative.", checked_by: ["cart-math:total-not-negative"] }
```

Profiles are validated on load: the base URL's host must be in `allowed_hosts`, and `captcha_policy` can only be `stop_and_flag`.

---

## 🛡️ Safety & ethics

- Runs **only** against environments you own or are authorised to test, enforced by `allowed_hosts`.
- **Never** bypasses CAPTCHAs or bot protection, never uses real credentials, card numbers or personal data.
- Active security scanning and load testing are **disabled** for third-party platforms such as Shopify.
- Every LLM call is traced. Every AI-judged finding needs human confirmation.

---

## 🗺️ Roadmap

- [x] **v0.1:** single UI agent, Playwright tools, deterministic oracles, catalogue v1, Demo Shop benchmark
- [x] **Web app:** start runs, live progress, findings and evidence, WCAG 2.2 AA
- [x] **Scheduling:** exploration and regression runs on chosen days at any number of times a day, plus manual runs
- [x] **QA reports:** exploratory and regression execution, test scripts and scenarios, defect and QA summary, with charts, in the app and on GitHub
- [x] **v0.2 (part):** every bug found becomes a generated regression test; trace capture
- [ ] **v0.2:** repro minimiser (shortest steps that still show the bug)
- [ ] **v0.3:** app mapper and risk-based planner
- [ ] **v0.4:** defect filing with dedupe and evidence
- [x] **v0.5:** CI/CD pipeline, auto-updating README and portfolio feed
- [ ] **v0.6:** Shopify target: full charter set
- [ ] **v0.7:** API, accessibility, performance and chaos agents, personas
- [ ] **Approach capabilities:** a second browser tab and a second customer, network chaos, forced session expiry, mobile viewports, and checks for variant consistency, page-versus-basket consistency, tax and shipping, consent and duplicate orders
- [ ] **v0.8:** LLM judge, coverage dashboard
- [ ] **Later:** mobile (Appium or Maestro), visual AI diffing

---

## 📄 License

MIT. See [`LICENSE`](LICENSE).

<!-- EXPLORATEST:UPDATED:START -->
<sub>README live sections not yet generated.</sub>
<!-- EXPLORATEST:UPDATED:END -->
