# Code review after fixes: eol-compliance-agent

Second review, updated on 2026-12-14 after the follow-up fixes (N2 to N5, plus the README and price comment). It covers the working tree on top of commit `9791682`. Original review: [code-review.md](code-review.md).

**Verdict:** Every finding from both earlier reviews that was in scope is now resolved. Nothing high or medium is open except N1 (link and URL stripping is best-effort), which is documented rather than changed in code. I found no new issues in the refactor. The remaining items are all Low.

How I checked: I read the current code and ran the test suite (18 passing). I also confirmed `uv run agent.py` with no question still prints the usage message. The earlier throwaway experiments with a fake client are now permanent tests in `tests/test_agent.py`.

## Status of every finding

| Finding | Severity | Status | Evidence |
|---|---|---|---|
| Unexpected `stop_reason` crashes the loop; `max_tokens` too low | High | Fixed | Test: `max_tokens` reply prints the partial answer and a warning and stops after one call. `MAX_TOKENS` is 4096. |
| Notice facts not validated | Medium | Fixed | `draft_owner_notice` rejects unknown teams, OS and zero-device combinations, and takes count and date from our data. Tests cover each case. |
| Values pasted unescaped into notices | Medium | Mitigated, best-effort | Newlines, `scheme://` and `www.` URLs and markdown links are stripped and tested. See N1. |
| Filename collisions | Medium | Fixed | Timestamp plus exclusive create. Tested. |
| No error handling around the API call | Medium | Fixed | Test: API error prints the summary and writes a `status: error` line to `runs.jsonl`. |
| Paths relative to current directory | Medium | Fixed | `inventory.py`, `generate_inventory.py` and `agent.py` use `__file__`. |
| Wrong tense in notices | Low | Fixed | Past and future wording, both tested. |
| **N2** No tests for `agent.py` | Medium | Fixed | Loop moved into `run()`/`main()`. `tests/test_agent.py` covers `end_turn`, a tool call, an unexpected stop reason, an API error and Ctrl-C using a fake client. |
| **N5** Log skipped on Ctrl-C or unexpected error | Low | Fixed | Summary and log are written in a `finally` block. Test: Ctrl-C still writes a `status: interrupted` line and re-raises. A log-write failure prints a warning instead of crashing. |
| **N3** String `"6"` flagged as a wrong count | Low | Fixed | Count is converted to an int before comparing; non-numeric values are still reported. Tested. |
| **N4** Absolute path returned to the model | Low | Fixed | `draft_owner_notice` returns only the filename. Tested, including in the path-traversal test. |
| **N7** README claims untested behaviour | Low | Fixed | The claims in question (always logged, stop-reason handling) are now tested, and the README test list matches the 18 tests. |
| Price comment said "fill these in" | Low | Fixed | Comment now states 0.10 / 0.50 USD per MTok for Haiku 5.5, verified on 2026-12-14. That verification was supplied by the project owner; I did not check the pricing page myself. |
| **N1** Link and URL stripping is best-effort | Medium | Documented, not changed in code | README now lists exactly what is stripped and says bare domains, emails, `javascript:` links, HTML and markdown emphasis pass through. Notices are described as human-reviewed drafts. |
| **N6** Case-insensitive team lookup could shadow teams | Low | Open | Only matters if the inventory holds two teams differing by case. |

## New findings from this round

None. I specifically checked the parts the refactor touched:

- `run()` returns the log record only on normal exits. On an exception the `finally` block runs first and the exception propagates, which is the intended behaviour.
- The inner `try/except Exception` around the API call and the outer `except BaseException` don't overlap. API errors end the run cleanly, and everything else is logged and re-raised.
- `main()` now loads `.env` and checks the API key at call time instead of at import, so importing `agent` in tests has no side effects.
- The tests use a temporary log directory, so they don't write to the real `logs/runs.jsonl`.

## Still open (all Low)

- N1 in code: the cleaning filter still lets bare domains, emails and HTML through. Only the documentation changed.
- Tool inputs are not type- or range-checked, apart from the device count, so bad values become generic tool errors (`tools.py:52-62`, `tools.py:71-73`).
- One malformed `last_patch_date` or a missing CSV column breaks every query that filters on patch age (`tools.py:62`).
- Notice filenames are not length-limited, and a name that is a Windows reserved word could fail on Windows (`tools.py:26-30`). Both come back as tool errors.
- `logs/runs.jsonl` stores the question and tool inputs in plain text.
- Nothing caps tool calls per step, only steps per run.
- N6, as above.
- Fake-data quirks: hostname location code can differ from the `location` column, and the generator's fixed `REFERENCE_DATE` drifts against `date.today()` (`generate_inventory.py:10`, `generate_inventory.py:45`).
- `main.py:20` assumes the first response block is text.
- `tests/test_tools.py:5` hardcodes 36 Windows 10 devices.

These are listed under "Known limitations" in the README.

## What held up

- Path traversal protection is intact: sanitized names, exclusive create, and a resolved-path check. The traversal test passes against a deliberately hostile inventory.
- `.env`, `logs/` and `output/` are git-ignored, and no secrets are tracked.
- Tools remain read-only apart from the one local draft file. There is still no network, email or send capability.

## Suggested next fixes, in order

1. Add type and range validation for tool inputs, with clear error messages for the model.
2. Cap tool calls per step and total notices per run.
3. If the notices will ever be sent automatically, strengthen the text cleaning (bare domains, emails, HTML) or switch to a fixed template with allow-listed fields.
4. Add the human approval step described in the README before anything could be sent.
