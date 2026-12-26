# Applied AI Lab

**Can a more complex model justify its place in a business workflow?** I tested financial evidence retrieval, product recommendations, demand forecasts and advertising metrics against public data. The dashboard opens on measured results. Six separate simulations let you change inputs and inspect the logic.

[![Core checks](https://github.com/Saksham06/applied-ai-lab/actions/workflows/verify.yml/badge.svg)](https://github.com/Saksham06/applied-ai-lab/actions/workflows/verify.yml) [![Public benchmarks](https://github.com/Saksham06/applied-ai-lab/actions/workflows/public.yml/badge.svg)](https://github.com/Saksham06/applied-ai-lab/actions/workflows/public.yml) · [Dashboard](dashboard.py) · [Reproduce the results](#reproduction) · [Source registry](sources.py)

## Public results

| Decision | Baseline | Alternative | What I would use |
| --- | ---: | ---: | --- |
| Find evidence for a financial question | BM25 recall@5 of 71.58% | Hybrid recall@5 of **80.92%** | Hybrid when coverage matters. Dense search for complete evidence sets. |
| Suggest another item from a basket | Popularity hit@10 of 36.68% | Co-purchase hit@10 of **57.79%** | Test co-purchases online before claiming sales impact. |
| Estimate tomorrow's UK unit sales | Weekly lag WAPE of 25.04% | Four-week weekday average of **22.78%** | Start with the weekday average and monitor errors on closed days. |

[Reference run and input fingerprints](https://github.com/Saksham06/applied-ai-lab/actions/runs/51906655740) · [Business calculations](business.py) · [Retrieval harness](retrieval.py)

### Financial filings · which evidence can an analyst trust?

I sampled 100 questions from the [FinQA public test split](https://github.com/czyssrs/FinQA) with seed 42. Each question comes with one filing excerpt. I indexed its sentences and table rows without using reference answers or reasoning programs. The labels are used only for grading. This evaluates evidence selection within an already identified document. A correct source is only one step toward a correct numerical answer.

| Search method | Mean recall@5 | All labeled evidence in top 5 | MRR@5 |
| --- | ---: | ---: | ---: |
| BM25 | 71.58% | 56/100 | 0.6268 |
| MiniLM and Qdrant | 79.67% | **68/100** | **0.7778** |
| Multi-query reciprocal rank fusion | **80.92%** | 67/100 | 0.7712 |
| TinyBERT reranking of the fused top ten | 78.08% | 64/100 | 0.7290 |

The [MiniLM encoder](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and BM25 each rank the original question and up to two deterministic rewrites. An in-memory Qdrant collection isolates each filing. Reciprocal rank fusion combines the lists with a constant of 60. The [cross-encoder](https://huggingface.co/cross-encoder/ms-marco-TinyBERT-L2-v2) lowered recall by 2.84 percentage points relative to fusion. The paired bootstrap interval in the JSON compares the reranker with BM25 only. No significance claim is made for fusion versus dense search.

### Does an agent improve the shortlist?

[Three LangGraph roles](live_agents.py) use the same local Qwen2.5 0.5B model via Ollama. The router chooses rows, prose or both. The analyst selects a candidate ID. The reviewer can accept or request one more search. The application returns a source passage only for an accepted ID. The model has no arbitrary SQL, file or network tools.

| Twelve public questions | First result matched | Accepted | Accepted and matched | Abstained |
| --- | ---: | ---: | ---: | ---: |
| [Multi-query BM25](https://github.com/Saksham06/applied-ai-lab/actions/runs/51906618684) | 12 | 5 | 4 | 7 |
| [Hybrid retrieval](https://github.com/Saksham06/applied-ai-lab/actions/runs/51906655740) | 12 | 7 | 6 | 5 |

A match means one supporting ID was found. Some questions need multiple facts. The smaller sample uses its own seeded draw and cannot establish generalization. **Keep the original shortlist visible.** Filtering on the model alone dropped useful evidence and still admitted an incorrect source. For that reason the CLI returns a trace and shortlist even when it abstains.

### Retail · recommendations and replenishment

I filtered [Daqing Chen's UCI Online Retail dataset](https://archive.ics.uci.edu/dataset/352/online+retail) to 482,528 positive-price, positive-quantity UK product lines, excluding the incomplete final day. The 56-day holdout spans 14 October through 8 December 2011.

- **Basket completion** uses the first listed item to predict another item in 3,926 multi-item invoices. It fits co-occurrence counts on prior baskets of 2–60 unique products and fills gaps with popular products. An invoice line is a proxy for a shopping interaction. The 21.11 percentage point gain measures offline hits, not extra sales.
- **Forecasting** compares a seven-day lag with the average of the previous four matching weekdays. Each forecast uses only earlier observations. Mean absolute error fell from 5,013.57 to 4,560.37 units. WAPE divides total absolute error by total observed units. Unrecorded days count as zero, so closures and stockouts may distort the target.

### Advertising · check attribution before spending

The [public KAG CSV mirror](https://github.com/SusanCloy/KAG_ConversionAnalysis/blob/main/KAG_conversion_data.csv) contains 1,143 ad rows. Campaign 936 had the highest CTR (0.0244%), but 916 had the lowest recorded spend per approval (6.24 versus 15.81 for 936). SQL totals matched independent pandas calculations across all three campaigns.

**71 rows report approvals with zero clicks.** The attribution window and original collection process are unverified. Treat approvals per click as a descriptive ratio. Do not infer post-click probability, app opens or incremental impact from this export.

### Credit · aggregate audit

Using [Yeh's UCI Default of Credit Card Clients dataset](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), I grouped 30,000 historical records by the recorded PAY_0 code. The outcome rates were 13.83% (code ≤0, n=23,182), 33.95% (code 1, n=3,688) and 69.55% (code ≥2, n=3,130). The report includes Wilson intervals. These are historical group summaries. No individual recommendations or underwriting thresholds are produced.

Both UCI datasets are used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Transformations are described above. The [FinQA authors](https://github.com/czyssrs/FinQA) provide the test questions and evidence annotations. The [download code](sources.py) records source URLs, byte counts and SHA-256 fingerprints. Raw files stay out of Git. Upstream files and model tags can change, so compare fingerprints before comparing runs.

## Reproduction

Use Python 3.12 in a fresh virtual environment. The dashboard includes a reference snapshot and works without model downloads. Use the following commands to regenerate reports with network access. Install CPU PyTorch first if needed. The [workflow](.github/workflows/public.yml) shows the tested Linux setup.

~~~sh
python -m pip install -r requirements-public.txt
python -m unittest -v check_public
python business.py ads
python business.py credit
python business.py retail
python -m pip install -r requirements-neural.txt
python retrieval.py
~~~

For live review, start Ollama on localhost. The first command downloads the model. The last command prints a single case for inspection. You can add the --question option to ask a different question about that same filing.

~~~sh
ollama pull qwen2.5:0.5b
python live_agents.py --hybrid
python live_agents.py --hybrid --case 0
~~~

Select **Read my local reports** in the dashboard after generating all five reports. To inspect monitoring locally, run `python -m uvicorn monitor:app --host 127.0.0.1` and open [reports](http://127.0.0.1:8000/docs) or [Prometheus metrics](http://127.0.0.1:8000/metrics). The API restricts report names, logs request IDs and measures response latency and status counts. It requires authentication and deployment controls before exposure beyond localhost.

## Offline simulations

The six examples below use fictional inputs to isolate individual behaviors. Their metrics are separate from the public experiments.

## Run the cases

Python 3.11 or 3.12 from the repository root. The core cases use only the standard library.

```sh
python lab.py all
python lab.py campaign
python -m unittest -v test_cases
```

Choose a simulation in the sidebar to inspect its outputs, or change the simulated incident, product preferences and analytics question.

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

Run `python agents.py --case finance` for an execution trace. With Ollama already running locally, replace MODEL with an installed model name in `python agents.py --model MODEL --question "Why did cash flow fall?"`. The model can route to a preset scenario and select an existing result field. It cannot create new figures, alter records or execute generated SQL. Invalid choices stop the run. The offline tests mock this model boundary. The public workflow above separately runs live inference.

Run `python tools_server.py` from this directory as a stdio MCP server. The tools are **analyze_demo** with a case name and **query_campaign** with a supported question. The [integration suite](test_integrations.py) starts a real client and server, exercises both tools, compares graph outputs to the core cases and opens each dashboard view.

## Validation boundaries

The deterministic fixtures are regression checks, not an independent generalization study. For deployment, replace the fixtures with authorized data, account for data freshness and permissions, add authentication and audit logs, and evaluate on unseen cases. The dashboard is intended for local use.
