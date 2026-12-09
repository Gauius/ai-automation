# Vulnerability Scan CSV: Clean, Summarize, Email (n8n)

An n8n workflow that takes a raw vulnerability scan export, cleans it, and emails a weekly summary with the cleaned file attached. If the upload is bad, it alerts instead of failing silently.

> All data in this repo is fake. Hosts, IPs and plugin IDs are made up. CVEs are real public identifiers.

![Workflow canvas](screenshots/workflow.png)

## The problem

Weekly scan exports are messy: duplicate rows, inconsistent severity labels (`crit`, `HIGH`, `med`), informational noise, and scores stored as text. Turning them into a readable weekly report by hand takes time every week and is easy to get wrong.

## What it does

1. **Upload**: a web form accepts the scan CSV.
2. **Validate**: stops with a clear error if the file has no data rows.
3. **Clean**: normalizes severity labels, converts CVSS to a number, removes exact duplicates, drops Info findings, sorts by CVSS.
4. **Summarize**: builds an HTML report with counts by severity, the top 10 hosts by critical findings, and the top 10 findings by CVSS.
5. **Deliver**: emails the report with the cleaned CSV attached.
6. **Alert**: a separate error workflow emails the workflow name, failed node and reason whenever a production run fails.

```mermaid
flowchart LR
  A[Form upload] --> B[Extract CSV] --> C{Has rows?}
  C -- no --> X[Stop with error] -.-> E[Error alert email]
  C -- yes --> D[Normalize severity] --> F[Remove duplicates] --> G[Drop Info] --> H[Sort by CVSS]
  H --> I[Build HTML report]
  H --> J[Convert to CSV]
  I --> K[Merge] 
  J --> K --> L[Send email]
```

## Results on the sample file

| Stage | Items |
| --- | --- |
| Raw upload | 200 |
| After removing duplicates | 190 |
| After dropping Info | 170 |

Email subject: `Weekly vuln summary: 69 critical, 59 high`

![Summary email](screenshots/email.png)

## How to run it

**Requirements:** Docker Desktop.

1. Start n8n and Mailpit (a local test inbox):
   ```
   docker compose up -d
   docker run -d --name mailpit -p 8025:8025 -p 1025:1025 axllent/mailpit
   ```
2. In n8n, import `workflows/csv-clean-summarize.json` and `workflows/error-alert.json`.
3. Create an SMTP credential: host `host.docker.internal`, port `1025`, no auth, SSL off.
4. In the main workflow's settings, set the error workflow to the imported alert workflow.
5. Publish the workflow, open the form's Production URL, and upload `sample-data/tenable-sample-week2.csv`.
6. Open http://localhost:8025 to see the email.

To test the alert path, upload `sample-data/tenable-empty-test.csv`.

## Repo layout

```
workflows/     exported n8n workflow JSON
sample-data/   fake scan CSVs
screenshots/   images used in this README
```

## Design choices

- **Code only where it adds something.** Built-in nodes handle duplicates, filtering and sorting. Code handles severity mapping and the HTML report.
- **Every item gets the same fields.** Empty CSV cells are dropped by the parser, so the normalize step fills in a blank CVE to keep duplicate detection reliable.
- **Fail loudly.** An empty file stops with a named error, and the error workflow emails the details.

## What I would add next

- Compare with last week's file to show new, fixed and still-open findings.
- Use Claude to rank risks and draft follow-up emails per asset owner (in progress).
- Mark findings that appear in the CISA Known Exploited Vulnerabilities catalog.

## Built with

n8n (self-hosted in Docker), JavaScript, Mailpit.
