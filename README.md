<h1 align="center">Exploratest: Agentic AI Exploratory Testing Framework</h1>

<p align="center">
An AI agent that explores a web application like a tester, records evidence for every bug it finds,
and turns each one into a regression test. Built with Python, Playwright, LangGraph, OpenAI and Claude,
with QA reports for every target.
</p>

<p align="center">
  <a href="https://www.python.org"><img alt="Python" src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white"></a>
  <a href="https://playwright.dev/python/"><img alt="Playwright" src="https://img.shields.io/badge/Playwright-Python-2EAD33?logo=playwright&logoColor=white"></a>
  <a href="#ai-in-this-framework"><img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-Agent_workflow-1C3C3C?logo=langchain&logoColor=white"></a>
  <a href="#ai-in-this-framework"><img alt="OpenAI API" src="https://img.shields.io/badge/OpenAI-API-412991?logo=openai&logoColor=white"></a>
  <a href="#ai-in-this-framework"><img alt="Claude API" src="https://img.shields.io/badge/Claude-ParaBank_target-D97757?logo=claude&logoColor=white"></a>
  <a href="#test-strategy"><img alt="pytest" src="https://img.shields.io/badge/pytest-Regression_pack-0A9EDC?logo=pytest&logoColor=white"></a>
  <a href="#getting-started"><img alt="SQLite" src="https://img.shields.io/badge/SQLite-Test_history-003B57?logo=sqlite&logoColor=white"></a>
  <a href="#metrics"><img alt="Allure" src="https://img.shields.io/badge/Allure-Reports-FF6F00"></a>
  <a href="#cicd-pipeline"><img alt="GitHub Actions" src="https://img.shields.io/badge/GitHub_Actions-Workflow-2088FF?logo=githubactions&logoColor=white"></a>
</p>

<div align="center">

<!-- EXPLORATEST:BADGES:START -->
[![CI](https://github.com/jfix1974QA/exploratest/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jfix1974QA/exploratest/actions/workflows/ci.yml)
[![Regression](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjfix1974QA%2Fexploratest%2Fmain%2Fqa-reports%2Fbadges%2Ftests.json)](qa-reports/README.md)
[![AI findings](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjfix1974QA%2Fexploratest%2Fmain%2Fqa-reports%2Fbadges%2Ffindings.json)](https://github.com/jfix1974QA/exploratest/actions)
[![AI-generated tests](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjfix1974QA%2Fexploratest%2Fmain%2Fqa-reports%2Fbadges%2Fgenerated.json)](tests/regression)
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

> **About the results:** the agent is measured against a Demo Shop with **5 planted bugs**. An automated benchmark checks that a
> full run finds all of them, and that the fixed version of the same shop gives **no findings**, so there are no false alarms.
> The reports in this repository come from that Demo Shop. It is a practice target, so it gets no release verdict.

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

- **Explores on its own**: 34 testing approaches (boundary values, money tours, saboteur tours, accessibility sweeps and more) in five categories, each run as a session with a mission and a step and time budget.
- **Judges with evidence**: script errors, server errors, broken links, WCAG 2.2 AA problems, and cart and bank arithmetic are checked after every step. Each bug has steps, a screenshot, a trace and network logs.
- **Turns every bug into a test**: a pytest + Playwright test replays the steps and fails while the bug is there, with more tests around it. The pack is versioned for each target, and a defect is retired after 3 passing runs in a row.
- **Reports like a QA team**: exploratory and regression execution reports, test scripts and scenarios, and a defect and QA summary, for each target.
- **Runs from an accessible web app**: start or schedule runs, follow them live and review the evidence.

| Start a run | Review the findings |
|---|---|
| ![New run page: choose a target, depth and testing approaches](docs/screenshots/web-new-run.png) | ![Run page: findings with evidence and steps to reproduce](docs/screenshots/web-run.png) |

**Targets**

| Target | What it is | What is tested |
|---|---|---|
| **Shopify QA store** | A development store, password protected | Basket, discounts, products, search, forms, privacy, accessibility |
| **ParaBank demo bank** | [Parasoft's public practice bank](https://parabank.parasoft.com/parabank/index.htm) | Transfers, bill payments, balances, loans, transaction search, accessibility |
| **Demo Shop** | Built in, runs on your computer | Practice target with 5 planted bugs, used for the benchmark |

**Known limitations**

- **One desktop browser.** Sessions run in Chromium with one customer. Approaches that need a second customer, a phone-sized screen or a forced session expiry explore as far as one browser allows ([details](docs/test-strategy.md#exploratory-testing-approaches)).
- **Unfinished sessions prove nothing.** A session that gets stuck or meets a CAPTCHA is reported as *Incomplete*, never as passed. CAPTCHAs are never bypassed.
- **Bugs are not filed as issues automatically yet.** That and other plans are on the [roadmap](docs/roadmap.md).

**Tech stack**

| Area | Tools |
|---|---|
| Language | Python 3.12+, uv, pydantic, mypy (types), ruff (lint) |
| Browser automation | Playwright: how the AI reads and interacts with the website |
| AI | Reasoning and decisions by the OpenAI API, or by the Claude API for ParaBank, with seeded offline rules when there is no key |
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

  AI[[OpenAI API, Claude for ParaBank,<br/>or offline rules]]
  CAT & PROF --> A
  A & G & V -.-> AI
  E <--> PW[Playwright<br/>Chromium] <--> SITE[(Shopify · ParaBank · Demo Shop)]
  R --> H & DB --> QA
```

**How a run flows**

1. **The planner** picks the approaches that apply to the target, by priority or as you ticked them.
2. **Sign-in** happens in a separate browser session, so passwords are never in the recorded evidence.
3. **The loop** reads the page, chooses an action and the behaviour it expects, carries it out, and compares what happened.
4. **Checks run first.** An AI judgement never overrides them, and is always marked *needs review*.
5. **Every confirmed bug** becomes a regression test, plus tests around it.
6. **The reports** are rebuilt from the run history.

More detail: [docs/architecture.md](docs/architecture.md).

---

## AI in this framework

| Where | What the AI does | Without an API key |
|---|---|---|
| **Analyse** | Reads the page and names the most valuable thing to test next | Rules: untested inputs, then unvisited pages, then state changes |
| **Generate** | Chooses the action and states what a correct application would do | A seeded, repeatable decider using boundary values and input sets |
| **Evaluate** | Compares actual with expected behaviour and the target's business rules | The automatic checks alone |

**Claude for ParaBank.** The ParaBank target reasons with Claude instead. Before each action Claude states a *hypothesis* (a problem that
may exist, such as "a negative transfer may be accepted") and the test of the [ParaBank test pack](docs/parabank-exploratory-test-pack.md)
it serves. Afterwards it says whether the problem was seen, and whether the pack's expected result was met. The report lists every
hypothesis. Its findings are AI judgements: a person confirms them, and they never become regression tests by themselves.

### Example

<!-- The block between the markers is replaced by CI with a real example when a run provides one. -->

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

### Guardrails

| Guardrail | How |
|---|---|
| Evidence first | Checks decide what is a bug. AI findings are labelled *needs review* and never enter the regression pack by themselves |
| Allowed sites only | The browser can only open or send data to the hosts in the target's profile, and pages the profile rules out are never requested |
| Limited actions | Click, fill, go to a page, go back or stop, and only on elements that are on the page |
| Secrets | Read from the environment, never written to code, logs, traces or reports |
| Budgets | Every session stops at its step or time limit |

---

## CI/CD pipeline

```mermaid
flowchart LR
  T{{push · 02:00 and 14:00 UTC<br/>pull request · manual}} --> B[Lint, types<br/>and tests]
  B --> R[Regression pack<br/>blocks the build]
  R --> E[Explore<br/>does not block]
  E --> H[New regression tests<br/>to review]
  R & E --> P[Allure and QA reports]
  P --> U[Update README<br/>and build history]
```

| Stage | What happens |
|---|---|
| Triggers | Push to `main`, pull requests, 02:00 UTC (regression and a full exploration), 14:00 UTC (regression only), and manual runs with a choice of target and depth |
| Test | ruff, mypy, unit and integration tests, including the Demo Shop benchmark |
| Regression | Every test in the pack. A failure fails the build |
| Explore | The agent explores the target. New bugs do not fail the build |
| Harvest | New bugs become regression tests, kept with the build as the `new-regression-tests` download for a person to review |
| Publish | QA reports are committed to `main`, and the Allure report is kept with the build; the badges and [Build results](#build-results) update themselves |

**Secrets:** `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` (ParaBank only), `SHOPIFY_STOREFRONT_PASSWORD`, `PARABANK_USERNAME` and `PARABANK_PASSWORD` (repository secrets).
Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## Build results

Updated automatically by CI after every build of `main`.

<!-- EXPLORATEST:BUILDS:START -->
| Build | Date (UTC) | Commit | Result | Tests passed | Pass rate | AI findings | Tests generated | Allure report |
|---|---|---|---|---|---|---|---|---|
| [#46](https://github.com/jfix1974QA/exploratest/actions/runs/51243269924) | 2026-12-23 04:16 | `6fcfffc` | ✅ Passed | 0/0 | n/a | 3 | 3 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51243269924#artifacts) |
| [#45](https://github.com/jfix1974QA/exploratest/actions/runs/51158881152) | 2026-12-22 20:25 | `43790bf` | ✅ Passed | 0/0 | n/a | n/a | n/a | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51158881152#artifacts) |
| [#44](https://github.com/jfix1974QA/exploratest/actions/runs/51082486472) | 2026-12-22 14:38 | `09e03a1` | ✅ Passed | 0/0 | n/a | 3 | 3 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51082486472#artifacts) |
| [#43](https://github.com/jfix1974QA/exploratest/actions/runs/51065315646) | 2026-12-22 13:16 | `a142da5` | ✅ Passed | 0/0 | n/a | 3 | 3 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51065315646#artifacts) |
| [#42](https://github.com/jfix1974QA/exploratest/actions/runs/51055968557) | 2026-12-22 12:29 | `f942e48` | ✅ Passed | 0/0 | n/a | 3 | 3 | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51055968557#artifacts) |

<sub>Showing the last 5 of 5 recorded builds. Full history: [`qa/build-history.json`](qa/build-history.json).</sub>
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
| Build | Result | Regression tests | Pass rate | Flaky | AI charters | AI findings | Tests generated | Duration | Allure report |
|---|---|---|---|---|---|---|---|---|---|
| [#46](https://github.com/jfix1974QA/exploratest/actions/runs/51243269924) | ✅ Passed | 0/0 | n/a | 0 | 4 | 3 | 3 | 0s | [View](https://github.com/jfix1974QA/exploratest/actions/runs/51243269924#artifacts) |
<!-- EXPLORATEST:STATS:END -->

**Reports** (for each target; start at the [index](qa-reports/README.md))

| Report | Demo Shop |
|---|---|
| Exploratory automation execution report | [view](qa-reports/demo-shop/exploratory-execution-report.md) |
| Regression automation execution report | [view](qa-reports/demo-shop/regression-execution-report.md) |
| Test scripts and scenarios | [view](qa-reports/demo-shop/test-scripts-and-scenarios.md) |
| Defect and QA summary | [view](qa-reports/demo-shop/defect-and-qa-summary.md) |

---

## Getting started

```bash
git clone https://github.com/jfix1974QA/exploratest.git
cd exploratest
uv sync
uv run playwright install chromium
cp .env.example .env     # optional: add your keys and sign-ins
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
  session.py                 the testing loop (LangGraph)
  browser_agent.py           reading pages, actions, sign-in, allowed sites
  analysis.py · deciders.py  the AI stages and their offline rules
  oracles.py                 the automatic checks
  harvest.py · pack.py       bugs to regression tests, and the versioned pack
  reports.py · report_site.py · charts.py   QA reports
  web/                       web app server and desktop launcher
web/public/                  web app pages
tests/
  unit/ integration/         Exploratest's own tests, including the benchmark
  regression/                generated regression packs, by target
```

---

<p align="center">Built by <a href="https://github.com/jfix1974QA">James</a> · Python · Playwright · LangGraph · OpenAI · Claude · GitHub Actions</p>

<!-- EXPLORATEST:UPDATED:START -->
<sub>Live sections last updated automatically by CI on 2026-12-23T04:16:42Z (build #46, commit `6fcfffc`).</sub>
<!-- EXPLORATEST:UPDATED:END -->
