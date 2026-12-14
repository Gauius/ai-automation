# AI Security Automation Portfolio

I'm a security analyst who automates security operations with AI, using n8n, Claude, Python and MCP.
Each project below is built so AI handles judgment, code handles facts, and a human stays in control.

> **All data in this repo is fake.** Hosts, IPs, teams, emails, inboxes and inventories are made up. CVEs are real public identifiers. No real company data is used.

## Projects

| Project | What it does | Stack | Standout highlight |
| --- | --- | --- | --- |
| [vulnerability-patch-assistant](projects/vulnerability-patch-assistant/) | Compares weekly scan exports, ranks what to patch first, drafts team emails and sends a weekly report after approval | n8n, Claude Haiku, CISA KEV, JavaScript | Turns 170 findings into 27 AI calls. Claude's "known exploited" answers are checked against KEV (18 of 27 are on it), and priority comes from code rules |
| [security-assistant-agent](projects/security-assistant-agent/) | Chat agent that answers vulnerability questions using live tools instead of memory | n8n Agent, Claude Haiku, MCP server | Two tools reached through one MCP server. Filtering the ~1.5 MB KEV feed in code saves about 400k tokens per question |
| [helpdesk-triage-agent](projects/helpdesk-triage-agent/) | Classifies the helpdesk inbox each morning, takes safe actions, sends risky mail to a human and posts a Slack summary | n8n, Claude Haiku, MCP, Mailpit, Slack | Scored on 30 test emails: category 29/30 correct. A prompt-injection email was caught by both the AI and a code rule |
| [eol-compliance-agent](projects/eol-compliance-agent/) | Finds devices on end-of-support operating systems and drafts a notice per owning team (never sends) | Python, Claude Haiku, FastAPI, n8n, uv, pytest | About $0.0024-$0.0032 per run, 18 tests passing, capped at 6 steps. Notice facts are re-checked in code |

## How I build

- **AI for judgment, code for facts.** Claude explains, classifies and writes. Counts, priorities, deadlines, URL extraction and exploit status come from code and official sources like CISA KEV.
- **Human approval before anything is sent.** The agents draft; people decide. Emails wait for Approve/Disapprove, risky tickets go to a human queue, and the EOL agent has no send tool at all.
- **Guardrails.** Structured output with validators, code rules an email can't talk its way past (prompt injection, bank changes), untrusted input treated as data, step caps and path-traversal protection.
- **Evals and tests.** A 30-email answer key scored automatically, a KEV accuracy check on every run, and 18 offline pytest tests that use a fake Claude client.
- **Least-privilege credentials.** API keys and tokens live in n8n credentials or `.env`, never in workflow files. Tools are read-only where possible, and the API sits behind an API key.
- **Cost tracking per run.** Tokens and estimated dollars are logged for every run (`logs/runs.jsonl`) and reported in Slack. Grouping and tool-side filtering keep calls few and small.
- **Secrets scanning with gitleaks.** The full git history was scanned. The one finding was triaged as a false positive (an n8n credential ID reference) and documented.

## Other folders

- [`workflows/`](workflows/): exported n8n workflows, including a CISA KEV watcher, a KEV last-30-days report, a vulnerability-priority webhook, and n8n course exercises.
- [`notes/`](notes/): setup notes, n8n Code node patterns, Docker and webhook testing tips, and [LLM design patterns](notes/llm-design-patterns.md).
- [`n8n/`](n8n/): the Docker Compose file for running n8n locally.
