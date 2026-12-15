# Requirements and agreed decisions

## Goal

Build an autonomous, news-driven US stock paper-trading pilot for Anchorline Capital, starting with $100,000 of pretend money. The core should make checkable, event-based decisions, enforce risk independently of the model, survive failures and produce credible evaluation evidence.

The user has only the original assignment PDF. There is no existing implementation.

## Agreed with the user

| Item | Decision |
|---|---|
| Deadline | Submission on 16 December 2026; exact time/timezone unconfirmed. This replaces the PDF's 13 December deadline. |
| Trading dates | Not confirmed. Do not assume the PDF's 14–18 December dates still apply. |
| Coverage | Focused, testable coverage of liquid US stocks. |
| Events | Earnings, guidance changes, confirmed corporate transactions and material regulatory decisions. |
| Directions | Long and short; shorts enabled only after separate validation. Disclosed long-only fallback accepted. |
| Model access | Gemini and OpenRouter API keys available; funded credits, quotas and model availability unverified. |
| Risk limits | Accepted limits in docs/03_RISK_AND_EXECUTION.md. |
| Sequence | Strong core first; required integrations after core validation. |
| Implementation owner | User intends Claude Code to implement; this package is the handoff. |

## Assignment requirements to preserve

- Operate autonomously on every US trading day of the confirmed pilot.
- Open each position for a specific news event and close within three trading days.
- No single stock above 10% of the portfolio; sufficient cash at all times.
- At least 20 completed trades by pilot end, with no unjustified trades merely to meet volume.
- Keep a written rationale and links to supporting news for every trade.
- Choose public sources and track their reliability; learn from closed outcomes.
- Apply permitted changes to pilot conditions received from the authorized email sender, with auditable policy versions.
- Send a short report before US market open, including quiet days.
- Show a full investment-head view, owner summary and representative family view limited to that family's allocation.
- Investment-head view includes the daily cost of running the system.
- Submit a live system/dashboard link and GitHub repository.
- Paper account only; no live account, real-money connection or real trading.

The PDF names squad_1@pg27.mesaschool.co as the report recipient and policy sender. Implement the configuration and verification for this address. Actual sending requires explicit user authorization; the PDF alone does not grant it.

The PDF requests paper account keys through an organizer-provided private form. Never include keys in the repository, reports or dashboard. Do not disclose them without the user's specific instruction.

## Definition of a complete outcome

- The real deployed path connects event evidence, model analysis, deterministic risk checks, paper execution, exits and outcomes.
- The ledger agrees with broker records and all views derive from the ledger.
- Required email and dashboards work with their intended access controls.
- Recovery and risk checks pass; unavailable features remain disabled and visible.
- Evaluation clearly distinguishes software correctness, simulated execution, observed broker behavior and investment performance.
- Public links work for evaluators without exposing family data or credentials.

## Scope boundaries

No real-money trading, extra asset classes or broad speculative event coverage. Extra strategies, complex model ensembles and visual polish are deferred until required behavior is reliable.

The 20-trade requirement remains a potential conflict with quality and a short pilot. Track opportunity volume and report shortfalls honestly. Widening the screened universe within the agreed categories is a proposed response, not a guarantee of compliance.

## Open assessment facts

Exact cutoff, trading dates, permission to short, completed-trade definition, holding-period counting, final-session closure, permitted email changes, report cutoff and family allocations require external confirmation. Defaults are documented separately and must not be presented as organizer decisions.
