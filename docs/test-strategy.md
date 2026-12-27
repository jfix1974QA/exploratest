# Test strategy

Scope, approaches, entry and exit criteria, oracles, defect management, the regression pack, and how Exploratest itself is tested.

[← Back to the README](../README.md)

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

Exploratest has 34 exploratory testing approaches. Each is a charter in [`catalog/charters.yaml`](../catalog/charters.yaml), numbered by its place in that file. An approach runs on a target only if the target's profile includes its area, and with an API key every step also gets the AI evaluator's expected-versus-actual judgement.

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

✅ the approach's question is covered by deterministic checks. ◐ the session explores the question with one desktop browser and the checks that exist today; the rest needs the capability named, on the [roadmap](roadmap.md#-roadmap).

**Where each approach runs:**
- **Checkout approaches (3, 9, 10, 11, 14, 20)** run on the Demo Shop only. Shopify's checkout is hosted by Shopify itself, which is out of scope.
- **Shopify-only approaches (13, 17, 18, 19)** need features the Demo Shop doesn't have: variants, search, a consent banner and a mobile layout.

**Banking approaches (ParaBank only)**

| # | Approach | The question it answers |
|---|---|---|
| 21 | **Money transfer boundaries** | Are zero, negative, tiny, huge and badly written amounts refused? |
| 22 | **Account balance integrity** | Does the total still equal the sum of the accounts after money moves? |
| 23 | **Bill payment inputs** | Are unusual payees, account numbers and amounts handled safely? |
| 24 | **Loan request limits** | Are impossible loan amounts and down payments refused? |
| 25 | **Opening a new account** | Does a new account appear with the right balance and activity? |
| 26 | **Transaction search** | Do unusual ids, dates and amounts cause errors? |
| 27 | **Landmark tour of the bank** | Does every page and link work? |
| 28 | **Bank accessibility sweep** | Does every banking page meet WCAG 2.2 AA? |
| 29 | **Repeated payments** | Does submitting again move money twice? *(including double clicks)* |
| 30 | **Financial rounding and decimal precision** | Are fractions of a cent refused, or rounded the same way everywhere? |
| 31 | **Available balance versus account balance** | Can a customer spend more than the account holds? |
| 32 | **Transaction ordering and date integrity** | Are quick transactions all recorded, and odd dates handled? |
| 33 | **Multiple transaction reconciliation** | Do balances still match the history after many transactions? |
| 34 | **Financial transaction limits** | Are very large and repeated amounts limited? |

The [ParaBank exploratory test pack](parabank-exploratory-test-pack.md) sets out 150 banking tests in 13 sections, and which of them these approaches cover.

**The bank check (`bank-math`)** reads the accounts page and the messages after a transfer or payment. It reports a total that is not the sum of the accounts, a balance that is not an amount, and any transfer or payment of zero or less that was accepted.

**The financial invariants (`ledger`)** are rules that hold whatever a customer does. After every step the check reads the bank's own balances and histories, through the same addresses its pages use, and compares them with the step before. It never moves money itself.

| ID | Rule | A planted bug that proves the check |
|---|---|---|
| FI01 | The source debit equals the destination credit | A transfer that loses a cent |
| FI02 | A failed transaction changes no balance and no history | A refused transfer that takes $1 |
| FI03 | A completed transaction is in the history of every account it touched | A missing credit line |
| FI04 | Each balance is its opening balance plus credits minus debits | A balance that drifts |
| FI05 | Repeated submissions do not duplicate a payment | A double click that pays twice |
| FI06 | A zero-value transaction moves nothing and is not recorded | A recorded $0.00 transfer |
| FI07 | A negative amount is rejected | An accepted -1 |
| FI08 | An account shows the same balance on every page | A page that shows $1 less |
| FI09 | A transaction affects only the accounts it names | A credit to another account |
| FI10 | Amounts keep their precision | Two sides rounded differently |

It also reports a transfer or payment larger than the balance. That is a business rule, not an invariant, because a bank may agree an overdraft.

**Limits:** loan accounts are left out. Two identical payments sent on purpose, with the form opened again in between, are not called duplicates. If the bank's records cannot be read, nothing is judged.

### The five testing categories

The agentic AI exploratory testing framework organises the approaches into five main testing categories. Each charter's `category` says which one it belongs to, and the web app's New run page groups the approaches under these headings.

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
| API functional, contract and authorisation *(planned)* | Playwright API, Schemathesis | Regression: ✅ |
| Accessibility (WCAG 2.2 AA) | axe-core, keyboard sessions | Critical violations: ✅ |
| Performance budgets *(planned)* | Lighthouse CI | ⚠️ warn |
| Visual *(planned)* | Playwright screenshots | ⚠️ warn |
| Security (owned targets) *(planned)* | OWASP ZAP, authorisation probes | Nightly |
| Resilience / network chaos *(planned)* | Playwright routing | Nightly |
| Load (owned targets) *(planned)* | k6 | Release only |

### ✅ In scope
- **Shopify storefront (phase 1):** theme (Liquid, JS, CSS), installed apps, product and variant data, cart, discounts, gift cards, shipping zones, taxes, markets and currencies, customer accounts, search and filters, checkout using **test payment modes only**, accessibility, mobile layouts, SEO basics.
- **ParaBank demo bank:** accounts, transfers, bill payments, loans and transaction search on Parasoft's public practice bank. The site is shared with other testers, so the agent never opens its admin page (which clears the database for everyone), the raw API, customer look-up, registration or your contact details, and each run is small.
- **Sign-ins are not recorded.** The agent signs in with a separate browser context, so passwords are not in traces or network logs.
- Automatic regression-pack generation.
- *Planned:* Firefox and WebKit, mobile viewports, and automatic defect filing.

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

*Planned. Today defects are kept in the QA reports and the regression pack, and are not filed as issues.*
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
                         bug still there ─▶ ✗ fails      bug fixed ─▶ ✓ passes; retired after a week of passing runs
```
- **Only found bugs go in the pack**, with [tests around each one](#tests-around-each-defect). Every deterministic finding from a run is turned into a test automatically at the end of the run (`uv run exploratest harvest --in <run folder>` does the same for an earlier run). There are no hand-written tests in it.
- **One test per bug.** Tests are named by the bug's fingerprint, so finding the same bug again adds nothing, and a test you have reviewed or edited is never overwritten.
- **Faithful replays.** The test replays the steps the agent actually took (as readable Python Playwright code) and asks the same oracle (console, page errors, HTTP 5xx, broken links, axe, cart maths) whether the bug is back. Locators are scoped to page regions so a fix elsewhere on the page does not break the replay.
- **Checked after every step.** The oracle looks after each step of a replay, as it does while exploring, so a later step cannot hide a problem.
- **Fresh data for a local copy.** A profile can name a `local_reset` path (ParaBank's does). When the target runs on your own computer, its sample data is put back before each session and each test, so one cannot affect the next. Any other site is never reset. `EXPLORATEST_LOCAL_RESET=off` switches it off.
- **Verified both ways:** an integration test explores the Demo Shop with its 5 planted bugs, generates the 6 tests, and checks that all 6 **fail** with the bugs on and all 6 **pass** on the fixed shop.
- Demo Shop tests run against its fixed version (the bugs are "fixed"); set `DEMO_SHOP_BUGS=on` to watch them fail. In CI, new tests are kept with the build (the `new-regression-tests` download) for review.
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
2. **A defect and its tests have passed every regression run for a week:** at least 3 runs, with 7 days or more from the first to the latest. They are removed, the previous pack is archived, and a new version is created without them.

| Change | Version | Example |
|---|---|---|
| Defects retired | First number goes up | `1.4.0` → `2.0.0` |
| Defects added | Second number goes up | `1.3.0` → `1.4.0` |
| Only tests around a defect already in the pack added | Third number goes up | `1.4.0` → `1.4.1` |

- **Where it is kept.** `tests/regression/found/<target>/pack.json` lists every version of that target's pack: what was added or retired, when, and by which run. `tests/regression/archive/<target>/regression-pack-<target>-v<version>.zip` is the whole pack as it was.
- **Adding tests back by hand.** *Add tests from earlier runs* on the Regression pack page lists every defect that earlier versions had and the pack no longer does. Tick the ones you want and they go back in with all their tests, as a new version (`1.4.0` → `1.5.0`). On the command line: `uv run exploratest pack --archived`, then `uv run exploratest pack --add demo-shop/fp-b69492be`. The week starts again, so a defect added back is retired after another week of passing runs.
- **What counts as a pass.** The bug's own test passed and no test around it failed. A test around it that was *skipped*, because the page no longer offers that variant, does not stop the defect being retired. A failure starts the week again.
- **Part runs.** A run with only some of a defect's tests does not count as a pass, but a failure in it starts the week again.
- **A bug that comes back.** If an exploration finds a retired defect again, it is added again as a new version, and its week starts again.
- **Schedules** that run chosen tests leave out any that have been retired.
- **Running one pack.** Choose the target on the Regression pack page, choose its pack in a schedule, or use `uv run exploratest regression --target demo-shop`. A schedule or command with no target runs every pack; each pack's results and versions are still kept apart.
- **Where to see it.** The Regression pack page (choose a target: current version, how long each defect has been passing, and every version with its archive to download), the regression execution report, and `uv run exploratest pack`.
- **In CI** the run history is not kept between builds, so CI adds defects as new versions but does not retire them. Retiring happens where the history database is: the web app and command line.

### Metrics
Defects found (by severity and oracle) · false-positive rate · regression tests promoted · pack pass rate · flaky rate · catalogue coverage · mean time to repro.

## 🎯 Targets

| Phase | Target | Profile | Highlights |
|---|---|---|---|
| **0** | Demo Shop (built in, local) | `targets/demo-shop/profile.yaml` | Practice target with 5 planted bugs (cart maths, HTTP 500, script error, missing label, broken link); starts automatically |
| **1** | Shopify QA store (`james-qa-shop.myshopify.com`, password-protected) | `targets/shopify-store/profile.yaml` | Cart and discount maths, checkout in test mode, markets and currencies, app conflicts, accessibility |

## 🔬 How Exploratest is tested

| Suite | Command | What it proves |
|---|---|---|
| Lint and types | `uv run ruff check` and `uv run mypy` | Style, common bugs and security lint; static types across the package |
| Unit | `uv run pytest tests/unit` | Config validation, planner, every oracle against real browser scenarios, deciders, the analyse and evaluate stages (including OpenAI fallbacks with a fake client), Allure results per loop stage, schedule validation, next-run times and the scheduler queue, report figures (pass rates, coverage, defect status), the Markdown reports and well-formed SVG charts, host guard, CAPTCHA detection, demo shop behaviour |
| Integration: agent benchmark (offline rules) | `uv run pytest tests/integration` | A full seeded run finds **all 5 planted bugs** in the Demo Shop, its 6 generated tests fail with the bugs on and pass with them fixed, and the fixed shop gives **no** findings (no false positives) |
| Integration: testing loop | `uv run pytest tests/integration` | With a scripted OpenAI client, the AI runs every stage of the loop: it names opportunities and states expected behaviour, and its evaluation records an AI-judged finding for review that does **not** become a regression test. A session stops when its time budget is used |
| Integration: schedules | `uv run pytest tests/integration` | The API checks schedules (times, days, targets, tests) and blocks cross-site requests; two schedules due at the same minute both run, one after the other, and record their runs; Run now starts a schedule by hand; the Schedules pages pass axe in light and dark mode, show an error summary, and reflow at 320 px |
| Integration: reports | `uv run pytest tests/integration` | The Reports page shows all four reports with their charts in light and dark mode; each chart's data opens as a table; the pages pass axe and reflow at 320 px |
| Integration: web app | `uv run pytest tests/integration` | axe WCAG 2.2 AA scans of every view in light and dark mode, keyboard-only run from skip link to results, error summary, 320 px reflow, API security (cross-origin, path traversal, one run at a time) |
| Regression pack | `uv run exploratest regression` | One test per bug found by exploration; each fails while its bug is present |

## 🛡️ Safety & ethics

- Runs **only** against environments you own or are authorised to test, enforced by `allowed_hosts`.
- **Never** bypasses CAPTCHAs or bot protection, never uses real credentials, card numbers or personal data.
- Active security scanning and load testing are **disabled** for third-party platforms such as Shopify.
- What the AI decided at each step (hypothesis, action, expected and actual) is kept in the session log; the raw model replies are not. Every AI-judged finding needs human confirmation.
