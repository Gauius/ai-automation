import os

from anthropic import Anthropic
from dotenv import load_dotenv

from tools import TOOLS

load_dotenv()
if not os.environ.get("ANTHROPIC_API_KEY"):
    raise SystemExit("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in.")

client = Anthropic()
response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=300,
    tools=TOOLS,
    messages=[{"role": "user", "content": "How many Windows 10 devices does the Blue Heron team have?"}],
)

# Claude only REQUESTS a tool call here. We print it and do not execute anything.
for block in response.content:
    if block.type == "tool_use":
        print(f"Claude picked: {block.name}")
        print(f"Inputs: {block.input}")
    elif block.type == "text":
        print(f"Text: {block.text}")
print(f"stop_reason: {response.stop_reason}")
