import os

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()  # reads .env into environment variables

api_key = os.environ.get("ANTHROPIC_API_KEY")
if not api_key:
    raise SystemExit("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in.")

client = Anthropic(api_key=api_key)

message = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=100,
    messages=[{"role": "user", "content": "Say hello in one sentence"}],
)

print(message.content[0].text)
