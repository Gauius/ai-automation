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

**Next**
- Week 4: week-over-week diff, follow-up drafts per owner, human approval step.
