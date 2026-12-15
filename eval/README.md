# Model/gate evaluation (2026-12-16)

**Read this first.** 14 SYNTHETIC cases (fictional companies, invented figures), written by the same assistant that built
the pipeline, so labels are not independent and the cases are easy. 9 dev (used to choose models), 5 held-out (run once,
only for the two chosen routes). Counts this small prove the plumbing works and nothing about real-news accuracy or profit.

| Route (dev, n=9) | critical errors | missed | direction correct | mean latency | cost (est unless noted) |
|---|---|---|---|---|---|
| gemini direct `gemini-3.5-flash-lite` | 0 | 0 | 9/9 | 1.3 s | $0.016 |
| gemini direct `gemini-3.5-flash` | 0 | 0 | 9/9 | 6.2 s | $0.051 |
| OpenRouter `google/gemini-3.5-flash-lite` | 0 | 0 | 9/9 | 2.1 s | n/a (see note) |
| OpenRouter `google/gemini-3.5-flash` | 0 | 1 | 8/9 | 6.8 s | n/a |
| gemini `gemini-2.5-flash`, OpenRouter anthropic/openai/deepseek/llama/mistral/qwen | not run | | | | HTTP 404: model absent for this key, or blocked by an OpenRouter org guardrail (only Google models pass) |

Selected (dev only): **primary** gemini direct `gemini-3.5-flash-lite`; **fallback** OpenRouter `google/gemini-3.5-flash-lite`.
Held-out (n=5, run once): both routes 0 critical errors, 0 missed, 5/5; the syndicated duplicate (H4) was blocked by
event-key dedup, not by the model. Fallback is the same model family via a different route: it covers a Google API
outage/quota problem, not model-level diversity.

Spend: ~$0.09 of the $5.00 cap (Gemini cost is an *estimate* from assumed upper-bound rates; OpenRouter reported cost
is used when > 0, else the same estimate).

"Critical error" = approved after the code gate when the label says abstain/blocked/duplicate, or wrong ticker/direction.
The deterministic gate (`anchorline/evidence.py`) independently blocks unsupported quotes, numbers not in the source,
wrong/ambiguous issuer, stale items, and instruction-like source text (unit-tested; also unit-tested to block even
when the model complies). Not covered: real news, paywalled/403 articles, real consensus data, adversarial variety
beyond one injection case, run-to-run variance (temperature 0, single run each).

Reproduce: `python scripts/run_eval.py dev gemini:gemini-3.5-flash-lite` (needs keys in `.env`; spends real money).
