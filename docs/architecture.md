# Architecture

Components, the testing loop, where AI is used, and how a run flows. Parts that are designed but not built yet are marked in the [roadmap](roadmap.md).

[← Back to the README](../README.md)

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

### Claude for ParaBank

A target can name its own AI in its profile. ParaBank does; the Demo Shop and the Shopify store use the default above.

```yaml
ai:
  provider: claude
  model: claude-opus-5-6
  effort: medium
```

```mermaid
flowchart LR
  L["Test pack<br/>docs/parabank-exploratory-test-pack.md"] --> C["Claude<br/>opportunity, hypothesis, action"]
  C --> P["Playwright<br/>carries it out"] --> D["Checks, then Claude<br/>actual against expected"] --> R["QA reports"]
  D -- next step --> C
```

- **Two model calls a step** (`claude_engine.py`): one plans (opportunity, hypothesis, pack test and action), one evaluates.
- **Hypothesis:** one problem that may exist, stated before the action. The evaluate stage marks it *problem seen*, *ruled out* or *unclear*.
- **Test pack:** Claude is given the steps and expected results of the pack's tests for the approach. It names the test a step serves, and says whether its expected result was met.
- **Where to see it:** *Hypothesis* and *Test pack* lines on each step in the web app, `suppose` lines in the session log, the defect candidate, and the *Hypotheses tested by the AI* table in the exploratory report.
- **Findings** are `ai-judge` findings, as above: marked for review, never regression tests by themselves. The automatic checks still run first.
- **Fallbacks:** an unusable reply means the rules do that step. After 3 failed requests in a row the rest of the session uses the rules. The key and the model name are checked, free of charge, before the run starts.
- **What is sent to Anthropic:** the text and controls of the bank's pages, the steps taken and the test pack. The sign-in and session ids are not sent.
- **Refusals:** the API's server-side fallback is on, so if a safety check declines a testing request, another Claude model answers it.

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

## 🏗️ Architecture

### System overview

This is the full design. Not built yet: the app map, git-diff ranking, the repro minimiser and the defect tracker.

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
| **App mapper** *(planned)* | Crawls screens, forms, roles and endpoints into a state graph |
| **Planner** | Before each session the AI picks the next approach, from its priority, what earlier runs learnt and what this run has found. Offline rules go by priority. Ticked approaches skip it |
| **Memory** | From the SQLite history, for each target: approaches run, hypotheses settled, known problems and whether their regression test now passes. Given to the AI planner and to every AI session as data |
| **Executors** | UI agent, API agent, accessibility and performance agent, chaos agent, each with persona support |
| **Oracles** | Deterministic checks (console, page errors, HTTP 5xx, broken links, axe, cart and bank maths) plus an AI judge whose findings need review |
| **Repro minimiser** *(planned)* | Shrinks a failing trace into the shortest deterministic pytest test |
| **Dedupe** | Fingerprints findings (error signature + location + oracle) so each bug is filed once |
| **Reporter** | Files issues, opens regression-test PRs, publishes reports and the build feed |
| **Memory** | Charters run, states visited, bugs found; drives coverage-gap targeting |

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Language | **Python** 3.12+ (managed with uv, typed with pydantic and mypy) |
| Browser automation | **Playwright** for Python: gives the AI the ability to interact with the website (it reads each page, then clicks, types and navigates for the agent), plus tracing, HAR capture and route interception |
| AI reasoning and decisions | **OpenAI API** (JSON-mode chat completions, validated with pydantic; offline heuristic fallback). **Claude API** for the ParaBank target (structured outputs) |
| Agent workflow | **LangGraph**: a `StateGraph` session loop of observe → decide → act → check |
| Test execution | **pytest**: the regression pack, the unit and integration suites, and the plugin that runs them from the CLI and web app |
| Test history and findings | **SQLite**: every run, finding, bug and regression result, with each bug's history across builds |
| Test reporting | **Allure**: exploration sessions (steps, screenshots, traces) and regression results in one report |
| Accessibility | axe-core (injected into the page by Playwright) |
| Performance *(planned)* | Lighthouse CI |
| API fuzzing *(planned)* | Schemathesis (OpenAPI-driven), `fast-check` (property-based testing) |
| Security *(planned)* | OWASP ZAP (passive on third-party platforms, active only on owned targets) |
| Load *(planned)* | k6 (owned targets only) |
| Test data *(planned)* | `@faker-js/faker`, Big List of Naughty Strings |
| LLM observability *(planned)* | Langfuse |
| Reporting | Allure, auto-generated README, JSON build feed |
| Web app | Python standard-library server, vanilla JavaScript UI, server-sent events for live progress |
| Unit & integration tests | pytest, Playwright, axe-core, ruff, mypy |
| CI/CD | **GitHub Actions** |
| Defect tracking *(planned)* | GitLab issues (self-hosted CE) via REST API |

## 🤖 The AI element

AI is used in **five places**. Three of them are stages of the [exploratory testing loop](#-the-exploratory-testing-loop), which runs today; each has offline rules as a fallback, and guardrails so the output is trustworthy.

| Where | What the AI does | Guardrail |
|---|---|---|
| **1. Planning** *(roadmap)* | Turns the app map, git diff and catalogue into risk-ranked charters (*"Explore X with Y to discover Z"*) | Fixed catalogue; budgets per session; allowed-host list |
| **2. Analysis** (loop stage 1) | Reads the page and what has been tried, and identifies the next testing opportunity | Bounded by the charter's mission and its step and time budgets |
| **3. Test action generation** (loop stage 2) | Chooses the next action, like a human tester, and states the behaviour it expects | Action allow-list; only elements on the page; stays on allowed hosts; never enters real credentials; stops on CAPTCHA |
| **4. Evaluation** (loop stage 4) | Compares actual behaviour with expected behaviour and judges subjective problems: wrong data, misleading messages, broken flows (FEW HICCUPPS) | Deterministic checks run first and take precedence; AI findings are labelled *needs review* and never enter the regression pack without a human |
| **5. Test generation** | Converts findings into deterministic pytest + Playwright tests | Only deterministic findings; one test per fingerprint; never overwrites a reviewed test; new tests are kept with the build for a person to review |
