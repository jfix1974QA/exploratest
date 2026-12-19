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
2. **Explore:** an agent drives a real browser (Playwright) and probes the API, deciding its next action from what it observes.
3. **Judge:** every observation passes through **oracles**: deterministic checks first (console errors, 5xx, accessibility, business invariants), then an LLM judge for subjective issues.
4. **Prove:** every finding is turned into a **deterministic pytest + Playwright test** that reproduces it.
5. **Report:** the bug is filed in the issue tracker with a trace, screenshots, HAR and the repro test, deduplicated by fingerprint.
6. **Regress:** stable, human-approved tests are promoted into the **regression pack**, which gates future merges.

> **Principle:** *Agents explore; code decides.* An LLM never alone decides that something is a bug without evidence, and no finding counts without a deterministic reproduction.

---

## ✨ Key features

| Feature | Description |
|---|---|
| 🧭 **Charter-driven exploration** | Session-based exploratory testing with missions, time and step budgets, and personas |
| 📚 **Heuristic catalogue** | Whittaker tours, SFDIPOT, FEW HICCUPPS and RCRCRC encoded as data (`catalog/*.yaml`) |
| 🎯 **Risk-based planning** | Prioritises recently changed code, historically buggy areas, money and authentication flows |
| 🖥️ **UI testing** | Playwright across Chromium, Firefox and WebKit, plus mobile viewports |
| 🔌 **API testing** | Schema-driven fuzzing, contract checks, authorisation probes (IDOR), idempotency |
| ♿ **Accessibility** | axe-core scans and keyboard-only sessions |
| ⚡ **Performance** | Lighthouse budgets on key pages |
| 🌐 **Network chaos** | Throttling, dropped and malformed responses via Playwright route interception |
| 🧪 **AI-assisted test generation** | Findings and explored journeys become deterministic Playwright regression tests |
| 🐞 **Automatic defect filing** | Deduplicated issues with full evidence and confidence labels |
| 🔁 **Self-growing regression pack** | Every bug an exploration run finds becomes a pytest test that fails while the bug is present; nothing else goes in the pack |
| 🖥️ **Accessible web app** | Start runs, watch them live and review evidence in the browser, built to WCAG 2.2 AA |
| 🛒 **Built-in Demo Shop** | A local practice target with five planted bugs, used to prove the agent finds real problems and reports no false ones |
| 📈 **Live reporting** | Auto-updated README, per-build HTML reports, and a JSON feed for portfolio sites |

---

## 💻 Web app

`uv run exploratest serve` starts the Exploratest web app at **http://127.0.0.1:4500**. Choose a target and depth, tick the exploratory testing approaches to run (one at a time or **Select all**), follow the live log, and review each finding with its reproduction steps, screenshot and Playwright trace.

The **Regression pack** page lists one test for **every bug the exploration runs have found**, and nothing else. Tick the tests you want (or **Select all**) and run them; each test's result, duration and failure message appear on the run page. Each finding on a run page links to its regression test.

| Start a run | Review findings and evidence |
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
        subgraph Session["Exploration session (loop)"]
            OBS[Observe<br/>a11y tree · DOM · network]
            DEC[Decide next action]
            ACT[Act]
            ORA[Oracles<br/>code checks → LLM judge]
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
    OBS --> DEC --> ACT --> ORA
    ORA -- budget left --> OBS
    ACT <--> PW <--> AUT
    PLAN -.-> LLM
    DEC -.-> LLM
    ORA -.-> LLM
    ORA -- finding --> EVD --> MIN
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

AI is used in **four places**. Each one has guardrails so the output is trustworthy.

| Where | What the AI does | Guardrail |
|---|---|---|
| **1. Planning** | Turns the app map, git diff and catalogue into risk-ranked charters (*"Explore X with Y to discover Z"*) | Fixed catalogue; budgets per session; allowed-host list |
| **2. Exploration** | Reads the accessibility tree and chooses the next action, like a human tester | Action allow-list; never enters real credentials; stops on CAPTCHA |
| **3. Judging** | Evaluates subjective problems: unclear errors, spec mismatches, UX inconsistencies (FEW HICCUPPS) | Must cite evidence; labelled `needs-triage` until a human confirms |
| **4. Test generation** | Converts findings and explored journeys into deterministic pytest + Playwright tests | 5× stability runs, dedupe and human review before entering the regression pack |

### Example from the project

> The block below is **replaced automatically** with a real showcase from the latest exploration run (`exploratest-out/showcase.json`). Until the first run it shows the format, using an **illustrative example** from the Shopify target.

<!-- EXPLORATEST:AI-EXAMPLE:START -->
**🧭 Charter** *(illustrative example)*
> Explore **cart discounts** with **boundary quantities and stacked codes** to discover **incorrect totals**.
> Persona: `bargain-hunter` · Budget: 40 steps / 10 min · Oracles: `cart-math`, `console`, `network`

**🔍 Agent reasoning (abridged)**
```text
[obs]   Cart: 1 × "Canvas Tote" £20.00. Discount field visible.
[think] Code SAVE10 is a fixed £10 discount. Boundary idea: does the discount persist
        if quantity drops below the minimum spend?
[act]   apply_code("SAVE10") → subtotal £10.00 ✔
[act]   set_quantity(line=1, qty=2) → subtotal £30.00 ✔
[act]   set_quantity(line=1, qty=0) → line removed
[obs]   Cart empty, but discount banner still says "SAVE10 applied −£10.00"
[act]   add_to_cart("Canvas Tote") → subtotal shows £10.00
[check] cart-math oracle: expected max(0, 20.00 − 10.00) with min-spend £25 → £20.00
        actual £10.00 → ❌ INVARIANT VIOLATION
```

**🐞 Finding**: `sev-high` · oracle `cart-math` (deterministic) · fingerprint `fp-3c91a2`
> Discount below its minimum spend stays applied after the cart is emptied and refilled.

**🧪 Generated regression test**
```ts
import { test, expect } from '@playwright/test';

// Generated by Exploratest from finding fp-3c91a2. Linked issue: #42
test.fail('discount is removed when cart falls below minimum spend @area-cart @sev-high @source-ai', async ({ page }) => {
  await page.goto('/products/canvas-tote');
  await page.getByRole('button', { name: 'Add to cart' }).click();
  await page.goto('/cart');
  await page.getByLabel('Discount code').fill('SAVE10');
  await page.getByRole('button', { name: 'Apply' }).click();
  await page.getByLabel('Quantity').fill('0');
  await page.goto('/products/canvas-tote');
  await page.getByRole('button', { name: 'Add to cart' }).click();
  await page.goto('/cart');
  await expect(page.getByTestId('cart-subtotal')).toHaveText('£20.00');
});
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
- **Mock financial site (phase 2):** authentication and MFA, sessions, accounts, transfers and payments, limits, scheduled payments, statements and exports, FX, audit log, ledger invariants, concurrency and double-spend, authorisation (IDOR), security scanning, load.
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
                         bug still there ─▶ ✗ fails      bug fixed ─▶ ✓ passes, and keeps it fixed
```
- **Only found bugs go in the pack.** Every deterministic finding from a run is turned into a test automatically at the end of the run (`uv run exploratest harvest --in <run folder>` does the same for an earlier run). There are no hand-written tests in it.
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
    P --> U[update README<br/>+ build feed]
```

| Trigger | Regression | Exploration | Harvest |
|---|---|---|---|
| **Pull request** | Smoke + affected areas | Short (≈10–15 min), changed areas only | ✗ |
| **Push to `main`** | Full pack | Medium | ✅ |
| **Nightly schedule** | Full pack | **Full catalogue**, all personas + chaos | ✅ |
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
| **2** | Mock financial site (owned) | `targets/mock-bank/profile.yaml` | Ledger invariants, double-spend races, IDOR, idempotency, active security scans, load |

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
│   ├── cli.py                    # exploratest explore | harvest | regression | history | serve | app | demo-shop
│   ├── run.py                    # plans charters, runs sessions, merges findings, records the run
│   ├── config.py                 # pydantic models and loaders for catalogue and profiles
│   ├── session.py                # LangGraph loop: observe → decide → act → check
│   ├── browser_agent.py          # observation, replayable locators, actions, host guard, sign-in
│   ├── deciders.py               # heuristic (offline, seeded) and OpenAI deciders
│   ├── oracles.py                # console, page errors, HTTP 5xx, broken links, axe, cart maths
│   ├── harvest.py                # bug → pytest regression test
│   ├── regression.py             # runs the regression pack with pytest
│   ├── regression_runtime.py     # bug_replay(): what each generated test uses
│   ├── pytest_plugin.py          # reports the pack's tests and results to the CLI and web app
│   ├── store.py                  # SQLite history of runs, findings, bugs and regression results
│   ├── allure_results.py         # exploration sessions as Allure results
│   ├── demo_shop.py              # local storefront with planted bugs
│   └── web/                      # web app server (server.py) and desktop launcher (launcher.py)
├── web/public/                   # web app UI (HTML, CSS, JavaScript)
├── pyproject.toml                # dependencies (uv), pytest, ruff and mypy settings
├── tests/
│   ├── unit/                     # fast tests (config, oracles, deciders, guards, demo shop)
│   ├── integration/              # agent benchmark and web app accessibility tests
│   └── regression/found/         # regression pack: one generated test per bug found (by target)
├── scripts/
│   ├── update_readme.py          # rewrites the live sections of this README
│   └── create-desktop-shortcut.ps1
├── assets/                       # exploratest.ico (Windows icon) and exploratest.png
└── docs/                         # build-history feed, badges, screenshots
```

## 🔬 How Exploratest is tested

| Suite | Command | What it proves |
|---|---|---|
| Lint and types | `uv run ruff check` and `uv run mypy` | Style, common bugs and security lint; static types across the package |
| Unit | `uv run pytest tests/unit` | Config validation, planner, every oracle against real browser scenarios, deciders (including LLM fallbacks with a fake client), host guard, CAPTCHA detection, demo shop behaviour |
| Integration: agent benchmark | `uv run pytest tests/integration` | A full seeded run finds **all 5 planted bugs** in the Demo Shop, its 6 generated tests fail with the bugs on and pass with them fixed, the fixed shop gives **no** findings (no false positives), and the OpenAI decider drives a session (with a scripted client) |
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
areas: [cart, discounts, navigation, accessibility, forms]
security_tests: passive_only     # never scan or fuzz Shopify itself
load_tests: false
captcha_policy: stop_and_flag    # never bypass
payments: test_mode_only
oracles: [http-5xx, page-errors, console-errors, broken-links, accessibility, cart-math]
budgets:
  short: { charters: 2, steps_per_charter: 15 }
  medium: { charters: 4, steps_per_charter: 25 }
  full: { charters: 99, steps_per_charter: 50 }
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
- [x] **v0.2 (part):** every bug found becomes a generated regression test; trace capture
- [ ] **v0.2:** repro minimiser (shortest steps that still show the bug)
- [ ] **v0.3:** app mapper and risk-based planner
- [ ] **v0.4:** defect filing with dedupe and evidence
- [x] **v0.5:** CI/CD pipeline, auto-updating README and portfolio feed
- [ ] **v0.6:** Shopify target: full charter set
- [ ] **v0.7:** API, accessibility, performance and chaos agents, personas
- [ ] **v0.8:** LLM judge, coverage dashboard
- [ ] **v1.0:** mock financial target: ledger, security, concurrency and load
- [ ] **Later:** mobile (Appium or Maestro), visual AI diffing

---

## 📄 License

MIT. See [`LICENSE`](LICENSE).

<!-- EXPLORATEST:UPDATED:START -->
<sub>README live sections not yet generated.</sub>
<!-- EXPLORATEST:UPDATED:END -->
