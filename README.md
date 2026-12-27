<h1 align="center">Exploratest: Agentic AI Automated Exploratory Testing Framework</h1>

<p align="center">
An AI agent that explores a web application like a tester, records evidence for every bug it finds,
and turns each one into a regression test. Built with Python, Playwright, LangGraph, OpenAI and Claude,
with QA reports for every target.
</p>

<p align="center">
<strong><a href="https://jfix1974qa.github.io/exploratest/">Open the live demo</a></strong> · <a href="https://jfix1974qa.github.io/exploratest/how-to-use.html">How to use it</a>
</p>

<p align="center">
  <a href="https://www.python.org"><img alt="Python" src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white"></a>
  <a href="https://playwright.dev/python/"><img alt="Playwright" src="https://img.shields.io/badge/Playwright-Python-2EAD33?logo=playwright&logoColor=white"></a>
  <a href="#ai-in-this-framework"><img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-Agent_workflow-1C3C3C?logo=langchain&logoColor=white"></a>
  <a href="#ai-in-this-framework"><img alt="OpenAI API" src="https://img.shields.io/badge/OpenAI-API-412991?logo=openai&logoColor=white"></a>
  <a href="#ai-in-this-framework"><img alt="Claude API" src="https://img.shields.io/badge/Claude-API-D97757?logo=claude&logoColor=white"></a>
  <a href="#test-strategy"><img alt="pytest" src="https://img.shields.io/badge/pytest-Regression_pack-0A9EDC?logo=pytest&logoColor=white"></a>
  <a href="#getting-started"><img alt="SQLite" src="https://img.shields.io/badge/SQLite-Test_history-003B57?logo=sqlite&logoColor=white"></a>
  <a href="#metrics"><img alt="Allure" src="https://img.shields.io/badge/Allure-Reports-FF6F00"></a>
  <a href="#cicd-pipeline"><img alt="GitHub Actions" src="https://img.shields.io/badge/GitHub_Actions-Workflow-2088FF?logo=githubactions&logoColor=white"></a>
</p>

<div align="center">

<!-- EXPLORATEST:BADGES:START -->
[![CI](https://github.com/jfix1974QA/exploratest/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jfix1974QA/exploratest/actions/workflows/ci.yml)
[![Regression](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjfix1974QA%2Fexploratest%2Fmain%2Fqa-reports%2Fbadges%2Ftests.json)](qa-reports/README.md)
[![Exploration findings](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjfix1974QA%2Fexploratest%2Fmain%2Fqa-reports%2Fbadges%2Ffindings.json)](https://github.com/jfix1974QA/exploratest/actions)
[![Generated tests](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjfix1974QA%2Fexploratest%2Fmain%2Fqa-reports%2Fbadges%2Fgenerated.json)](tests/regression)
<!-- EXPLORATEST:BADGES:END -->

</div>

<p align="center">
  <b><a href="qa-reports/README.md">QA reports</a></b> ·
  <a href="qa/build-history.json">Build history</a> ·
  <a href="https://github.com/jfix1974QA/exploratest/actions">CI runs</a> ·
  <a href="docs/test-strategy.md">Test strategy</a> ·
  <a href="docs/parabank-exploratory-test-pack.md">Banking test pack</a> ·
  <a href="docs/user-guide.md">User guide</a>
</p>

> **About the results.** Exploratest explores in one of two modes, and every run says which one it used:
>
> - **AI mode:** a model (Claude for ParaBank, OpenAI for the other targets) decides what to test, acts, and judges the outcome. It needs an API key.
> - **Offline rules:** no key and no AI. A seeded, repeatable explorer goes through the same loop. The builds and the
>   benchmark use this mode, so they are free and give the same result every time. Most runs in the [reports](#metrics) do too: each run says who explored it.
>
> The two have been [compared on the same planted bugs](#claude-against-the-offline-rules).
>
> The benchmark checks that a full offline run finds all **5 bugs planted** in the Demo Shop, and reports **nothing** on the fixed version of the same shop.


---

## Contents

- [About the project](#about-the-project)
- [Architecture](#architecture)
- [AI in this framework](#ai-in-this-framework)
- [CI/CD pipeline](#cicd-pipeline)
- [Build results](#build-results)
- [Test strategy](#test-strategy)
- [Metrics](#metrics)
- [Getting started](#getting-started)
- [Project structure](#project-structure)

---

## About the project

Scripted automation only checks what someone thought to write down. Exploratory testing finds the bugs nobody predicted, but it is
manual, hard to repeat, and its findings rarely become automated tests. Exploratest automates it and closes the loop.

**What it does**

- **Explores on its own**: it reads each page, decides what to try next and follows up anything unusual. It has 34 testing approaches (boundary values, money tours, saboteur tours, accessibility sweeps and more) in five categories, each run as a session with a mission and a step and time budget.
- **Judges with evidence**: automatic checks come first. Script errors, server errors, broken links, WCAG 2.2 AA problems, and cart and bank arithmetic are checked after every step. For ParaBank that includes 10 money rules, such as "a transfer is recorded once". Each bug has steps, a screenshot, a trace and network logs.
- **Turns every bug into a test**: a pytest + Playwright test replays the steps and fails while the bug is there, with more tests around it. The pack is versioned for each target, and a defect is retired after a week of passing runs.
- **Reports like a QA team**: exploratory and regression execution reports, test scripts and scenarios, and a defect and QA summary, for each target.
- **Runs from an accessible web app**: start or schedule runs, follow them live and review the evidence.

**Exploratest testing ParaBank, a demo bank**

| Start a run | Review the findings |
|---|---|
| ![New run page with the ParaBank demo bank selected and the depth to choose](docs/screenshots/parabank-new-run.png) | ![A ParaBank run explored by Claude, with six findings about money transfers, the most severe first](docs/screenshots/parabank-run.png) |

| Test scripts | Defects and quality gates |
|---|---|
| ![A ParaBank test script: preconditions, numbered steps, expected and actual results](docs/screenshots/parabank-test-scripts.png) | ![ParaBank defect and QA summary with the quality gates and the verdict](docs/screenshots/parabank-defects.png) |

**Targets**

| Target | What it is | What is tested |
|---|---|---|
| **ParaBank demo bank** | [Parasoft's public practice bank](https://parabank.parasoft.com/parabank/index.htm) | Transfers, bill payments, balances, loans, transaction search, accessibility |
| **Shopify QA store** | A development store, password protected | Basket, discounts, products, search, forms, privacy, accessibility |
| **Demo Shop** | Built in, runs on your computer | Practice target with 5 planted bugs, used for the benchmark |

**Known limitations**

- **The AI has a short track record.** Claude has explored in six sessions, 116 steps in all: four on ParaBank ([example](#a-real-ai-session)) and two on the Demo Shop ([comparison](#claude-against-the-offline-rules)). When the API account had no credit left, the offline rules took over, so most ParaBank runs in the reports are theirs. The OpenAI mode has been tested only with a stand-in for the API.
- **Planning and memory are new.** Claude has planned one real run, and in it the second session was told what the first had found. Learning from *earlier runs* is covered by automated tests, but has not been measured in a paid run yet.
- **The AI can report one cause several times.** In the comparison, four of its findings came from one discount bug. A person has to group them.
- **One desktop browser.** Sessions run in Chromium with one customer. Approaches that need a second customer, a phone-sized screen or a forced session expiry explore as far as one browser allows ([details](docs/test-strategy.md#exploratory-testing-approaches)).
- **Unfinished sessions prove nothing.** A session that gets stuck or meets a CAPTCHA is reported as *Incomplete*, never as passed. CAPTCHAs are never bypassed.
- **Bugs are not filed as issues automatically yet.** That and other plans are on the [roadmap](docs/roadmap.md).

**Tech stack**

| Area | Tools |
|---|---|
| Language | Python 3.12+, uv, pydantic, mypy (types), ruff (lint) |
| Browser automation | Playwright: how the agent reads and uses the website |
| AI | Claude API for ParaBank, OpenAI API for the other targets, and seeded offline rules when there is no key |
| Agent workflow | LangGraph |
| Test execution | pytest |
| Test history | SQLite |
| Accessibility | axe-core (WCAG 2.2 AA) |
| Reporting | Allure, and a QA report generator with SVG charts |
| CI/CD | GitHub Actions |

---

## Architecture

```mermaid
flowchart LR
  subgraph In["Inputs"]
    CAT[Approaches<br/>catalog/]
    PROF[Target profiles<br/>targets/]
  end

  subgraph Loop["Session loop (LangGraph)"]
    A[1. Analyse] --> G[2. Generate<br/>test action] --> E[3. Execute] --> V[4. Evaluate] --> R[5. Record]
    R -- until a stopping condition --> A
  end

  subgraph Out["Results"]
    H[Bug → pytest test]
    DB[(SQLite history)]
    QA[QA reports<br/>Allure]
  end

  AI[[Claude for ParaBank,<br/>OpenAI for other targets,<br/>or offline rules]]
  CAT & PROF --> A
  A & G & V -.-> AI
  E <--> PW[Playwright<br/>Chromium] <--> SITE[(Shopify · ParaBank · Demo Shop)]
  R --> H & DB --> QA
```

**How a run flows**

1. **The plan:** the approaches you ticked, or, when an AI is used, the AI chooses each next approach from what earlier runs learnt and what this run has found. With the offline rules it goes by priority.
2. **Sign-in** happens in a separate browser session, so passwords are never in the recorded evidence.
3. **The loop** reads the page, chooses an action and the behaviour it expects, carries it out, and compares what happened.
4. **Checks run first.** An AI judgement never overrides them, and is always marked *needs review*.
5. **Every confirmed bug** becomes a regression test, plus tests around it.
6. **The reports** are rebuilt from the run history.

More detail: [docs/architecture.md](docs/architecture.md).

---

## AI in this framework

### What makes it agentic

An agent is given a goal and works out the steps itself, using tools and reacting to what happens. This is how Exploratest measures up:

| Ability | In AI mode | With the offline rules |
|---|---|---|
| Works towards a goal, not a script | ✅ A charter: what to explore, how, and what to discover | ✅ The same charters |
| Observes its surroundings | ✅ The page, the application state, network and console activity | ✅ |
| Chooses its own next action | ✅ The model decides | ⚠️ Rules decide, from boundary values and input sets |
| Forms and tests hypotheses | ✅ Claude | ❌ |
| Uses tools | ✅ A real browser, through a small set of allowed actions | ✅ |
| Judges the outcome and adapts | ✅ The model compares actual with expected, and unusual behaviour becomes a lead | ⚠️ Automatic checks and leads only |
| Recovers and decides when to stop | ✅ | ✅ |
| Plans which approaches to run | ✅ Before each session, with its reason, unless you ticked them yourself | ❌ By priority |
| Learns from earlier runs | ✅ Problems already known and whether they are fixed, hypotheses already settled, approaches never tried | ❌ On purpose, so that runs can be repeated |

### Where the AI is used

| Where | What the AI does | Without an API key |
|---|---|---|
| **Plan** | Chooses the next approach and says why, from the approaches that apply to the target | By priority |
| **Analyse** | Reads the page and names the most valuable thing to test next | Rules: untested inputs, then unvisited pages, then state changes |
| **Generate** | Chooses the action and states what a correct application would do | A seeded, repeatable decider using boundary values and input sets |
| **Evaluate** | Compares actual with expected behaviour and the target's business rules | The automatic checks, and simple facts such as whether a link led where it said |

**Claude** is used for ParaBank, and for any other target when you ask for it by name (`--decider claude`), as each run is charged. Before each action Claude states a *hypothesis* (a problem that
may exist, such as "a negative transfer may be accepted") and, for ParaBank, the test of the [test pack](docs/parabank-exploratory-test-pack.md)
it serves. Afterwards it says whether the problem was seen, and whether the pack's expected result was met. The report lists every
hypothesis. Its findings are AI judgements: a person confirms them, and they never become regression tests by themselves.

### A real AI session

<!-- The block between the markers can be replaced by CI with an example from a build. -->

<!-- EXPLORATEST:AI-EXAMPLE:START -->
Claude exploring a local copy of ParaBank on 27 December 2026: 2 sessions, 30 steps, about $1.80. It chose both approaches and every step itself.
It picked *Loan request limits* first, because "loans commit the bank's money".

| Hypothesis Claude stated | What it did | What happened | Its verdict |
|---|---|---|---|
| A loan of -$100 may be approved | Sent it. The page said nothing, so it opened Accounts Overview to check | No new account, and no money moved | Unclear, then ruled out |
| **A negative down payment may add money to the account** | Asked for $1,000 with `-100` down | **Approved. The account went up by $100.00**, from -$2,300.00 to -$2,200.00 | **Confirmed: critical** |
| A loan of $999,999,999 may be approved | Sent it with $0 down | Denied, with a clear message | Ruled out |
| A blank down payment may cause an error | Left the field empty | "An internal error has occurred", and nothing about the down payment | Confirmed: medium |

The first row is the agent at work: when the page gave no answer, it looked for the evidence somewhere else. In the second session it moved $25.50
between two accounts and opened a new one, then compared the overview, account and transaction pages. Every cent agreed, and it reported no bug.

**What a tester would add.** Repeat the negative down payment, to see whether a customer can keep adding money. Ask, too, why an account that is
$2,300 overdrawn gets a loan at all. Both findings are marked *needs review* until a person confirms them. An earlier session, on 22 December, found
that [transfers of zero, negative and very large amounts were accepted](docs/screenshots/parabank-run.png).
<!-- EXPLORATEST:AI-EXAMPLE:END -->

### Claude against the offline rules

Both explored the Demo Shop, which has 5 planted bugs, on 23 December 2026 with the same limits: 2 sessions of 20 steps, the same checks, and no
hint that bugs were planted. The rules ran 10 times with different seeds. Claude ran **once**, so this is a first measurement, not a proof.

| | Claude (1 run) | Offline rules (10 runs) |
|---|---|---|
| **Planted bugs found, of 5** | **2** | **1.2 on average**, from 0 to 2 |
| Discount kept on an emptied basket (total −£10.00) | ✅ Found | In 1 of 10 runs |
| Server error for a quantity above 10 | ✅ Found | In 2 of 10 runs |
| Script error on the About page | ❌ Missed | In 9 of 10 runs |
| Form field without a label | ❌ Missed | Never |
| Broken link in the footer | ❌ Missed | Never |
| Other findings to review | 5: four more reports of the discount bug, and one false alarm | None |
| Cost | $1.49 (82 requests) | Free |

- **Claude was better at the bugs that need reasoning.** It found both basket bugs in one run, which none of the 10 rule runs did. It then followed the
  discount into the checkout, where the shop asked £2.00 for a £12.00 order: the effect on the business, which the checks do not report.
- **The rules were better at covering ground.** They wander onto other pages and so met the About page error. Claude stayed on its mission.
- **Neither can find everything in 40 steps.** The last two bugs are only checked by approaches that neither ran: Claude planned the same two that priority
  gives. A *full* run of the rules finds all five.
- **The false alarm:** Claude reported that a quantity of 999999 is refused without a message. The browser shows its own message there, which Claude cannot
  see. It said that this needed checking.

Raw results: [`qa/ai-benchmark.json`](qa/ai-benchmark.json). To repeat it: `uv run python scripts/compare_ai.py` (add `--claude` for the paid part; it stops before $2).

### Guardrails

| Guardrail | How |
|---|---|
| Evidence first | Checks decide what is a bug. AI findings are labelled *needs review* and never enter the regression pack by themselves |
| Allowed sites only | The browser can only open or send data to the hosts in the target's profile, and pages the profile rules out are never requested |
| Limited actions | Click, fill, go to a page, go back or stop, and only on elements that are on the page |
| Secrets | Read from the environment, never written to code, logs, traces or reports |
| Budgets | Every session stops at its step or time limit. The AI planner can only pick from the target's approaches, within the run's budget |

---

## CI/CD pipeline

```mermaid
flowchart LR
  T{{push · 02:00 and 14:00 UTC<br/>pull request · manual}} --> B[Lint, types<br/>and tests]
  B --> R[Regression pack<br/>blocks the build]
  R --> E[Explore: AI or offline rules<br/>does not block]
  E --> H[New regression tests<br/>to review]
  R & E --> P[Allure and QA reports]
  P --> U[Update README<br/>and build history]
```

| Stage | What happens |
|---|---|
| Triggers | Push to `main`, pull requests, 02:00 UTC (regression and a full exploration), 14:00 UTC (regression only), and manual runs with a choice of target and depth |
| Test | ruff, mypy, and over 200 unit and integration tests, including the Demo Shop benchmark and planted-bug tests of the money rules |
| Regression | Every test in the Demo Shop's pack. A failure fails the build. The ParaBank and Shopify packs are in the repository too, but run on your computer: their bugs are still there, so their tests fail |
| Explore | Explores the target: with AI when an API key is saved as a repository secret, and with the offline rules when not (as now). New bugs do not fail the build |
| Harvest | New bugs become regression tests, kept with the build as the `new-regression-tests` download for a person to review |
| Publish | QA reports are committed to `main`, and the Allure report is kept with the build; the badges and [Build results](#build-results) update themselves |

**Optional secrets:** `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` (ParaBank only), `SHOPIFY_STOREFRONT_PASSWORD`, `PARABANK_USERNAME` and `PARABANK_PASSWORD` (repository secrets).
Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## Build results

Updated automatically by CI after every build of `main`. *Explored by* says whether an AI or the offline rules chose the steps.

<!-- EXPLORATEST:BUILDS:START -->
| Build | Date (UTC) | Commit | Result | Own tests | Regression pack | Explored by | Findings | Tests generated | Allure report |
|---|---|---|---|---|---|---|---|---|---|
| [#74](https://github.com/jfix1974QA/exploratest/actions/runs/52120603700) | 2026-12-27 14:22 | `83ff760` | ✅ Passed | 239/239 | 37/37 | Offline rules | 3 | 0 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52120603700#artifacts) |
| [#73](https://github.com/jfix1974QA/exploratest/actions/runs/52118873754) | 2026-12-27 14:09 | `419fe5a` | ✅ Passed | 239/239 | 37/37 | Offline rules | 3 | 0 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52118873754#artifacts) |
| [#72](https://github.com/jfix1974QA/exploratest/actions/runs/52116906112) | 2026-12-27 13:51 | `83325d3` | ✅ Passed | 239/239 | 37/37 | Offline rules | 3 | 0 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52116906112#artifacts) |
| [#71](https://github.com/jfix1974QA/exploratest/actions/runs/52108677453) | 2026-12-27 12:43 | `f168a1f` | ✅ Passed | 232/232 | 37/37 | Offline rules | 3 | 0 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52108677453#artifacts) |
| [#70](https://github.com/jfix1974QA/exploratest/actions/runs/52106459092) | 2026-12-27 12:22 | `7eedb90` | ✅ Passed | 231/231 | 37/37 | Offline rules | 3 | 0 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52106459092#artifacts) |
| [#69](https://github.com/jfix1974QA/exploratest/actions/runs/52102706330) | 2026-12-27 12:01 | `6de577e` | ✅ Passed | 229/229 | 37/37 | Offline rules | 3 | 0 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52102706330#artifacts) |
| [#66](https://github.com/jfix1974QA/exploratest/actions/runs/52102636514) | 2026-12-27 11:48 | `4e447af` | ✅ Passed | 223/223 | Pack empty | Offline rules | 3 | 3 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52102636514#artifacts) |
| [#65](https://github.com/jfix1974QA/exploratest/actions/runs/52077957726) | 2026-12-27 08:07 | `b16809c` | ✅ Passed | 223/223 | Pack empty | Offline rules | 4 | 4 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/52077957726#artifacts) |
| [#64](https://github.com/jfix1974QA/exploratest/actions/runs/51991146573) | 2026-12-26 18:51 | `a85f5ee` | ✅ Passed | 223/223 | Pack empty | n/a | n/a | n/a | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51991146573#artifacts) |
| [#63](https://github.com/jfix1974QA/exploratest/actions/runs/51918405984) | 2026-12-26 08:08 | `64f0df7` | ✅ Passed | 223/223 | Pack empty | Offline rules | 4 | 4 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51918405984#artifacts) |

<sub>Showing the last 10 of 25 recorded builds. Full history: [`qa/build-history.json`](qa/build-history.json).</sub>
<!-- EXPLORATEST:BUILDS:END -->

---

## Test strategy

Full document: **[docs/test-strategy.md](docs/test-strategy.md)**.

**Objective:** find the high-impact defects that scripted tests miss, especially where money and state are involved, and make sure each one stays fixed.

| Category | Covers |
|---|---|
| **1. Functional exploration** | Discounts, newsletter, basket persistence, product options, opening accounts, transaction search |
| **2. Boundary and negative testing** | Quantities, checkout and search input, transfer, bill payment and loan amounts |
| **3. Navigation and usability** | Every page and link, accessibility, back button, mobile layout |
| **4. Resilience and integration** | Interrupted checkout, several tabs, session expiry, error recovery, repeated payments |
| **5. Security and data integrity** | Price calculation, account balances, privacy and consent, duplicate orders |

**In scope:** the Shopify storefront, the ParaBank demo bank, the Demo Shop, accessibility (WCAG 2.2 AA), and money arithmetic.

**Out of scope:** Shopify's hosted checkout and admin, real payments or customer data, load testing, active security scanning, and bypassing bot protection.

---

## Metrics

<!-- EXPLORATEST:STATS:START -->
| Latest build | Result | Exploratest's own tests | Regression pack | Explored by | Sessions | Findings | Regression tests generated |
|---|---|---|---|---|---|---|---|
| [#74](https://github.com/jfix1974QA/exploratest/actions/runs/52120603700) | ✅ Passed | 239/239 | 37/37 | Offline rules | 4 | 3 | 0 |
<!-- EXPLORATEST:STATS:END -->

**Reports** (for each target; start at the [index](qa-reports/README.md))

| Report | ParaBank | Shopify QA store | Demo Shop |
|---|---|---|---|
| Exploratory automation execution report | [view](qa-reports/parabank/exploratory-execution-report.md) | [view](qa-reports/shopify-store/exploratory-execution-report.md) | [view](qa-reports/demo-shop/exploratory-execution-report.md) |
| Regression automation execution report | [view](qa-reports/parabank/regression-execution-report.md) | [view](qa-reports/shopify-store/regression-execution-report.md) | [view](qa-reports/demo-shop/regression-execution-report.md) |
| Test scripts and scenarios | [view](qa-reports/parabank/test-scripts-and-scenarios.md) | [view](qa-reports/shopify-store/test-scripts-and-scenarios.md) | [view](qa-reports/demo-shop/test-scripts-and-scenarios.md) |
| Defect and QA summary | [view](qa-reports/parabank/defect-and-qa-summary.md) | [view](qa-reports/shopify-store/defect-and-qa-summary.md) | [view](qa-reports/demo-shop/defect-and-qa-summary.md) |

![ParaBank exploratory execution report: sessions, steps, coverage and bugs found](docs/screenshots/parabank-exploratory-report.png)

- **The verdicts are about the sites under test, not about Exploratest.** *Not ready to release* means that the checks found open high-severity defects there.
- **One fault can be counted more than once**, when it shows up on several pages or in several checks. A person has to group them.
- **Where the runs come from.** CI explores the Demo Shop after every build. The ParaBank and Shopify runs were made on a local computer and added by hand,
  most of them against a local copy of ParaBank.
- **A failed regression test usually means the bug is still there.** Each test is made from a bug that was found, or checks around it. In ParaBank's latest run
  (27 December 2026, 314 tests), 42 passed, 244 failed, 22 did not apply, and 6 could not finish because a form field's id changes on every page load. The report counts those 6 as failed.

---

## Getting started

### Try it in your browser

The [live demo](https://jfix1974qa.github.io/exploratest/) is a read-only copy of the web app with real, saved results. There is nothing to install.

1. Open [How to use](https://jfix1974qa.github.io/exploratest/how-to-use.html) for a five-minute tour.
2. Choose **Runs**, open a run, then choose a finding to see its steps, evidence and screenshot.
3. Choose **Reports** for the QA reports, or **Regression pack** for the tests made from bugs.

Starting runs and changing settings are switched off there. For those, run the full app on your computer.

### Run it on your computer

```bash
git clone https://github.com/jfix1974QA/exploratest.git
cd exploratest
uv sync
uv run playwright install chromium
cp .env.example .env     # optional: add an API key for AI mode, and sign-ins
```

| Command | What it does |
|---|---|
| `uv run exploratest serve` | Opens the web app at http://127.0.0.1:4500 |
| `uv run exploratest explore --target demo-shop --mode full` | Explores the Demo Shop |
| `uv run exploratest explore --target shopify-store` | Explores the Shopify store (needs `SHOPIFY_STOREFRONT_PASSWORD`) |
| `uv run exploratest explore --target parabank` | Explores ParaBank (needs `PARABANK_USERNAME` and `PARABANK_PASSWORD`) |
| `uv run exploratest regression` | Runs the regression pack |
| `uv run exploratest report` | Builds the QA reports |
| `uv run pytest` | Runs Exploratest's own tests |

### Test a local copy of ParaBank

ParaBank can also run on your own computer, so nobody else's changes affect the results. The app comes from Parasoft's
[official repository](https://github.com/parasoft/parabank) and needs Java 21, Maven and Apache Tomcat 11.

1. Build it (this also runs its unit tests):

   ```bash
   git clone https://github.com/parasoft/parabank.git
   cd parabank
   mvn clean package
   ```

2. Copy `target/parabank-<version>.war` to Tomcat's `webapps` folder **as `parabank.war`**, as the file name sets the address.
3. Start Tomcat, wait about 45 seconds, and open http://localhost:8080/parabank/. The sample customer is `john`, password `demo`.
4. In the Exploratest folder, point the ParaBank target at it. In PowerShell:

   ```powershell
   $env:PARABANK_BASE_URL = "http://localhost:8080"
   $env:PARABANK_USERNAME = "john"
   $env:PARABANK_PASSWORD = "demo"
   uv run exploratest explore --target parabank --decider heuristic
   ```

These settings override `.env` until the window is closed. To use the local copy every time, put them in `.env` instead.
`--decider heuristic` uses the free offline rules; without it, Claude is used, and charged for, when `ANTHROPIC_API_KEY` is set.

**Keep it private.** ParaBank's database (port 9001, no password) and message broker (port 61616) accept connections from your
network by default. To limit them to your computer, stop Tomcat, make these changes in `webapps/parabank/WEB-INF/classes`, and start it again.
Deploying a new build undoes them.

| File | Change |
|---|---|
| `applicationContext-hsqldb.xml` | Add `<prop key="server.address">127.0.0.1</prop>` next to the other `server.` settings |
| `applicationContext-jms.xml` | Change `tcp://0.0.0.0:61616` to `tcp://127.0.0.1:61616` |

For the web pages, add `address="127.0.0.1"` to the port 8080 `<Connector>` in Tomcat's `conf/server.xml`.

The web app, schedules, settings and troubleshooting are in the [user guide](docs/user-guide.md).

---

## Project structure

```
.github/
  workflows/ci.yml           CI/CD pipeline
  ISSUE_TEMPLATE/            defect report template
  pull_request_template.md
catalog/                     testing approaches and input sets
targets/                     one profile for each target: demo-shop, parabank, shopify-store
docs/
  architecture.md            components, the testing loop, where AI is used
  test-strategy.md           scope, approaches, oracles, regression pack, defect management
  parabank-exploratory-test-pack.md   150 banking tests in 13 sections
  user-guide.md              web app, schedules, reports, settings
  roadmap.md                 what is built and what is planned
qa/
  build-history.json         every build's results (written by CI)
qa-reports/                  generated QA reports, charts, test scripts and evidence for each target
scripts/                     README updater, sample reports, desktop shortcut
src/exploratest/
  run.py                     plans a run and chooses AI or offline rules
  session.py                 the testing loop (LangGraph)
  browser_agent.py           reading pages, actions, sign-in, allowed sites
  analysis.py · deciders.py  the OpenAI stages and the offline rules
  claude_engine.py           the Claude stages: hypotheses, actions, verdicts
  investigation.py           risks, unusual behaviour and leads to follow
  oracles.py · ledger.py     the automatic checks, and the bank's money rules
  harvest.py · pack.py       bugs to regression tests, and the versioned pack
  reports.py · report_site.py · charts.py   QA reports
  web/                       web app server and desktop launcher
web/public/                  web app pages
demo/                        the public demo: its saved results, instructions and settings (scripts/build_demo.py)
tests/
  unit/ integration/         Exploratest's own tests, including the benchmark
  regression/                generated regression packs, by target
```

---

<p align="center">Built by <a href="https://github.com/jfix1974QA">James</a> · Python · Playwright · LangGraph · OpenAI · Claude · GitHub Actions</p>

<!-- EXPLORATEST:UPDATED:START -->
<sub>Live sections last updated automatically by CI on 2026-12-27T14:22:59Z (build #74, commit `83ff760`).</sub>
<!-- EXPLORATEST:UPDATED:END -->
