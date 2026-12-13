import json
import os
import sys

from anthropic import Anthropic
from dotenv import load_dotenv

import tools

load_dotenv()  # load ANTHROPIC_API_KEY from .env
if not os.environ.get("ANTHROPIC_API_KEY"):
    raise SystemExit("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in.")
if len(sys.argv) < 2:
    raise SystemExit('Usage: uv run agent.py "your question"')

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

for step in range(MAX_STEPS):
    # Ask Claude what to do next, giving it the tools and the history so far
    response = client.messages.create(
        model="claude-haiku-5-5", max_tokens=1024,
        system=SYSTEM, tools=tools.TOOLS, messages=messages,
    )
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
        print(f"TOOL: {block.name}({block.input})")
        try:
            # Run the matching function with Claude's inputs
            output = FUNCTIONS[block.name](**block.input)
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(output)})
        except Exception as e:
            # Report the failure to Claude instead of crashing
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": f"Error: {e}", "is_error": True})
    # Send all results back as one user message, linked by tool_use_id
    messages.append({"role": "user", "content": results})
else:
    # The loop used all MAX_STEPS without Claude finishing
    print(f"WARNING: stopped after {MAX_STEPS} steps without a final answer.")
