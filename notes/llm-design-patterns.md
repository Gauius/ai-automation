# LLM design patterns: my cheat sheet

My own notes from Anthropic's article [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents). I check this before I design a new flow.

**First question I ask:** can I draw the steps ahead of time?
- Yes → build a **workflow** (cheaper, faster, easier to trust).
- No, the next step depends on what it finds → build an **agent**.

Using Claude inside a flow doesn't make it an agent. It's an agent only when Claude picks the next step.

---

## 1. Prompt chaining
One LLM step after another, and each step uses the output of the one before. I can add a check (a "gate") in between to stop if something looks wrong.

- **When:** the task splits cleanly into fixed steps.
- **My example:** my Vulnerability Patch Assistant. Claude ranks the findings, then code validates them, then Claude writes the summary, then code checks the numbers.

## 2. Routing
First classify the input, then send it down the right path. Each path has its own prompt or tools.

- **When:** different kinds of input need different handling.
- **My example:** helpdesk inbox triage. Phishing report → URL check, password reset → ticket, vuln question → finding lookup. Easy ones can go to Haiku, hard ones to a bigger model to save cost.

## 3. Parallelization
Run several LLM calls at the same time, then combine the results.
- **Sectioning:** split the job into independent parts. Example: one call answers the user while another call checks the request for anything unsafe.
- **Voting:** run the same check a few times and compare. Example: 3 prompts review a script for vulnerabilities, and it's flagged if any of them finds something.

- **When:** parts don't depend on each other, or I want more confidence on a risky decision.

## 4. Orchestrator-workers
One "boss" LLM breaks a task into pieces on the fly, hands them to worker LLMs, then puts the results together.

- **When:** I can't know the subtasks in advance.
- **My example:** an incident investigation where the boss decides to check the host, the user and the logs, depending on the alert.

## 5. Evaluator-optimizer
One LLM writes, another LLM reviews and gives feedback, and they loop until it's good enough.

- **When:** I have clear criteria and a second look really improves the result.
- **My example:** Claude drafts the management summary, a reviewer step checks it against the real numbers and tone, and it rewrites if needed.

## Agent
Claude gets a goal and tools, then decides by itself which tool to use, looks at the result, and continues until it's done.

- **When:** open-ended problems where the path changes every time.
- **My example:** my Security Assistant Agent (Week 5). It picks CheckKEV and/or OwnerLookup depending on the question.

---

**My rules:** start simple, add complexity only when it clearly helps, use code for facts and AI for judgment, and always keep a human approval step before anything irreversible.
