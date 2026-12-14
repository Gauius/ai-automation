# Security Assistant Agent (n8n + Claude + MCP)

A chat agent that answers vulnerability questions using **live facts from tools**, not from memory.
Ask it "CVE-2024-3400 was found on SRV-WEB-01. Is it urgent and who should fix it?" and it decides by itself which tools to call, combines the results, and adds its own judgment.

> All hosts, teams and emails are fake sample data. No real company data is used.

## demo

https://github.com/user-attachments/assets/6a2df4e4-e91d-41c6-9f0c-81eca75e362b

## Why an agent (and not a workflow)?

My [Vulnerability Patch Assistant](../vulnerability-patch-assistant/) is a workflow: the steps are the same every week, so a fixed flow is the right design.
This project is different. Every question needs different lookups, so I can't draw the steps ahead of time. That is when an agent makes sense: **the agent decides, the workflows do the facts.**

## How it works

```
User (n8n Chat)
   |
   v
w5-SecAgent  (n8n Agent builder, Claude Haiku, session memory)
   |
   '-- MCP Client --> mcp-SecurityTools (MCP Server Trigger)
                           |-- tool-CheckKEV
                           |      downloads the CISA KEV feed, returns one short answer
                           '-- tool-OwnerLookup
                                  fake host -> owner team + email
```

All tools reach the agent through **one MCP server**. The agent itself has no direct tools, only the MCP Client. The same MCP server could be used by any other MCP app (for example Claude Desktop).

| Part | What it does |
|---|---|
| **w5-SecAgent** | Chat agent. Instructions: answer briefly, never invent CVE details, always use the KEV tool for KEV questions. |
| **mcp-SecurityTools** | MCP server that exposes both tools below. |
| **tool-CheckKEV** | Gets a CVE ID, checks the live CISA KEV feed in code, returns `on_kev`, name, date added, due date, ransomware use. |
| **tool-OwnerLookup** | Gets a host name, returns the owner team and email from a fake owner list. Accepts messy input (`host`, `host=...`, JSON string). |

The exported workflows are in `workflows/`: `w5-SecAgent.json`, `mcp-SecurityTools.json`, `tool-CheckKEV.json`, `tool-OwnerLookup.json`.

## Design choices

- **Code for facts, AI for judgment.** The KEV feed is ~1.5 MB. Sending it to Claude would cost ~400k tokens per question. The tool filters it in code and returns one line.
- **Tool descriptions matter.** The agent picks tools by reading their descriptions ("Tool search" in the logs).
- **Forgiving tools.** If the input is wrong, the tool returns a clear error message instead of crashing, so the agent can fix its call.
- **No send tool.** The agent can draft emails but cannot send them. Sending should go behind human approval.
- **MCP output is untrusted.** n8n wraps MCP results in `<untrusted_data>`, so tool output is treated as data, not instructions (prompt injection defense).

## Test results

All questions were asked to the final agent, so every tool call goes through MCP.

| # | Test question | Tools used (via MCP) | Result | Screenshot |
|---|---|---|---|---|
| 1 | Is CVE-2024-3400 on the CISA KEV list today? | CheckKEV | Yes, added 2024-04-12, ransomware: Known | `agent-answer-1.png` |
| 2 | Is CVE-2099-0001 exploited? | CheckKEV | Not on KEV, and noted 2099 is not a real CVE year | `agent-answer-2.png` |
| 3 | What is Log4Shell? | none | Answered from knowledge, no tool needed | `agent-answer-3.png` |
| 4 | CVE-2024-3400 was found on SRV-WEB-01. Is it urgent and who should fix it? | CheckKEV + OwnerLookup | Urgent, Web Platform Team, and flagged a possible false positive (PAN-OS is firewall firmware, not a web server) | `agent-answer-4.png` |
| 5 | Check CVE-2021-44228 too. (same chat) | CheckKEV | Remembered the host from the chat, did not assume Log4j was on it | `agent-answer-5.png` |
| 6 | Who owns SRV-DB-02? | OwnerLookup | Database Team | `agent-answer-6.png` |
| 7 | New session: What CVEs did we discuss? | none | Nothing discussed yet, memory is per session | `agent-answer-7.png` |

### Highlights

**Two tools in one answer, plus its own judgment** (flags PAN-OS on a web server as a possible false positive)

![Two tools](screenshots/agent-answer-4.png)

**Uses a tool only when needed** (Log4Shell is general knowledge, so no tool call)

![No tool](screenshots/agent-answer-3.png)

**The tool call going through MCP**

![MCP call](screenshots/agent-answer-6.png)

**Memory is per session**

![New session](screenshots/agent-answer-7.png)

The other answers (1, 2 and 5) are in `screenshots/`.

## Problems I hit and fixed

1. **`Cannot read properties of undefined (reading 'trim')`**: the Code node read the CVE from the HTTP node instead of the trigger. Fixed the node reference and pinned test data on the trigger.
2. **Agent sent `kev` instead of `cve`**: found it in the agent's tool-call log. Fixed the input field name and re-published.
3. **MCP tool got an `input` string instead of `host`**: set the workflow input to "From AI" and made the tool parse the host from any format.

## How to run

1. n8n (self-hosted in Docker) with an Anthropic credential.
2. Import the workflows in `workflows/`: `tool-CheckKEV.json`, `tool-OwnerLookup.json`, `mcp-SecurityTools.json`, then the agent.
3. Publish the two tools and the MCP server, then paste the MCP server's Production URL into the agent's MCP Client tool.
4. Open the agent's chat and ask the test questions above.

## Layout

```
security-assistant-agent/
  README.md
  workflows/
    w5-SecAgent.json
    tool-CheckKEV.json
    tool-OwnerLookup.json
    mcp-SecurityTools.json
  screenshots/
    agent-answer-1.png ... agent-answer-7.png
```

## What I'd do next

- Add a ticket lookup tool and a human-approval step before any email is sent.
- Connect the MCP server to Claude Desktop so the same tools work outside n8n.
