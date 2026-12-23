# Roadmap

What works today and what is planned.

[← Back to the README](../README.md)

## 🗺️ Roadmap

- [x] **v0.1:** single UI agent, Playwright tools, deterministic oracles, catalogue v1, Demo Shop benchmark
- [x] **Web app:** start runs, live progress, findings and evidence, WCAG 2.2 AA
- [x] **Scheduling:** exploration and regression runs on chosen days at any number of times a day, plus manual runs
- [x] **QA reports:** exploratory and regression execution, test scripts and scenarios, defect and QA summary, with charts, in the app and on GitHub
- [x] **v0.2 (part):** every bug found becomes a generated regression test; trace capture
- [ ] **v0.2:** repro minimiser (shortest steps that still show the bug)
- [x] **v0.3 (part):** AI planner
- [ ] **v0.3:** app mapper, and risk from code changes
- [ ] **v0.4:** defect filing with dedupe and evidence
- [x] **v0.5:** CI/CD pipeline, auto-updating README and portfolio feed
- [ ] **v0.6:** Shopify target: full charter set
- [ ] **v0.7:** API, accessibility, performance and chaos agents, personas
- [ ] **Approach capabilities:** a second browser tab and a second customer, network chaos, forced session expiry, mobile viewports, and checks for variant consistency, page-versus-basket consistency, tax and shipping, consent and duplicate orders
- [x] **v0.8 (part):** AI judge of expected against actual behaviour, and hypotheses (Claude)
- [ ] **v0.8:** coverage dashboard
- [x] **More agentic:** the AI plans which approaches to run, learns from earlier runs, and has been [measured against the planted bugs](../README.md#claude-against-the-offline-rules) once
- [ ] **AI measurement:** repeat the comparison, measure what learning from earlier runs adds, run Claude on the fixed shop to count false alarms, and group AI findings that share a cause
- [ ] **Later:** mobile (Appium or Maestro), visual AI diffing

## ✨ The full vision, including planned features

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
| 📋 **QA reports with charts** | Exploratory and regression execution reports, test scripts and scenarios, and a defect and QA summary, as web pages in the app and in the repository |
| 📈 **Live reporting** | Auto-updated README, per-build HTML reports, and a JSON feed for portfolio sites |
