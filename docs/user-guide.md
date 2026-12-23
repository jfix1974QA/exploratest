# User guide

Using the web app, schedules and reports, with every setting.

[← Back to the README](../README.md)

## 💻 Web app

`uv run exploratest serve` starts the Exploratest web app at **http://127.0.0.1:4500**. Choose a target and depth, tick the exploratory testing approaches to run (one at a time or **Select all**), follow the live log, and review each finding with its reproduction steps (each with its testing opportunity, expected and actual behaviour), screenshot and Playwright trace. AI-judged findings are marked *needs review*.

The **Regression pack** page lists one test for **every bug the exploration runs have found**, and nothing else. Tick the tests you want (or **Select all**) and run them; each test's result, duration and failure message appear on the run page. Each finding on a run page links to its regression test.

For **ParaBank**, the New run page lists its [exploratory test pack](parabank-exploratory-test-pack.md): 150 tests in the five testing categories, with steps and expected results. Tick the tests for the agent to run. Under each category, **Steps, and … tests to do by hand** opens the full grid, including the tests a person runs. To write a pack for another target, add `docs/<target>-exploratory-test-pack.md` in the same layout.

The **Schedules** page runs explorations and the regression pack automatically, on chosen days at as many times a day as you like (see [Scheduled and manual runs](#-scheduled-and-manual-runs)).

The **Reports** link opens the four QA report pages, with charts, for the runs in the app (see [QA reports](#-qa-reports)).

| Start a run by hand | Review findings and evidence |
|---|---|
| ![Start a run form with target, depth and a checkbox for each exploratory testing approach, plus Select all](screenshots/web-new-run.png) | ![Run results with a findings table, evidence, steps to reproduce and a screenshot](screenshots/web-run.png) |

| Choose regression tests to run |
|---|
| ![Regression pack page with a checkbox for each test, its tags, and Select all](screenshots/web-regression.png) |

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

## ⏰ Scheduled and manual runs

Both kinds of run can be started **by hand at any time**, or **scheduled** to run automatically on chosen days, at as many times a day as you like.

| | Exploration runs | Regression runs |
|---|---|---|
| **By hand** | **New run** page, or `uv run exploratest explore` | **Regression pack** page, or `uv run exploratest regression` |
| **On a schedule** | **Schedules** page, or `uv run exploratest schedule add --run explore …` | **Schedules** page, or `uv run exploratest schedule add --run regression …` |
| **Run a schedule now** | **Run now** on the Schedules page | **Run now** on the Schedules page |

**A schedule** has a name, what to run, the days of the week, and one or more times of day:

- **Exploration:** target, depth, the approaches to run (or leave them unticked: an AI then plans the run, and the offline rules go by priority), and the decision maker. Leave the seed blank to explore differently on every run, or fix it to repeat the same heuristic run.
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
| ![Schedules page listing a regression schedule for weekdays at 06:00 and 18:30, its next run, and Run now, Pause, Edit and Delete buttons](screenshots/web-schedules.png) |

**From the command line**

```bash
uv run exploratest schedule add --name "Regression twice a day" --run regression --at 06:00 --at 18:00
uv run exploratest schedule add --name "Weekday exploration" --run explore --target demo-shop --mode medium --days weekdays --at 09:30 --at 14:00
uv run exploratest schedule add --name "One bug, three times a week" --run regression --test "found/demo-shop/test_fp_701dbfcd.py::test_fp_701dbfcd" --days mon,wed,fri --at 07:00
uv run exploratest schedule list            # each schedule, when it runs next, and its last run
uv run exploratest schedule pause 2         # also: resume 2, remove 2
```

**In CI**, GitHub Actions runs the pipeline on a schedule too (`schedule:` in `.github/workflows/ci.yml`). The regression pack runs at 02:00 and 14:00 UTC; the full exploration runs at 02:00. Add more `cron` lines for more runs, and use **Run workflow** (`workflow_dispatch`) to start one by hand.

## 📋 QA reports

Four QA reports **for each target**, as web pages with an index: the **Reports** link in the web app (`/qa-reports/`), and the [`qa-reports/`](../qa-reports/index.html) folder. All three show the same pages, laid out like the [shopify-automation QA reports](https://jfix1974qa.github.io/shopify-automation/qa-reports/): figures in tiles, charts in cards with their data beneath, colour-coded badges, folded tables, and a card for every test case and defect. A Markdown copy of each report ([`qa-reports/README.md`](../qa-reports/README.md)) reads on GitHub too.

| Page | What it shows |
|---|---|
| **Index** | Each target's own figures and reports: sessions, regression tests, passed, failed, defects and the QA verdict, with a link to each report and to the latest Allure report |
| **Exploratory automation execution report** | Execution of the AI exploratory sessions: figures, a donut of session results and pass rate, results by approach category (table and charts, with time), results per run, step results (actual against expected), bugs by severity, coverage of the approaches and areas with an approach traceability table, the slowest sessions, failed sessions, sessions stopped early, the regression tests each run added (and the tests around each bug), and the environment |
| **Regression automation execution report** | Execution of the regression pack: figures, a donut of the latest run, results by test type (bug tests and the tests around each bug) and by severity, results and pass rate per run, coverage by check with a defect traceability table (bug test result and the tests around it), the slowest, failed and skipped tests, each test's history, and the environment |
| **Test scripts and scenarios** | Every test case: a folded index, then a card for each regression script and each exploratory scenario (grouped by approach category), with its result badge, test steps, expected result, the steps executed in this run (Playwright code and actual result), the actual result, and for a regression script the tests around its bug |
| **Defect and QA summary** | The QA verdict and 8 quality gates (met or not met), defects by severity (with what each severity means), by area and by check, found and fixed over time, the defect register, then a card for every defect: severity and status badges, priority, type, area, environment, preconditions, steps to reproduce, expected and actual, screenshot evidence, the check's output, impact, possible cause, recommendation and acceptance criteria for closure. Ends with observations that are not defects, recommendations and scope |

**Separate for each target.** The Demo Shop, the Shopify store and ParaBank each have their own set of the four reports, in `qa-reports/<target>/`, built only from that target's runs, tests, defects and [regression pack](test-strategy.md#pack-versions-and-retired-defects). A regression run that covered both packs is divided between them. Choose the target at the top of the index to see its figures and reports. *All targets* on every report page goes back there.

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
- **CI.** Every build of `main` and every scheduled build runs `exploratest report`. That adds the build's runs to `qa-reports/data/history.json`, so the trends carry across builds, and commits the updated reports to `main`. The Allure report is kept with each build as the `allure-report` download.
- **By hand:**
  ```bash
  uv run exploratest report                       # from the web app's runs and the CLI's output folders
  uv run exploratest report results exploratest-out --out qa-reports
  uv run python scripts/sample_reports.py         # rebuild qa-reports/ from fresh Demo Shop runs
  ```

The reports in the repository start from the sample release cycle in `scripts/sample_reports.py`. It runs three explorations of the buggy Demo Shop, which find 6 bugs and build a pack of 37 tests: 6 bug tests and 31 tests around them. Against the buggy shop all 6 bug tests fail, and so do most of the tests around them (about 22 of 31), which shows how far each bug reaches. Against the fixed shop all 6 bug tests pass, so every defect is verified fixed, and 30 of the 31 tests around them pass (one is skipped because the page no longer offers its step). Finally an exploration of the fixed shop finds nothing.

| Defect and QA summary page |
|---|
| ![Defect and QA summary page: the QA verdict, the quality gates chart and table, with the navigation to the other reports](screenshots/web-reports.png) |

## ⚙️ Getting started

### Prerequisites
- [uv](https://docs.astral.sh/uv/) (it installs Python 3.13 for you)
- *(Optional)* an OpenAI API key for the AI decider. Without one, Exploratest uses its offline heuristic decider.

### Install
```bash
git clone https://github.com/jfix1974QA/exploratest.git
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
uv run exploratest explore --target parabank --mode short        # explore the ParaBank demo bank (needs PARABANK_USERNAME and PARABANK_PASSWORD)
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
| `ANTHROPIC_API_KEY` | Enables Claude for the ParaBank target, the only target that uses it. **Never commit it.** Runs are charged to your Claude API account |
| `SHOPIFY_STOREFRONT_PASSWORD` | Storefront password for the Shopify QA store. **Never commit it.** |
| `PARABANK_USERNAME`, `PARABANK_PASSWORD` | Your ParaBank sign-in. **Never commit them.** Use a password you use nowhere else |
| `PARABANK_BASE_URL` | Test your own copy of ParaBank instead of the public site, such as `http://localhost:8080` |
| `EXPLORATEST_LOCAL_RESET` | Set to `off` to keep the data in your own copy of ParaBank. Otherwise its sample data is put back before each session and each regression test, which removes customers you registered in it. A site that is not on this computer is never reset |
| `EXPLORATEST_BASE_URL` | Point the demo-shop target or the regression pack at another URL |
| `DEMO_SHOP_BUGS` | `off` starts the Demo Shop without its planted bugs |
| `EXPLORATEST_DB` | Where the SQLite history is kept (default `exploratest.db` in the project folder) |

### Troubleshooting
**"Executable doesn't exist … playwright install"**: Playwright's browser is missing, usually after Playwright was updated. Run `uv run playwright install chromium` in the project folder. The desktop launcher (`uv run exploratest app`) checks for the browser and installs it automatically.

A `.env` file in the project folder is loaded automatically. In CI, secrets are **GitHub Actions secrets** and `EXPLORATEST_MODEL` is a repository variable.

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

## Portfolio feed

Each build appends a record to [`qa/build-history.json`](../qa/build-history.json). A portfolio site can fetch it directly:

```html
<div id="exploratest-builds"></div>
<script>
  fetch('https://raw.githubusercontent.com/<user>/exploratest/main/qa/build-history.json')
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
  "reportUrl": "https://github.com/<user>/exploratest/actions/runs/123456789#artifacts",
  "runUrl": "https://github.com/jfix1974QA/exploratest/actions/runs/123456789"
}
```
