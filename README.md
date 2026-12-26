# Applied AI Lab

Six business investigations in advertising, finance and retail. Each begins with a decision, includes a reproducible baseline or control, and exposes the evidence behind the answer.

[![Verify](https://github.com/Saksham06/applied-ai-lab/actions/workflows/verify.yml/badge.svg)](https://github.com/Saksham06/applied-ai-lab/actions) · [Dashboard](dashboard.py) · [Test cases](test_cases.py) · [Orchestration](agents.py)

All records, policies and financial statements are fictional. These are independent engineering demonstrations. The figures below describe the default fixtures and carry no claims about employer systems or commercial performance.

## Run the cases

Python 3.11 or 3.12 from the repository root. The core cases use only the standard library.

```sh
python lab.py all
python lab.py campaign
python -m unittest -v test_cases
```

Choose a case in the sidebar to inspect its outputs, or change the simulated incident, product preferences and analytics question.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run dashboard.py
```

Alternatively, build with `docker build -t applied-lab .` and run `docker run --rm -p 127.0.0.1:8501:8501 applied-lab`. Open [the local dashboard](http://localhost:8501).

## Campaign investigation

**A media buyer sees better click-through rates and higher costs per open. Where should the team investigate first?**

[Campaign analysis](campaign.py) creates two weeks of traffic across three networks. CTR rises from 2.50% to 2.93% while cost per open climbs from ₹13.42 to ₹18.79. Network B’s post-click open rate drops from 17.69% to 5.36%. At the previous rate and current click volume, that segment would have produced about 672 additional opens.

The workflow compares pooled proportions, screens drops above three standard errors and orders alerts by estimated open gap. The tests vary the injected incident across 30 scenarios and include a quiet week. The simulated gap is a diagnostic estimate. Check placement mix and missing SDK events before changing spend. Correlated users and repeated testing would require a stronger design on real traffic.

## Financial research

**Revenue grew 25%. Why did operating cash flow decline by ₹22 million?**

[Statement analysis](finance.py) decomposes the change into earnings (+13), depreciation (+1), receivables (−27), inventory (−11) and payables (+2), in INR millions. A graph traversal follows adverse changes to fictional note IDs. For example, cash flow → receivables → N7 leads to a change in distributor payment terms.

The analyst, researcher and verifier are deterministic roles coordinated by [LangGraph](agents.py). A statement that fails reconciliation or a missing citation stops the report. The notes are structured fixtures, so this tests multi-hop evidence traversal without claiming arbitrary PDF understanding.

## Credit investigation

**Can a reviewer reconstruct the inputs behind a score and identify an incomplete statement?**

[Statement review](credit.py) reads three labeled text fields, reports each term of a hand-specified logistic formula, and fuses literal and synonym-expanded policy matches by reciprocal rank. A missing or zero limit prevents scoring. The example's 75% utilization adds 1.5 log-odds units and 15 late days add 0.6.

This is a transparency exercise with invented coefficients and four policy excerpts. It is uncalibrated and unsuitable for lending decisions. The parser expects plain text with fixed labels.

## Conversational recommendations

**A shopper wants an office laptop bag under ₹2,000, then adds a waterproof requirement. Which options remain?**

[Session search](retail.py) stores the budget and required tags across turns. It embeds catalog tags into TF-IDF vectors, ranks by cosine similarity and shows matching terms. Metro 15 leads initially. Rain 18 at ₹1,899 leads after refinement. An empty result is valid when constraints conflict.

Try “must be waterproof”, “up to 1500” or “reset”. The controlled vocabulary and in-memory vectors make the ranking inspectable. There is no learned user profile or remote vector database.

## Enterprise analytics

**Which network costs the most per app open this week?**

[Question compiler](analytics.py) translates a restricted English grammar to parameterized SQLite queries. Network B leads at ₹52.22 per open. The query divides total spend by total opens to avoid averaging daily ratios. Tests independently aggregate the source data.

| Supported question | Decision |
| --- | --- |
| show cost per open by network this week | Compare acquisition efficiency |
| ctr by day last week for network-a | Review daily engagement |
| open rate by network last week | Check conversion quality |

Only approved dimensions and measures can enter the SQL. Other questions are rejected. The database is ephemeral and switches to read-only mode after loading synthetic rows.

## Demand planning

**How many units should a store order for tomorrow if stock is exhausted?**

[Rolling forecast](forecast.py) compares a seven-day lag against recent weekday demand plus a promotion adjustment. Both use only observations available before each forecast. Across 84 one-day origins, mean absolute error falls from **12.46 to 5.56 units**. The next forecast is 103 units. Adding 10 units from the empirical 90th percentile of signed errors gives a suggested 113 units.

The simulation assumes a known promotion calendar and one-day replenishment. The error buffer is a historical heuristic. It has no guaranteed coverage under changing demand.

## How the tools fit together

```mermaid
flowchart TD
    A[Case selection or local model] --> B[LangGraph planner]
    B --> C[Analyze fixed scenario]
    C --> D{Evidence needed}
    D -->|Cash flow| E[Trace filing notes]
    D -->|Open rate drop| F[Compare segments]
    D -->|Other cases| G[Review]
    E --> G
    F --> G
    G --> H[Return result and trace]
    H --> I[Optional local evidence selection]
```

Run `python agents.py --case finance` for an execution trace. With Ollama already running locally, replace MODEL with an installed model name in `python agents.py --model MODEL --question "Why did cash flow fall?"`. The model can route to a preset scenario and select an existing result field. It cannot create new figures, alter records or execute generated SQL. Invalid choices stop the run. CI mocks the model boundary.

Run `python tools_server.py` from this directory as a stdio MCP server. The tools are **analyze_demo** with a case name and **query_campaign** with a supported question. The [integration suite](test_integrations.py) starts a real client and server, exercises both tools, compares graph outputs to the core cases and opens each dashboard view.

## Validation boundaries

The deterministic fixtures are regression checks, not an independent generalization study. For deployment, replace the fixtures with authorized data, account for data freshness and permissions, add authentication and audit logs, and evaluate on unseen cases. The dashboard is intended for local use.
