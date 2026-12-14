import json
import os
import sys
import time
from datetime import datetime, timezone

from anthropic import Anthropic
from dotenv import load_dotenv

import tools

load_dotenv()  # load ANTHROPIC_API_KEY from .env
if not os.environ.get("ANTHROPIC_API_KEY"):
    raise SystemExit("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in.")
if len(sys.argv) < 2:
    raise SystemExit('Usage: uv run agent.py "your question"')

# Check the current Haiku price on Anthropic's pricing page and fill these in (USD per million tokens).
PRICE_INPUT_PER_MTOK = 0.10
PRICE_OUTPUT_PER_MTOK = 0.50

MODEL = "claude-haiku-5-5"
MAX_STEPS = 6  # cost safety: hard cap on model calls
SYSTEM = (
    "You are an IT compliance assistant. Use tools for facts; never invent device counts or dates. "
    "Notices are drafts only: you cannot send anything."
)

# Map tool names to the real Python functions in tools.py
FUNCTIONS = {
    "query_inventory": tools.query_inventory,
    "get_os_eol_date": tools.get_os_eol_date,
    "draft_owner_notice": tools.draft_owner_notice,
}

client = Anthropic()
# The conversation starts with the user's question from the command line
messages = [{"role": "user", "content": sys.argv[1]}]

# Usage tracking
input_tokens = 0
output_tokens = 0
steps = 0
tool_log = []  # one entry per tool call

for step in range(MAX_STEPS):
    # Ask Claude what to do next, giving it the tools and the history so far
    response = client.messages.create(
        model=MODEL, max_tokens=1024,
        system=SYSTEM, tools=tools.TOOLS, messages=messages,
    )
    steps += 1
    input_tokens += response.usage.input_tokens
    output_tokens += response.usage.output_tokens
    # Remember Claude's reply (text and any tool requests) in the history
    messages.append({"role": "assistant", "content": response.content})

    # Claude is finished: print the final answer and stop
    if response.stop_reason == "end_turn":
        print("\n".join(b.text for b in response.content if b.type == "text"))
        break

    # Otherwise Claude asked for tools: run each one and collect the results
    results = []
    for block in response.content:
        if block.type != "tool_use":
            continue
        start = time.perf_counter()
        errored = False
        try:
            # Run the matching function with Claude's inputs
            output = FUNCTIONS[block.name](**block.input)
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(output)})
        except Exception as e:
            errored = True
            # Report the failure to Claude instead of crashing
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": f"Error: {e}", "is_error": True})
        ms = round((time.perf_counter() - start) * 1000, 1)
        tool_log.append({"name": block.name, "input": block.input, "ms": ms, "error": errored})
        print(f"TOOL: {block.name}({block.input}) {ms}ms error={errored}")
    # Send all results back as one user message, linked by tool_use_id
    messages.append({"role": "user", "content": results})
else:
    # The loop used all MAX_STEPS without Claude finishing
    print(f"WARNING: stopped after {MAX_STEPS} steps without a final answer.")

# ---- Run summary ----
cost = (input_tokens * PRICE_INPUT_PER_MTOK + output_tokens * PRICE_OUTPUT_PER_MTOK) / 1_000_000
print(
    f"\n--- Summary ---\nsteps: {steps}\ntool calls: {len(tool_log)}\n"
    f"input tokens: {input_tokens}\noutput tokens: {output_tokens}\n"
    f"estimated cost: ${cost:.6f}"
)

os.makedirs("logs", exist_ok=True)
with open("logs/runs.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({
        "time": datetime.now(timezone.utc).isoformat(),
        "question": sys.argv[1],
        "model": MODEL,
        "steps": steps,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": cost,
        "tool_calls": tool_log,
    }) + "\n")
