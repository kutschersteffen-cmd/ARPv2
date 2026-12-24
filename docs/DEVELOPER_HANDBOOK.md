# ARP Developer Handbook

Dec 24, 2026

## What this is about

ARP is our research platform: research at scale, every number traceable. It turns company disclosures into cited, comparable data and then into decisions, in two steps: find and extract, then analyse and decide. From January 2027 it runs company-wide in four project workspaces (Proxy USA, ESG data, Green Bonds, Themes) on one shared document foundation. This handbook sums up what has been decided, built and left open, so you can start without a briefing call.

**The four goals**

1. **Do proxy research in-house.** Voting recommendations precise enough that ISS research can be dropped. 2027 a shadow season for the USA only, from 2028 global. The voting platform (agendas, deadlines, vote execution) stays; only research and recommendations are replaced.
2. **ESG data.** Collect ESG data from issuer reports ourselves, close data gaps, and avoid and reduce data costs. Where nothing is reported, our own estimation models (sector intensity, peers) fill the gap, clearly flagged as estimates.
3. **Assess green bonds.** Use of proceeds, impact (e.g. avoided t CO2e, MW) and our own share per portfolio. CO2 figures are shown per bond as reported, never estimated.
4. **Build thematic products.** Model a theme in Theme Lab and show which companies are exposed; from April 2027 also slim index construction (weighting, capping, rebalancing, backtest with `known_at`).

**The principle: one platform, every number traceable.** Cited, not asserted: every value carries its evidence (document, page, passage, model, processing profile, reviewer), and every citation is checked. Agents propose, people ratify: a person checks what is uncertain, and an audit package (ZIP per value or run) makes every number traceable. We call this Glass-Box. We measure ourselves against the data we use today with four parity tests: accuracy on a checked sample, agreement with classified differences, coverage and timeliness, effect on the product.

**How ARP works** (the same principles as in the architecture presentation):

- **Structured data first.** XBRL and ESEF tags before any model call; a model reads only what no tag gives.
- **The LLM plans, code computes.** Models find and read; sums, ratios and checks are code.
- **Not found is an answer.** A value we cannot find stays empty and marked, never guessed.
- **Versioned and dated.** Every value keeps the run, the schema version and the date it was read; the publication date of its source follows as the `known_at` date.
- **Resumable at scale.** Every job can stop and pick up where it left off.

**Decision dates:** ISS research USA on 15 July 2027 (after the shadow season), ESG data providers on 15 November 2027, ISS global after the 2028 season.

**The full description** of the goal, the four projects, today’s functions and everything they depend on is in the part [Goal, functions and dependencies](#goal-functions-and-dependencies).

**How the code is built** (layers, domains, how the parts are connected, the path of a value file by file, and where to start for a change) is in the part [Codebase](#codebase-structure-and-connections). Read it before your first change.

**Wording rule for all documents, code and slides:** we write “corporate environment”, never the name or kind of our firm. No names of clients or group companies in code, data or text.

## Where we are today

All five workspaces and the four project workspaces are in the product (as of 24 Dec 2026). The table shows the technical base; what is still open per project is listed under the target process per project.

| Area | Built today | Still open |
| --- | --- | --- |
| Codebase | about 195,000 lines of Python (`backend/arp`), about 76,000 lines of TypeScript (`frontend/src`, without the generated interface types), 113 router modules with 986 routes, 32 kinds of background job, 147 tables; Alembic linear with one head (`0049_voice_fir_grid`) | About 54,000 lines still sit in shared packages instead of a domain; 51 accepted direct imports between domains (a list that may only shrink) |
| Job engine | Every piece of background work is a row in `jobs` that `arp worker run` processes under a lease, also plans (`plan_run`), agent turns (`agent_turn`) and barrier derivations; the worker sweeps orphaned rows every 3 minutes, and a job that lost its lease writes nothing | Two daemon threads (observation fill in `stewardship/universe.py`, the heartbeat) are debt, not a pattern |
| Data in Postgres | `run-inputs-in-postgres` slices 1–5 (revisions 0031–0036): nine run inputs in `run_inputs`, stewardship policies, logs and Ask threads, ISO date checks | Reports, report templates, `.*_state` folders, loaded documents and the parse cache `content.db` (SQLite) are still files |
| UI | One shell for all workspaces: the workspace’s screens on the left, a context panel on the right for the current screen only. Home, Inbox, Agent ARP, Companies and Portfolios above the workspaces. Two palettes (dark and light), one icon set, small cards for facts, documents and items, long lists in a scroll window with search | – |
| Agent layer | Agent ARP with the modes Ask, Plan and Present; a router with typed reads, voting and engagement included; Python code in the sandbox (Node + Pyodide); plans as JSON steps; skills; export as Word, Excel, PowerPoint, PDF | – |
| Argus rollout | The four project workspaces from Setup to the hand-over of a dataset, with workbench and calibration | The shared Engine and its spec, the register adapters (a prototype was tested live), and the open points per project |

**Known gaps the foundation has to close:** the parse cache is local SQLite only; chunks and vectors hang on the per-company `doc_id` instead of the content; StewardIQ reads DEF 14A with a random `doc_id`, bypassing the cache; Excel is flattened to text; XBRL facts are re-read on every run; 10-Q and 8-K are looked up only for voting, not as documents for the projects.

## The four project workspaces

Each initiative is its own project workspace in Argus that runs on incrementally year after year: Proxy USA, ESG data, Green Bonds and Themes. Projects start at different times and repeat, but often use the same documents. So a project owns only its subject matter; fetching, parsing and embedding are done once per document by a shared foundation, the Engine.

**What a project owns:** a universe (companies, bonds or a theme basket) and the document demand that follows from it; schemas with a recipe per field (tag first, section route, model tier, field group, cost cap); a schedule plus a “new document” trigger; owners, reviewers and review rules; outputs (feed, recommendations, reports), a parity comparison with today’s provider, and a budget.

**Deviating is allowed.** Every document type has a standard processing profile. A project may pick a named variant per document type, per field or for a single document (`ocr`, `vision_tables`, `long_sections`, another embedding); the narrowest level wins. Each variant is computed once per content and shared by everyone, and every value stores the profile of its evidence.

| Project | Idea | Universe and cadence | Required documents | Output | Spec |
| --- | --- | --- | --- | --- | --- |
| **Proxy USA** | Our own voting recommendation with a written rationale for every US agenda item, measured against ISS. Today the rules in the active guidelines give the direction for every kind of item they cover; an item without a rule result goes to a person | All US companies whose meetings we vote on; DEF 14A about 40 days before the meeting; shadow season April to June 2027 | DEF 14A and DEFA14A, 8-K (item 5.07, prior-year result), N-PX, 10-K for pay versus performance, meeting agenda from the voting platform | Direction plus rationale per item, comparison with ISS per item and per kind; basis for the decision on 15 Jul 2027 | `proxy-research-us`, 55 rows, 4 slices |
| **ESG data** | ESG data per issuer from reported data, first in four blocks: transition plan; nature risk, impact and management; AI governance and risk management; business segments and revenues. Later our own sector models close gaps, flagged as “Estimate”, and values are aggregated per portfolio | All companies of the MSCI World, in two stages: the 500 largest with FY 2024 and 2025 by 31 March 2027, all others and FY 2026 by 30 June 2027 | 10-K, ESEF annual report, annual report without ESEF, sustainability report/ESRS, DEF 14A (board diversity), controversy sources. No CDP | ESG data per issuer and portfolio with evidence, feed with as-of date; fewer data gaps, lower data costs; provider decision 15 Nov 2027 | `esg-data-core`, 46 rows, 4 slices |
| **Green Bonds** | Create labelled bonds under their issuers, read use of proceeds and impact from the framework, SPO, allocation and impact report, and assess each bond against the four ICMA pillars | First all bonds of one of our own green bond funds, later the labelled bonds in every portfolio; all reports since issuance. Master data and label come from our portfolio data, the prospectus only for gaps | Green bond framework, SPO, allocation report, impact report | Impact (t CO2e, MW) per bond and pro rata per portfolio, `GET /api/bonds/impact` with CSV, a section on the company page. Today bonds are picked from the holdings and values are stored per issuer | `green-bonds`, 49 rows, 4 slices |
| **Themes** | A Theme Lab theme (graph and exposure verdicts per company) becomes an investable basket: screens, selection, weighting, capping, quarterly rebalancing, backtest without look-ahead, generated methodology page, CSV export for the PM or an index provider | Five themes, energy infrastructure and electrification first; now only exposure, basket and backtest from April 2027; annual and quarterly reports on a rolling basis; up to 10 years for the backtest | 10-K, 10-Q, ESEF, annual report without ESEF; also sustainability report and investor presentation. No earnings call transcripts | Product engine with preview, backtest with `known_at`, “Products” tab, methodology and export. The old v1 Index Builder is not ported | `theme-products`, 34 rows, 4 slices |

Underneath sits stream **0 Foundation** (`wave1-foundation`, 52 rows): a GPU model tier through a vLLM client (verifier from another model family), preset `fundamentals_core` from XBRL/ESEF tags, a point-in-time feed with `known_at` and ISIN/LEI/CIK per fact, 10-Q and 8-K from EDGAR. Proxy, ESG and Themes depend on it.

**How it looks in Argus View:** the left panel has three groups. **Extraction** at the top holds the overview and the pages of one extraction in the order of the work, from the companies to the results. **All extractions** holds what concerns every run: Open reviews, Run history, Research Desk and Documents. **Projects** holds one entry per project and “New” for a further one. Each project has the pages Overview, Setup, Workbench, Runs, Review, Results and Calibration, and one work object: Proxy USA has meetings, ESG data has companies and indicators, Green Bonds has bonds, Themes has themes with their companies. The company ledger and ratings stay outside Argus View; schemas are maintained centrally in Design Studio. A group for the shared Engine follows when the Engine is built.

### Target process per project: research and daily work

**Every project works in two modes.** Research finds a method that answers the question and proves it on a small sample. Daily work applies the approved method to every new document. The step between them is always an approval by a person.

|  | Research: find a solution | Daily work: run it |
| --- | --- | --- |
| Question | Which method gives the right answer? | What is new, and what needs a person? |
| Data | A few sample documents or past cases | Every new document in the universe |
| Where in ARP | Workbench and Calibration | Overview, Runs, Review, Results |
| Result | An approved version of schema, rules and settings | Checked values with evidence, handed over |
| Effect outside the project | None, a trial publishes nothing | Recommendation, dataset, report or basket |

The four drawings show the target. In the blue steps a person decides.

#### Proxy USA

![Rules are proven on past meetings, then applied to every new filing (Proxy USA · research and daily work, 5 steps each)](handbook/proxy-usa.png)

#### ESG data

![Each indicator is calibrated first, then read from every new report (ESG data · research and daily work, 5 steps each)](handbook/esg-data.png)

#### Green Bonds

![First agree how impact is compared, then follow every held bond (Green Bonds · research and daily work, 5 steps each)](handbook/green-bonds.png)

#### Themes

![First test the theme and its method, then let the basket follow new evidence (Themes · research and daily work, 5 steps each)](handbook/themes.png)

#### A normal working day

| Project | Rhythm | What the analyst does | Done when |
| --- | --- | --- | --- |
| Proxy USA | Daily in the season from April to June, by voting cut-off | Adds missing facts, decides open items, explains deviations from ISS | Every meeting is released before its cut-off |
| ESG data | With each new report, most from March to June | Decides uncertain values, confirms “not disclosed”, looks at large changes from the prior year | A new dataset version is handed over |
| Green Bonds | With each new report, plus a regular look at overdue ones | Follows up on missing reports, decides open values, assesses the bond | Every held green bond has a current report or an accepted gap |
| Themes | With each new report, basket every quarter | Decides changed ratings, renews old evidence, checks the proposed basket | The new basket is approved and handed over |

**When daily work goes back to research:** a new document type or layout, a changed schema or guideline, a new model, or corrections in review that keep rising for one field. The current method stays in use until the new version is approved.

**Built and still open:** every project already has Setup, Workbench (a trial on 3 to 5 companies, current against changed settings), Runs, Review, Results, Calibration and the dataset hand-over. Still to be built are settings per document type, the estimation models for ESG gaps, the ICMA assessment and pro rata impact for bonds, the basket with backtest and rebalancing for themes, and an automatic start for new proxy filings.

### Essential tasks to develop a solution

**A solution is ready when a person can approve it on measured results, not on a good example.** These eight tasks lead there. They are the same in every project and run in this order; tasks 4 to 6 repeat until the target is met.

| # | Task | Who leads | Finished when |
| --- | --- | --- | --- |
| 1 | Define the question and the target: which decision needs the value, how accurate and how complete it must be | Business owner | The target is written down before the first test |
| 2 | Define the fields: meaning, unit, period, allowed values, what “not disclosed” means | Analyst | Two people read the same document and get the same value |
| 3 | Build the reference set: sample documents from different sectors, languages and layouts, values read by hand | Analyst | Each field has easy, hard and “not disclosed” cases |
| 4 | Secure the documents: source, access, history, terms of use | Developer | The sample arrives automatically, with source and publication date |
| 5 | Calibrate the extraction per document type and content | Developer and analyst | The settings beat the current ones on the reference set |
| 6 | Build rules and calculations: checks, estimates, recommendation or weights, always as code | Developer and analyst | Every rule has a test and gives a reason |
| 7 | Measure and explain errors: accuracy, coverage, cost and time; sort errors into document, reading, search, extraction or rule | Developer | The target from task 1 is met on documents that were not used for tuning |
| 8 | Approve and hand over to daily work: version, owner, review rules, schedule | Business owner | The first normal run is reviewed and nobody needs the developer for it |

**What is hardest in each project**

- **Proxy USA:** turn each position of the house policy into a rule and the facts it needs; read pay and board tables reliably; explain every deviation from ISS.
- **ESG data:** settle one definition per indicator across reporting standards; get units, scope and year right; prove that an estimate is good enough to fill a gap.
- **Green Bonds:** link each report to the right bond, because many reports cover several; make impact methods comparable; calculate our share.
- **Themes:** draw the line between real exposure and marketing language; find a revenue share where companies do not report one; keep the backtest free of later knowledge.

## Target architecture

The target has two levels: at the top the project workspaces, which own only their subject matter; below them an Engine that fetches, parses, embeds and tags every document exactly once. Everything runs in one modular monolith with Postgres as the only store and one worker process for all background work.

![All projects read from one shared Engine (Target architecture · sources, Engine F1 to F5, extraction, calibration, projects)](handbook/target-architecture.png)

Read from the bottom up: the sources fill the Engine, extraction reads from it with the approved recipe, and the projects read only checked values. Corrections from review flow back to calibration.

### The Engine in five parts

1. **F1 Demand and fetch.** Projects declare document type × universe × years; this becomes a demand queue per issuer and document. Adapters per source (registers with an API, register adapters without an API, website crawler, upload) fetch each document once; the `content_key` detects duplicates. The Engine then emits `document.new` as a job.
2. **F2 Parse** once per (`content_key`, profile) into a Postgres table `parsed_content` instead of the local SQLite cache. Prose with PyMuPDF, table pages with Docling on the GPU (parser routing already exists).
3. **F3 Index:** chunks per `content_key`, embeddings per (text hash, model), batched on the GPU; query vectors cached per schema. A proxy statement read by both Proxy and ESG has exactly one set of vectors.
4. **F4 Facts:** store XBRL/ESEF facts once per filing instead of reading them on every run (tier 0: no model call for tagged fields).
5. **F5 Section tags** once for everyone, so a field like “CEO pay” reads only the Summary Compensation Table.

**Model tiers:** deterministic and tags first, then an open model on the GPU (vLLM), then cloud batch through the gateway (50 % discount), and only hard cases go to the largest model. The verifier comes from a different model family than the extractor. A project run is incremental: only new documents and fields with a changed `input_hash`.

**Glass-Box output:** checked values land in the publish layer (`arp/publish`) with versions, `as_of` reads and an event feed; on top come `known_at` (publication date of the evidence), ISIN/LEI/CIK and CSV export. Review, the audit package and the Inspector show the evidence, profile and reviewer for every value.

### Compute

The Engine is sized for 4,500 issuers, more than the first projects need. At about 2.4 million pages a year for them, parsing plus embedding drops from roughly 2,600 CPU hours per set of projects (computed several times over) to under 100 hours once (estimate from measurements: PyMuPDF 51–128 ms per page, Docling about 2 s per page on 4 cores, MiniLM 190 ms per chunk on CPU). Once on the GPU, model calls are the largest cost; tags first, section routes, field groups, batch and incremental runs keep them down.

### Engine build plan

| Slice | Content | Replaces | Depends on |
| --- | --- | --- | --- |
| S1 Parse store | `parsed_content` in Postgres, standard profile per document type plus variants | SQLite cache, re-parsing for a different parser | – |
| S2 Content-addressed index | chunks per `content_key`, embeddings per (text hash, model), GPU embedder, query vector cache | chunks and vectors per `doc_id` | S1 |
| S3 Document demand | demand queue, dedup by source key, `document.new` as a job | `fetch_all` per run | S1 |
| S4 Project object | **Built in its first form:** table `projects` with companies, document kinds, schema and add-on schemas, settings, review rules and people; projects in the Argus left panel; an hourly check for new reports. Still open: recipe per field, budget, outputs | scattered `scheduled_runs` and schema settings | S3 |
| S5 Incremental runs | new documents × fields with a changed `input_hash`, indexed run history | full scan in `RunHistory.load`, cap of 20 runs a day | S2, S4 |
| S6 Recipe optimisation | section tags, field groups, batch by default, cost per field, calibration proposals (propose only) | one call per field with the whole document | S5 |
| S7 All readers on the foundation | StewardIQ `vote_facts`, Desk upload, rfp, research\_desk, news\_mining on the shared index | random `doc_id`, a second 3,500-character chunk path | S2 |

S2 and S3 run in parallel after S1, S7 right after S2. The spec for the shared Engine (S1 to S3, S5 to S7) is still to be written; it builds on `run-inputs-in-postgres`. The project pages (S4) are built.

### Rules that already apply

- **Layers** in `backend/arp/`: entrypoints (`api`, `cli`, `worker`) → `runtime` (composition root, `wire()`) → domains and legacy packages → `platform` (LLM base, blob store, hooks, agent, telemetry) → `core`. The architecture guard (`arch_guard.py --strict`) checks this, with no allowlist and no import cycles.
- **Five domains** (UI workspaces in brackets): `argus` (Argus View), `rd_lab` (Theme Lab), `stewardiq` (StewardIQ with ProxyBeacon), `transition` (Design Studio), `data_hub` (Data Hub). Domain A calls domain B only through `arp.domains.<B>.public`; new code goes into its domain, no new top-level package. That is why the register adapters live under `arp/domains/argus/sources/`.
- **Background work** is always a job (`enqueue`, handler in `arp/runtime/job_kinds.py`), never a thread or `keep_task`. Schedulers run only in `arp worker run`, with an advisory lock.
- **Database:** every schema change is a new linear, idempotent Alembic revision, always exactly one head; DDL and data migrations always count as high risk. New state goes into Postgres, never into a new file store.
- **Heavy dependencies** are optional extras (`parsing`, `reporting`, `embeddings`, `rdf`, `all`, …), imported lazily.
- **Frontend:** one barrel per domain (`frontend/src/features/<domain>/index.ts`), `HashRouter`, new API calls through `src/api/typedClient.ts` and TanStack Query.
- **Do not bring back:** Superset, v1 Projects, Decision Studio, Index Builder, Strategy Replication, Signal Lab, the XBRL Facts page, OpenSearch, S3, snapshots, proxy-vote execution, Arcade.

### Corporate environment

Python 3.14 (fallback 3.12), Node 22, no Deno, no Docker daemon (BuildKit only), pip and npm through Artifactory, no Conda, no direct downloads. Models only through the Gemini gateway (`gemini-3.8-flash-eu`, `gemini-4-argon-eu`, `gemini-embedding-001-eu`; token refresh is built). A GPU is available. Sandbox there: `ARP_SANDBOX_BACKEND=node` with Pyodide. Still missing for company-wide operation: a shared Postgres server with backup, 4 API workers plus a separate worker process, a GPU host for vLLM, Docling and embeddings, gateway quotas for 4,000 issuers per season, security headers and CSP, and the role `holdings_reader` for users with holdings data.

## Calibration: agent and Research Workbench

The project setup includes two tools with which a project tunes its own extraction. A **calibration agent** tunes the pipeline per document type and improves it over time from the issues it finds. In the **Research Workbench** an analyst runs dry runs by hand and tests settings. Both use the same trial-run mechanism. Both only propose: a new setting applies only once a person approves it.

### Calibrate per document type and content

**The extraction pipeline must be calibrated for each document type and for the content inside it.** No single setting works for a tagged 10-K, a designed sustainability report and a scanned bond report. One report also mixes several kinds of content, so we calibrate per group of fields, not only per file.

| Content | Typical documents | What to calibrate |
| --- | --- | --- |
| Tagged figures | 10-K, 10-Q, 20-F, ESEF report | Which tag belongs to which field, including company-specific tags; the value comes from the tag, without a model |
| Large tables | Segment note, emissions table, bond allocation table | Table search, table reader, unit and scale (thousand, million), choice of year column |
| Long text | Risk factors, strategy, transition plan | Section route, passage size, number of passages, search terms |
| Designed pages, charts, scans | Sustainability report, bond impact report | PDF reader, OCR, vision model, page reading instead of passages |
| Fixed forms | Proxy statement, 8-K, N-PX | Item or agenda structure, one record per item; XML fields are read directly |
| Other languages | Reports from Japan, Korea, China, Brazil, parts of Europe | Search terms in the language, number and date formats, local units |

An example of why this matters: when we searched tables as whole units, the right segment revenue table reached the model in 18 of 21 reports instead of 11, with the same number of passages.

**Rule for the rollout:** a document type runs across the full universe only after its settings were measured on sample documents and a person approved them. The sample covers different sectors, languages and report layouts. Measure again when the schema, the report format, the model or the PDF reader changes, or when corrections in review rise.

**Today** a project has one set of settings for all its documents, and search terms per field. Settings per document type are still to be built; the recipe below is the plan for it.

### What gets tuned: the recipe

A **recipe** is the versioned setting for a pair of document type and schema. It builds on the Engine’s processing profiles (standard plus variants, narrowest choice wins) and has five levers:

1. **Parsing and vision:** PDF reader and router thresholds, Docling fast or accurate, a vision model for charts and scans, Excel as a cell matrix.
2. **Chunking and search:** chunk size, table-aware splitting, keyword or semantic search, reranker, number of passages, pre-filters.
3. **Model roles and escalation:** which model per role (extractor, verifier, adjudicator, vision, …), deterministic first, when a higher model tier takes over.
4. **Schema instructions and search terms:** wording, multilingual terms, section hints, notes on unit and period; as a new schema version in the register.
5. **Check and routing thresholds:** confidence cut-offs, tolerance bands, what passes automatically and what goes to review.

Every published value stores the recipe version it was made with.

### Calibration agent

**Ad hoc per document type** (new project, new document type or new schema): the analyst gives 5 to 15 sample documents, the schema and a budget cap. The agent profiles the documents (share of tables, charts, scans, languages, XBRL present), sets up 3 to 5 candidate recipes (economy, balanced, high recall), runs them as a trial on a sample and measures them against reference cases and XBRL values. The result is a proposal with accuracy, cost and time per candidate and the errors per field. Approval pins the recipe version for this document type and this schema.

**Systematically over time:** a job in the worker keeps collecting issues from four sources: corrections and rejections in review, disagreements between extractor and verifier, free checks (match against XBRL, sum rules such as segments equal total or scope 1 + 2 + 3 equals total) and differences from provider data. It groups them by document type, field and error class (for example ktCO2e instead of tCO2e, wrong period, value from the wrong table). When an error class crosses a threshold, or a new model or a cheaper price appears, it starts a trial run with a changed recipe and presents a proposal with before and after. Review shows first the cases calibration learns most from.

**Guardrails the agent never relaxes:** every value needs checked evidence; for material fields the verifier comes from a different model family; deterministic sources (XBRL, Excel cells) take precedence; every trial run has a hard budget cap; the agent never changes a recipe, a schema or a threshold by itself.

### Research Workbench

The place for dry runs by hand. The analyst picks a document type, a few companies or documents, a schema version and settings, and starts a dry run. A dry run publishes nothing and does not go to review. It shows value, evidence, verifier verdict, cost and time per field, and puts two settings side by side. A good result is saved as a recipe proposal, or a value is marked as a reference case. The agent’s proposals open here so a person can check them. Proposed UI: its own Engine screen “Calibration“ in Argus and a dry-run button in the Settings step of every project.

Note on the name: the spec slug `research-workbench` is already taken (app layout of 14 Dec). The new spec needs a different slug, for example `calibration-workbench`.

### What already exists

| Building block | Where | What it does | What is missing for calibration |
| --- | --- | --- | --- |
| Schema Workbench trial runs | `arp/extraction/schema_trials.py`; API `…/trial-sample`, `…/trials`, `…/check-report`; UI Data Hub, Verify step | sample of 10 companies by sector, check report per field, release from the report | only per schema version; no comparison of two settings, no cost/time trade-off, no link to the document type |
| Reference cases | `arp/extraction/reference_cases.py` | confirmed values (two reviewers agree, or added by an analyst) as a baseline | not analysed by error class |
| Argus bench and profile test | `arp/argus_bench/` (CLI), `POST/GET /api/argus/profiles/{name}/test`, `ArgusProfileTest.tsx` | measures a settings profile: parse seconds per page, lost gold spans, retrieval recall, seconds per field, and with review labels also accuracy, auto-accept precision and model cost | cases from `tests/golden/retrieval/cases.json`, not from project documents; one profile per test, no candidate comparison |
| Settings profiles | router `argus_profiles`, spec `argus-profile-keys` (PDF reader, search, reranker, models per profile) | named profiles with a default | bound to a profile instead of document type and schema; no approved, pinned version |
| Provider benchmark | `arp/provider_benchmark/` | sorts differences into classes (ARP wrong, provider wrong, definition, period) and, for “ARP wrong”, into the stage (document, parsing, ranking, extraction, verification) | these error classes do not flow back into recipes; the natural starting point for the issue collector |
| Model roles | `arp/extraction/model_roles.py` | roles with stage and independence rule | roles cannot yet be chosen per recipe |
| Golden set | `arp/golden_set/`, `arp golden-set run` | fixed cases with a real model | guards against regressions, no calibration |
| `calibration_agent.py` and `/api/calibration` | `arp/agents/`, router `calibration` | only checks whether Theme Lab verdicts are outdated by newer documents (timestamps, no model), runs on an interval | unrelated to extraction calibration; the name is taken and its schedule is still a file; extend it or pick a new name |

### What is missing

1. **Recipe version** per document type and schema in Postgres, with approval, pinning and the recipe version on the value. Builds on Engine S1 (processing profiles) and the profile keys, and fills Engine S6 (recipe optimisation).
2. **Issue collector:** an error class when correcting in review (reuse the provider benchmark classes), plus extractor/verifier conflicts and sum and XBRL checks, stored in Postgres.
3. **Watcher job** in the worker (its own job kind in the `jobs` table, no thread) that turns error classes into proposals.
4. **Candidate run** over sample documents with a budget cap, built from the schema trial run and the Argus bench.
5. **Research Workbench** in the UI: dry run, two settings side by side, cost and time, “save as proposal”.
6. **Technology and cost catalogue:** which models and GPU services are available right now and what they cost.

None of the five stream specs and no Engine slice covers this yet. Decided: a separate spec `calibration-workbench`, written right after the Engine spec and built after Engine S1.

## Data sources and documents

The projects need 18 document types; today ARP fetches 5 fully, 5 partly and 8 not at all. Four types serve three or more projects and go into the foundation first: US annual report, ESEF annual report, annual report without ESEF and sustainability report. The full matrix is in the document catalogue named under Further reading.

Where these documents are published, what each one contains, and how to read SEC EDGAR (files, tags, APIs) is in the part [Filing sources](#filing-sources-where-company-reports-are-published). It also lists the official registers worldwide.

| Document type | Source | Format | In ARP today | Needed by |
| --- | --- | --- | --- | --- |
| US annual report (10-K, 20-F, 40-F) | SEC EDGAR, free | HTML with iXBRL | yes | Foundation, Proxy, ESG, Themes |
| Quarterly report 10-Q | SEC EDGAR | HTML with iXBRL | for voting only | Foundation, Themes |
| 8-K (mainly item 5.07) | SEC EDGAR | HTML | for voting only (item 5.02) | Proxy, ESG |
| DEF 14A, DEFA14A | SEC EDGAR | HTML, pay versus performance tagged | DEF 14A yes, DEFA14A for voting only | Proxy, ESG |
| N-PX | SEC EDGAR | XML | partly (shadow season comparison) | Proxy |
| ESEF annual report | filings.xbrl.org, free | XHTML with iXBRL | yes | Foundation, ESG, Themes |
| Annual report without ESEF | register adapter or website | PDF | yes, via website search or upload | Foundation, ESG, Themes |
| Sustainability report, ESRS | website; under CSRD in the ESEF management report | PDF or ESEF | yes | ESG, Green Bonds, Themes |
| Transition plan | website | PDF | yes | Proxy, ESG |
| Green bond framework, SPO | website, upload | PDF | no | Green Bonds |
| Allocation and impact report | website, upload | PDF with tables | no | Green Bonds |
| Prospectus, final terms | exchange, only for gaps | PDF | no | Green Bonds |
| Investor presentation | website | PDF | type exists, no fetch | Themes |
| Meeting agenda and deadlines | voting platform (existing contract) | structured | import exists | Proxy |
| Controversy sources | open | web | only analyst notes with a link | ESG, Proxy, Themes |

Not used: CDP responses and earnings call transcripts. Not documents, but needed everywhere: identifiers (LEI via GLEIF, CIK via SEC, ISIN, local register codes in the company master data), classification (NACE, GICS, HS codes) and market data.

### Three routes to a document

1. **Registers with an API:** SEC EDGAR (USA, about 63 % of ACWI weight), filings.xbrl.org (EU ESEF), EDINET (Japan), OpenDART (Korea), CVM (Brazil).
2. **Registers without an API:** UK NSM, SEDAR+, HKEXnews, CNINFO, ASX, BSE/NSE, MOPS, SGXNet. Legal has confirmed that we may fetch from them automatically; we build one adapter per register. We do not license a commercial aggregator.
3. **Website crawler and upload:** Switzerland and every document without a register (sustainability, transition plan, green bonds, presentations). The crawler remembers a start page per issuer, respects robots.txt and a fixed pace, and sends uncertain matches to review. Missing documents show up in the project under “Needs you“ with an upload link.

**Adapter prototype** (code in `backend/arp/domains/argus/sources/`, 11 offline tests, CLI `probe.py`; not yet in the product): tested live and working are HKEX, CNINFO (ESG search by keywords), ASX, NSM, BSE and NSE, and the crawler (Unilever, Enel, Vestas). Blocked from our test environment: MOPS, SGX (403) and SEDAR+ (captcha, do not solve; use the crawler or CSA access there). This needs to be re-checked from the corporate environment.

**Fetch phases:** January 2027 USA complete (10-Q, 8-K, DEFA14A, N-PX) and measure the gaps in filings.xbrl.org; February to March crawler and upload; March to April EDINET, OpenDART, NSM; Q2 to Q3 the remaining countries; from January 2028 ESMA’s ESAP as a second EU source.

### Licences and rules

- We hold all needed data licences except FTSE (Green Revenues), ECLASS, EPO (PATSTAT) and ISO (standard texts): do not use these.
- We may store, compare and benchmark ISS and MSCI data as we like. SEDOL and CUSIP only if licensed.
- History: 3 fiscal years (FY 2024–2026) for Foundation and ESG; up to 10 years for theme backtests (ESEF only from FY 2020).
- Voting data: ISS VDS 2023–2026 in Postgres for StewardIQ analytics and the shadow season, plus public N-PX data.

**Open questions on sources:** do prices, free float and market value come from an existing contract? May the crawler reach issuer websites directly from the corporate environment, or only through an approved proxy? Are Chinese, Japanese and Korean original reports enough? Which news source for controversies is licensed? And as the next step: the field list per project with definition and unit.

## Getting started

On day one: start the app locally, then read the code style rules (`docs/CODE_STYLE.md`, ten rules, reference domain `backend/arp/domains/transition/`) and `DESIGN.md`. Work happens in small slices: spec, hidden acceptance tests, build, review, release once every check passes.

### Setup

```bash
# install the backend (extras all, dev) and frontend dependencies first
export ARP_POSTGRES_DSN=postgresql://...      # Postgres with the vector extension
arp db upgrade
ARP_SANDBOX_BACKEND=node ARP_AUTH_MODE=local bash backend/scripts/e2e_stack.sh up   # app on :5173
```

In the corporate environment use the corporate launcher; the gateway URL lives only in `backend/.env`. Users with holdings data need the role `holdings_reader` in the users file.

### Checks before every change

- Backend: `cd backend && ruff check . && python3 -m pytest tests/<file>`
- Frontend: `cd frontend && npm run lint && npx tsc -b && npm test`
- Architecture: the architecture guard `arch_guard.py --strict` (about 6 s)
- API contract: after changing a request or response model run `python scripts/export_openapi.py`, then `npm run gen:api`, and keep both generated files with the change
- Browser: `pytest -m e2e tests/e2e` against the running stack; after UI changes take screenshots at 1440 and 390 px, both themes
- The golden set with a real model runs automatically when `arp/extraction`, `arp/llm` or model settings change

### How we work

1. **Spec** with an acceptance table at the end; every row is observable and exact. The product owner approves the spec.
2. **Hidden acceptance tests**, written by someone who does not build the slice.
3. **Build** one slice at a time with the smallest working diff and a risk level (low, normal, high; DDL and data migrations are always high).
4. **Review** by someone who did not build it: correctness and over-engineering. Blocking question: would a new developer understand this in 5 minutes?
5. **Release** when every check passes and the review has no blocker. A change with a new Alembic revision must be based on the latest state. After three failed fix rounds: stop and ask.

### Rules people often forget

- Never delete or weaken an existing test to make it pass; list every test change with the change.
- Do not touch neighbouring code, comments or formatting that are not part of the task. Report dead code, do not delete it.
- Design: Marine (dark) and Schneeweiß (light) for the whole app; 1 px lines, small cards for facts, documents and items, no card around a whole section and none in the voting and portfolio analytics; amber only where a person must act; progress as a dot stepper. Left panel = the workspace’s screens, right panel = only the content of the current screen. Details in `DESIGN.md` and the specs `linear-a-brand` and `flat-panes`.
- The code wiki (`openwiki/`) is generated, never edited by hand; it is up to date with this handbook. When in doubt the code wins.

## Next steps and split

The project pages are built, so the four projects can start on the present foundation: define fields, read reference values by hand, prove the method on a small sample. In parallel comes the missing spec for the Engine, then the Engine itself. The plan below is a proposal and moves with the approvals.

![Engine, projects and the US shadow season run until the ISS decision (Proposed timeline 2027 · phases and decision dates)](handbook/timeline-2027.png)

Until mid-February we harden and build the Engine. After that the pilot in the corporate environment starts, and the ISS decision for the USA follows the shadow season.

### Proposed split

Two areas with one owner each, so there is exactly one owner of the Engine and exactly one Alembic head. You write or check the specs, review, and decide when something is blocked; the building itself can be delegated.

|  | Developer 1: Engine and documents | Developer 2: projects and streams |
| --- | --- | --- |
| First | Write the Engine spec (S1–S3, S7) based on `run-inputs-in-postgres`; bring the register adapters into the product | Get to know the built project pages; reference values and first small samples for Proxy USA and ESG data |
| January | S1 parse store, then S2 index and S3 document demand; foundation spec slice 4 (10-Q, 8-K) and slice 1 (GPU tier) | S5 incremental runs; Proxy USA slices 1–2 (engine for all proposal kinds, DEF 14A facts); settings per document type |
| February to March | Crawler and upload, EDINET, OpenDART; S7 (StewardIQ and Desk on the shared index) | Proxy USA slices 3–4 (rationale, ISS comparison) before the season; ESG data stage 1 by 31 March; Green Bonds slice 1 (bond tables) |
| Ongoing | Performance and cost per field (S6), GPU operations in the corporate environment, then the `calibration-workbench` spec | ESG data and thematic products (both wait for `known_at` from foundation slice 3), pilot users per stream |

Bottlenecks: analysts for review and parity checks, and compute for tests and model calls. Business contacts per stream are still to be named.

### Open decisions

- [ ] Approval of the five stream specs
- [ ] Write the Engine spec now
- [ ] Embedding model on the GPU: bge-m3 (multilingual, re-embed everything once; recommended) or keep MiniLM
- [ ] Name of the shared group in the left panel: “Engine“ recommended
- [ ] Market data (prices, free float, market value) from an existing contract?
- [ ] Crawler access from the corporate environment directly or through a proxy
- [ ] Licensed news source for controversies
- [ ] Field list per project with definition and unit; ESG data comes first. For Green Bonds also the date and the accuracy target

Already decided, do not reopen: all five streams in parallel from January 2027; projects as sub-workspaces inside Argus; shadow season 2027 USA only; the voting platform stays; our own ESG estimation models; slim index construction in Theme Lab; GPU available; 3 fiscal years of history; ESG data for the whole MSCI World in two stages; no estimates for green bond CO2 figures; themes with exposure first, baskets from April 2027; no CDP, no earnings calls; bond master data from portfolio data; fetch registers without an API automatically; deviating from the standard profile allowed; Glasbox belongs in the Engine; calibration as its own spec after the Engine spec.

## Further reading

The rollout documents, most of them in German. Read them in this order when you go deeper.

| Document | Date | What it covers |
| --- | --- | --- |
| Argus company-wide rollout plan | 20 Dec | Phases, workstreams H/E/P/0–4, 15 audit findings that block scaling (English) |
| Plan: ESG data, proxy research, green bonds, themes | 19 Dec | Ambition, five streams, parity tests, decision dates |
| Project workspaces on a shared document foundation | 20 Dec | Current code, target picture, variants, compute, slices S1–S7, screen mapping |
| Document catalogue per Argus project | 20 Dec | 18 document types, type × project matrix, history, processing profiles |
| Data needs and sources per project | 20 Dec | Whiteboard: data flow in 7 steps, source × project |
| Plan: how Argus gets the documents | 20 Dec | Registers, crawler, upload, sources per country, phases, adapter prototype |
| Company-wide blueprint analysis | 19 Dec | Blueprint checked against the code: what exists, rule clashes, real gaps |
| Wave 1 specs | 20 Dec | The five stream specs to read and approve |
| Argus projects prototype | 20 Dec | Clickable target: Extract, Projects, Engine, start pages for Proxy and Bonds |
| Wave 1 prototype | 20 Dec | First sketch of the streams with sample data |

**In the code:** `docs/CODE_STYLE.md` (ten style rules), `DESIGN.md`, `docs/adr/` (decisions behind the structure), `openwiki/` (one page per area) and the specs folder. The five stream specs and the register adapters are not yet in the product. **Beside this handbook:** [CODEGRAPH.md](CODEGRAPH.md), the generated map of all packages, routes, jobs and tables.

# Goal, functions and dependencies

ARP turns company disclosures into checked values and turns those values into research decisions. This part describes what the platform is for, what each part can do today, and what depends on what. **“Today” means it is in the code as of 24 December 2026. “Open” means it is a goal and not built yet.**

## The goal

**ARP is meant to replace bought research and data with our own, wherever our own is proven to be good enough.** One platform reads the documents, keeps the evidence for every value, and feeds four projects that each end in a decision, a dataset, a report or a product.

The same chain runs through every project:

1. **Collect:** find the company, its filings and its reports.
2. **Extract:** read values from tags first, then from text and tables with a model, and check every quote against the document.
3. **Review:** a person decides what is uncertain. The decision is stored with the value.
4. **Analyse:** rules and calculations turn values into a recommendation, a comparison, a rating or an exposure.
5. **Hand over:** a released version goes to a dataset, a report, the voting team or a portfolio.

| Goal of the platform | Today | Open |
| --- | --- | --- |
| Every number is traceable | Document, page, quote, run and reviewer are stored with each value; an audit package can be exported | A publication date (`known_at`) on every value, so that a past date can be reproduced exactly |
| Each document is read once for all projects | One document store and one passage index; parsed text is cached | The shared Engine: parse results in Postgres, one index per content, one demand queue across projects |
| Models are used only where they are needed | Tagged facts are read without a model; cost is counted per run, with a limit | An own model tier on a GPU, settings per document type |
| Projects run on their own through the year | Every project has an hourly check for new reports, switched off by default | Automatic fetching of new proxy filings and bond reports |
| We can show we are as good as the source we replace | Comparison with voting providers per item; calibration from review decisions | The four parity tests as a standing report per project |
| Company-wide use | Sign-in, roles, second-person approval, a job queue that several workers can share | Shared database server, GPU host, gateway quotas |

**What ARP does not do.** It recommends votes and never casts them. It sends no letters to companies. It does not trade. A model never releases a value, a schema, a theme or a vote recommendation: a person does.

## The four projects

The four projects live in Argus View. They share the same pages (Overview, Setup, Workbench, Runs, Review, Results, Calibration) and the same extraction. Only the work object, the results and the hand-over differ. Further projects can be added; they get the general pages with one table of all values.

| Project | Goal | Work object | Ends in |
| --- | --- | --- | --- |
| **Proxy USA** | Our own voting research for US meetings, so that bought research can be dropped | Meeting and agenda item | A released recommendation in Proxy Desk |
| **ESG data** | Collect ESG data from company reports, close data gaps, avoid and reduce data costs | Company and indicator | A dataset version in Data Hub |
| **Green Bonds** | Show what each bond financed and what it achieved | Bond and issuer | Results per bond and per portfolio, a dataset version |
| **Themes** | Turn a theme into a list of companies with proven exposure, later into a product | Theme and company | Ratings and revenue shares, a dataset version; later a basket |

**The frame of each project.** These targets are set; what is still open says so. They tell you what to build for, and when a method is good enough for daily work.

| Project | Scope | Delivers | Good enough when |
| --- | --- | --- | --- |
| **Proxy USA** | All US companies whose meetings we vote on | A recommendation with reason and evidence for every agenda item; unclear items go to a person | At least 95 % match our own past votes; 90 % for director elections and pay; 90 % of our own votes against management are found; at most 15 % of the items go to a person |
| **ESG data** | The whole MSCI World, in two stages: the 500 largest companies with fiscal years 2024 and 2025 by 31 March 2027; all others, and fiscal year 2026, by 30 June 2027 | Four blocks: transition plan; nature risk, impact and management; AI governance and risk management; business segments and revenues | 95 % of the values are right on a sample checked by hand. The field list still has to be released |
| **Green Bonds** | All bonds of one of our own green bond funds | Use of proceeds, impact, and our own share per portfolio | Every CO2 figure is reported for the bond and has its source; nothing is estimated. Date and accuracy target are still open |
| **Themes** | Five themes: energy infrastructure and electrification (first); AI development and deployment; nature; critical minerals and supply chain disruptions; adaptation and resilience | Which companies are exposed, with risk, opportunity and how they manage it | Set per theme. Baskets and backtests follow from April 2027 |

For shareholder proposals in Proxy USA, **known topics are decided by rule; new or unclear topics go to a person**. The approval of a method always rests on these numbers, measured on cases that were not used to build it.

### Proxy USA

- **Today:** lists the coming meetings of the project’s companies with five steps each: filing, facts, recommendation, compared, released. Reads facts from the proxy statement on request. Rules in the active voting guidelines give a direction and the reason for it. Shows the provider’s direction next to ours; every deviation needs a written reason. A missing fact is entered by hand with page and quote, and is refused when the quote is not in the filing. An item without a rule result stays open until a person decides it.
- **Open:** an automatic start when a new filing appears, a shadow season measured against the provider, markets outside the USA. Reading a complete filing with a model still has to be proven on real cases.
- **Needs:** meeting data in the voting store, active guidelines with rules (Proxy Desk), SEC filings, the company register for matching.

### ESG data

- **Today:** extracts the fields of the project’s schema and of up to five add-on schemas for a list of companies. Results come in three views: against the prior year, against the sector median, and all values. Units with the same meaning compare; currencies are never converted. A median needs at least three companies with approved values.
- **Open:** estimation models for gaps, a comparison with the data used today, a dated feed to other systems.
- **Needs:** a released schema from Design Studio, annual and sustainability reports, sectors from the company register, reviewers.

### Green Bonds

- **Today:** a person picks the bonds from the holdings, because the holdings carry no green label. Their issuers join the project automatically. The preset “Green bond report” has 12 fields: issue size, allocated amount, five uses of proceeds, unallocated amount, refinancing share, avoided CO2, installed capacity and method. The project shows overdue reports and results per bond and per portfolio, and takes a report by upload.
- **Open:** the check against the four ICMA pillars, our share of the impact, a search for bond reports, maturity and coupon data. Values are stored per issuer, so a report that covers several bonds is shown as such. The preset has not been run with a model yet and must be released first.
- **Needs:** holdings with bond positions, the issuer link in the company register, the bond report.

### Themes

- **Today:** receives approved theme results from Theme Lab with companies and ratings (High, Medium, Low). A new version waits until a person takes it; the earlier one stays in use until then. Follows the revenue share per theme for up to three years and marks evidence that is too old.
- **Open:** the basket with selection, weighting and capping, rebalancing, a backtest without later knowledge, the methodology page.
- **Needs:** an approved theme from Theme Lab, a field chosen as the revenue share, annual reports. The basket will also need price histories, which no feed loads today.

## What ARP can do today: shared areas

Five areas serve everyone. They mostly show and collect what the workspaces produce.

| Area | What it does today | Takes its content from |
| --- | --- | --- |
| **Home** | Entry page with what is waiting and quick access to the workspaces | All workspaces |
| **Inbox** | One list of tasks that need a person: reviews, second approvals, data releases, overdue points | Review queue, StewardIQ, Data Hub, Theme Lab |
| **Agent ARP** | Answers questions in a chat, plans longer work, builds presentations, reports and answers to requests for proposal | Read-only questions to all workspaces, documents, a code sandbox |
| **Companies** | One page per company with Overview, Ledger (all values with source), Transition and Stewardship; fact sheet export; can start the extraction of missing values | Data Hub, Argus View, Design Studio, StewardIQ |
| **Portfolios** | Seven views: Overview, Holdings, Sectors & regions, ESG, Financed emissions, Exclusions, Engagement & alerts; compares two portfolios, simulates exclusion rules, exports, raises alerts by rules | The released data state in Data Hub, StewardIQ |

### Agent ARP in more detail

- **Three modes:** Ask (a question), Plan (several steps, shown before they run), Present (slides and reports).
- **How a question is answered:** a small, fast model picks the route. Known questions use typed reads on the database, such as facts, holdings, votes, themes or engagements. Questions about text go to the document search. Calculations run as Python code in a sandbox without network access.
- **Plans** can use six kinds of step: build a universe, find documents, extract, read tagged facts, resolve company identity, render a report.
- **Reports:** company, fact sheet, stewardship, voting season, project results and influence (VOICE). Export as PowerPoint, PDF, Word or Excel, depending on the report.
- **Requests for proposal:** upload the investor’s file, ARP finds the questions, drafts answers from the approved answer library and the reference documents, inserts current stewardship figures and released case studies, and fills the answers back into the investor’s file after a person approved them.
- **Limits:** the agent proposes changes and shows them; a person confirms before anything is written.

## What ARP can do today: the five workspaces

### Argus View: from document to checked value

| Function | What it does today | Hands on to |
| --- | --- | --- |
| New extraction | A one-off run in steps: companies, documents, what to extract, run, review | Review, results |
| Projects | The four projects above and any further one, each with its own setup, runs and results | Data Hub (dataset versions), Proxy Desk (released meetings) |
| Finding documents | Finds company websites and report links, reads SEC and ESEF filings, takes uploads | Document store |
| Extraction | Picks passages, reads values, checks each quote, lets a second model verify, settles disagreements, repairs units and scale | Review queue, company values |
| Review | Approve, correct, reject or confirm “not disclosed”, with the passage next to the value; a second person where the rule asks for one | Company values, calibration |
| Workbench | Two trial runs side by side on 3 to 5 companies, current against changed settings; nothing is published | A new version of the project’s settings |
| Calibration | Learns from review decisions which fields can be accepted automatically and where settings should change; proposes only | Project settings, after approval |
| Progress, Run history, Inspector | Shows a run live, lists all runs, shows every step behind one value | The person who looks for a cause |
| Research Desk | Questions over selected reports, answered with quotes and pages | Notes, reports |

### Design Studio: what we ask and by which rules

| Function | What it does today | Hands on to |
| --- | --- | --- |
| Reference Library | Seven reporting standards, an indicator bank, the activities of the EU Taxonomy and a crosswalk between them | Schemas |
| Schema Workbench | Drafts a schema from a description or a sample document; fields, checks, rules and computed fields; trial and release by a second person | Every extraction and every project |
| Transition Barriers | A rule book of 35 criteria for nine sectors in the EU, the USA and China, with sources | Plan assessments |
| Plan Assessments | Assesses a transition plan on 64 indicators, what a company says against what it does: targets, investment, pathway, changes between years, actions against barriers | Company page, reports |
| Benchmarks and ratings | Compares an extraction with known answers; scorecards from approved values | Schema and model choice, company page |

### Theme Lab: from an idea to exposed companies

| Function | What it does today | Hands on to |
| --- | --- | --- |
| Themes & Radar | Scans news and company sources for new themes and tracks known ones; the catalogue holds their status | Theme Builder |
| Theme Graph | Builds the value chain of a theme as a graph of products, activities and links, each with a source; bills of materials where they exist | Activities, company search |
| Activities | The list of activities that count for the theme, approved by a second person | Schema of the theme |
| Companies | Finds companies along the graph and through text search | Rating |
| Results | Rates each company’s exposure with evidence; approved by a person | Project Themes in Argus View, company page |

### StewardIQ: engagement and voting

| Function | What it does today | Hands on to |
| --- | --- | --- |
| Today, Companies | What is due, and the yearly list of companies with the themes to raise | Engagements |
| Engagements | One page per engagement: contacts, goals, promises, letters, and an escalation ladder with six stages | Company page, reports, voting context |
| VOICE influence | Judges how much an engagement contributed to a change, with 17 tests and levels 1 to 5; client report as PDF, PowerPoint or Excel | Case studies, reports |
| Outlook & Tracker | Compares meetings in the calendar with the entries in the Engagement Tracker (Aladdin) and reminds the lead when one is missing | Today, reminder mails |
| Proxy Desk | Meetings and ballots, facts from filings, the voting policy engine with rules and their tests, what-if simulation, audit trail, voting analytics | Released recommendations, project Proxy USA, reports |
| Reports and case studies | Figures of the season, case studies that a second person releases | Requests for proposal, client reports |
| Standards | Guidelines and themes in versions, from draft to active | Voting policy engine, engagements |

Outlook & Tracker has been tested against replacement services only, not yet against a real mailbox or a real Aladdin account.

### Data Hub: one agreed state of the data

| Function | What it does today | Hands on to |
| --- | --- | --- |
| Feeds | Loads the security master, holdings, index weights, ESG data, news and datasets from Argus projects, by file or by interface | A new data state |
| Security Master | Matches securities to companies, finds companies listed twice, merges them with undo | Every function that names a company |
| Release | Compares the new state with the one in use; a second person releases it; an earlier state can be brought back | Portfolios, Companies, Agent ARP |
| Data Library | Finds documents, values, results, lists and passages, and shows where each one is used | All workspaces |

Two rules apply here. Values and holdings count only after a release. The answer to “which company is this” counts at once, is logged and can be undone.

## How the functions depend on each other

**Three things hold everything together: the company register, the released schema and the reviewed value.** If one of them is wrong or missing, every function further along is affected.

![Argus View is the engine, Data Hub decides what the others see (How the parts of ARP feed each other · 5 workspaces, 2 kinds of source)](handbook/how-the-parts-connect.png)

### Which function needs what

| Function | Cannot work without | Works with less when missing |
| --- | --- | --- |
| Extraction | A released schema, a list of companies, at least one document, a model or tagged facts | Passage search by meaning falls back to word search |
| Review | A finished run with open values, a reviewer with the right role | Page image next to the value |
| Calibration | At least 20 reviewed values of the project | None |
| Project Proxy USA | Meetings in the voting store, active guidelines with rules | Provider comparison: the column stays “Not received” |
| Project ESG data | Released schema, reports | Sector view: companies without a sector form their own group |
| Project Green Bonds | Holdings with bonds, linked issuers, released preset | Our holding in euro stays empty when the holdings carry no market value |
| Project Themes | An approved theme from Theme Lab | Revenue share shows “No field chosen” |
| Theme Lab companies and ratings | Approved activities, company profiles or reports | Reported segment revenue; the reason is named when a report cannot be read |
| Plan Assessments | Rule book, company reports | Investment and emission values from Argus View |
| Portfolios | A released holdings state, matched securities | ESG, emissions and engagement views show what is missing |
| Company page | The company register | Each part stays empty and says why |
| Proxy Desk | Meetings, an active guideline version | Provider files, earlier votes |
| Engagement figures and reports | Logged contacts and engagements | Votes and case studies |
| Outlook & Tracker | Access to the calendar and to Aladdin | None |
| Agent ARP | A model; the data of the workspace asked about | Calculations need the sandbox |
| Requests for proposal | Approved answers or reference documents | Current figures and case studies from StewardIQ |

### The path of one value

1. A schema is released in Design Studio. Its fields say what to read, in which unit, and how to check it.
2. A run in Argus View reads the document and stores each reading as an observation with its citation.
3. Uncertain readings go to the review queue. A person decides, and the decision is added, never overwritten.
4. The approved reading becomes the company’s current value. Company page, ledger and Agent ARP read it from there.
5. A project freezes its approved values as a dataset version and hands it to Data Hub.
6. After the release in Data Hub, the dataset also shows on the company and portfolio pages.

### Modules

The backend is one application with layers. Each layer may import only the ones below it, and a check enforces this on every change.

| Layer | What is in it | May use |
| --- | --- | --- |
| Entrances (`arp.api`, `arp.cli`, `arp.worker`) | Web routes, command line, background worker | Everything below; the worker may not use the web routes |
| Runtime (`arp.runtime`) | Connects the parts at start, holds the job handlers | Domains, shared packages, platform, core |
| Domains (`arp.domains.*`) | `argus`, `transition`, `rd_lab`, `stewardiq`, `data_hub`: the five workspaces | Shared packages, platform, core; another domain only through its `public` module |
| Shared packages (`arp.extraction`, `arp.stewardship`, `arp.research`, …) | Older code that several domains use | Platform, core |
| Platform (`arp.platform`) | Model access, file storage, schedules, hooks, cost counting | Core |
| Core (`arp.core`) | Errors, sign-in, safe paths, sector codes | Nothing else in ARP |

**Where one domain needs another without importing it**, a hook in `arp/platform/hooks.py` is filled at start by `wire()`:

| Hook | Provided by | Used by |
| --- | --- | --- |
| Start an extraction | Argus | Scheduled runs, refresh after a new document was found |
| Presets | Design Studio | Extraction routes |
| Portfolio emissions | Data Hub | Portfolio alerts |
| Theme exposure sync | Theme Lab | Run manager |
| Theme search terms, theme tracking | Theme Lab | News radar |
| Stewardship figures, released case studies | StewardIQ | Requests for proposal |

51 older direct imports between domains are still accepted, most of them between Argus and Design Studio and from Data Hub to StewardIQ. The list may only get shorter.

### Data

Postgres holds the state of the system. Documents, loaded reports and the cache of parsed text are files.

| Data | Main tables | Written by | Read by |
| --- | --- | --- | --- |
| Company register | `companies`, `company_identifiers`, `securities`, `data_changes` | Data Hub, matching during loads and runs | Everyone |
| Documents and passages | `documents`, `document_chunks`, `document_sections`, `chunk_embeddings` | Document finding, uploads, extraction | Extraction, Research Desk, Agent ARP, voting facts |
| Schemas | `data_schemas`, `data_schema_fields`, `field_definitions` | Design Studio, project setup | Extraction, review, results |
| Runs and readings | `runs`, `run_results`, `field_observations`, `value_citations`, `model_calls` | Extraction and the other pipelines | Results, Inspector, audit package |
| Review | `review_items`, `review_decisions`, `review_cosigns` | Review, Inbox | Company values, calibration |
| Company values | `company_facts` | Approved readings, data loads | Company page, Agent ARP, assessments |
| Projects | `projects`, dataset versions in `app_documents` | Argus View | Data Hub |
| Holdings | `portfolios`, `holdings` | Data Hub after a release | Portfolios, Green Bonds, StewardIQ |
| Themes | `theme_graphs`, `theme_graph_nodes`, `theme_graph_edges`, `boms` | Theme Lab | Themes project, company page |
| Voting | `vote_meetings`, `vote_items`, `vote_governance_facts`, `vote_recommendations`, `vote_decisions` | Proxy Desk, vote loads, project Proxy USA | Voting analytics, company page, reports |
| Engagement | `stw_engagements`, `stw_activities`, `stw_commitments`, `stw_objectives` | StewardIQ | Company page, portfolios, reports |
| Background work | `jobs`, `scheduled_runs` | Every long task | Worker |

### Background work

Nothing long runs inside a page request. The request writes a row to `jobs`; the worker picks it up, renews its claim while it works, and another worker takes over if it dies. **Without a running worker the pages open, but no extraction, no plan and no calculation by the agent finishes.** One worker also leads the schedules: document search, news radar, project runs, portfolio alerts, calibration, tracker reminders and loading of voting files. Most schedules are off until someone switches them on, because they cost money or need access to an outside service.

### Outside services and models

| Service | Used for | What happens without it |
| --- | --- | --- |
| Postgres | All state | ARP does not run |
| Language model behind the gateway | Extraction, checks, drafts, agent answers | Stored data stays usable; nothing new is read from text |
| Embedding model (local or through the gateway) | Search by meaning | Word search only |
| Code sandbox | Calculations by the agent | Questions with typed reads still work |
| SEC EDGAR | 10-K, proxy statements, tagged US facts, vote records | US filings only by upload |
| ESEF register (filings.xbrl.org) | Tagged European annual reports | European reports only from websites or by upload |
| Company websites and web search | Annual and sustainability reports | Upload |
| Security master, holdings and ESG interfaces | Data Hub loads | File upload in the feed wizard |
| News sources | News radar in Theme Lab | No new signals; existing themes stay |
| Outlook and Aladdin | Control of engagement entries | No control and no reminders; engagements are still logged in ARP |
| Voting files from the provider | Comparison and own votes | Recommendations still work, the comparison is empty |

Several models work in one extraction, each with its own setting: one reads, a different one verifies, and further ones settle disagreements, look at page images, filter passages and write summaries. **The verifier must stay a different model from the reader**, otherwise both make the same mistake.

Large libraries are optional packages. `parsing` is needed for tables and scans in PDF files, `reporting` for PowerPoint and PDF export, `embeddings` for local search by meaning, `rdf` for the check and export of theme graphs, `emerging_themes` for the news radar.

## If you change something, check this too

| You change | Check |
| --- | --- |
| A field in a schema | Checks and computed fields that name it, project copies of the schema, the revenue-share choice in Themes, the green bond pages, calibration (its history belongs to the old field) |
| How documents are read or cut into passages | Citations on stored values, the passage index, Research Desk, voting facts; run the reference sets again |
| The reader or the verifier model | Reference sets, cost limits, calibration; reader and verifier must stay different |
| Matching or merging of companies | Holdings, engagements, votes, project lists and company values follow the company; test the undo |
| The format of a data load | The comparison before a release, going back to an earlier state, all portfolio views |
| Voting guidelines or rules | The tests of the rules, open meetings in Proxy USA, the what-if simulation; released meetings keep what was released |
| Review rules | What is accepted automatically, second-person approval, the Inbox counts |
| A database table | One new migration that can run twice, only one latest version; older data must still load |
| A request or response of a route | The generated interface description and the typed client in the frontend |
| A job kind or a schedule | Restart after a crash, two workers at once; a schedule that costs money stays off by default |

# Codebase: structure and connections

This part explains how the code is built and how its parts are connected, so that you know where a change belongs before you open an editor. What the product does and what it is for is in the part [Goal, functions and dependencies](#goal-functions-and-dependencies). The complete lists (every package, route, job and table, with their connections) are in the separate file **[CODEGRAPH.md](CODEGRAPH.md)**, which is generated from the code. This part gives you the reasons; the code graph gives you the addresses.

## The system in one picture

ARP is **one application in one codebase**, not a set of services. It runs as three processes that share one Postgres database:

| Process | Started with | What it does | What it must not do |
| --- | --- | --- | --- |
| API | `uvicorn arp.api.main:app` | Answers the frontend, checks the role of the user, stores what was asked | Long work. It stores a job and returns |
| Worker | `arp worker run` | Takes jobs from the table `jobs`, runs all schedules | Import anything from `arp.api` |
| Frontend | Vite in development, static files in operation | React application with one address per screen | Hold business rules. It shows what the API returns |

The split has one practical result: **if something should still be running after the browser is closed, it is a job.** The API only writes the job row, the worker does the work, the screen reads the progress from the database.

## The layers

The backend is `backend/arp/` with about 195,000 lines in 1,244 modules. Every module belongs to exactly one layer.

![Every layer may import only what lies below it (the backend layers · 6 layers, 5 domains)](handbook/backend-layers.png)

The rule is checked by a script that takes a few seconds, and it runs with every change:

```
python3 .github/scripts/arch_guard.py --strict
```

Four examples of what it accepts and refuses:

| Situation | Import | Result |
| --- | --- | --- |
| StewardIQ needs the name of a company | `from arp.domains.data_hub import public as data_hub` | Allowed: through the public interface |
| StewardIQ takes a helper from the inside of Data Hub | `from arp.domains.data_hub.changes import …` | Refused: the inside of another domain |
| A document reader wants to start an Argus run | `from arp.domains.argus import public` inside `arp/ingestion` | Refused for new code: a shared package does not know the domains. Use a hook |
| An import moved into a function to hide a circle | `def f(): from arp.x import y` | Still found: the check reads imports inside functions too |

When the check fails, the fix is to move the shared piece one layer down or to use a hook. There is no list of exceptions to add yourself to.

## The five domains

A domain is one workspace with its rules, data and screens. New code goes into `arp/domains/<name>/`. A good part of the older code still lies in packages directly under `arp/` that belong to a domain by agreement; the public interface of the domain passes them on.

| Domain | Its job | Lines, of which already in the domain folder | Older packages that belong to it |
| --- | --- | --- | --- |
| **argus** | Read documents and turn them into checked values; projects | 24,100, of which 3,800 | `argus`, `argus_bench`, `checks`, `extraction`, `golden_set`, `orchestration`, `planning`, `presets`, `review`, `run_review`, `scale`, `universe_workbench`, `walkthrough`, `xbrl_pipeline` |
| **rd\_lab** | Build themes, find exposed companies, answer research questions | 23,500, of which 7,500 | `agents`, `company_graph`, `emerging_themes`, `research`, `research_desk`, `risk_view`, `text_clustering`, `themes`, `universe_narrow` |
| **stewardiq** | Votes, engagements, guidelines, requests for proposal | 31,700, of which 22,400 | `refine`, `rfp`, `stewardship` |
| **transition** | Schemas and assessment methods, transition plans, ratings | 7,100, of which 3,200 | `transition_alignment`, `transition_barrier`, `transition_data`, `transition_plan` |
| **data\_hub** | Companies, holdings, portfolios, releases of data states | 13,900, of which 7,500 | `catalog`, `holdings`, `portfolio`, `provider_benchmark`, `publish`, `showcase`, `smart_search` |

**The domain to copy from is `arp/domains/transition/`.** It is small and follows the style rules in `docs/CODE_STYLE.md`. `extraction` belongs to argus, but it is the engine for everyone: theme runs, transition assessments and vote facts all go through it. A change there needs the whole test suite.

## How the parts are connected

There are five ways in which one part of ARP reaches another. Choosing the right one is most of the architecture work in a change.

| Way | Use it when | Where | Example |
| --- | --- | --- | --- |
| **Public interface** | You need data or a function of another domain now, in the same request | `arp/domains/<name>/public.py` | StewardIQ reads holdings through `data_hub.public` |
| **Hook** | A shared package or a lower layer must call a domain without knowing it | Slot in `arp/platform/hooks.py`, filled in `wire()` | After a run ends, `job_runtime` calls the exposure sync that rd\_lab registered |
| **Job** | The work takes longer than a request or must survive a restart | `enqueue` in `arp/job_runtime/jobs.py`, handler registered in `arp/runtime/job_kinds.py` | Loading proxy filings, building a theme, releasing a data state |
| **Typed read** | The agent or its sandbox needs data from several domains | Port in `arp/platform/semantic/ports.py`, data source in the domain, connected in `wire()` | “Which holdings have an open engagement?” |
| **Router** | One screen needs two domains that should stay independent | The route in `arp/api/routers/` calls both | The company ledger, which shows values and theme results together |

`wire()` in `arp/runtime/container.py` is the one place where the parts are plugged together. The API, the worker, the command line and the tests all call it at start. If a hook, a typed read or a job seems to do nothing, look there first: it is probably not registered.

**Fifty-one direct imports between domains are older than these rules.** Most of them run between argus and transition, from data\_hub to stewardiq, and from argus to data\_hub. They are written down in a list that may only get shorter. Do not take one of them as a pattern.

## The life of a value, file by file

This is the path that matters most. If you understand it, you understand about half of the code.

| Step | What happens | Where in `backend/arp/` |
| --- | --- | --- |
| 1. Start | The screen sends companies, documents and a schema; the API stores a run and a job | `api/routers/argus.py`, `argus_projects.py`; `extraction/pipeline.py`: `create_extraction_run` |
| 2. Take over | The worker claims the job under a lease and restores checkpoints of an earlier attempt | `job_runtime/jobs.py`, `orchestration/resume.py` |
| 3. Prepare the company | Identity, website search, choice of documents, check of the index; each step can be switched off | `extraction/pre_steps.py` |
| 4. Load documents | From SEC, the ESEF register, uploads or the company website; each content is stored once | `ingestion/registry.py`, `ingestion/edgar.py`, `storage/document_store.py` |
| 5. Decide what to read | A field whose documents and definition have not changed keeps its value; the others get the right document types | `planning/doc_routing.py` |
| 6. Tagged facts first | XBRL and ESEF tags are read without a model | `ingestion/xbrl.py`, `xbrl_pipeline/, extraction/field_graph.py` |
| 7. Find passages | Search by words and by meaning, then reranking; optional gate that drops useless passages | `retrieval/evidence.py`, `extraction/evidence_gate.py` |
| 8. Read | The model returns value, unit, period and a quote, one graph per field | `extraction/field_graph.py`, `extractor_agent.py` |
| 9. Check the quote | The quote must stand in the document at the place that was named | `grounding.py` |
| 10. Verify | A second model answers without seeing the first answer; a third one settles a disagreement | `extraction/verifier_agent.py`, `adjudicator.py` |
| 11. Check the numbers | Units, scale, plausibility, prior year, sums and own rules of the schema | `checks/runner.py`, `normalise/` |
| 12. Decide the route | Rules, not a model, decide: accept, send to review, or hold | `extraction/routing.py` |
| 13. Store | Observation, citations and review item, all in one transaction | `db/observations.py` |
| 14. Review | A person accepts, corrects or rejects; the decision writes the company fact | `api/routers/review.py`, `db/observations.py`: `apply_decision` |
| 15. Use | Company page, project results, reports, dataset versions | `db/company_data.py`, `publish/`, `domains/data_hub/` |

Three rules hold along the whole path:

- **Observations are only added, never changed.** `field_observations` keeps every value that was ever read. `company_facts` holds the value that counts now. A correction adds a row.
- **A missing value is a result.** “Not found”, “zero” and “not applicable” are different states, never an empty cell.
- **Only `extraction/routing.py` decides whether a person has to look; a project can only add a sample or fixed fields on top.** Do not add a second place.

## The main flows

Each flow starts at a screen and ends in tables. The code graph has a drawing, the packages on the way and the complete table list for each of them.

| Flow | Screen | Route | Job | Main tables |
| --- | --- | --- | --- | --- |
| Extract values from reports | `pages/ArgusFlow.tsx` | `POST /api/argus/flows/{flow_id}/start` | `run` | `runs`, `field_observations`, `value_citations`, `company_facts`, `review_items` |
| Run a project | `pages/ArgusProject.tsx` | `POST /api/argus/projects/{project_id}/runs` | `run` | `projects`, `runs`, then as above |
| Decide a value | `pages/ArgusReview.tsx` | `POST /api/review/runs/{run_id}/items/{item_key}/decision` | none | `review_decisions`, `review_items`, `company_facts` |
| Ask the agent | `pages/Agent.tsx` | `POST /api/agent/turns` | `agent_turn` | `agent_threads`, `agent_turns` |
| Ask the Research Desk | `pages/desk/ResearchDesk.tsx` | `POST /api/desk/chats/{chat_id}/turns` | `desk_turn` | `desk_turns`, `document_chunks` |
| Build a theme | `pages/theme-builder/ThemeLab.tsx` | `POST /api/theme-builder/themes/{taxonomy_id}/{version}/run` | `theme_run` | `runs`, `field_observations`, `review_items` |
| Release a data state | `features/data_hub/release/ReleasePage.tsx` | `POST /api/data-hub/states/{state_id}/release` | `data_state_release` | `holdings`, `portfolios`, `company_facts`, `data_changes` |
| Start an engagement | `features/stewardiq/desk/EngagementsPage.tsx` | `POST /api/engagement/desk/engagements` | none | `stw_engagements`, `stw_objectives`, `stw_events` |
| Recommend votes | `features/stewardiq/proxybeacon/ProxyBeacon.tsx` | `POST /api/stewardship/voting/filings/load` | `vote_filings` | `vote_documents`, `vote_governance_facts`, `vote_recommendations` |
| Answer a request for proposal | `pages/RfpAnswers.tsx` | `POST /api/rfp/projects` | rfp\_detect, then rfp\_draft | `rfp_projects`, `rfp_questions` |
| Check meetings against the tracker | `features/stewardiq/desk/TrackerPage.tsx` | `POST /api/engagement/tracker/check` | `tracker_check` | `app_documents` |
| Record influence (VOICE) | `features/stewardiq/voice/VoicePage.tsx` | `POST /api/engagement/desk/voice/{objective_id}/records` | none | `app_documents` |
| Open Company 360 | `features/data_hub/companies/CompanyPage.tsx` | `GET /api/stewardship/issuers/{company_uuid}/company-360` | none | reads only |

## The data model in short

Postgres is the system of record, with 147 tables described in five modules under `arp/db/`.

| Group | Main tables | Module |
| --- | --- | --- |
| Companies and identifiers | `companies`, `company_identifiers` | `models.py` |
| Documents and passages | `documents`, `document_sections`, `document_chunks`, `chunk_embeddings` | `documents` in `models.py`, the rest in `postgres_models.py` |
| Runs and values | `runs`, `run_companies`, `field_observations`, `value_citations`, `company_facts` | `models.py` |
| Review | `review_items`, `review_decisions`, `review_cosigns` | `models.py` |
| Portfolios | `portfolios`, `holdings`, `holdings_revisions` | `postgres_models.py` |
| Agent and sandbox | `agent_threads`, `agent_turns`, `sandbox_executions` | `agent_models.py` |
| Traces | what a run asked and received, step by step | `trace_models.py` |
| Plans | `research_plans` | `plan_models.py` |

- **One company has one id.** `companies.id` is the key for everything new; names, ISIN, LEI and CIK are looked up through `company_identifiers`. Never join on a name or a text key. Two older company tables (legacy\_companies for portfolios, stw\_companies for StewardIQ) still exist and are being replaced.
- **Small documents without a table of their own** (settings, drafts, notes) go into `app_documents` through `arp/db/json_document_repo.py`, never into a new file.
- **A change to a table is one new revision** in `backend/migrations/versions/`. It must be safe to run twice, and there is always exactly one newest revision, today `0049_voice_fir_grid`.
- **Still files, not tables:** reports and their templates, uploaded originals, and the cache of parsed text (`content.db`). The cache can be deleted; it is built again from the originals.

## Background work

There are 32 kinds of job. Each is registered once in `arp/runtime/job_kinds.py` with its handler and the number of attempts.

- A worker claims a job **under a lease of 60 seconds** and renews it with a heartbeat. If the worker disappears, the lease ends and another worker takes the job over, as long as attempts are left.
- **A job that lost its lease writes nothing more.** So two workers never write the same result.
- A long run stores checkpoints per field. A second attempt continues there and does not pay for the same model call twice.
- Several workers can take jobs at the same time. The schedules run in only one of them, which holds a lock in the database.
- Settings travel with the job. A run uses the settings of the moment it was started, also when they change in between.

**When you write a handler, decide what a second attempt does.** If it cannot be repeated safely, allow one attempt and store a clear error.

## The frontend

React 19 with TypeScript and Vite, about 76,000 lines in `frontend/src/`.

| Folder | What is in it |
| --- | --- |
| `App.tsx` | The frame with left panel, page and right panel; the address decides the page |
| `features/<domain>/index.ts` | The only door into a domain; pages are loaded when they are opened |
| `features/<domain>/…` | Newer screens, with their queries next to them |
| `pages/` | Older screens, opened through the same doors |
| `api/typedClient.ts` | The client for new calls; its types are generated from the API contract |
| `api/client.ts` | The older client with hand-written calls; do not extend it |
| `lib/queryClient.ts` | Cache settings and shared cache keys |

- **Server data lives in TanStack Query**, not in a component state and not in an effect that fetches.
- **After a change to a request or response** run `backend/scripts/export_openapi.py` and then `npm run gen:api`. The compiler then shows every screen that no longer fits.
- Addresses start with `#/`, so any static server can deliver the app.
- Colours, sizes and components are defined in `DESIGN.md`. Amber means that a person has to act, and nothing else.

## The agent layer

The agent is not a separate system. It uses the same functions as the screens, through a catalogue.

1. **Question comes in** (`api/routers/agent.py`). A small model picks one of four routes: read, code, documents or plan (`arp/agent/router.py`).
2. **Read** calls one entry of the catalogue in `arp/platform/agent/catalog.py`. Every entry says whether it only reads, proposes something, or starts a run.
3. **Code** writes Python that runs in a sandbox without network access (`arp/agent/sandbox`). The sandbox sees data only through the typed reads in `arp/platform/semantic`, with the rights of the user who asked.
4. **Documents** goes to the same passage search as the extraction.
5. **Plan** shows the steps first and runs them as a job after the person agreed (`arp/orchestration`).

Eleven skills under `arp/agent/skills` tell the agent how to do recurring tasks. A skill is a text file with a header, checked when the application starts.

**The agent has no way to release anything.** Entries that change data return a proposal, and the normal screen with its role check carries it out.

## Where to start for a typical change

| You want to | Start here | Do not forget |
| --- | --- | --- |
| Add a route | The router in `arp/api/routers/` that owns the path | Logic belongs in the domain; export the API contract |
| Add a screen | `App.tsx` for the address, `features/<domain>/index.ts` for the page | Loading, empty and error state; a long list scrolls in a window |
| Use data of another domain | `arp/domains/<other>/public.py` | If the name is missing, add it there |
| Add a field to an extraction | Schema Workbench in the app, or a preset in `arp/presets/` | Definition, unit and a test case for “not found” |
| Change how a value is found | `arp/retrieval/evidence.py`, `arp/extraction/` | Run the golden set: results can change while all tests stay green |
| Add a check on values | `arp/checks/`, called from `runner.py` | A check marks a value; it never changes it silently |
| Add long work | `arp/runtime/job_kinds.py` | What does a second attempt do? |
| Add or change a table | The module in `arp/db/` that holds its neighbours, one new revision | Test on a filled database, not only on an empty one |
| Add a document source | `arp/ingestion/`, registered in `retrieval/registry_factory.py` | Rate limits and the allowed hosts |
| Give the agent a new read | A port in `arp/platform/semantic/ports.py`, the source in the domain | Register it in `wire()`; check the role |
| Add a setting | `arp/config.py` | A safe default; keys only in the environment file |

## Known debts

These are known and accepted for now. Do not build on them, and do not repair them in passing.

- About 54,000 lines lie in shared packages, and many domain packages still lie outside their domain folder.
- The 51 old direct imports between domains.
- Two clients for the API in the frontend; the older one still has about 200 calls.
- Two threads that run outside the job table: the filling of observations in `stewardship/universe.py` and the heartbeat of the worker.
- The cache of parsed text is a local SQLite file, so two machines do not share it.
- Vote facts are read outside the shared document index: each reading creates a new document id, so the same filing can be parsed more than once.
- Extraction settings apply per project, not yet per document type.

## How to keep an overview

- **[CODEGRAPH.md](CODEGRAPH.md)** is generated from the code. Create it again after a larger change with `python3 docs/code-graph/generate.py . docs/CODEGRAPH.md`; the script stops when a screen, route or package it describes no longer exists.
- **`openwiki/`** in the codebase describes each area in prose. It is generated too, so never edit it by hand.
- **`docs/adr/`** holds the decisions behind the structure, for example why there is one company id.
- Where a description and the code disagree, the code is right.

# Filing sources: where company reports are published

Checked on Dec 24, 2026

Every listed company has to publish its reports through an official channel. The United States has one for the whole market, SEC EDGAR, with free APIs and tagged data. Japan, Korea, Brazil and France also offer a usable API; most other countries have a website only. This part explains EDGAR in detail, then lists the official sources worldwide.

## SEC EDGAR in five terms

- **CIK**: the number of a filer, padded to 10 digits in the APIs (Apple is `0000320193`). [company\_tickers.json](https://www.sec.gov/files/company_tickers.json) maps ticker to CIK.
- **Form type**: what kind of document it is, for example `10-K`. An `/A` at the end means an amendment, such as `10-K/A`.
- **Accession number**: the ID of one filing, for example `0000320193-26-000026`. The first block is the CIK of whoever submitted it, which can be a filing agent, then the year, then a running number.
- **Primary document**: the report itself. Everything else in the filing is an exhibit, an image or a data file.
- **Tag**: a machine-readable label on a single value, such as `us-gaap:PaymentsToAcquirePropertyPlantAndEquipment` for capital expenditure.

## What companies file with the SEC

The main text is HTML for company reports and XML for ownership and voting forms. Tags cover the financial statements in full, but only a few parts of the text.

| Form | What it is, and when it is due | What is in it | Format and tags | Useful for |
| --- | --- | --- | --- | --- |
| 10-K | Annual report of a US company; 60, 75 or 90 days after year end, depending on filer size | Business, risk factors, cybersecurity, management discussion, audited statements with notes | HTML with inline XBRL: statements, notes, cover page, cybersecurity | All four projects |
| 10-Q | Quarterly report for quarters 1 to 3; 40 or 45 days after quarter end | Unaudited statements, management discussion, changes in risk factors | HTML with inline XBRL | Themes, Foundation |
| 8-K | Current report on an event; normally 4 business days | One or more numbered items, often a press release as exhibit 99.1 | HTML; the cover page is tagged, the text mostly not | Proxy, ESG, Themes |
| 20-F | Annual report of a foreign company; 4 months after year end | Similar to a 10-K, different item numbers; US GAAP, IFRS or local GAAP | HTML with inline XBRL (`us-gaap` or `ifrs-full`) | ESG, Themes |
| 40-F | Annual report of a larger Canadian company | Wrapper around the Canadian annual information form, statements and management discussion | HTML with inline XBRL; the content sits in exhibits | ESG, Themes |
| 6-K | Interim news of a foreign company | Whatever was published at home: results, notices, reports | HTML; rarely tagged | Themes |
| DEF 14A | Proxy statement for the shareholder meeting | Agenda, board, director biographies, pay tables, auditor fees, shareholder proposals | HTML; pay versus performance is tagged (`ecd`) | Proxy, ESG |
| DEFA14A, PX14A6G | Extra proxy material from the company; letters from shareholders | Arguments for or against agenda items | HTML, no tags | Proxy |
| N-PX | Votes cast by funds, and by large managers on pay; by 31 August for the year to 30 June | Company, CUSIP or ISIN, agenda item, vote, shares | XML with its own fields, not XBRL | Proxy |
| 13F-HR | Quarterly US holdings of large managers; 45 days after quarter end | Security, CUSIP, shares, value | XML | Ownership |
| 3, 4, 5 | Share dealings of directors and officers | Transactions and holdings | XML | Governance |
| SC 13D, SC 13G | Holders above 5 % (newer filings: SCHEDULE 13D, SCHEDULE 13G) | Holder, stake, purpose | XML in newer filings, HTML before | Ownership, Proxy |
| S-1, F-1, 424B | Registration statements and prospectuses | Offer terms, use of proceeds, risks | HTML, partly tagged | Green Bonds (SEC-registered bonds only) |
| SD | Conflict minerals and payments to governments | Supply chain due diligence report as exhibit 1.01 | HTML | ESG |
| ARS | Glossy annual report sent to shareholders | Designed version of the annual report | PDF | Background |

The quarterly rhythm may change: in May 2026 the SEC [proposed](https://www.sec.gov/newsroom/press-releases/2026-42-sec-proposes-amendments-permit-optional-semiannual-reporting-public-companies) that companies may choose a half-year report (Form 10-S) instead of the 10-Q. We found no final rule as of today.

## Where to look inside a report

Item numbers are the same in every 10-K, so they are the best section route for extraction.

| 10-K item | Content | Typical fields |
| --- | --- | --- |
| 1 Business | Products, segments, markets, employees, regulation | Theme exposure, headcount |
| 1A Risk Factors | Risks in the company’s own words | Climate, supply chain and regulatory risk |
| 1C Cybersecurity | Risk management and board oversight | Governance indicators |
| 2 Properties, 3 Legal Proceedings | Sites; major lawsuits, including environmental ones | Asset locations, controversies |
| 7 Management’s Discussion and Analysis | Why the numbers moved, investment plans, liquidity | Capital expenditure plans, outlook |
| 8 Financial Statements | Balance sheet, income, cash flow, notes, segments | All tagged figures |
| 9A Controls | Weaknesses in financial reporting | Governance flag |
| 10 to 14 (Part III) | Board, pay, ownership, auditor fees | Often only a reference to the DEF 14A |
| 15 Exhibits | List of all exhibits | Subsidiaries (exhibit 21), contracts (exhibit 10) |

For 8-K filings the item number tells you the event. The submissions API returns it, so most filings can be sorted without opening them.

| 8-K item | Event |
| --- | --- |
| 1.01, 1.02 | Major contract signed or ended |
| 1.05 | Material cybersecurity incident |
| 2.01 | Acquisition or sale completed |
| 2.02 | Results published |
| 2.05, 2.06 | Restructuring costs; impairments |
| 4.01, 4.02 | Auditor changed; earlier statements no longer reliable |
| 5.02 | Director or top manager leaves or joins |
| 5.03 | Articles or bylaws changed |
| 5.07 | Voting results of the shareholder meeting |
| 7.01, 8.01 | Other information, often strategy or investor news |

## What one filing looks like

A filing is a folder of files. Example: [Apple’s 10-K of 3 November 2026](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/0000320193-26-000026-index.htm) has 143 files. The folder path is the CIK without leading zeros, then the accession number without dashes:

```
https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/
```

| File | What it is | Use it for |
| --- | --- | --- |
| `aapl-20260926.htm` | The report as HTML, with the tags inside | Text, citations and tagged values |
| `aapl-20260926_htm.xml` | Only the tagged values, extracted by the SEC | Reading all facts without parsing HTML |
| `aapl-20260926.xsd` | The company’s own tags | Recognising custom tags |
| `_lab.xml`, `_pre.xml`, `_cal.xml`, `_def.xml` | Labels, order, sums, dimensions | Readable names, table structure, sum checks |
| `MetaLinks.json` | Every tag used, with its definition | Looking up what a tag means |
| `R1.htm` to `R79.htm`, `FilingSummary.xml` | Each statement and note as a small HTML table, plus their index | Quick look at one table |
| `a10-kexhibit….htm` | Exhibits | Subsidiaries, contracts, certifications |
| `index.json` | List of all files | Finding files by program |
| `0000320193-26-000026.txt` | The whole filing in one text file | Archiving |

## HTML, XBRL and where the tags are

The report is one HTML file that people and machines both read. This is called inline XBRL: the visible number is wrapped in an `ix:` element that carries the tag. Simplified, Apple’s capital expenditure looks like this:

```
<ix:nonFraction name="us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
    contextRef="c-1" unitRef="usd" scale="6" decimals="-6">9,041</ix:nonFraction>
```

- `name` is the tag. `ix:nonFraction` marks numbers, `ix:nonNumeric` marks text, up to a whole note.
- `contextRef` points to the company, the period and any dimension, for example a segment or region.
- `unitRef` is the unit. `scale="6"` means millions, so the value is 9,041,000,000. A minus can sit in a separate `sign` attribute.
- `decimals` is the rounding, not the scale. Do not multiply by it.

The prefix shows which dictionary (taxonomy) a tag comes from. The SEC lists the [accepted versions](https://www.sec.gov/data-research/standard-taxonomies/operating-companies).

| Prefix | Covers |
| --- | --- |
| `us-gaap` | US accounting |
| `ifrs-full` | IFRS accounting, foreign filers |
| `dei` | Cover page: name, fiscal year, shares outstanding |
| `srt` | Shared elements, for example ranges and geography |
| `ecd` | Executive pay disclosure |
| `cyd` | Cybersecurity |
| Company prefix, such as `aapl` | The company’s own tags; not comparable between companies |

Four ways to find the tag of a value:

1. Open the filing in the SEC’s [inline viewer](https://www.sec.gov/ix?doc=/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm) and click the number. It shows tag, period and definition.
2. Search the HTML source for `ix:nonFraction`.
3. Read `MetaLinks.json` in the filing folder.
4. Call the company facts API below and search the labels.

## The SEC APIs

All are free and need no key. The JSON is updated as filings come in: submissions usually within a second, XBRL within a minute ([SEC documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)).

| API | URL pattern | Returns |
| --- | --- | --- |
| Submissions | `https://data.sec.gov/submissions/CIK0000320193.json` | Company data and the filing list: form, dates, 8-K items, primary document. Holds at least one year or 1,000 filings; older ones are in linked files |
| Company facts | `https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json` | Every standard tag the company ever reported, with period, form and accession number |
| Company concept | `https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/Assets.json` | One tag for one company over time |
| Frames | `https://data.sec.gov/api/xbrl/frames/us-gaap/Assets/USD/CY2025Q4I.json` | One tag for one period across all companies |
| Full-text search | [EDGAR full-text search](https://www.sec.gov/edgar/search/) | Words in filings and exhibits since 2001. The JSON address behind it (`efts.sec.gov`) is not among the documented APIs |
| Bulk files | [companyfacts.zip](https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip), [submissions.zip](https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip) | All companies, rebuilt every night |
| Index files | `/Archives/edgar/full-index/`, `/Archives/edgar/daily-index/` | All filings by form, company or CIK since 1994 |
| Quarterly data sets | [Financial Statement Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) | Statement figures of all filers as flat tables, since 2009 |

From company to value, step by step:

1. Ticker to CIK with `company_tickers.json`.
2. Filing list from the submissions API; pick the form and the report date.
3. Build the folder path from CIK and accession number, and download the primary document. Keep the original file.
4. Tagged figures: company facts. Figures by segment or region, and company-specific tags: read them from the filing itself.
5. Everything without a tag: go to the right item and let the model read that section.
6. Store the accession number, the filing date and the quote with the value. The filing date is `known_at`.

## Rules and traps

- **Pace:** at most 10 requests per second in total, across all machines. Above that the SEC blocks the address for a while.
- **Identify yourself:** the `User-Agent` header must name the company and a contact address. Otherwise the archive returns an error page in HTML, sometimes where you expect JSON. Our default (`edgar_user_agent` in the settings) is a placeholder and must be set in the corporate environment.
- **Company facts are incomplete by design:** they leave out company-specific tags and anything split by segment or region.
- **The same value appears several times,** because each 10-K repeats earlier years. `fy` is the year of the filing, not of the value; use `start` and `end`.
- **Restatements:** a later filing may correct a value. For a backtest take the one filed by the date in question.
- **Fiscal years differ:** Apple’s year ends in late September. Frames maps values to the nearest calendar year.
- **Tag choice varies:** companies use different tags for revenue or capital expenditure, so we keep an ordered list per metric.
- **10-K405, 10-KT and amendments** are separate form types and are missed by an exact match on `10-K`.
- **Sustainability reports are not on EDGAR** as a rule; they are on the company’s website. The SEC’s 2024 climate disclosure rules never took effect, and in May 2026 the SEC [proposed to rescind them](https://www.gibsondunn.com/sec-proposes-rescission-of-climate-related-disclosure-rules/).

## What ARP uses today

| Piece | Code | State |
| --- | --- | --- |
| 10-K, 20-F, 40-F, DEF 14A | `arp/ingestion/edgar.py` | Built: filing list, download, text, stored original |
| Tagged company figures | `arp/ingestion/xbrl.py` (company facts) | Built |
| Segment figures | `arp/xbrl_pipeline/segments.py` (from the filing) | Built |
| DEFA14A, PX14A6G, 8-K item 5.02, latest 10-Q | `arp/domains/stewardiq/vote_filings.py` | Built for voting meetings only |
| Full-text search | `arp/emerging_themes/ingestion/edgar_fts.py` | Built for theme discovery |
| 10-Q and 8-K for all projects, N-PX fetch, bulk files | – | Open |
| ESEF annual reports | `arp/ingestion/esef.py` (filings.xbrl.org) | Built |
| EDINET, OpenDART, CVM, France | – | Open |

## Sources worldwide with an API

These come first, because they need no page scraping. “Checked” says what we tried ourselves.

| Country | Source | Documents | Access and formats | Checked |
| --- | --- | --- | --- | --- |
| USA | [SEC EDGAR](https://www.sec.gov/search-filings) | See above | Free JSON APIs, no key; HTML with inline XBRL, XML | In use; APIs called 24 Dec 2026 |
| EU, UK and others | [filings.xbrl.org](https://filings.xbrl.org) (run by XBRL International, not an authority) | Annual reports in ESEF format | [Free JSON API](https://filings.xbrl.org/docs/api); report package plus the facts as JSON. Not complete: the operator says so itself | In use |
| France | [info-financiere.gouv.fr](https://www.info-financiere.gouv.fr) | All regulated information of listed companies: annual and half-year reports, press releases | Free JSON API, dataset `flux-amf-new-prod`: about 543,000 records with ISIN, LEI, title and download link | API called 24 Dec 2026 |
| UK | [Companies House](https://developer-specs.company-information.service.gov.uk/) | Statutory accounts of all UK companies, also unlisted | Free API with key, 600 requests per 5 minutes; PDF, partly inline XBRL | Documentation only |
| Japan | [EDINET](https://disclosure2.edinet-fsa.go.jp) | Annual securities report (type 120), half-year report (160), extraordinary report (180) | Free API v2 with key: list by filing date, then a ZIP with XBRL, PDF, English file or CSV; annual reports stay 10 years ([specification](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf), Japanese) | Specification read, no key yet |
| Korea | [OpenDART](https://opendart.fss.or.kr) | Business, half-year and quarterly reports, major events, share ownership | Free API with key; error 020 normally comes at 20,000 requests; original as ZIP, XBRL, ready-made tables on board, pay, dividends and staff | Documentation read, no key yet |
| Brazil | [CVM open data](https://dados.cvm.gov.br/dataset/cia_aberta-doc-ipe) | DFP (annual statements), FRE (reference form: business, risks, board, pay), IPE (all other documents, including sustainability reports) | Weekly CSV files in ZIP, open licence; IPE has a download link per document | File downloaded 24 Dec 2026 |
| All | [GLEIF](https://www.gleif.org/en/lei-data/gleif-api) | No reports: company identifiers (LEI), parent companies, ISIN mapping | JSON API without key | In use |

**EDINET in practice:** there is no search by company. You ask for each day’s filings (`documents.json?date=…&type=2`), keep the ones you need by EDINET code, and download each with `documents/{docID}?type=1` (1 = XBRL package, 2 = PDF, 4 = English, 5 = CSV).

**OpenDART in practice:** `corpCode.xml` maps companies to an 8-digit code, `list.json` lists filings, `document.xml` returns the original.

## Registers without a public API

Here we need one adapter per register, or the website crawler. Prototype results are from 20 December 2026.

| Country | Register | Typical documents | How to search | State |
| --- | --- | --- | --- | --- |
| UK | [FCA National Storage Mechanism](https://data.fca.org.uk/#/nsm/nationalstoragemechanism) | Annual report (PDF and ESEF), half-year report, announcements | Name, LEI, document type; CSV export of results. The FCA plans a successor with an API | Adapter prototype works |
| Hong Kong | [HKEXnews](https://www.hkexnews.hk) | Annual report, ESG report, circulars | Stock code, category | Adapter prototype works |
| China | [CNINFO](https://www.cninfo.com.cn) | Annual report, ESG report, mostly Chinese | 6-digit code, category, title words | Adapter prototype works |
| Australia | [ASX announcements](https://www.asx.com.au) | Annual report, sustainability report, presentations | Ticker, year | Adapter prototype works |
| India | [BSE](https://www.bseindia.com), [NSE](https://www.nseindia.com) | Annual report including BRSR, the sustainability section required of the 1,000 largest companies | BSE code or NSE symbol | Adapter prototype works |
| Taiwan | [MOPS](https://mops.twse.com.tw) ([English](https://emops.twse.com.tw)) | Annual report, statements, sustainability report | Company number, year counted from 1911 | Document server blocked our test environment |
| Singapore | [SGXNet](https://www.sgx.com) | Annual and sustainability reports | Company name | Blocked our test environment |
| Canada | [SEDAR+](https://www.sedarplus.ca) | Annual information form, statements, management discussion, circular | Company name | Terms forbid automated access, see below |
| Switzerland | [SIX Exchange Regulation](https://www.ser-ag.com/en/home.html) | Company notices; reports are on company websites | Company name | Crawler planned |
| Japan (news) | [TDnet](https://www.release.tdnet.info/inbs/I_main_00.html) | Results releases and exchange news | Date | Not tested |
| New Zealand | [NZX](https://www.nzx.com) | Annual report, climate statement | Ticker | Not tested |
| Mexico | [BMV](https://www.bmv.com.mx) | Annual and quarterly reports | Ticker | Not tested |
| Chile | [CMF](https://www.cmfchile.cl) | Annual report including sustainability, statements | Company name or tax number | Not tested |
| Turkey | [KAP](https://www.kap.org.tr/en) | Statements, annual report, announcements | Company name | Not tested |
| South Africa, Saudi Arabia, Israel, Indonesia, Malaysia | JSE SENS, Saudi Exchange, TASE Maya, IDX, Bursa Malaysia | Annual reports and announcements | Exchange website | Refused our test request; retest from the corporate environment |

**Do not access SEDAR+ automatically.** Its [terms of use](https://systems.securities-administrators.ca/?p=4978) rule out scraping, automated searches and building a database from its content. For Canada, use the company website, and EDGAR for the companies that file a 40-F. Smaller companies can be missing this way. The possible complete source is the licensed bulk service of the Canadian regulators (Data Distribution Services).

## European Union: one official store per country

Each EU and EEA country names an Officially Appointed Mechanism (OAM). It keeps the regulated information of companies listed on a regulated market there: annual and half-year reports, major holdings and ad hoc news. The links come from [ESMA’s list](https://www.esma.europa.eu/access-regulated-information).

| Country | Official store |
| --- | --- |
| Austria | [OeKB issuerinfo](http://issuerinfo.oekb.at/startpage.html) |
| Belgium | [FSMA STORI](https://www.fsma.be/en/stori) |
| Bulgaria | [FSC](https://eis.fsc.bg/services/520/) |
| Croatia | [HANFA](https://www.hanfa.hr/areas-of-supervision/capital-market/officially-appointed-mechanism-for-the-central-storage-of-regulated-information/) |
| Cyprus | [Cyprus Stock Exchange](https://www.cse.com.cy/en-GB/regulated-market/announcements/) |
| Czechia | [CNB](https://oam.cnb.cz/sipresextdad/SIPRESWEB.WEB21.START_INPUT_OAM?p_lang=en&p_hist=N) |
| Denmark | [Finanstilsynet](https://oam.finanstilsynet.dk/#!/) |
| Estonia | [Finantsinspektsioon](http://oam.fi.ee/et/home) |
| Finland | [Nasdaq Helsinki](https://csf.omxgroup.com/cns-web/oam/Search.action?request_locale=fi) |
| France | [info-financiere](https://www.info-financiere.gouv.fr) (has an API) |
| Germany | [Unternehmensregister](https://www.unternehmensregister.de) |
| Greece | [Athens Exchange](https://www.athexgroup.gr/web/guest/home) |
| Hungary | [MNB](https://kozzetetelek.mnb.hu/) |
| Iceland | [Nasdaq Iceland store](https://csf.omxgroup.com/cns-web/oam/Search.action?request_locale=is) |
| Ireland | [Euronext Direct](https://direct.euronext.com/#/oamfiling) |
| Italy | [1Info](https://www.1info.it) and [eMarket Storage](https://www.emarketstorage.it) |
| Latvia | [CSRI](https://csri.investinfo.lv/lv/) |
| Liechtenstein | [FMA](https://register.fma-li.li/search) |
| Lithuania | [Nasdaq Vilnius](https://csf.omxgroup.com/cns-web/oam/Search.action?request_locale=lt) |
| Luxembourg | [Luxembourg Stock Exchange](https://www.luxse.com/) |
| Malta | [Malta Stock Exchange](https://www.borzamalta.com.mt/) |
| Netherlands | [AFM registers](https://www.afm.nl/en/sector/registers/meldingenregisters) |
| Norway | [Oslo Børs NewsWeb](https://newsweb.oslobors.no/) |
| Poland | [KNF](https://www.knf.gov.pl/en/MARKET/OAM) |
| Portugal | [CMVM](https://www.cmvm.pt/PInstitucional/) |
| Romania | [ASF](https://oam.asfromania.ro/oam/loadedPDFReportsForPublic.jsp) |
| Slovakia | [NBS CERI](https://ceri.nbs.sk/) |
| Slovenia | [Ljubljana Stock Exchange](https://www.oam.si/) |
| Spain | [CNMV](https://www.cnmv.es/portal/home.aspx) |
| Sweden | [Finansinspektionen](https://finanscentralen.fi.se/search/search.aspx) |

**ESEF is the European counterpart to inline XBRL at the SEC.** The annual report is one XHTML file. Consolidated IFRS statements are tagged value by value, the notes only as text blocks. The tags are `ifrs-full` plus company extensions. The file comes as a ZIP with the company’s taxonomy ([ESMA](https://www.esma.europa.eu/issuer-disclosure/electronic-reporting)).

**ESAP will be the single EU entry point.** ESMA’s plan: collection from July 2026, public access from July 2027, the second phase from January 2028 ([ESMA](https://www.esma.europa.eu/esmas-activities/data/european-single-access-point-esap)). Until then, filings.xbrl.org plus the national stores are the way.

## Where sustainability data is published

There is no worldwide register for sustainability reports. The place depends on the country.

| Region | Where it is | Tagged? |
| --- | --- | --- |
| EU | In the management report of the annual report, for companies above 1,000 employees and €450 million turnover ([Directive 2026/470](https://www.corporatesolutions.euronext.com/blog/eu-omnibus-directive-csrd-csddd)) | Not yet; the tagging rules are not in force |
| USA | Company website; some climate risk text in 10-K items 1A and 7 | No |
| Japan | In the annual securities report on EDINET; required under the SSBJ standards from the year ending March 2027 for the largest companies ([FSA](https://www.fsa.go.jp/en/news/2026/20260409/02.pdf)) | Check per filing |
| Hong Kong | ESG report on HKEXnews, separate or inside the annual report | No |
| India | BRSR in the annual report on BSE and NSE | Check per filing |
| Australia | Sustainability report lodged with the annual report; large companies from financial years starting January 2025 | No |
| Brazil | CVM IPE files, category “Relatório de Sustentabilidade” | No |
| Elsewhere | Company website | No |

Green bond frameworks, second-party opinions, and allocation and impact reports are normally on the company’s website too.

## What this means for the rollout

Proposed order, matching the phases in the main part:

1. **USA complete:** 10-Q, 8-K, DEFA14A and N-PX for all projects. Use the nightly bulk files for large universes.
2. **EU:** measure the gaps in filings.xbrl.org per country. Add France through its API, and check Germany first among the national stores.
3. **Japan and Korea:** request the two free API keys now; both adapters depend on them.
4. **Brazil:** the weekly CSV already contains the download links, so this adapter is small.
5. **Registers without an API:** move the five working prototypes into the product; retest the blocked ones from the corporate environment.
6. **Website crawler:** sustainability and green bond documents everywhere, and Switzerland.

Every adapter stores the same six facts with a document: source, the register’s own ID, form or document type, fiscal period, publication date and link. The register’s ID prevents double downloads, and the publication date is `known_at`.

**Fetching a document is only half the work.** Each new source brings new document types, layouts and languages, so the extraction must be calibrated for them before a full run. The main part explains how, under “Calibrate per document type and content”.

## Not confirmed yet

- Coverage of filings.xbrl.org per country: the site was not reachable from our test environment today.
- Terms of use of each register. Only the SEDAR+ terms were read for this page.
- Registers marked “Not tested”: the website opens, but nobody has tried automated retrieval.
