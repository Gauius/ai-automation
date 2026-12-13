# Learning Log

## Week 0 – Setup (28 Nov 2026)

- Installed Docker, n8n, Mailpit, Git, Node, Python, VS Code
- Cleaned up GitHub and added a profile README

## Week 1–2 (30 Nov – 9 Dec 2026)

**What I built**

- KEV watcher that checks CISA's exploited vulnerabilities list
- A webhook that takes a vulnerability and returns its priority
- My first portfolio project: upload a scan CSV, clean it, and email a summary report with the cleaned file attached

**What I learned**

- n8n passes data as items, and each item is one row of JSON
- When to use a built-in node and when to write code (Summarize vs Code node gave the same answer in different shapes)
- `{{ }}` only works in Expression mode. My email subject came out as raw text the first time!
- Error workflows only fire on real runs, not test runs

**What was hard**

- Empty cells in the CSV made n8n drop the field completely, which broke Remove Duplicates. I fixed it by filling in a blank value.

## Week 3 (8 to 10 Dec): Claude in n8n

**What I built**

- Hooked Claude (Haiku) into my vuln pipeline. It now gives each finding a priority, a short summary for the asset owner, a fix and a "data issue" note.
- Grouped 170 findings into 27 unique vulns so I make 27 calls, not 170.
- Added a validator, a CISA KEV check, and an accuracy report email that shows where Claude and KEV disagree.
- Merged Week 2 and Week 3 into one project folder: `projects/vulnerability-patch-assistant`.

**What I learned**

- System prompt = rules. User + AI example = shows Claude what a good answer looks like. The real prompt is just my data filled into a template.
- Use the Structured Output Parser so I get JSON fields, not paragraphs.
- If the prompt fields are blank, Claude copies the example. Lost some time on this when I renamed fields and forgot to update the prompt.
- Same input can give a different answer. One run Claude said Dirty Pipe wasn't exploited, and my KEV check caught it.
- Let code decide facts (priority, KEV, counts). Let Claude do the explaining.
- Agents cost way more than single calls. My two heavy days (7 and 8 Dec) used about 1.2M input tokens each. Model choice matters too: Sonnet cost much more than Haiku for the same tokens.

## Week 4 (10 to 11 Dec): full weekly patch report

**What I built**

- Added last week's scan to the form and compared both weeks in code: 14 new, 18 fixed, 156 still open.
- Assigned each finding to a team (by host name for now, a CMDB in real life) and built a to-do list per team.
- Claude drafts a follow-up email for each team. Claude writes only the opening and closing; the table of hosts, CVEs and deadlines comes from code.
- Human approval before anything goes to the teams, on by default. Approve sends, Disapprove stops.
- A weekly report for me: Claude writes the summary, code does all the numbers, and a red warning appears if Claude uses a number that isn't in the data.
- Retries on every API call and the error workflow hooked up.
- Recorded a 5-minute demo of all 4 cases: no data, auto-send, disapprove, approve.

**What I learned**

- Merge (Append) is how you wait for two branches before comparing them.
- Pinned data is great for saving money while building, but a forgotten pin gave me wrong results (Sort was still holding last week's data).
- "Send and Wait for Response" continues on Disapprove too. You still need an If node to check the answer.
- Edit Fields is a good magnifying glass for checking a node's output. Summarize is for counting.
- Keep the AI to writing and judgment. Anything that has to be exact goes to code.

## Week 5: agents, tools and MCP

- Read "Building effective agents". Big lesson: using Claude doesn't make something an agent. It's an agent only when Claude picks the next step. My patch assistant is a workflow, and that's the right choice for it.
- My 5 work tasks: weekly vuln report (workflow), SCCM compliance status (workflow), owner email with mitigation (workflow, Claude only writes), escalation email flag (workflow with a Claude classify step, could become an agent if it investigates first), ticket closure monitor (workflow).
- Built the agent in the new n8n Agent tab (my n8n training helped here). Session memory is built in.
- tool-CheckKEV: filter the 1.5 MB KEV feed in code, return one short answer. Never feed the whole file to Claude.
- Debugged with the agent logs: agent sent "kev" instead of "cve". Field names and tool descriptions matter a lot.
- Agent only used tools when needed (Log4Shell = no tool). It also flagged PAN-OS on a web server as a possible false positive by itself.
- MCP: exposed OwnerLookup with the MCP Server Trigger, called it from the agent with MCP Client. Had to set the input to "From AI" and make the tool accept messy input.
- Final version: moved both tools behind the MCP server, so the agent only has the MCP Client. Re-ran all 7 test questions on it, all tool calls go through MCP.
- n8n wraps MCP results in untrusted_data, nice prompt injection defense.

## Week 6: Security Helpdesk Triage Agent

- Built a fake inbox of 30 helpdesk emails in Mailpit, with tricky ones on purpose (prompt injection, fake bank change, user who typed their password on a phishing site, HR and legal).
- Design = routing: Claude classifies, a Switch sends each email to its path. Only the vuln questions use a real agent (KEV + owner lookup through my MCP server).
- Added an automated Score node with an answer key. Category 29/30. Changed the prompt once, then stopped so I don't overfit to the test.
- Lesson: one prompt fix can break another case (bitcoin spam became phishing).
- Guardrail = 2 layers: Claude's needs_human flag + code rules. The injection email was caught by both. But code rules are dumb about context: "typed my password wrong" got flagged until I narrowed the regex.
- LLM answers change between runs (needs_human 23 / 25 / 24). Code rules don't.
- The AI Agent node only returns `output`, so I had to join the drafts back to the emails in code. Added a check that fails loudly if the counts don't match.
- Agent looped once (~30 calls). Now I always set Max Iterations + a tool-use rule in the prompt + the spending limit in the Claude Console.
- Daily summary to Slack with a bot token in an n8n credential (never in the node, so it's not in the export).
