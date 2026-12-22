# ARPv2 Developer Handbook

Dec 21, 2026

## What this is about

ARPv2 is our research platform: research at scale, every number traceable. It turns company disclosures into cited, comparable data and then into decisions, in two steps: find and extract, then analyse and decide. From January 2027 it runs company-wide in four project workspaces (Proxy USA, ESG data, Green Bonds, Themes) on one shared document foundation. This handbook sums up what has been decided, built and left open, so you can start without a briefing call.

**The four goals**

1. **Do proxy research in-house.** Voting recommendations precise enough that ISS research can be dropped. 2027 a shadow season for the USA only, from 2028 global. The voting platform (agendas, deadlines, vote execution) stays; only research and recommendations are replaced.
2. **ESG data.** Collect ESG data from issuer reports ourselves, close data gaps, and avoid and reduce data costs. Where nothing is reported, our own estimation models (sector intensity, peers) fill the gap, clearly flagged as estimates.
3. **Assess green bonds.** Allocation and impact (e.g. avoided t CO2e, MW) per bond and per portfolio, with reporting.
4. **Build thematic products.** Model any popular theme in Theme Lab, including slim index construction (weighting, capping, rebalancing, backtest with `known_at`).

**The principle: one platform, every number traceable.** Cited, not asserted: every value carries its evidence (document, page, passage, model, processing profile, reviewer), and every citation is checked. Agents propose, people ratify: a person checks what is uncertain, and an audit package (ZIP per value or run) makes every number traceable. We call this Glass-Box. We measure ourselves against the data we use today with four parity tests: accuracy on a checked sample, agreement with classified differences, coverage and timeliness, effect on the product.

**How ARP works** (the same principles as in the architecture presentation):

- **Structured data first.** XBRL and ESEF tags before any model call; a model reads only what no tag gives.
- **The LLM plans, code computes.** Models find and read; sums, ratios and checks are code.
- **Not found is an answer.** A value we cannot find stays empty and marked, never guessed.
- **Versioned and dated.** Every value has a recipe version and a `known_at` date.
- **Resumable at scale.** Every job can stop and pick up where it left off.

**Decision dates:** ISS research USA on 15 July 2027 (after the shadow season), ESG data providers on 15 November 2027, ISS global after the 2028 season.

**Wording rule for all documents, code and slides:** we write “corporate environment”, never the name or kind of our firm. No names of clients or group companies in code, data or text.

## Where we are today

ARPv2 runs stably today (as of 21 Dec 2026): a full check opened 396 page views without a crash, and 11 of 18 user journeys passed. The hardening sprint from the 20 Dec audit is running. The four project workspaces exist so far only as specs and prototypes, not yet in the product.

| Area | Built today | Still open |
| --- | --- | --- |
| Codebase | about 150,000 lines of Python (`backend/arp`), about 126,000 lines of TypeScript (`frontend/src`), 87 API routers, 889 test files; Alembic linear with one head (`0037_fk_indexes`) | The domain layer is mostly a facade over legacy packages; 61 accepted edges between domains (a ratchet that may only shrink) |
| Job engine | All background work is a row in `jobs` that `arp worker run` processes under a lease. Since `job-engine-completion` (slices 1–4, 20/21 Dec) this includes plans (`plan_run`), agent turns (`agent_turn`) and barrier derivations; the worker sweeps orphaned rows every 3 minutes, and a job that lost its lease writes nothing | Two daemon threads (observation fill in `stewardship/universe.py`, the heartbeat) are debt, not a pattern |
| Data in Postgres | `run-inputs-in-postgres` slices 1–5 (revisions 0031–0036): nine run inputs in `run_inputs`, stewardship policies, logs and Ask threads, ISO date checks | Reports, report templates, `.*_state` folders, loaded documents and the parse cache `content.db` (SQLite) are still files |
| UI | One shell (`workbench-shell` slices 1–4) for Argus, Theme Lab and Design Studio: the workspace’s screens on the left, a context panel on the right for the current screen only. Object structure with Home, Inbox, Companies, Portfolios, Notes | New design agreed, build running: flat Orb, line icons, G shortcuts (`linear-a-brand`) and hairlines instead of cards and shadows (`flat-panes`) |
| Agent layer | Ask ARP and AgentPanel, router with typed reads (also by name), code mode Python-only in the sandbox (Node + Pyodide), plans as JSON steps, skills, answer export as Word, Excel, PowerPoint, PDF | Voting answers (`ask-voting-answers`) and Desk retrieval quality run as separate specs |
| Argus rollout | – | 5 stream specs (236 acceptance rows, ready for approval), projects prototype, register adapter prototype (tested live); none of it in the product yet. Specs for the Engine and the projects layout are still missing |

**Known gaps the foundation has to close:** the parse cache is local SQLite only; chunks and vectors hang on the per-company `doc_id` instead of the content; StewardIQ reads DEF 14A with a random `doc_id`, bypassing the cache; no project object; Excel is flattened to text; XBRL facts are re-read on every run; 10-Q and 8-K are not fetched.

## The four project workspaces

Each initiative is its own project workspace in Argus that runs on incrementally year after year: Proxy USA, ESG data, Green Bonds and Themes. Projects start at different times and repeat, but often use the same documents. So a project owns only its subject matter; fetching, parsing and embedding are done once per document by a shared foundation, the Engine.

**What a project owns:** a universe (companies, bonds or a theme basket) and the document demand that follows from it; schemas with a recipe per field (tag first, section route, model tier, field group, cost cap); a schedule plus a “new document” trigger; owners, reviewers and review rules; outputs (feed, recommendations, reports), a parity comparison with today’s provider, and a budget.

**Deviating is allowed.** Every document type has a standard processing profile. A project may pick a named variant per document type, per field or for a single document (`ocr`, `vision_tables`, `long_sections`, another embedding); the narrowest level wins. Each variant is computed once per content and shared by everyone, and every value stores the profile of its evidence.

| Project | Idea | Universe and cadence | Required documents | Output | Spec |
| --- | --- | --- | --- | --- | --- |
| **Proxy USA** | Our own voting recommendation with a written rationale for every US agenda item, measured against ISS. Today the engine gives a direction only for director elections and auditor ratification; all other kinds are derived from the 46 positions of the house policy | US meetings of our portfolio holdings; DEF 14A about 40 days before the meeting; shadow season April to June 2027 | DEF 14A and DEFA14A, 8-K (item 5.07, prior-year result), N-PX, 10-K for pay versus performance, meeting agenda from the voting platform | Direction plus rationale per item, comparison with ISS per item and per kind; basis for the decision on 15 Jul 2027 | `proxy-research-us`, 55 rows, 4 slices |
| **ESG data** | ESG data per issuer from reported data (environmental, social and governance indicators, business-involvement flags); our own sector models close the gaps, flagged as “Estimate”; controversy flag from analysts’ notes; aggregation per portfolio | Liquid ACWI issuers (3,000 to 4,500); harvest March to June 2027; 3 fiscal years (FY 2024–2026) | 10-K, ESEF annual report, annual report without ESEF, sustainability report/ESRS, DEF 14A (board diversity), controversy sources. No CDP | ESG data per issuer and portfolio with evidence, feed with as-of date; fewer data gaps, lower data costs; provider decision 15 Nov 2027 | `esg-data-core`, 46 rows, 4 slices |
| **Green Bonds** | Create labelled bonds under their issuers, read use of proceeds and impact from the framework, SPO, allocation and impact report, and assess each bond against the four ICMA pillars | Labelled bonds in our portfolios; MVP from March 2027; all reports since issuance. Master data and label come from our portfolio data, the prospectus only for gaps | Green bond framework, SPO, allocation report, impact report | Impact (t CO2e, MW) per bond and pro rata per portfolio, `GET /api/bonds/impact` with CSV, a section on the company page. v2 has no bond entity yet | `green-bonds`, 49 rows, 4 slices |
| **Themes** | A Theme Lab theme (graph and exposure verdicts per company) becomes an investable basket: screens, selection, weighting, capping, quarterly rebalancing, backtest without look-ahead, generated methodology page, CSV export for the PM or an index provider | Theme universe from Theme Lab; annual and quarterly reports on a rolling basis; up to 10 years for the backtest | 10-K, 10-Q, ESEF, annual report without ESEF; also sustainability report and investor presentation. No earnings call transcripts | Product engine with preview, backtest with `known_at`, “Products” tab, methodology and export. The old v1 Index Builder is not ported | `theme-products`, 34 rows, 4 slices |

Underneath sits stream **0 Foundation** (`wave1-foundation`, 52 rows): a GPU model tier through a vLLM client (verifier from another model family), preset `fundamentals_core` from XBRL/ESEF tags, a point-in-time feed with `known_at` and ISIN/LEI/CIK per fact, 10-Q and 8-K from EDGAR. Proxy, ESG and Themes depend on it.

**How it looks in Argus** (see the projects prototype): the left panel has three groups. **Extract** at the top for one-off questions without a project (four steps Companies, Documents, What to extract, Settings; plus Runs, Review, Research Desk). Below it **Projects**, one entry per project and “+ New project”. At the bottom the **Engine** (Documents, Models, Feed, Run history, Inspector, Glasbox). Page 2 of every project is its work object: Proxy → Meetings, ESG → Companies × Indicators, Green Bonds → Bonds, Themes → Themes with the tabs Companies and Basket. A run from Extract can become a project with “Make it a project”. Company Ledger and Ratings stay outside Argus; the Schema Workbench stays central.

## Target architecture

The target has two levels: at the top the project workspaces, which own only their subject matter; below them an Engine that fetches, parses, embeds and tags every document exactly once. Everything runs in one modular monolith with Postgres as the only store and one worker process for all background work.

![All projects read from one shared Engine: sources, Engine F1 to F5, extraction and checks, calibration, checked values, projects](handbook/target-architecture.png)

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

At about 2.4 million pages a year for 4,500 issuers, parsing plus embedding drops from roughly 2,600 CPU hours per set of projects (computed several times over) to under 100 hours once (estimate from measurements: PyMuPDF 51–128 ms per page, Docling about 2 s per page on 4 cores, MiniLM 190 ms per chunk on CPU). Once on the GPU, model calls are the largest cost; tags first, section routes, field groups, batch and incremental runs keep them down.

### Engine build plan

| Slice | Content | Replaces | Depends on |
| --- | --- | --- | --- |
| S1 Parse store | `parsed_content` in Postgres, standard profile per document type plus variants | SQLite cache, re-parsing for a different parser | – |
| S2 Content-addressed index | chunks per `content_key`, embeddings per (text hash, model), GPU embedder, query vector cache | chunks and vectors per `doc_id` | S1 |
| S3 Document demand | demand queue, dedup by source key, `document.new` as a job | `fetch_all` per run | S1 |
| S4 Project object | table `projects` (universe, demand, schemas, recipe per field, schedule, owners, review rules, outputs, budget), projects in the Argus left panel | scattered `scheduled_runs` and schema settings | S3 |
| S5 Incremental runs | new documents × fields with a changed `input_hash`, indexed run history | full scan in `RunHistory.load`, cap of 20 runs a day | S2, S4 |
| S6 Recipe optimisation | section tags, field groups, batch by default, cost per field, calibration proposals (propose only) | one call per field with the whole document | S5 |
| S7 All readers on the foundation | StewardIQ `vote_facts`, Desk upload, rfp, research\_desk, news\_mining on the shared index | random `doc_id`, a second 3,500-character chunk path | S2 |

S2 and S3 run in parallel after S1, S7 right after S2. The spec for S1–S7 (“Engine”) and the one for the projects layout are still to be written; they build on `run-inputs-in-postgres`.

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

The place for dry runs by hand. The analyst picks a document type, a few companies or documents, a schema version and settings, and starts a dry run. A dry run publishes nothing and does not go to review. It shows value, evidence, verifier verdict, cost and time per field, and puts two settings side by side. A good result is saved as a recipe proposal, or a value is marked as a reference case. The agent’s proposals open here so a person can check them. Proposed UI: its own Engine screen “Calibration” in Argus and a dry-run button in the Settings step of every project.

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

The projects need 18 document types; today v2 fetches 5 fully, 5 partly and 8 not at all. Four types serve three or more projects and go into the foundation first: US annual report, ESEF annual report, annual report without ESEF and sustainability report. The full matrix is in the document catalogue (in German).

| Document type | Source | Format | In v2 today | Needed by |
| --- | --- | --- | --- | --- |
| US annual report (10-K, 20-F, 40-F) | SEC EDGAR, free | HTML with iXBRL | yes | Foundation, Proxy, ESG, Themes |
| Quarterly report 10-Q | SEC EDGAR | HTML with iXBRL | no (foundation spec slice 4) | Foundation, Themes |
| 8-K (mainly item 5.07) | SEC EDGAR | HTML | no (foundation spec slice 4) | Proxy, ESG |
| DEF 14A, DEFA14A | SEC EDGAR | HTML, pay versus performance tagged | DEF 14A yes, DEFA14A no | Proxy, ESG |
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
- Design: Marine (dark) and Schneeweiß (light) for the whole app; no cards or frames, 1 px lines; boxes only for a decision (amber), a running agent (blue) and chat; progress as a dot stepper. Left panel = the workspace’s screens, right panel = only the content of the current screen. Details in `DESIGN.md` and the specs `linear-a-brand` and `flat-panes`.
- The code wiki (`openwiki/`) is generated, never edited by hand; it dates from 13 Dec and is partly outdated, so when in doubt the code wins.

## Next steps and split

Next come the two missing specs (Engine S1–S7 and projects layout); then you build the Engine and the projects in parallel while the streams start on the foundation. The plan is a proposal of 20 Dec and moves with the approvals.

![Proposed timeline 2027: hardening, Engine, streams, projects layout, pilot, ESG harvest, US shadow season and the decision dates](handbook/timeline-2027.png)

Until mid-February we harden and build the Engine. After that the pilot in the corporate environment starts, and the ISS decision for the USA follows the shadow season.

### Proposed split

Two areas with one owner each, so there is exactly one owner of the Engine and exactly one Alembic head. You write or check the specs, review, and decide when something is blocked; the building itself can be delegated.

|  | Developer 1: Engine and documents | Developer 2: projects and streams |
| --- | --- | --- |
| First | Write the Engine spec (S1–S3, S7) based on `run-inputs-in-postgres`; bring the register adapters into the product | Write the projects layout spec (project object S4, left panel Extract / Projects / Engine, page 2 per project) |
| January | S1 parse store, then S2 index and S3 document demand; foundation spec slice 4 (10-Q, 8-K) and slice 1 (GPU tier) | S4 project object and screens, S5 incremental runs; Proxy USA slices 1–2 (engine for all proposal kinds, DEF 14A facts) |
| February to March | Crawler and upload, EDINET, OpenDART; S7 (StewardIQ and Desk on the shared index) | Proxy USA slices 3–4 (rationale, ISS comparison) before the season; Green Bonds slice 1 (bond tables) for the March MVP |
| Ongoing | Performance and cost per field (S6), GPU operations in the corporate environment, then the `calibration-workbench` spec | ESG data and thematic products (both wait for `known_at` from foundation slice 3), pilot users per stream |

Bottlenecks: analysts for review and parity checks, and compute for tests and model calls. Business contacts per stream are still to be named.

### Open decisions

- [ ] Approval of the five stream specs
- [ ] Write the Engine and projects layout specs now
- [ ] Embedding model on the GPU: bge-m3 (multilingual, re-embed everything once; recommended) or keep MiniLM
- [ ] Name of the shared group in the left panel: “Engine” recommended
- [ ] Market data (prices, free float, market value) from an existing contract?
- [ ] Crawler access from the corporate environment directly or through a proxy
- [ ] Licensed news source for controversies
- [ ] Field list per project with definition and unit

Already decided, do not reopen: all five streams in parallel from January 2027; projects as sub-workspaces inside Argus; shadow season 2027 USA only; the voting platform stays; our own ESG estimation models; slim index construction in Theme Lab; GPU available; 3 fiscal years of history; no CDP, no earnings calls; bond master data from portfolio data; fetch registers without an API automatically; deviating from the standard profile allowed; Glasbox belongs in the Engine; calibration as its own spec after the Engine spec.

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

**In the code:** `docs/CODE_STYLE.md` (ten style rules), `DESIGN.md` and the specs folder (all specs, the newest from 20 and 21 Dec). The five stream specs, the projects prototype and the register adapters are not yet in the product.
