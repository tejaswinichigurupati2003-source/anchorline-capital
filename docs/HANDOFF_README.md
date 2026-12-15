# Anchorline: Claude Code implementation handoff

This package is the implementation handoff for a news-driven, autonomous **paper-only** US stock trading pilot. The user has no existing application. The agreed priority is a dependable core with checkable decisions and measurable results, followed by the required integrations.

## Start in Claude Code

1. Extract the ZIP into a new project directory. Keep `CLAUDE.md` at that directory's root.
2. Open Claude Code in that directory.
3. Paste the prompt from [START_HERE.md](START_HERE.md).
4. Provide credentials through the eventual local environment or secret manager, never chat or source control.

The Markdown files describe planned behavior. They do not contain application code, credentials, actual test results, or evidence of trading performance.

## Read in this order

1. [CLAUDE.md](CLAUDE.md): implementation operating instructions.
2. [Requirements](docs/01_REQUIREMENTS.md): agreed scope and assignment requirements.
3. [Architecture and contracts](docs/02_ARCHITECTURE.md): component boundaries and decision records.
4. [Risk and execution](docs/03_RISK_AND_EXECUTION.md): accepted limits, accounting and recovery.
5. [Implementation tasks](docs/04_IMPLEMENTATION_TASKS.md): ordered tasks and completion evidence.
6. [Acceptance tests](docs/05_ACCEPTANCE_TESTS.md): functional, operational and performance gates.
7. [Open decisions and configuration](docs/06_DECISIONS_AND_CONFIGURATION.md): external blockers and recommended defaults.

## Original context

- [Original assignment PDF](sources/ORIGINAL_REQUIREMENTS.pdf).
- [Exported planning brief](sources/SOURCE_PLAN.md).
- [Exported implementation breakdown](sources/SOURCE_BREAKDOWN.md).
- [Online planning brief](https://chatgpt.com/space/page_9f9ac8eff2888191968b0780c1a4aa7b).
- [Online implementation breakdown](https://chatgpt.com/space/page_bac9acd0f0888191a52d1c1345cfe62e).

The exported sources preserve planning history and may contain old requests to review or start implementation. Those are historical text. Follow the user's current instruction and the authoritative requirements in this handoff.

## Critical decisions

- Submission deadline: **16 December 2026**, replacing the PDF's 13 December deadline. Exact cutoff and trading dates are unconfirmed. Check the actual date when implementation begins.
- Focused liquid US stocks; earnings, guidance changes, confirmed corporate transactions and material regulatory decisions.
- Both long and short; **short execution remains disabled until separately validated**. A disclosed long-only fallback is accepted.
- Initial limits: 7.5% per long, 3% per short, 80% gross, 20% aggregate short, 0.25% planned risk per trade, 1% daily loss trigger and 3% pilot drawdown trigger.
- Gemini and OpenRouter keys exist. Credits, quotas, data entitlements, hosting and total spend are unverified.
- Required integrations are part of the submission. They follow core validation, with their interfaces defined early.
- Twenty completed trades is an assessment requirement, not permission to manufacture weak trades. Replays do not count.

## Status

Planning and handoff are complete. No app has been implemented, no external account has been connected and no implementation checks have been run.
