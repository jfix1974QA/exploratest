<div align="center">

# 🧭 Exploratest

### Autonomous AI exploratory testing that turns every bug it finds into a regression test.

*AI agents explore your web app like a skilled tester, prove each bug with evidence, file it, and leave a growing regression suite behind after every build.*

![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge&logo=playwright&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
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
- [Architecture](#-architecture)
- [Tech stack](#-tech-stack)
- [The AI element](#-the-ai-element)
- [Test strategy](#-test-strategy)
- [CI/CD pipeline](#-cicd-pipeline)
- [Build history & portfolio feed](#-build-history--portfolio-feed)
- [Targets](#-targets)
- [Project structure](#-project-structure)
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
4. **Prove:** every finding is minimised into a **deterministic Playwright test** that reproduces it.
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
| 🔁 **Self-growing regression pack** | Candidate tests are stabilised (5× clean runs) and human-reviewed before promotion |
| 📈 **Live reporting** | Auto-updated README, per-build HTML reports, and a JSON feed for portfolio sites |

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

    subgraph Orchestrator["LangGraph.js orchestrator"]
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
| **Repro minimiser** | Shrinks a failing trace into the shortest deterministic Playwright test |
| **Dedupe** | Fingerprints findings (error signature + location + oracle) so each bug is filed once |
| **Reporter** | Files issues, opens regression-test PRs, publishes reports and the build feed |
| **Memory** | Charters run, states visited, bugs found; drives coverage-gap targeting |

---

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Language | **TypeScript** (Node.js) |
| Agent orchestration | **LangGraph.js**: stateful graph with loops, checkpoints and parallel sessions |
| LLM | OpenAI API, behind a provider-agnostic model gateway |
| Browser & API automation | **Playwright** (`@playwright/test`, `APIRequestContext`, route interception) |
| Accessibility | `@axe-core/playwright` |
| Performance | Lighthouse CI |
| API fuzzing | Schemathesis (OpenAPI-driven), `fast-check` (property-based testing) |
| Security | OWASP ZAP (passive on third-party platforms, active only on owned targets) |
| Load | k6 (owned targets only) |
| Test data | `@faker-js/faker`, Big List of Naughty Strings |
| LLM observability | Langfuse |
| Reporting | Playwright HTML report, Allure, auto-generated README, JSON build feed |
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
| **4. Test generation** | Converts findings and explored journeys into deterministic Playwright tests | 5× stability runs, dedupe and human review before entering the regression pack |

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

### Regression pack lifecycle
```text
candidate ─▶ dedupe ─▶ stabilise (5× clean runs) ─▶ PR review ─▶ regression pack
                              │
                         flaky ─▶ quarantine/
```
- **Bug tests** (`ai-bugs/`) are marked `test.fail()` until the fix lands, then become normal regression tests.
- **Flow tests** (`ai-flows/`) lock in explored journeys that work today, asserting invariants rather than pixels.
- Tests that start failing intermittently are **quarantined automatically**. A nightly job prunes overlapping or obsolete tests.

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
| **1** | Shopify storefront (development store) | `targets/shopify-store/profile.yaml` | Cart and discount maths, checkout in test mode, markets and currencies, app conflicts, accessibility |
| **2** | Mock financial site (owned) | `targets/mock-bank/profile.yaml` | Ledger invariants, double-spend races, IDOR, idempotency, active security scans, load |

---

## 🗂️ Project structure

```text
exploratest/
├── .github/workflows/ci.yml     # CI/CD pipeline
├── catalog/                     # exploratory techniques as data (tours, heuristics, inputs)
├── targets/
│   ├── shopify-store/profile.yaml
│   └── mock-bank/profile.yaml
├── src/
│   ├── graph/                   # LangGraph.js nodes: plan, observe, decide, act, check, minimize, report
│   ├── agents/                  # UI, API, a11y/perf, chaos executors
│   ├── oracles/                 # deterministic checks + LLM judge
│   ├── repro/                   # trace minimiser and test generator
│   ├── reporters/               # issue tracker, PRs, showcase, summary
│   └── mapper/                  # app crawler / state graph
├── tests/regression/
│   ├── smoke/  ai-bugs/  ai-flows/  manual/  quarantine/
├── scripts/update-readme.ts     # rewrites the live sections of this README
├── docs/build-history.json      # portfolio feed
└── exploratest-out/             # per-run output (git-ignored)
```

---

## ⚙️ Getting started

### Prerequisites
- Node.js 22+ · npm
- An LLM API key
- A test target: a Shopify **development store** or a local mock app
- *(Optional)* GitLab instance and token for defect filing

### Install
```bash
git clone https://github.com/<user>/exploratest.git
cd exploratest
npm ci
npx playwright install --with-deps
cp .env.example .env   # add your keys
```

### Run
```bash
npm run test:regression                                   # run the regression pack
npm run explore -- --target shopify-store --budget 15     # AI exploration session
npm run harvest                                           # turn findings into candidate tests and issues
npm run readme:update                                     # refresh the README locally
```

### Environment variables
| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | LLM access |
| `BASE_URL` | Target under test |
| `GITLAB_URL`, `GITLAB_TOKEN`, `GITLAB_PROJECT_ID` | Defect filing |
| `LANGFUSE_*` | LLM tracing (optional) |

All secrets are stored as **GitHub Actions secrets**, never committed.

---

## 🔧 Configuration

```yaml
# targets/shopify-store/profile.yaml
base_url: ${BASE_URL}
allowed_hosts: [my-dev-store.myshopify.com]
security_tests: passive_only     # never scan or fuzz Shopify itself
load_tests: false
captcha_policy: stop_and_flag    # never bypass
payments: test_mode_only
personas: [first-time-buyer, bargain-hunter, returning-customer, screen-reader]
invariants: [cart_math, inventory_decrements, order_matches_admin_api]
seed: scripts/seed-shopify.ts
reset: scripts/reset-shopify.ts
budgets: { pr_minutes: 15, nightly_minutes: 90, steps_per_charter: 60 }
```

---

## 🛡️ Safety & ethics

- Runs **only** against environments you own or are authorised to test, enforced by `allowed_hosts`.
- **Never** bypasses CAPTCHAs or bot protection, never uses real credentials, card numbers or personal data.
- Active security scanning and load testing are **disabled** for third-party platforms such as Shopify.
- Every LLM call is traced. Every AI-judged finding needs human confirmation.

---

## 🗺️ Roadmap

- [ ] **v0.1:** single UI agent, Playwright tools, deterministic oracles, catalogue v1
- [ ] **v0.2:** trace capture, repro minimiser, generated regression tests
- [ ] **v0.3:** app mapper and risk-based planner
- [ ] **v0.4:** defect filing with dedupe and evidence
- [ ] **v0.5:** CI/CD pipeline, auto-updating README and portfolio feed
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
