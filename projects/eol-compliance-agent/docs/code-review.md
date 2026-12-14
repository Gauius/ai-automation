# Code review: eol-compliance-agent

Reviewed all Python files on 2026-12-14. No code was changed. No high-severity security issues were found; the one high item is a bug in the agent loop.

## High

- **`agent.py:59-82`**: The loop only handles `end_turn` and otherwise assumes tool calls. If Claude stops for another reason (`max_tokens`, `refusal`, `pause_turn`) with no tool calls, `results` is empty. The code then sends an empty user message, which the API rejects, so the run crashes and the partial answer is never shown.
- **`agent.py:49`**: `max_tokens=1024` makes this much more likely. Eight parallel `draft_owner_notice` calls can hit the limit mid-tool-call and leave a truncated tool request.

## Medium

- **`tools.py:62-73`**: `draft_owner_notice` writes the model's `owner_team`, `os_label`, `device_count` and `eol_date` into a file without checking them against the inventory or EOL table. The "never invent counts or dates" rule exists only in the system prompt, so a hallucinated or prompt-injected value ends up in a file meant for a real team.
- **`tools.py:64-69`**: Those values go into the notice text unescaped. Inventory fields reach the model as tool results, so injected text containing newlines or links can end up in the notice.
- **`tools.py:15-28`**: The sanitizing makes different inputs collide. `"A B"` and `"A-B"` produce the same filename, so one draft silently overwrites another. Two different drafts for the same team and OS also overwrite each other.
- **`agent.py:48-106`**: There is no error handling around the API call. If it raises (network, rate limit, 400), the summary and `runs.jsonl` entry are skipped, so a failed run, along with the tokens it spent, leaves no log.
- **`inventory.py:5`, `agent.py:95`**: `data/inventory.csv` and `logs/` are relative to the current directory, unlike `NOTICE_DIR`, which uses `__file__`. Running the agent or pytest from another directory fails or creates a stray `logs/` folder.

## Low

- **`tools.py:19`, `tools.py:27`**: A sanitized name that is only a Windows reserved word (for example team `"CON"` with an empty `os_label`) would fail on Windows. Very long names also raise an `OSError` because the filename isn't truncated. The agent catches both and reports them as tool errors.
- **`tools.py:34-41`, `tools.py:51-52`**: Inputs aren't type-checked. A string for `patched_older_than_days`, a negative or huge number, or a missing `os_name` raises `TypeError`, `OverflowError` or `AttributeError`. The agent catches these, but the error messages are unhelpful to the model.
- **`tools.py:41`**: One malformed `last_patch_date` or a missing column in the CSV crashes every query that uses that filter.
- **`agent.py:19-20`**: The prices are filled in, but the comment still says to fill them in. Verify 0.10/0.50 USD per million tokens is the real Haiku 5.5 price.
- **`agent.py:99`, `agent.py:105`**: `logs/runs.jsonl` stores the question and all tool inputs in plain text. It's git-ignored, but it will hold anything sensitive that gets typed into a question.
- **`agent.py:82`, `agent.py:72`**: Nothing caps the number of tool calls per step, so one reply could write many notice files in parallel. `MAX_STEPS` limits steps, not calls.
- **`agent.py` (whole file)**: The agent loop runs at import time with no `main()`, so it can't be tested without calling the API. The loop variable `step` (line 46) is unused.
- **`generate_inventory.py:45`, `generate_inventory.py:50`**: The hostname's location code and the `location` column come from separate random picks, so they often disagree. `REFERENCE_DATE` (line 10) is fixed while the tools use `date.today()`, so "patched older than N days" results drift over time.
- **`main.py:20`**: `message.content[0].text` breaks if the first block isn't text.
- **`tests/test_tools.py:5`**: The test hardcodes 36 Windows 10 devices, so regenerating the inventory with a different seed or count breaks it.

The path-traversal defence in `tools.py` holds up. `.env` is git-ignored and untracked.
