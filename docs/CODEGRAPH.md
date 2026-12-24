# ARP code graph

This file shows how the code is built and how its parts are connected. Everything in the tables and diagrams is read from the code itself; only the short descriptions are written by hand. Each diagram is followed by a table with the same content, so the file also works in a viewer that does not draw diagrams.

**Contents:** [1. The system in one picture](#1-the-system-in-one-picture) · [2. The layers](#2-the-layers) · [3. The five domains](#3-the-five-domains) · [4. Packages](#4-packages) · [5. How domains talk to each other](#5-how-domains-talk-to-each-other) · [6. Main flows](#6-main-flows) · [7. Screens and the routes they call](#7-screens-and-the-routes-they-call) · [8. API routers](#8-api-routers) · [9. Background jobs](#9-background-jobs) · [10. Tables](#10-tables) · [11. Modules everything depends on](#11-modules-everything-depends-on) · [12. Where to start for a typical change](#12-where-to-start-for-a-typical-change) · [13. How to read and renew this file](#13-how-to-read-and-renew-this-file)

## 1. The system in one picture

ARP is one backend codebase with three entrances (web API, worker, command line), one browser app and one Postgres database.

```mermaid
flowchart LR
  UI["Browser app<br/>frontend/src"] -->|HTTP| API["Web API<br/>arp/api"]
  CLI["Command line<br/>arp/cli"] --> D
  API --> D["Five domains<br/>and shared packages"]
  API -->|writes a job row| DB[(Postgres)]
  W["Worker<br/>arp/worker"] -->|claims jobs| DB
  W --> D
  D --> DB
  D --> EXT["Model gateway, filings,<br/>company websites"]
```

| Part | Where | Size |
| --- | --- | --- |
| Backend | `backend/arp` | 194,859 lines, 1,244 modules, 83 packages |
| Browser app | `frontend/src` | 77,102 lines, 836 files |
| API | `backend/arp/api/routers` | 986 routes in 113 modules |
| Background jobs | `backend/arp/runtime/job_kinds.py` | 32 kinds of job |
| Database | `backend/arp/db`, `backend/migrations` | 147 tables |

## 2. The layers

An import may only point downwards. The architecture guard `arch_guard.py --strict` checks this in a few seconds and also finds import cycles.

```mermaid
flowchart TB
  entry["Entrances<br/>33,029 lines"]
  runtime["Runtime (wire())<br/>1,185 lines"]
  domains["Domains<br/>100,431 lines"]
  shared["Shared packages<br/>54,323 lines"]
  platform["Platform<br/>3,703 lines"]
  core["Core<br/>2,183 lines"]
  entry --> runtime --> domains --> shared --> platform --> core
```

| Layer | Packages | Lines | May import |
| --- | --- | --- | --- |
| Entrances | `__main__`, `api`, `cli`, `worker` | 33,029 | everything (the worker not the API) |
| Runtime (`wire()`) | `runtime` | 1,185 | everything except the entrances |
| Domains | `agents`, `argus`, `argus_bench`, `catalog`, `checks`, `company_graph`, `domains.argus`, `domains.data_hub`, `domains.rd_lab`, `domains.stewardiq`, `domains.transition`, `emerging_themes` and 30 more | 100,431 | own code, shared, platform, core; another domain only through its `public.py` |
| Shared packages | `agent`, `agent_board`, `ask`, `compliance`, `compute`, `compute_client`, `config`, `db`, `discovery`, `domains`, `grounding`, `ingestion` and 13 more | 54,323 | shared, platform, core |
| Platform | `platform`, `platform.agent`, `platform.cost_tracker`, `platform.hooks`, `platform.interval_scheduler`, `platform.llm`, `platform.semantic`, `platform.storage`, `platform.telemetry`, `platform.trace` | 3,703 | platform, core |
| Core | `core` | 2,183 | only core |

## 3. The five domains

Each domain has a new home in `arp/domains/<name>/` and older packages next to it. Both belong to the domain; new code goes into the new home.

```mermaid
flowchart LR
  argus["Argus View<br/>24,137 lines"]
  rd_lab["Theme Lab<br/>23,523 lines"]
  stewardiq["StewardIQ<br/>31,745 lines"]
  transition["Design Studio<br/>7,142 lines"]
  data_hub["Data Hub<br/>13,884 lines"]
  argus -->|4| data_hub
  argus -->|3| rd_lab
  argus -->|1| stewardiq
  argus -->|5| transition
  data_hub -->|1| argus
  data_hub -->|3| stewardiq
  rd_lab -->|7| argus
  rd_lab -->|1| data_hub
  stewardiq -->|2| argus
  stewardiq -->|12| data_hub
  transition -->|9| argus
  transition -->|1| data_hub
```

The number on an arrow is how many modules of the first domain import something from the second.

| Domain | Screen area | New home | Older packages | Imports from | Imported by |
| --- | --- | --- | --- | --- | --- |
| `argus` | Argus View | `arp/domains/argus` (3,790 lines) | `argus`, `argus_bench`, `checks`, `extraction`, `golden_set`, `orchestration`, `planning`, `presets`, `review`, `run_review`, `scale`, `universe_workbench`, `walkthrough`, `xbrl_pipeline` | transition 5, data_hub 4, rd_lab 3, stewardiq 1 | transition 9, rd_lab 7, stewardiq 2, data_hub 1 |
| `rd_lab` | Theme Lab | `arp/domains/rd_lab` (7,520 lines) | `agents`, `company_graph`, `emerging_themes`, `research`, `research_desk`, `risk_view`, `text_clustering`, `themes`, `universe_narrow` | argus 7, data_hub 1 | argus 3 |
| `stewardiq` | StewardIQ | `arp/domains/stewardiq` (22,379 lines) | `refine`, `rfp`, `stewardship` | data_hub 12, argus 2 | data_hub 3, argus 1 |
| `transition` | Design Studio | `arp/domains/transition` (3,154 lines) | `transition_alignment`, `transition_barrier`, `transition_data`, `transition_plan` | argus 9, data_hub 1 | argus 5 |
| `data_hub` | Data Hub | `arp/domains/data_hub` (7,512 lines) | `catalog`, `holdings`, `portfolio`, `provider_benchmark`, `publish`, `showcase`, `smart_search` | stewardiq 3, argus 1 | stewardiq 12, argus 4, transition 1, rd_lab 1 |

## 4. Packages

"Uses" and "Used by" count packages. The names are the ones with the most importing modules.

### Argus View

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.domains.argus` | Argus projects, company gaps, public interface of the extraction domain | 3,790 | `db`, `schemas`, `argus`, `config` (of 16) | `api`, `domains.transition`, `research`, `domains.stewardiq` (of 8) |
| `arp.extraction` | The extraction pipeline: find evidence, extract, verify, check, route to review | 6,812 | `schemas`, `platform.llm`, `config`, `job_runtime` (of 21) | `api`, `argus`, `golden_set`, `research` (of 14) |
| `arp.argus` | Argus flows, settings profiles, the document step and the ledger grid | 2,353 | `schemas`, `db`, `core`, `extraction` (of 18) | `api`, `domains.argus`, `argus_bench`, `run_review` (of 7) |
| `arp.orchestration` | Plans (steps as JSON), resuming runs, publishing schedule | 2,010 | `db`, `core`, `config`, `job_runtime` (of 21) | `api`, `cli`, `runtime`, `agent` (of 5) |
| `arp.checks` | Code checks on extracted values: range, sums, wording, climate arithmetic | 1,998 | `schemas`, `core`, `db`, `job_runtime` (of 6) | `extraction`, `review`, `api`, `transition_barrier` (of 8) |
| `arp.golden_set` | Fixed test cases with a real model | 1,500 | `schemas`, `platform.llm`, `extraction`, `config` (of 19) | `cli`, `argus_bench` |
| `arp.review` | Review decisions, their context and reviewer quality | 1,444 | `core`, `db`, `schemas`, `config` (of 17) | `api`, `cli`, `domains.argus`, `argus` (of 8) |
| `arp.presets` | Built-in extraction schemas | 1,298 | `schemas`, `db`, `ingestion`, `transition_plan` | `domains.argus`, `transition_alignment`, `api`, `cli` (of 10) |
| `arp.xbrl_pipeline` | Tagged financial facts from XBRL filings | 882 | `storage`, `ingestion`, `schemas`, `config` (of 9) | `orchestration`, `cli` |
| `arp.run_review` | Suggestions after a finished run | 681 | `db`, `schemas`, `argus`, `config` (of 10) | `api`, `runtime` |
| `arp.argus_bench` | Measures one settings profile on a cases file | 474 | `argus`, `config`, `golden_set`, `db` (of 14) | `api`, `cli`, `runtime` |
| `arp.universe_workbench` | What is already stored per company | 293 | `schemas`, `storage`, `db` | `api`, `argus`, `cli`, `xbrl_pipeline` |
| `arp.planning` | Which field is read from which document and period | 250 | `schemas`, `db`, `normalise`, `storage` | `domains.argus`, `extraction`, `golden_set`, `review` |
| `arp.walkthrough` | Step-by-step trace of one extracted value | 197 | `core`, `extraction`, `ingestion`, `job_runtime` (of 7) | `api`, `domains.argus` |
| `arp.scale` | Load tests and cost per 1,000 issuers | 155 | `schemas`, `config`, `db`, `extraction` (of 7) | `cli` |

### Theme Lab

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.domains.rd_lab` | Theme graph, theme builder, drivers, theme tracking, value chain | 7,520 | `db`, `schemas`, `storage`, `research` (of 16) | `api`, `cli`, `runtime` |
| `arp.research` | Theme research: taxonomy, exposure verdicts, value chain, trends | 10,068 | `schemas`, `platform.llm`, `config`, `core` (of 23) | `api`, `cli`, `domains.rd_lab`, `agents` (of 8) |
| `arp.emerging_themes` | Theme Radar: collects news and papers, clusters them, scores new themes | 2,707 | `schemas`, `platform.llm`, `storage`, `db` (of 16) | `domains.rd_lab`, `api`, `cli`, `runtime` (of 6) |
| `arp.research_desk` | Chat over stored reports, every sentence checked | 1,298 | `config`, `schemas`, `db`, `ingestion` (of 11) | `api`, `runtime`, `cli`, `worker` |
| `arp.themes` | Theme dossiers and theme research notes | 695 | `core`, `schemas`, `storage`, `db` (of 11) | `api`, `domains.rd_lab`, `runtime` |
| `arp.risk_view` | Risk section of annual reports as a structured view | 515 | `db`, `grounding`, `ingestion`, `models` (of 6) | `cli`, `research` |
| `arp.agents` | Two scheduled checks for themes: outdated verdicts and taxonomy research | 365 | `config`, `db`, `job_runtime`, `platform.interval_scheduler` (of 10) | `api`, `runtime` |
| `arp.company_graph` | Supplier and customer relations between companies | 159 | `db` | `cli`, `domains.rd_lab`, `research` |
| `arp.text_clustering` | Groups similar texts | 156 | `retrieval`, `schemas` | `emerging_themes`, `research` |
| `arp.universe_narrow` | Narrows a company list to a theme's sectors | 40 | `core`, `schemas` | `cli` |

### StewardIQ

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.domains.stewardiq` | Engagement desk, case studies, voting analysis and dashboards, stewardship reports | 22,379 | `db`, `schemas`, `stewardship`, `core` (of 18) | `api`, `cli`, `runtime`, `worker` |
| `arp.stewardship` | Voting rules, guidelines, worklist, engagement intake, outreach | 6,175 | `db`, `schemas`, `storage`, `core` (of 6) | `domains.stewardiq`, `api`, `cli`, `portfolio` (of 6) |
| `arp.rfp` | RFP questionnaires: detect questions, fill from approved answers | 2,003 | `platform.llm`, `schemas`, `core`, `db` (of 12) | `domains.stewardiq`, `api`, `refine`, `cli` (of 5) |
| `arp.refine` | Chat that edits a presentation or report | 1,188 | `schemas`, `db`, `reporting`, `storage` (of 7) | `api`, `runtime`, `golden_set` |

### Design Studio

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.domains.transition` | Ratings, research and reference library for transition assessments (reference domain for code style) | 3,154 | `db`, `config`, `schemas`, `transition_barrier` (of 16) | `api`, `cli`, `runtime` |
| `arp.transition_barrier` | Barrier assessment: facts, criteria, rules engine | 2,069 | `schemas`, `transition_data`, `config`, `db` (of 14) | `api`, `domains.transition`, `cli`, `review` (of 5) |
| `arp.transition_data` | Rule books and sector benchmarks | 1,116 | `config`, `core`, `presets`, `schemas` | `transition_barrier`, `transition_alignment`, `domains.transition`, `cli` (of 7) |
| `arp.transition_alignment` | Checks a transition plan against benchmarks | 778 | `schemas`, `transition_data`, `presets` | `api` |
| `arp.transition_plan` | Indicators of a transition plan | 25 | `schemas` | `api`, `domains.transition`, `cli`, `presets` |

### Data Hub

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.domains.data_hub` | Data states and releases, document library, company and security master, portfolio facts | 7,512 | `db`, `core`, `schemas`, `storage` (of 17) | `api`, `domains.stewardiq`, `cli`, `runtime` (of 6) |
| `arp.portfolio` | Portfolios, climate figures, news and provider feeds, monitoring | 3,129 | `schemas`, `storage`, `db`, `config` (of 12) | `domains.data_hub`, `api`, `cli`, `showcase` (of 8) |
| `arp.publish` | Published facts, releases and events | 1,015 | `schemas`, `core`, `db`, `job_runtime` (of 6) | `api`, `cli`, `orchestration`, `domains.data_hub` (of 5) |
| `arp.provider_benchmark` | Compares a data provider's values with extracted ones | 762 | `db`, `core`, `schemas` | `api` |
| `arp.holdings` | Holdings intake, validation and the security master | 713 | `schemas`, `core`, `db`, `storage` (of 5) | `domains.data_hub`, `api`, `portfolio`, `discovery` (of 6) |
| `arp.showcase` | Loads sample portfolios | 558 | `portfolio`, `config`, `db`, `schemas` (of 5) | `cli` |
| `arp.smart_search` | Turns a question into a filter over Data Hub lists | 107 | `catalog`, `platform.llm`, `portfolio` | `api`, `ask` |
| `arp.catalog` | Catalogue of stored outputs and who uses them | 88 | `db`, `storage` | `api`, `domains.data_hub`, `smart_search` |

### Shared packages

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.db` | ORM tables, sessions, migrations, company master, run store | 11,081 | `core`, `schemas`, `config`, `normalise` (of 7) | `api`, `domains.stewardiq`, `domains.data_hub`, `domains.rd_lab` (of 51) |
| `arp.reporting` | Presentations and reports: storyline, charts, Word, PowerPoint and PDF writers | 9,118 | `schemas`, `storage`, `platform.llm`, `core` (of 7) | `api`, `domains.stewardiq`, `refine`, `agent_board` (of 9) |
| `arp.schemas` | Shared Pydantic models | 7,860 | `core` | `api`, `research`, `domains.stewardiq`, `extraction` (of 56) |
| `arp.ingestion` | Fetches and parses documents (SEC filings, ESEF, PDF, local files) | 4,434 | `schemas`, `core`, `storage`, `config` (of 12) | `research`, `api`, `extraction`, `domains.stewardiq` (of 27) |
| `arp.agent` | Code-mode turns of the agent: sandbox, routing of a question, export of an answer to Word, Excel, PowerPoint, PDF | 3,633 | `core`, `config`, `db`, `platform.llm` (of 19) | `api`, `runtime`, `cli` |
| `arp.storage` | Stores for portfolios, engagements, documents and reports | 3,509 | `schemas`, `db`, `core`, `config` | `api`, `domains.rd_lab`, `domains.data_hub`, `portfolio` (of 35) |
| `arp.retrieval` | Document index, keyword and vector search, reranking | 3,205 | `schemas`, `config`, `db`, `core` (of 12) | `research`, `api`, `extraction`, `cli` (of 21) |
| `arp.discovery` | Finds a company's website and its reports, starts refresh runs on new filings | 2,460 | `schemas`, `core`, `config`, `db` (of 17) | `research`, `api`, `cli`, `orchestration` (of 11) |
| `arp.job_runtime` | Job table, leases, batch runner, run progress | 2,352 | `db`, `schemas`, `platform.llm`, `platform.cost_tracker` (of 8) | `api`, `extraction`, `research`, `cli` (of 32) |
| `arp.llm` | Model clients and the factory that picks one | 1,200 | `platform.llm`, `config`, `core`, `job_runtime` (of 5) | `cli`, `api`, `agent`, `extraction` (of 16) |
| `arp.agent_board` | Board of typed blocks (chart, table, text) that belongs to an agent thread | 1,089 | `platform.llm`, `reporting`, `db` | `agent`, `api`, `cli` |
| `arp.normalise` | Units, scales, periods and values in one form | 967 | `schemas` | `extraction`, `golden_set`, `checks`, `db` (of 10) |
| `arp.config` | All settings, read from `backend/.env` | 857 | `core` | `api`, `cli`, `extraction`, `research` (of 40) |
| `arp.models` | Local and remote embedding, reranking and classification models | 369 | `core`, `config`, `compute_client` | `retrieval`, `compute`, `ingestion`, `preflight` (of 6) |
| `arp.compliance` | Checks the wording of texts that leave the firm | 339 |  | `agent`, `api`, `domains.stewardiq`, `reporting` (of 5) |
| `arp.grounding` | Checks that a quoted passage really stands in the document | 335 | `core`, `schemas` | `research`, `domains.stewardiq`, `extraction`, `golden_set` (of 15) |
| `arp.compute_client` | Client of that GPU service | 328 | `config`, `core`, `schemas` | `retrieval`, `cli`, `compute`, `ingestion` (of 6) |
| `arp.compute` | Optional GPU service for parsing, reranking and embedding | 269 | `compute_client`, `core`, `ingestion`, `models` (of 6) |  |
| `arp.ask` | Sends a plain-language question to one read-only tool | 224 | `core`, `db`, `portfolio`, `review` (of 6) | `api`, `domains.transition`, `runtime` |
| `arp.retention` | Deletes files after their retention period | 179 | `db` | `cli` |
| `arp.standins` | Answers model and web calls from files in tests | 176 | `config`, `core`, `platform.llm` | `agent`, `discovery`, `domains.transition`, `llm` (of 5) |
| `arp.universe` | Reads and checks company lists | 143 | `core`, `db`, `schemas` | `cli`, `api`, `research`, `discovery` (of 11) |
| `arp.preflight` | Readiness checks of an installation | 111 | `compute_client`, `config`, `db`, `llm` (of 5) | `cli` |
| `arp.net_safety` | Guards every fetch of a foreign URL | 76 | `core` | `discovery`, `transition_barrier`, `domains.data_hub`, `emerging_themes` (of 7) |
| `arp.domains` | The list of the five domains | 9 |  | `runtime` |

### Platform

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.platform.semantic` | Typed reads for the agent: ontology, metrics, ports | 2,806 | `core` | `api`, `domains.data_hub`, `domains.rd_lab`, `agent` (of 8) |
| `arp.platform.interval_scheduler` | Base class of all schedulers | 217 |  | `agents`, `discovery`, `emerging_themes`, `orchestration` (of 6) |
| `arp.platform.hooks` | Slots through which domains call each other without importing | 152 |  | `emerging_themes`, `rfp`, `api`, `argus` (of 11) |
| `arp.platform.trace` | Write side of the run trace | 118 |  | `db`, `job_runtime`, `run_review`, `runtime` |
| `arp.platform.llm` | Model client interface and gateway token | 107 |  | `research`, `extraction`, `api`, `reporting` (of 29) |
| `arp.platform.cost_tracker` | Counts the cost of model calls | 86 | `platform.llm` | `research`, `agent`, `extraction`, `job_runtime` (of 8) |
| `arp.platform.storage` | Stores the original bytes of documents | 86 | `core` | `ingestion`, `api`, `cli`, `golden_set` (of 12) |
| `arp.platform.telemetry` | Tracing spans | 85 |  | `agent`, `api` |
| `arp.platform.agent` | Catalogue of functions an agent may call | 46 | `core` | `agent`, `runtime`, `api`, `orchestration` |
| `arp.platform` | Technical base below the domains | 0 |  | `agent`, `rfp`, `api` |

### Core

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.core` | Pure helpers with no other import: errors, roles, safe paths, industry codes, rule formulas | 2,183 |  | `api`, `domains.data_hub`, `domains.stewardiq`, `research` (of 51) |

### Runtime (wire())

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.runtime` | Connects everything at start: `wire()`, job handlers, schedulers | 1,185 | `db`, `config`, `domains.data_hub`, `orchestration` (of 41) | `api`, `cli`, `worker` |

### Entrances

| Package | What it does | Lines | Uses most | Used most by |
| --- | --- | --- | --- | --- |
| `arp.api` | The HTTP layer: FastAPI app, routers, sign-in and roles, the Inbox | 25,688 | `config`, `db`, `schemas`, `storage` (of 57) | `cli` |
| `arp.cli` | The `arp` command line | 6,854 | `config`, `db`, `llm`, `schemas` (of 51) | `__main__` |
| `arp.worker` | The background process: jobs, schedulers, leader lock | 482 | `config`, `db`, `argus`, `domains.stewardiq` (of 11) | `cli` |
| `arp.__main__` | Lets you start the command line with `python -m arp` | 5 | `cli` |  |

## 5. How domains talk to each other

There are two ways. A domain may import `arp.domains.<other>.public`. Or it uses a hook: a slot in `arp/platform/hooks.py` that `wire()` in `arp/runtime/container.py` fills at start, so neither side imports the other.

### Public interfaces

| Interface | Names | Examples | Imported by (modules) |
| --- | --- | --- | --- |
| `arp.domains.argus.public` | 28 | `FlowStore`, `PRESETS`, `ProjectError`, `ProjectResults`, `ProjectSource`, `SchemaRegistry`, `ThemeRating`, `XbrlFactSource` and 20 more | entry 4, transition 3, rd_lab 3, argus 2, stewardiq 2, data_hub 1, runtime 1 |
| `arp.domains.rd_lab.public` | 162 | `Bom`, `BomLine`, `CATALOG_DRAFT_METHODS`, `CATALOG_STATUSES`, `CascadeCompany`, `CascadeStep`, `CatalogError`, `CatalogRow` and 154 more | entry 19, rd_lab 1, runtime 1 |
| `arp.domains.stewardiq.public` | 39 | `AlreadyRatified`, `ApprovalRefused`, `CaseStudies`, `HouseBuild`, `HouseUniverseSetting`, `NoteLog`, `PostgresEngagementStore`, `PostgresStewardshipSource` and 30 more | entry 12, stewardiq 1, runtime 1 |
| `arp.domains.transition.public` | 51 | `BARRIER_RUN_TYPE`, `CompanyInputs`, `RULEBOOK_SCHEMA_ID`, `Ratings`, `RunTransitionSource`, `Theme`, `TransitionResearchDraft`, `WorkbenchError` and 43 more | entry 9, transition 1, runtime 1 |
| `arp.domains.data_hub.public` | 55 | `ClimateFactors`, `CodeView`, `DataHubOperationsSource`, `DuplicateCode`, `HeldCompany`, `HeldOn`, `IdentifierMapStore`, `IssuerSectorStore` and 47 more | entry 14, stewardiq 12, runtime 4, data_hub 1, transition 1 |

### Hooks

| Slot, filled in `wire()` | Read by |
| --- | --- |
| `register_exposure_sync` | `arp.job_runtime.job_manager` |
| `register_extraction_runner` | `arp.argus.scheduled_start`, `arp.discovery.refresh` |
| `register_portfolio_emissions_provider` | `arp.portfolio.monitoring.evaluator` |
| `register_preset_provider` | `arp.api.routers.extraction` |
| `register_query_terms_provider` | `arp.emerging_themes.scheduler` |
| `register_rfp_case_studies` | `arp.rfp.case_studies` |
| `register_rfp_figures` | `arp.rfp.figures` |
| `register_theme_tracker` | `arp.emerging_themes.pipeline` |

### Old direct imports

51 direct imports between domains are older than the rule. The list may only get shorter; a new one fails the check.

| From | To | Imports |
| --- | --- | --- |
| argus | transition | 9 |
| data_hub | stewardiq | 9 |
| transition | argus | 8 |
| argus | data_hub | 7 |
| shared | data_hub | 4 |
| argus | rd_lab | 4 |
| rd_lab | argus | 4 |
| shared | argus | 3 |
| rd_lab | data_hub | 2 |
| argus | stewardiq | 1 |

## 6. Main flows

Each flow goes from the screen through the API and the code to the tables. The tables are found by following the calls in the code; where a call depends on data, a table may be listed that a single request does not touch.

### Extract values from reports

The request only stores a run and a job. The worker reads the documents, extracts and checks each value, and sends uncertain ones to review.

```mermaid
flowchart LR
  s0["Screen<br/>ArgusFlow.tsx"]
  s1["POST /api/argus/flows/{flow_id}/start<br/>argus.start_flow"]
  s0 --> s1
  t0[("runs<br/>run_companies<br/>jobs")]
  s1 --> t0
  j_run["Worker: job run<br/>_resume_extraction"]
  t0 -.->|job row| j_run
  tj_run[("field_observations<br/>value_citations<br/>company_facts<br/>review_items")]
  j_run --> tj_run
```

| Step | Where |
| --- | --- |
| Screen | `pages/ArgusFlow.tsx` (`api.startArgusFlow`) |
| Route | `POST /api/argus/flows/{flow_id}/start`, `backend/arp/api/routers/argus.py`: `start_flow` |
| Writes | `app_documents`, `app_log_rows`, `companies`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `field_definitions`, `fields`, `jobs`, `projects`, `run_companies`, `run_errors`, `run_inputs`, `runs` |
| Reads | `documents`, `review_cosigns`, `review_decisions`, `review_items`, `run_log`, `run_results` |
| Job | `run`, `backend/arp/orchestration/resume.py`: `_resume_extraction` |
| The job writes | `app_log_rows`, `chunk_embeddings`, `companies`, `company_facts`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks`, `document_index_state`, `document_sections`, `documents`, `field_definitions`, `field_observations`, `fields`, `jobs`, `review_item_observations`, `review_items`, `run_errors` and 7 more |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.extraction` | `arp/extraction/pipeline.py: execute_extraction_run` | 323 |
| `arp.checks` | `arp/checks/prior_period.py: open_restatement_candidates` | 100 |
| `arp.job_runtime` | `arp/job_runtime/run_trace.py: recording` | 155 |
| `arp.platform.storage` | `arp/platform/storage/indexing_config.py: IndexingConfig.from_settings` | 12 |
| `arp.retrieval` | `arp/retrieval/content_store_factory.py: content_store_for` | 160 |
| `arp.ingestion` | `arp/ingestion/registry.py: DocumentSourceRegistry.fetch_all` | 191 |
| `arp.llm` | `arp/llm/factory.py: build_llm_client` | 63 |
| `arp.planning` | `arp/planning/doc_routing.py: route_documents` | 23 |
| `arp.platform.cost_tracker` | `arp/platform/cost_tracker.py: combine_usage` | 9 |
| `arp.platform.llm` | `arp/platform/llm/base.py: LLMClient.complete_structured` | 7 |
| `arp.platform.trace` | `arp/platform/trace.py: get_trace_recorder` | 17 |
| `arp.storage` | `arp/storage/identifier_map.py: IdentifierMapStore.add` | 64 |

### Decide a value in review

A person accepts, corrects or rejects one value. The decision and the company fact are written in one transaction.

```mermaid
flowchart LR
  s0["Screen<br/>ArgusReview.tsx"]
  s1["Calls the API<br/>useItemDecision.ts"]
  s2["POST /api/review/runs/{run_id}/items/{item_key}/decision<br/>review.post_item_decision"]
  s0 --> s1 --> s2
  t0[("review_decisions<br/>review_items<br/>company_facts")]
  s2 --> t0
```

| Step | Where |
| --- | --- |
| Screen | `pages/ArgusReview.tsx` → `lib/useItemDecision.ts` (`api.decideItem`) |
| Route | `POST /api/review/runs/{run_id}/items/{item_key}/decision`, `backend/arp/api/routers/review.py`: `post_item_decision` |
| Writes | `company_facts`, `review_decisions`, `review_item_observations`, `review_items`, `run_snapshots`, `runs`, `section_hits` |
| Reads | `data_schemas`, `document_chunks`, `document_sections`, `field_definitions`, `field_observations`, `review_cosigns`, `run_inputs`, `run_log`, `run_results`, `value_citations` |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.api` | `arp/api/routers/review.py: post_item_decision` | 14 |
| `arp.retrieval` | `arp/retrieval/registry_factory.py: get_document_content_store` | 2 |
| `arp.review` | `arp/review/decide.py: decide` | 68 |
| `arp.storage` | `arp/storage/factories.py: get_run_store` | 24 |
| `arp.job_runtime` | `arp/job_runtime/review_queue.py: effective_decisions` | 16 |
| `arp.discovery` | `arp/discovery/review.py: apply_decision` | 9 |
| `arp.extraction` | `arp/extraction/pipeline.py: load_run_schema` | 1 |
| `arp.transition_barrier` | `arp/transition_barrier/ratings.py: current_cell` | 15 |
| `arp.checks` | `arp/checks/numeric.py: parse_number` | 4 |
| `arp.grounding` | `arp/grounding.py: ground_citations` | 22 |
| `arp.normalise` | `arp/normalise/locale.py: parse_number` | 36 |
| `arp.transition_data` | `arp/transition_data/data_files.py: load_scores` | 11 |

### Ask the agent

The router picks a typed read, a skill, a plan or code. Short answers come back at once, code and plan turns run as a job.

```mermaid
flowchart LR
  s0["Screen<br/>Agent.tsx"]
  s1["Calls the API<br/>useAskChat.ts"]
  s2["POST /api/agent/turns<br/>agent.post_agent_turn"]
  s0 --> s1 --> s2
  t0[("agent_threads<br/>agent_turns<br/>jobs")]
  s2 --> t0
  j_agent_turn["Worker: job agent_turn<br/>agent_turn"]
  t0 -.->|job row| j_agent_turn
  tj_agent_turn[("agent_turns<br/>agent_explorations<br/>research_plans")]
  j_agent_turn --> tj_agent_turn
```

| Step | Where |
| --- | --- |
| Screen | `pages/Agent.tsx` → `lib/useAskChat.ts` (`api.postAgentTurn`) |
| Route | `POST /api/agent/turns`, `backend/arp/api/routers/agent.py`: `post_agent_turn` |
| Writes | `agent_threads`, `agent_turns`, `app_documents`, `companies`, `company_identifiers`, `desk_chats`, `desk_scope`, `desk_turns`, `jobs`, `refine_turns`, `run_companies`, `run_errors`, `runs` |
| Reads | `desk_uploads`, `portfolios`, `rfp_projects` |
| Job | `agent_turn`, `backend/arp/runtime/job_handlers.py`: `agent_turn` |
| The job writes | `agent_artifacts`, `agent_explorations`, `agent_threads`, `agent_turns`, `app_documents`, `research_plans`, `runs`, `sandbox_executions` |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.runtime` | `arp/runtime/job_handlers.py: agent_turn` | 4 |
| `arp.agent` | `arp/agent/router.py: failed` | 86 |
| `arp.job_runtime` | `arp/job_runtime/jobs.py: restore_settings` | 14 |
| `arp.llm` | `arp/llm/factory.py: build_llm_client` | 62 |
| `arp.orchestration` | `arp/orchestration/plan_planner.py: unknown_schemas` | 46 |
| `arp.platform.llm` | `arp/platform/llm/base.py: LLMClient.complete_structured` | 7 |
| `arp.standins` | `arp/standins.py: StandInLLMClient.complete_structured` | 12 |
| `arp.universe` | `arp/universe.py: saved_universes` | 3 |
| `arp.platform.agent` | `arp/platform/agent/catalog.py: catalog` | 4 |
| `arp.platform.cost_tracker` | `arp/platform/cost_tracker.py: estimate_cost_usd` | 8 |
| `arp.storage` | `arp/storage/taxonomy_store.py: TaxonomyStore.create` | 14 |
| `arp.compliance` | `arp/compliance/disclosure_guard.py: scan_disclosure_text` | 10 |

### Ask the Research Desk

A question over stored reports. The job finds passages, writes the answer and checks every sentence against them.

```mermaid
flowchart LR
  s0["Screen<br/>ResearchDesk.tsx"]
  s1["POST /api/desk/chats/{chat_id}/turns<br/>desk.post_turn"]
  s0 --> s1
  t0[("desk_turns<br/>jobs")]
  s1 --> t0
  j_desk_turn["Worker: job desk_turn<br/>desk_turn"]
  t0 -.->|job row| j_desk_turn
  tj_desk_turn[("desk_turns")]
  j_desk_turn --> tj_desk_turn
```

| Step | Where |
| --- | --- |
| Screen | `pages/desk/ResearchDesk.tsx` (`api.postDeskTurn`) |
| Route | `POST /api/desk/chats/{chat_id}/turns`, `backend/arp/api/routers/desk.py`: `post_turn` |
| Writes | `desk_turns`, `jobs` |
| Reads | `desk_chats`, `desk_scope`, `desk_uploads` |
| Job | `desk_turn`, `backend/arp/runtime/job_handlers.py`: `desk_turn` |
| The job writes | `chunk_embeddings`, `desk_turns`, `document_chunks`, `document_index_state`, `document_sections`, `runs` |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.runtime` | `arp/runtime/job_handlers.py: desk_turn` | 1 |
| `arp.job_runtime` | `arp/job_runtime/jobs.py: restore_settings` | 13 |
| `arp.llm` | `arp/llm/factory.py: build_llm_client` | 64 |
| `arp.research_desk` | `arp/research_desk/turn.py: run_turn` | 84 |
| `arp.platform.llm` | `arp/platform/llm/base.py: LLMClient.complete_structured` | 7 |
| `arp.standins` | `arp/standins.py: StandInLLMClient.complete_structured` | 11 |
| `arp.universe` | `arp/universe.py: load_saved_universe_file` | 7 |
| `arp.ingestion` | `arp/ingestion/outline.py: text_page_breaks` | 145 |
| `arp.retrieval` | `arp/retrieval/index.py: index_documents` | 190 |
| `arp.grounding` | `arp/grounding.py: is_grounded` | 19 |
| `arp.storage` | `arp/storage/document_store.py: DocumentContentStore.content_key_for_file` | 43 |
| `arp.compute_client` | `arp/compute_client.py: parse_pdf` | 42 |

### Build a theme

A theme and its company list go through screening, evidence and a verdict per company and activity. When the run ends, a hook copies the verdicts to `company_theme_exposures`.

```mermaid
flowchart LR
  s0["Screen<br/>ThemeLab.tsx"]
  s1["Calls the API<br/>themeApi.ts"]
  s2["POST /api/theme-builder/themes/{taxonomy_id}/{version}/run<br/>theme_builder.start_run"]
  s0 --> s1 --> s2
  t0[("runs<br/>run_companies<br/>jobs")]
  s2 --> t0
  j_theme_run["Worker: job theme_run<br/>_resume_theme"]
  t0 -.->|job row| j_theme_run
  tj_theme_run[("run_results<br/>review_items")]
  j_theme_run --> tj_theme_run
```

| Step | Where |
| --- | --- |
| Screen | `pages/theme-builder/ThemeLab.tsx` → `pages/theme-builder/CompaniesStep.tsx` → `pages/theme-builder/themeApi.ts` (`typedApi`) |
| Route | `POST /api/theme-builder/themes/{taxonomy_id}/{version}/run`, `backend/arp/api/routers/theme_builder.py`: `start_run` |
| Writes | `app_documents`, `companies`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `field_definitions`, `fields`, `jobs`, `run_companies`, `run_errors`, `run_inputs`, `runs` |
| Reads | `holdings`, `legacy_companies`, `portfolios`, `review_decisions`, `run_results`, `securities`, `security_resolutions`, `theme_graph_edges`, `theme_graph_nodes`, `theme_graphs` and 1 more |
| Job | `theme_run`, `backend/arp/orchestration/resume.py`: `_resume_theme` |
| The job writes | `app_log_rows`, `chunk_embeddings`, `companies`, `company_facts`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks`, `document_index_state`, `document_sections`, `documents`, `field_definitions`, `field_observations`, `fields`, `review_item_observations`, `review_items`, `run_errors`, `run_held_documents` and 6 more |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.research` | `arp/research/pipeline.py: resume_theme_run` | 165 |
| `arp.discovery` | `arp/discovery/site_finder.py: build_web_search_client` | 6 |
| `arp.universe` | `arp/universe.py: load_company_universe` | 3 |
| `arp.ingestion` | `arp/ingestion/registry.py: DocumentSourceRegistry.fetch_all` | 168 |
| `arp.job_runtime` | `arp/job_runtime/batch_runner.py: run_company_batch` | 98 |
| `arp.platform.llm` | `arp/platform/llm/base.py: LLMClient.complete_structured` | 7 |
| `arp.standins` | `arp/standins.py: active_dir` | 15 |
| `arp.storage` | `arp/storage/xbrl_store.py: XbrlStore.original` | 57 |
| `arp.extraction` | `arp/extraction/field_requests.py: request_fields` | 299 |
| `arp.platform.cost_tracker` | `arp/platform/cost_tracker.py: estimate_cost_usd` | 9 |
| `arp.grounding` | `arp/grounding.py: is_grounded` | 23 |
| `arp.risk_view` | `arp/risk_view/section.py: find_risk_section` | 12 |

### Release a data state

Loaded data stays apart until a second person releases it. The job then writes it in one transaction.

```mermaid
flowchart LR
  s0["Screen<br/>ReleasePage.tsx"]
  s1["Calls the API<br/>api.ts"]
  s2["POST /api/data-hub/states/{state_id}/release<br/>data_hub.release_state"]
  s0 --> s1 --> s2
  t0[("app_documents<br/>jobs")]
  s2 --> t0
  j_data_state_release["Worker: job data_state_release<br/>data_state_release"]
  t0 -.->|job row| j_data_state_release
  tj_data_state_release[("holdings<br/>securities<br/>company_facts<br/>data_changes")]
  j_data_state_release --> tj_data_state_release
```

| Step | Where |
| --- | --- |
| Screen | `features/data_hub/release/ReleasePage.tsx` → `features/data_hub/release/ChangedPositions.tsx` → `features/data_hub/release/api.ts` (`typedApi`) |
| Route | `POST /api/data-hub/states/{state_id}/release`, `backend/arp/api/routers/data_hub.py`: `release_state` |
| Writes | `app_documents`, `app_log_rows`, `jobs` |
| Reads | `companies`, `company_identifiers`, `holdings`, `legacy_companies`, `portfolio_observations`, `portfolios`, `securities`, `security_resolutions` |
| Job | `data_state_release`, `backend/arp/runtime/job_handlers.py`: `data_state_release` |
| The job writes | `app_documents`, `app_log_rows`, `companies`, `company_facts`, `company_identifiers`, `data_changes`, `data_sources`, `field_definitions`, `field_observations`, `fields`, `holdings`, `holdings_revisions`, `legacy_companies`, `portfolio_events`, `portfolio_observations`, `portfolios`, `provider_metric_codes`, `run_errors` and 5 more |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.runtime` | `arp/runtime/job_handlers.py: data_state_release` | 1 |
| `arp.domains.data_hub` | `arp/domains/data_hub/states/steps.py: apply_release` | 181 |
| `arp.holdings` | `arp/holdings/intake.py: ingest` | 17 |
| `arp.portfolio` | `arp/portfolio/climate/esg_intake.py: ingest_esg` | 23 |
| `arp.storage` | `arp/storage/postgres_portfolio_store.py: PostgresPortfolioStore.dsn` | 48 |
| `arp.platform.storage` | `arp/platform/storage/document_blob_store.py: LocalBlobStore.put` | 6 |

### Start an engagement

A new engagement with a company, its goal and its first step.

```mermaid
flowchart LR
  s0["Screen<br/>Engagements.tsx"]
  s1["Calls the API<br/>engagementApi.ts"]
  s2["POST /api/engagement/desk/engagements<br/>engagement_desk_engagements.start"]
  s0 --> s1 --> s2
  t0[("stw_engagements<br/>stw_objectives<br/>stw_events")]
  s2 --> t0
```

| Step | Where |
| --- | --- |
| Screen | `features/stewardiq/engagements/Engagements.tsx` → `features/stewardiq/desk/EngagementsPage.tsx` → `features/stewardiq/desk/engagementApi.ts` (`typedApi`) |
| Route | `POST /api/engagement/desk/engagements`, `backend/arp/api/routers/engagement_desk_engagements.py`: `start` |
| Writes | `app_documents`, `stw_companies`, `stw_engagements`, `stw_events`, `stw_objectives` |
| Reads | `companies`, `company_facts`, `company_identifiers`, `data_sources`, `documents`, `field_observations`, `holdings`, `legacy_companies`, `portfolio_observations`, `portfolios` and 10 more |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.api` | `arp/api/routers/engagement_desk_engagements.py: start` | 24 |
| `arp.domains.stewardiq` | `arp/domains/stewardiq/desk/engagement_actions.py: Desk.start` | 286 |
| `arp.storage` | `arp/storage/postgres_engagement_store.py: PostgresEngagementStore.lock` | 35 |
| `arp.domains.data_hub` | `arp/domains/data_hub/portfolios/held_companies.py: held_companies` | 37 |
| `arp.stewardship` | `arp/stewardship/config_store.py: PolicyStore.names` | 86 |
| `arp.portfolio` | `arp/portfolio/monitoring/evaluator.py: is_cash` | 11 |

### Run an Argus project

A project holds companies, document kinds, its own schema copy and review rules. Its run is an ordinary extraction run that carries the project's id. Two starts at once give one run.

```mermaid
flowchart LR
  s0["Screen<br/>ArgusProject.tsx"]
  s1["Calls the API<br/>argusProjects.ts"]
  s2["POST /api/argus/projects/{project_id}/runs<br/>argus_projects.start_project_run"]
  s0 --> s1 --> s2
  t0[("runs<br/>run_companies<br/>run_inputs<br/>jobs")]
  s2 --> t0
  j_run["Worker: job run<br/>_resume_extraction"]
  t0 -.->|job row| j_run
  tj_run[("field_observations<br/>value_citations<br/>company_facts<br/>review_items")]
  j_run --> tj_run
```

| Step | Where |
| --- | --- |
| Screen | `pages/ArgusProject.tsx` → `features/argus/projects/ProjectRuns.tsx` → `lib/argusProjects.ts` (`typedApi`) |
| Route | `POST /api/argus/projects/{project_id}/runs`, `backend/arp/api/routers/argus_projects.py`: `start_project_run` |
| Writes | `app_documents`, `companies`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `field_definitions`, `fields`, `jobs`, `projects`, `run_companies`, `run_errors`, `run_inputs`, `runs` |
| Reads | `company_facts`, `documents`, `field_observations`, `holdings`, `review_cosigns`, `review_decisions`, `run_results`, `securities` |
| Job | `run`, `backend/arp/orchestration/resume.py`: `_resume_extraction` |
| The job writes | `app_log_rows`, `chunk_embeddings`, `companies`, `company_facts`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks`, `document_index_state`, `document_sections`, `documents`, `field_definitions`, `field_observations`, `fields`, `jobs`, `review_item_observations`, `review_items`, `run_errors` and 7 more |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.extraction` | `arp/extraction/pipeline.py: execute_extraction_run` | 323 |
| `arp.checks` | `arp/checks/prior_period.py: open_restatement_candidates` | 100 |
| `arp.job_runtime` | `arp/job_runtime/run_trace.py: recording` | 155 |
| `arp.platform.storage` | `arp/platform/storage/indexing_config.py: IndexingConfig.from_settings` | 12 |
| `arp.retrieval` | `arp/retrieval/content_store_factory.py: content_store_for` | 160 |
| `arp.ingestion` | `arp/ingestion/registry.py: DocumentSourceRegistry.fetch_all` | 191 |
| `arp.llm` | `arp/llm/factory.py: build_llm_client` | 63 |
| `arp.planning` | `arp/planning/doc_routing.py: route_documents` | 23 |
| `arp.platform.cost_tracker` | `arp/platform/cost_tracker.py: combine_usage` | 9 |
| `arp.platform.llm` | `arp/platform/llm/base.py: LLMClient.complete_structured` | 7 |
| `arp.platform.trace` | `arp/platform/trace.py: get_trace_recorder` | 17 |
| `arp.storage` | `arp/storage/identifier_map.py: IdentifierMapStore.add` | 64 |

### Recommend votes for a meeting

The job loads the filings of the meeting, reads the governance facts and runs the rules of the voting guidelines on every item. A missing fact sends the item to an analyst. ARP recommends a vote, it never casts one.

```mermaid
flowchart LR
  s0["Screen<br/>ProxyBeacon.tsx"]
  s1["Calls the API<br/>deskApi.ts"]
  s2["POST /api/stewardship/voting/filings/load<br/>stewardship_voting_filings.post_filings_load"]
  s0 --> s1 --> s2
  t0[("app_documents<br/>jobs")]
  s2 --> t0
  j_vote_filings["Worker: job vote_filings<br/>vote_filings"]
  t0 -.->|job row| j_vote_filings
  tj_vote_filings[("vote_documents<br/>vote_governance_facts<br/>vote_recommendations<br/>vote_recommendation_events")]
  j_vote_filings --> tj_vote_filings
```

| Step | Where |
| --- | --- |
| Screen | `features/stewardiq/proxybeacon/ProxyBeacon.tsx` → `features/stewardiq/proxybeacon/desk/Overview.tsx` → `features/stewardiq/proxybeacon/deskApi.ts` (`typedApi`) |
| Route | `POST /api/stewardship/voting/filings/load`, `backend/arp/api/routers/stewardship_voting_filings.py`: `post_filings_load` |
| Writes | `app_documents`, `jobs` |
| Reads | `companies`, `company_identifiers`, `vote_governance_facts`, `vote_items`, `vote_meeting_freezes`, `vote_meetings` |
| Job | `vote_filings`, `backend/arp/runtime/job_handlers.py`: `vote_filings` |
| The job writes | `app_documents`, `app_log_rows`, `chunk_embeddings`, `companies`, `company_identifiers`, `document_chunks`, `document_index_state`, `document_sections`, `documents`, `runs`, `stw_policy_versions`, `vote_documents`, `vote_governance_facts`, `vote_recommendation_events`, `vote_recommendations` |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.runtime` | `arp/runtime/job_handlers.py: vote_filings` | 1 |
| `arp.domains.stewardiq` | `arp/domains/stewardiq/vote_filings.py: run_job` | 149 |
| `arp.job_runtime` | `arp/job_runtime/jobs.py: restore_settings` | 69 |
| `arp.ingestion` | `arp/ingestion/xbrl.py: XbrlFactSource.fetch_company_facts` | 178 |
| `arp.platform.storage` | `arp/platform/storage/document_blob_store.py: blob_store_for` | 11 |
| `arp.stewardship` | `arp/stewardship/voting_rules.py: unplaced` | 212 |
| `arp.storage` | `arp/storage/document_store.py: DocumentContentStore.store` | 54 |
| `arp.extraction` | `arp/extraction/field_requests.py: request_fields` | 299 |
| `arp.llm` | `arp/llm/factory.py: build_verifier_llm_client` | 64 |
| `arp.grounding` | `arp/grounding.py: is_grounded` | 23 |
| `arp.publish` | `arp/publish/reader.py: facts_as_of` | 14 |
| `arp.checks` | `arp/checks/runner.py: check_record` | 97 |

### Answer an RFP

The questionnaire is read into questions, and each gets a draft from approved answers and reference documents. A person approves every answer; an approved one joins the library.

```mermaid
flowchart LR
  s0["Screen<br/>RfpAnswers.tsx"]
  s1["POST /api/rfp/projects<br/>rfp.create_project"]
  s0 --> s1
  t0[("rfp_projects<br/>rfp_questions")]
  s1 --> t0
```

| Step | Where |
| --- | --- |
| Screen | `pages/RfpAnswers.tsx` (`api.createRfpProject`) |
| Route | `POST /api/rfp/projects`, `backend/arp/api/routers/rfp.py`: `create_project` |
| Writes | `companies`, `company_identifiers`, `jobs`, `rfp_projects`, `rfp_questions`, `run_companies`, `run_errors`, `runs` |
| Reads | `rfp_library_entries`, `rfp_reference_documents` |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.api` | `arp/api/routers/rfp.py: create_project` | 21 |
| `arp.platform.storage` | `arp/platform/storage/document_blob_store.py: upload_or_fail` | 12 |
| `arp.rfp` | `arp/rfp/store.py: add_known` | 82 |
| `arp.storage` | `arp/storage/factories.py: get_run_store` | 1 |
| `arp.job_runtime` | `arp/job_runtime/jobs.py: enqueue_other` | 57 |
| `arp.llm` | `arp/llm/factory.py: build_llm_client` | 24 |
| `arp.compliance` | `arp/compliance/disclosure_guard.py: scan_disclosure_text` | 7 |

### Check meetings against the engagement tracker

The job reads the watched Outlook calendar and the entries in Aladdin. A meeting without an entry is shown, and its lead is reminded when reminders are on. The worker runs the same check once an hour.

```mermaid
flowchart LR
  s0["Screen<br/>TrackerPage.tsx"]
  s1["Calls the API<br/>trackerApi.ts"]
  s2["POST /api/engagement/tracker/check<br/>engagement_tracker.check_now"]
  s0 --> s1 --> s2
  t0[("app_documents<br/>jobs")]
  s2 --> t0
  j_tracker_check["Worker: job tracker_check<br/>tracker_check"]
  t0 -.->|job row| j_tracker_check
  tj_tracker_check[("app_documents")]
  j_tracker_check --> tj_tracker_check
```

| Step | Where |
| --- | --- |
| Screen | `features/stewardiq/desk/TrackerPage.tsx` → `features/stewardiq/desk/trackerApi.ts` (`typedApi`) |
| Route | `POST /api/engagement/tracker/check`, `backend/arp/api/routers/engagement_tracker.py`: `check_now` |
| Writes | `app_documents`, `jobs` |
| Reads | `companies`, `company_identifiers`, `stw_activities`, `stw_commitments`, `stw_companies`, `stw_engagements`, `stw_events`, `stw_objectives`, `stw_transitions`, `vote_meetings` |
| Job | `tracker_check`, `backend/arp/runtime/job_handlers.py`: `tracker_check` |
| The job writes | `app_documents` |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.runtime` | `arp/runtime/job_handlers.py: tracker_check` | 1 |
| `arp.domains.stewardiq` | `arp/domains/stewardiq/tracker/control.py: run_check` | 212 |

### Record the influence of an engagement (VOICE)

A person adds a record with its source to a goal. The level is never typed in: 17 fixed tests derive it from the record on every read.

```mermaid
flowchart LR
  s0["Screen<br/>VoicePage.tsx"]
  s1["Calls the API<br/>api.ts"]
  s2["POST /api/engagement/desk/voice/{objective_id}/records<br/>engagement_desk_voice.add_record"]
  s0 --> s1 --> s2
  t0[("app_documents")]
  s2 --> t0
```

| Step | Where |
| --- | --- |
| Screen | `features/stewardiq/voice/VoicePage.tsx` → `features/stewardiq/voice/VoiceGoals.tsx` → `features/stewardiq/voice/GoalDialog.tsx` → `features/stewardiq/voice/api.ts` (`typedApi`) |
| Route | `POST /api/engagement/desk/voice/{objective_id}/records`, `backend/arp/api/routers/engagement_desk_voice.py`: `add_record` |
| Writes | `app_documents` |
| Reads | `companies`, `company_identifiers`, `holdings`, `legacy_companies`, `portfolio_observations`, `portfolios`, `securities`, `security_resolutions`, `stw_activities`, `stw_commitments` and 6 more |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.api` | `arp/api/routers/engagement_desk_voice.py: add_record` | 21 |
| `arp.domains.stewardiq` | `arp/domains/stewardiq/voice/editing.py: VoiceDesk.add_record` | 217 |
| `arp.domains.data_hub` | `arp/domains/data_hub/portfolios/held_companies.py: held_companies` | 37 |
| `arp.portfolio` | `arp/portfolio/monitoring/evaluator.py: is_cash` | 11 |
| `arp.storage` | `arp/storage/postgres_portfolio_records.py: observation_history` | 6 |

### Open Company 360

Only reads: the holding, the next shareholder meeting with the vote we expect per item, our own votes and what is planned.

```mermaid
flowchart LR
  s0["Screen<br/>CompanyPage.tsx"]
  s1["Calls the API<br/>api.ts"]
  s2["GET /api/stewardship/issuers/{company_uuid}/company-360<br/>stewardship_war_room.get_company_360"]
  s0 --> s1 --> s2
  t0[("vote_decisions<br/>vote_governance_facts<br/>vote_items<br/>vote_meeting_freezes")]
  t0 --> s2
```

| Step | Where |
| --- | --- |
| Screen | `features/data_hub/companies/CompanyPage.tsx` → `features/data_hub/companies/companyQueries.ts` → `features/data_hub/companies/api.ts` (`typedApi`) |
| Route | `GET /api/stewardship/issuers/{company_uuid}/company-360`, `backend/arp/api/routers/stewardship_war_room.py`: `get_company_360` |
| Writes | nothing |
| Reads | `app_documents`, `companies`, `company_identifiers`, `holdings`, `legacy_companies`, `portfolio_observations`, `portfolios`, `securities`, `security_resolutions`, `stw_activities` and 16 more |

Packages on the way, nearest first:

| Package | First function reached | Definitions reached |
| --- | --- | --- |
| `arp.api` | `arp/api/routers/stewardship_war_room.py: get_company_360` | 17 |
| `arp.domains.stewardiq` | `arp/domains/stewardiq/company_360.py: company_360` | 229 |
| `arp.domains.data_hub` | `arp/domains/data_hub/portfolios/held_companies.py: held_companies` | 37 |
| `arp.stewardship` | `arp/stewardship/config_store.py: PolicyStore.active_version` | 98 |
| `arp.portfolio` | `arp/portfolio/monitoring/evaluator.py: is_cash` | 11 |
| `arp.storage` | `arp/storage/postgres_portfolio_records.py: observation_history` | 6 |

## 7. Screens and the routes they call

`frontend/src/App.tsx` maps an address to a screen. "Calls" lists the route groups used by the screen's file and the files it imports, without what every screen loads.

| Address | Area | Screen | File | Calls |
| --- | --- | --- | --- | --- |
| `#/home` | Start | HomePage | `pages/Home.tsx` | `/api/portfolio`, `/api/inbox`, `/api/review`, `/api/runs`, `/api/climate`, `/api/holdings` and 1 more |
| `#/inbox` | Inbox | Inbox | `pages/Inbox.tsx` | `/api/inbox` |
| `#/backgroundAgents` | Background Agents | BackgroundAgents | `pages/BackgroundAgents.tsx` | `/api/runs`, `/api/taxonomy-researcher`, `/api/calibration`, `/api/taxonomies` |
| `#/argus/new` | Argus View | ArgusNew | `pages/ArgusStart.tsx` | `/api/transition-projects`, `/api/argus`, `/api/documents`, `/api/extraction` |
| `#/argus/glasbox` | Argus View | ArgusGlasbox | `pages/ArgusGlasbox.tsx` | `/api/runs`, `/api/review`, `/api/argus` |
| `#/argus/docs` | Argus View | ParsedDocuments | `pages/DataLibrary.tsx` | `/api/documents`, `/api/extraction`, `/api/review`, `/api/runs` |
| `#/argus/desk` | Argus View | ResearchDesk | `pages/desk/ResearchDesk.tsx` | `/api/desk`, `/api/argus`, `/api/documents`, `/api/extraction`, `/api/agent` |
| `#/argus/projects` | Argus View | ArgusProject | `pages/ArgusProject.tsx` | `/api/argus`, `/api/stewardship`, `/api/review`, `/api/extraction`, `/api/runs`, `/api/inbox` and 5 more |
| `#/argus/run` | Argus View | ArgusRunPage | `pages/ArgusRunPage.tsx` | `/api/runs`, `/api/review`, `/api/extraction`, `/api/documents`, `/api/argus` |
| `#/argus/runs` | Argus View | RunHistory | `pages/RunHistory.tsx` | `/api/argus`, `/api/runs`, `/api/inbox`, `/api/review` |
| `#/argus/inspector` | Argus View | ArgusInspector | `pages/ArgusInspector.tsx` | `/api/runs`, `/api/review`, `/api/argus`, `/api/extraction`, `/api/model-calls` |
| `#/argus/run-review` | Argus View | ArgusRunSuggestions | `pages/ArgusRunSuggestions.tsx` | `/api/runs`, `/api/review`, `/api/argus` |
| `#/argus/review` | Argus View | ArgusReview | `pages/ArgusReview.tsx` | `/api/argus`, `/api/review`, `/api/agent`, `/api/documents`, `/api/runs`, `/api/transition-plan` and 2 more |
| `#/argus` | Argus View | ArgusFlow | `pages/ArgusFlow.tsx` | `/api/argus`, `/api/extraction`, `/api/review`, `/api/documents`, `/api/outputs`, `/api/me` and 2 more |
| `#/argus` | Argus View | ArgusView | `pages/ArgusView.tsx` | `/api/argus`, `/api/runs`, `/api/inbox`, `/api/review` |
| `#/rdLab` | Theme Lab | ThemeLab | `pages/theme-builder/ThemeLab.tsx` | `/api/theme-builder`, `/api/theme-graph`, `/api/runs`, `/api/rd-lab`, `/api/boms`, `/api/emerging-themes` and 2 more |
| `#/transitionIntel` | Design Studio | WorkbenchOverview | `pages/WorkbenchOverview.tsx` | `/api/review`, `/api/runs`, `/api/extraction`, `/api/taxonomies`, `/api/argus` |
| `#/dataHub` | Data Hub | DataHubOverview | `features/data_hub/hub/OverviewPage.tsx` | `/api/data-hub`, `/api/portfolio`, `/api/climate`, `/api/holdings`, `/api/feeds` |
| `#/stewardiq` | StewardIQ | EngagementCompanies | `features/stewardiq/desk/CompaniesPage.tsx` | `/api/engagement`, `/api/portfolio`, `/api/stewardship`, `/api/transition-projects`, `/api/companies`, `/api/documents` and 6 more |
| `#/stewardiq` | StewardIQ | EngagementVoice | `features/stewardiq/voice/VoicePage.tsx` | `/api/engagement` |
| `#/stewardiq` | StewardIQ | DeskStandards | `features/stewardiq/desk/StandardsPage.tsx` | `/api/engagement`, `/api/stewardship` |
| `#/stewardiq` | StewardIQ | DeskSettings | `features/stewardiq/desk/SettingsPage.tsx` | `/api/engagement`, `/api/stewardship` |
| `#/stewardiq` | StewardIQ | DeskReports | `features/stewardiq/desk/reports/ReportsPage.tsx` | `/api/engagement`, `/api/portfolio`, `/api/stewardship`, `/api/climate`, `/api/holdings` |
| `#/stewardiq` | StewardIQ | EngagementCaseStudies | `features/stewardiq/case_studies/CaseStudiesPage.tsx` | `/api/stewardship`, `/api/engagement` |
| `#/stewardiq` | StewardIQ | EngagementFigures | `features/stewardiq/desk/figures/FiguresPage.tsx` | `/api/engagement`, `/api/stewardship` |
| `#/stewardiq` | StewardIQ | DeskLogContact | `features/stewardiq/desk/LogContactPage.tsx` | `/api/engagement`, `/api/portfolio`, `/api/stewardship`, `/api/transition-projects`, `/api/companies`, `/api/documents` and 6 more |
| `#/stewardiq` | StewardIQ | DeskTracker | `features/stewardiq/desk/TrackerPage.tsx` | `/api/engagement`, `/api/companies` |
| `#/stewardiq` | StewardIQ | DeskToday | `features/stewardiq/desk/TodayPage.tsx` | `/api/engagement` |
| `#/securityMaster` | Security Master | SecurityMaster | `features/data_hub/master/SecurityMasterPage.tsx` | `/api/data-hub` |
| `#/feeds` | Feeds | Feeds | `features/data_hub/hub/Feeds.tsx` | `/api/data-hub`, `/api/portfolio`, `/api/holdings`, `/api/climate`, `/api/feeds`, `/api/security-master` |
| `#/release` | Release | ReleasePage | `features/data_hub/release/ReleasePage.tsx` | `/api/portfolio`, `/api/data-hub`, `/api/climate`, `/api/holdings` |
| `#/emergingThemes` | Theme Radar | EmergingThemesDetector | `pages/EmergingThemesDetector.tsx` | `/api/emerging-themes`, `/api/runs`, `/api/outputs`, `/api/universe` |
| `#/transition` | Plan Assessments | TransitionWorkbench | `pages/transition/TransitionWorkbench.tsx` | `/api/argus`, `/api/extraction`, `/api/benchmarks`, `/api/transition-projects`, `/api/design-studio`, `/api/taxonomies` and 1 more |
| `#/transitionBarrier` | Transition Barriers | TransitionBarrierAssessment | `pages/TransitionBarrierAssessment.tsx` | `/api/transition-barrier`, `/api/runs` |
| `#/portfolios` | Portfolios | PortfolioListPage | `features/data_hub/portfolios/PortfolioListPage.tsx` | `/api/portfolio`, `/api/data-hub`, `/api/climate`, `/api/holdings` |
| `#/portfolios/alerts` | Portfolios | AlertsPage | `features/data_hub/portfolios/AlertsPage.tsx` | `/api/portfolio`, `/api/data-hub`, `/api/climate`, `/api/holdings` |
| `#/portfolios` | Portfolios | AnalyticsPage | `features/data_hub/portfolios/AnalyticsPage.tsx` | `/api/portfolio`, `/api/data-hub`, `/api/design-studio`, `/api/climate`, `/api/holdings`, `/api/stewardship` |
| `#/agent` | Agent ARP | Agent | `pages/Agent.tsx` | `/api/stewardship`, `/api/engagement`, `/api/argus`, `/api/reports`, `/api/portfolio`, `/api/rfp` and 15 more |
| `#/stewardship` | Steward Workflow | StewardWorkflow | `pages/StewardWorkflow.tsx` | `/api/stewardship`, `/api/engagement` |
| `#/engagements` | Engagements | Engagements | `features/stewardiq/engagements/Engagements.tsx` | `/api/engagement`, `/api/stewardship`, `/api/portfolio`, `/api/transition-projects`, `/api/companies`, `/api/documents` and 6 more |
| `#/drivers` | Drivers | DriverPage | `pages/DriverPage.tsx` | `/api/drivers`, `/api/taxonomies`, `/api/theme-graph` |
| `#/drivers` | Drivers | Drivers | `pages/Drivers.tsx` | `/api/drivers` |
| `#/library` | Data Library | DataLibrary | `features/data_hub/library/Library.tsx` | `/api/data-hub`, `/api/engagement`, `/api/stewardship`, `/api/companies`, `/api/portfolio`, `/api/rfp` and 2 more |
| `#/companies` | Company | CompaniesPage | `features/data_hub/companies/CompaniesPage.tsx` | `/api/engagement`, `/api/stewardship`, `/api/companies`, `/api/portfolio`, `/api/rfp`, `/api/company-list` and 1 more |
| `#/companies` | Company | Company | `pages/Company.tsx` | `/api/companies`, `/api/facts`, `/api/documents`, `/api/observations`, `/api/transition-barrier` |
| `#/companies` | Company | ContactPage | `features/data_hub/companies/ContactPage.tsx` | `/api/portfolio`, `/api/transition-projects`, `/api/engagement`, `/api/stewardship`, `/api/companies`, `/api/documents` and 6 more |
| `#/companies` | Company | CompanyPage | `features/data_hub/companies/CompanyPage.tsx` | `/api/stewardship`, `/api/engagement`, `/api/portfolio`, `/api/data-hub`, `/api/transition-projects`, `/api/documents` and 11 more |
| `#/issuer360` | Issuer 360 | Issuer360 | `features/stewardiq/Issuer360.tsx` | `/api/stewardship`, `/api/waiting`, `/api/companies` |
| `#/proxybeacon` | Proxy Desk | ProxyBeacon | `features/stewardiq/proxybeacon/ProxyBeacon.tsx` | `/api/stewardship`, `/api/companies` |
| `#/whatif` | What-If Simulator | WhatIf | `features/stewardiq/proxybeacon/WhatIf.tsx` | `/api/stewardship` |

## 8. API routers

One row per module in `backend/arp/api/routers`. "Passes on to" lists the packages its routes call first; database, settings and shared models are left out.

| Path | Module | Routes | Passes on to |
| --- | --- | --- | --- |
| `/api/agent` | `routers.agent` | 18 | `agent`, `orchestration`, `llm`, `platform.telemetry`, `platform` and 6 more |
| `/api/agent/boards/{thread_kind}/{thread_id}` | `routers.agent_board` | 6 | `agent_board`, `platform.llm` |
| `/api/agent/presentations` | `routers.presentations` | 3 | `agent`, `runtime`, `storage` |
| `/api/agent/turns/export/{fmt}` | `routers.agent_export` | 1 | `agent`, `reporting`, `compliance` |
| `/api/argus` | `routers.argus` | 27 | `argus`, `domains.argus`, `storage`, `ingestion`, `extraction` and 8 more |
| `/api/argus` | `routers.argus_saved` | 4 | `argus`, `domains.argus` |
| `/api/argus/profiles` | `routers.argus_profiles` | 9 | `argus_bench`, `argus`, `extraction` |
| `/api/argus/projects` | `routers.argus_projects` | 39 | `domains.argus`, `argus`, `storage` |
| `/api/argus/projects/proxy-usa` | `routers.argus_project_meetings` | 6 | `domains.argus`, `stewardship`, `domains.stewardiq` |
| `/api/argus/projects/{project_id}/workbench` | `routers.argus_project_workbench` | 3 | `domains.argus`, `argus`, `extraction` |
| `/api/argus/schedules` | `routers.argus_schedules` | 4 | `argus` |
| `/api/ask` | `routers.ask` | 1 | `portfolio`, `storage`, `smart_search`, `ask`, `platform.llm` |
| `/api/authority-taxonomy` | `routers.authority_taxonomy` | 8 | `research`, `runtime` |
| `/api/backbone/{scheme}/{code:path}` | `routers.backbone` | 1 | `domains.data_hub` |
| `/api/benchmarks` | `routers.benchmarks` | 12 | `provider_benchmark`, `argus` |
| `/api/boms/{taxonomy_id}/{version}` | `routers.bom` | 2 | `domains.rd_lab` |
| `/api/calibration` | `routers.calibration` | 4 | `runtime`, `agents` |
| `/api/capabilities` | `routers.capabilities` | 1 | `platform.agent` |
| `/api/climate` | `routers.climate` | 2 | `portfolio` |
| `/api/companies`, `/api/facts` | `routers.companies` | 6 | `portfolio` |
| `/api/companies`, `/api/drivers` | `routers.drivers` | 8 | `domains.rd_lab`, `platform.semantic` |
| `/api/companies/{ref}/gaps` | `routers.company_gaps` | 2 | `domains.argus`, `storage`, `llm` |
| `/api/companies`, `/api/company-list` | `routers.company_ledger` | 2 | `domains.rd_lab`, `transition_plan` |
| `/api/companies`, `/api/transition-alignment` | `routers.transition_alignment` | 3 | `transition_alignment`, `presets`, `transition_barrier`, `transition_data` |
| `/api/data-hub` | `routers.data_hub_changes` | 4 | `domains.data_hub` |
| `/api/data-hub` | `routers.data_hub` | 31 | `domains.data_hub`, `domains.argus`, `holdings` |
| `/api/data-hub/library` | `routers.data_library` | 10 | `storage`, `catalog`, `domains.argus`, `research_desk`, `argus` and 1 more |
| `/api/data-hub/master` | `routers.data_hub_master` | 13 | `domains.data_hub` |
| `/api/design-studio` | `routers.design_studio_analytics` | 5 | `platform.semantic`, `storage` |
| `/api/design-studio` | `routers.design_studio_send` | 2 | `domains.stewardiq`, `domains.data_hub`, `storage` |
| `/api/design-studio/reference-library` | `routers.design_studio` | 6 | `extraction`, `domains.transition` |
| `/api/desk` | `routers.desk` | 12 | `research_desk`, `catalog`, `argus` |
| `/api/discovery` | `routers.discovery` | 5 | `discovery`, `runtime` |
| `/api/documents` | `routers.documents` | 10 | `ingestion`, `universe`, `retrieval`, `storage` |
| `/api/dossiers` | `routers.dossiers` | 4 | `themes`, `storage` |
| `/api/dossiers/{dossier_id}/research` | `routers.dossier_research` | 9 | `themes`, `storage` |
| `/api/emerging-themes` | `routers.emerging_themes` | 11 | `emerging_themes`, `storage`, `domains.rd_lab`, `platform.llm`, `runtime` and 1 more |
| `/api/engagement/companies/{ref}` | `routers.company_stewardship` | 5 | `domains.stewardiq`, `stewardship`, `reporting`, `storage` |
| `/api/engagement` | `routers.engagement` | 17 | `domains.stewardiq`, `storage`, `ingestion`, `stewardship` |
| `/api/engagement/desk` | `routers.engagement_desk_today` | 11 | `domains.stewardiq`, `platform.llm` |
| `/api/engagement/desk/campaigns` | `routers.engagement_desk_letters` | 14 | `domains.stewardiq`, `storage` |
| `/api/engagement/desk/case-studies/{engagement_id}` | `routers.engagement_desk_case_studies` | 3 | `domains.stewardiq`, `storage` |
| `/api/engagement/desk` | `routers.engagement_desk_figures` | 7 | `domains.stewardiq` |
| `/api/engagement/desk/engagements` | `routers.engagement_desk_engagements` | 19 | `domains.stewardiq`, `reporting`, `storage` |
| `/api/engagement/desk` | `routers.engagement_desk_standards` | 12 | `domains.stewardiq` |
| `/api/engagement/desk/lists` | `routers.engagement_desk` | 9 | `domains.stewardiq` |
| `/api/engagement/desk/reports` | `routers.engagement_desk_reports` | 10 | `reporting`, `domains.stewardiq` |
| `/api/engagement/desk/voice` | `routers.engagement_desk_voice` | 9 | `domains.stewardiq` |
| `/api/engagement/tracker` | `routers.engagement_tracker` | 10 | `domains.stewardiq` |
| `/api/etf-overlap` | `routers.overlap` | 1 | `research` |
| `/api/extraction` | `routers.extraction` | 28 | `presets`, `extraction`, `review`, `storage`, `argus` and 4 more |
| `/api/extraction/preview-hits` | `routers.preview_hits` | 1 | `extraction` |
| `/api/extraction/rules/formula` | `routers.rule_formulas` | 2 | `extraction` |
| `/api/extraction` | `routers.schema_drafts` | 8 | `extraction` |
| `/api/extraction/schemas/{schema_id}` | `routers.schema_versions` | 2 |  |
| `/api/extraction/schemas/{schema_id}` | `routers.schema_cases` | 3 | `extraction` |
| `/api/extraction/schemas/{schema_id}/versions/{version}` | `routers.schema_trials` | 5 | `extraction`, `argus` |
| `/api/feeds`, `/api/issues`, `/api/security-master` and 1 more | `routers.security_master` | 9 | `portfolio`, `holdings`, `smart_search`, `storage`, `platform.llm` |
| `/api/health`, `/api/me` | `main` | 2 | `platform.semantic`, `agent`, `domains.argus`, `runtime`, `transition_barrier` and 7 more |
| `/api/holdings` | `routers.holdings` | 4 | `holdings`, `domains.data_hub`, `storage` |
| `/api/identity/runs` | `routers.identity` | 3 | `discovery`, `ingestion`, `runtime`, `llm` |
| `/api/inbox` | `routers.inbox` | 7 | `stewardship`, `storage` |
| `/api/model-calls`, `/api/runs` | `routers.run_trace` | 4 | `extraction` |
| `/api/observations`, `/api/runs` | `routers.audit_package` | 2 |  |
| `/api/outputs` | `routers.outputs` | 1 | `catalog` |
| `/api/plan-templates`, `/api/plans` | `routers.plans` | 12 | `orchestration` |
| `/api/portfolio` | `routers.portfolio` | 22 | `portfolio`, `holdings`, `domains.stewardiq`, `platform.llm`, `storage` |
| `/api/portfolio` | `routers.portfolio_workspace` | 8 | `domains.data_hub` |
| `/api/publish` | `routers.publish` | 6 | `publish` |
| `/api/ratings` | `routers.ratings` | 16 | `domains.transition` |
| `/api/rd-lab` | `routers.rd_lab_workspace` | 15 | `domains.rd_lab`, `storage`, `portfolio`, `research`, `runtime` |
| `/api/refine` | `routers.refine` | 6 | `refine`, `storage` |
| `/api/reports` | `routers.reporting` | 23 | `reporting`, `storage`, `refine` |
| `/api/reports/standard` | `routers.standard_reports` | 2 | `reporting`, `argus` |
| `/api/revenue-catalogue/suggest-mapping` | `routers.revenue_catalogue` | 1 | `research`, `storage` |
| `/api/review` | `routers.review` | 9 | `review`, `checks`, `storage` |
| `/api/rfp` | `routers.rfp` | 20 | `rfp`, `domains.stewardiq`, `platform.storage` |
| `/api/runs` | `routers.runs` | 11 | `research`, `orchestration`, `domains.argus`, `extraction` |
| `/api/runs/{run_id}/review-suggestions` | `routers.run_review` | 3 | `run_review` |
| `/api/search` | `routers.search` | 1 | `storage` |
| `/api/semantic` | `routers.semantic` | 24 | `platform.semantic`, `retrieval`, `domains.rd_lab` |
| `/api/stewardship/case-studies` | `routers.stewardship_case_studies` | 7 | `domains.stewardiq`, `storage` |
| `/api/stewardship` | `routers.stewardship_outreach` | 10 | `stewardship`, `domains.stewardiq`, `storage`, `reporting` |
| `/api/stewardship` | `routers.stewardship_war_room` | 8 | `domains.stewardiq`, `stewardship`, `domains.transition` |
| `/api/stewardship/mandates` | `routers.stewardship_mandates` | 6 | `storage`, `stewardship`, `domains.stewardiq` |
| `/api/stewardship` | `routers.stewardship_monitoring` | 3 | `stewardship`, `storage` |
| `/api/stewardship` | `routers.stewardship_policies` | 6 | `stewardship` |
| `/api/stewardship` | `routers.stewardship_worklist` | 7 | `stewardship`, `storage` |
| `/api/stewardship` | `routers.stewardship_reporting` | 11 | `stewardship`, `domains.stewardiq`, `storage` |
| `/api/stewardship/review-queue` | `routers.stewardship_review` | 1 | `domains.stewardiq`, `stewardship`, `storage` |
| `/api/stewardship/triage` | `routers.stewardship_triage` | 2 | `domains.stewardiq` |
| `/api/stewardship/voting` | `routers.stewardship_voting` | 40 | `domains.stewardiq`, `stewardship`, `ingestion`, `storage` |
| `/api/stewardship/voting` | `routers.stewardship_voting_policies` | 12 | `domains.stewardiq`, `stewardship` |
| `/api/stewardship/voting` | `routers.stewardship_voting_reviews` | 9 | `domains.stewardiq`, `platform.storage`, `retrieval`, `stewardship` |
| `/api/stewardship/voting` | `routers.stewardship_voting_builder` | 8 | `domains.stewardiq`, `stewardship` |
| `/api/stewardship/voting` | `routers.stewardship_voting_filings` | 9 | `domains.stewardiq`, `stewardship`, `ingestion` |
| `/api/stewardship/voting/votes` | `routers.stewardship_voting_stats` | 10 | `domains.stewardiq` |
| `/api/stewardship/voting/votes/dashboards` | `routers.stewardship_voting_dashboards` | 5 | `domains.stewardiq` |
| `/api/taxonomies` | `routers.taxonomies` | 14 | `research`, `domains.rd_lab`, `storage`, `discovery`, `ingestion` |
| `/api/taxonomy-researcher` | `routers.taxonomy_researcher` | 4 | `runtime`, `storage`, `agents` |
| `/api/theme-builder/themes` | `routers.theme_builder` | 26 | `domains.rd_lab`, `storage`, `domains.argus`, `research`, `ingestion` |
| `/api/theme-catalog` | `routers.theme_catalog` | 2 | `domains.rd_lab` |
| `/api/theme-graph/{taxonomy_id}/{version}` | `routers.theme_graph` | 13 | `domains.rd_lab` |
| `/api/theme-tracking` | `routers.theme_tracking` | 2 | `domains.rd_lab`, `emerging_themes` |
| `/api/themes` | `routers.themes` | 10 | `research`, `storage`, `retrieval`, `discovery`, `llm` and 1 more |
| `/api/transition-barrier` | `routers.transition_barrier` | 13 | `transition_barrier` |
| `/api/transition-plan` | `routers.transition_plan` | 6 | `transition_plan` |
| `/api/transition-projects` | `routers.transition_projects` | 32 | `domains.transition` |
| `/api/universe` | `routers.universe` | 4 | `research`, `universe` |
| `/api/universe/workbench` | `routers.universe_workbench` | 1 | `universe_workbench`, `storage`, `universe` |
| `/api/value-chain` | `routers.value_chain` | 22 | `research`, `storage` |
| `/api/waiting` | `routers.waiting` | 1 | `stewardship`, `review`, `domains.stewardiq` |
| `/api/walkthrough/runs/{run_id}/companies/{company_id}` | `routers.walkthrough` | 1 | `storage`, `walkthrough` |

## 9. Background jobs

Long work never runs inside a request. The route adds a row to `jobs`; the worker claims it with a lease, runs the handler and renews the lease while it works. If a worker dies, the row is given to another one or its owner is marked as failed.

`run`, `theme_run` and `identity_run` share one handler that picks the pipeline by the type of the run, so their tables are those of all pipelines together.

| Kind | Handler | Tables it writes |
| --- | --- | --- |
| `agent_turn` | `runtime.job_handlers`: `agent_turn` | `agent_artifacts`, `agent_explorations`, `agent_threads`, `agent_turns`, `app_documents`, `research_plans`, `sandbox_executions` |
| `authority_taxonomy` | `runtime.job_handlers`: `authority_taxonomy` | `chunk_embeddings`, `run_snapshots` |
| `barrier_derivation` | `runtime.job_handlers`: `barrier_derivation` | `barrier_extractions`, `barrier_source_documents`, `chunk_embeddings`, `document_chunks`, `document_index_state`, `document_sections`, `review_item_observations` and 2 more |
| `calibration_run` | `runtime.job_handlers`: `calibration_run` | `companies`, `company_identifiers`, `documents`, `run_results` |
| `data_state_release` | `runtime.job_handlers`: `data_state_release` | `app_documents`, `companies`, `company_facts`, `company_identifiers`, `data_changes`, `data_sources`, `field_definitions` and 14 more |
| `desk_turn` | `runtime.job_handlers`: `desk_turn` | `chunk_embeddings`, `desk_turns`, `document_chunks`, `document_index_state`, `document_sections` |
| `desk_upload` | `runtime.job_handlers`: `desk_upload` | `chunk_embeddings`, `desk_uploads`, `document_chunks`, `document_index_state`, `document_sections` |
| `dossier_research` | `runtime.job_handlers`: `dossier_research` | `app_documents` |
| `emerging_themes_run` | `runtime.job_handlers`: `emerging_themes_run` | `app_documents`, `chunk_embeddings`, `companies`, `company_identifiers`, `documents`, `run_results`, `signal_items` and 1 more |
| `identity_run` | `runtime.job_kinds`: `_run_job` | `chunk_embeddings`, `companies`, `company_facts`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks` and 14 more |
| `library_read` | `runtime.job_handlers`: `library_read` | `app_documents`, `chunk_embeddings`, `document_chunks`, `document_index_state`, `document_sections` |
| `plan_run` | `runtime.job_handlers`: `plan_run` | `app_documents`, `companies`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `field_definitions`, `fields` and 4 more |
| `presentation` | `runtime.job_handlers`: `presentation` | `agent_asks`, `agent_board_blocks`, `agent_board_versions`, `agent_explorations`, `research_plans` |
| `profile_test` | `runtime.job_handlers`: `profile_test` | `app_documents`, `chunk_embeddings`, `companies`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks` and 5 more |
| `project_calibration` | `runtime.job_handlers`: `project_calibration` | `app_documents`, `projects` |
| `refine_turn` | `runtime.job_handlers`: `refine_turn` | `chunk_embeddings`, `refine_turns` |
| `rfp_detect` | `runtime.job_handlers`: `rfp` | `chunk_embeddings`, `rfp_projects`, `rfp_questions` |
| `rfp_draft` | `runtime.job_handlers`: `rfp` | `chunk_embeddings`, `rfp_projects`, `rfp_questions` |
| `risk_theme_run` | `runtime.job_handlers`: `risk_theme_run` | `chunk_embeddings`, `companies`, `company_facts`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks` and 13 more |
| `run` | `runtime.job_kinds`: `_run_job` | `chunk_embeddings`, `companies`, `company_facts`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks` and 14 more |
| `run_review` | `runtime.job_handlers`: `run_review` | `app_documents`, `data_schema_fields`, `data_schemas`, `field_definitions`, `fields` |
| `schema_draft` | `runtime.job_handlers`: `schema_draft` | `app_documents` |
| `taxonomy_research_run` | `runtime.job_handlers`: `taxonomy_research_run` | `app_documents`, `run_results` |
| `theme_graph_proposals` | `runtime.job_handlers`: `theme_graph_proposals` | `app_documents`, `theme_graph_edges`, `theme_graph_nodes` |
| `theme_run` | `runtime.job_kinds`: `_run_job` | `chunk_embeddings`, `companies`, `company_facts`, `company_identifiers`, `data_schema_fields`, `data_schemas`, `document_chunks` and 14 more |
| `tracker_check` | `runtime.job_handlers`: `tracker_check` | `app_documents` |
| `transition_refresh_run` | `runtime.job_handlers`: `transition_refresh_run` | `review_item_observations`, `review_items`, `run_results` |
| `vote_analysis` | `runtime.job_handlers`: `vote_analysis` | `app_documents` |
| `vote_backtest` | `runtime.job_handlers`: `vote_backtest` | `app_documents` |
| `vote_comparison` | `runtime.job_handlers`: `vote_comparison` | `app_documents` |
| `vote_filings` | `runtime.job_handlers`: `vote_filings` | `app_documents`, `chunk_embeddings`, `companies`, `company_identifiers`, `document_chunks`, `document_index_state`, `document_sections` and 6 more |
| `vote_gap_fill` | `runtime.job_handlers`: `vote_gap_fill` | `app_documents`, `chunk_embeddings`, `companies`, `company_identifiers`, `document_chunks`, `document_index_state`, `document_sections` and 6 more |

## 10. Tables

The ORM classes sit in several modules on one base class. The diagram shows the tables most others point to. "none found" under "Written by" means that no code in `backend/arp` writes the table through its class: a database trigger, a migration or a data load fills it, or it is no longer used.

```mermaid
flowchart LR
  field_observations --> data_sources
  field_observations --> runs
  fields --> data_sources
  review_items --> field_observations
  review_items --> runs
```

| Table | Tables that point to it |
| --- | --- |
| `runs` | `company_theme_exposures`, `field_observations`, `jobs`, `model_calls`, `review_cosigns`, `review_decisions`, `review_items`, `run_attempts`, `run_companies`, `run_errors` and 8 more |
| `companies` | `company_theme_exposures`, `model_calls`, `run_companies`, `run_held_documents`, `stage_events`, `stw_client_exceptions`, `stw_companies`, `stw_engagements`, `stw_programme_assessments`, `stw_programme_lifecycle_events` and 4 more |
| `documents` | `documents`, `run_held_documents`, `stw_activities`, `stw_commitments`, `stw_evidence_assessments`, `stw_programme_assessments`, `value_citations` |
| `fields` | `company_facts`, `field_definitions`, `provider_metric_codes`, `stw_programme_expectations` |
| `field_observations` | `company_facts`, `review_item_observations`, `review_items`, `value_citations` |
| `data_sources` | `field_observations`, `fields`, `provider_metric_codes`, `source_loads` |
| `review_items` | `review_cosigns`, `review_decisions`, `review_item_observations` |
| `stw_programmes` | `stw_objectives`, `stw_programme_expectations`, `stw_programme_lifecycle_events` |
| `desk_chats` | `desk_scope`, `desk_turns`, `desk_uploads` |

### `backend/arp/db/postgres_models.py`

| Table | Written by | Also read by |
| --- | --- | --- |
| `app_log_rows` | `db`, `stewardship` | none found |
| `assessment_handoffs` | none found | none found |
| `assessment_issuer_scores` | none found | none found |
| `assessment_projects` | `domains.transition` | none found |
| `assessment_snapshots` | none found | none found |
| `barrier_cell_assessments` | `domains.transition` | none found |
| `bom_lines` | `domains.rd_lab` | none found |
| `boms` | `domains.rd_lab` | none found |
| `chunk_embeddings` | `research_desk`, `storage` | `retrieval` |
| `company_inputs` | `domains.transition` | none found |
| `company_theme_exposures` | none found | `db`, `research` |
| `custom_argus_presets` | `domains.transition` | none found |
| `document_chunks` | `research_desk`, `retrieval` | `db`, `domains.argus`, `domains.data_hub`, `domains.stewardiq`, `extraction` |
| `document_index_state` | `db`, `research_desk`, `retrieval` | none found |
| `document_sections` | `research_desk`, `retrieval` | `db`, `domains.stewardiq` |
| `driver_links` | `domains.rd_lab` | none found |
| `drivers` | `domains.rd_lab` | none found |
| `fact_events` | `db`, `publish` | none found |
| `holdings` | `db`, `domains.data_hub`, `storage` | `domains.argus`, `domains.stewardiq` |
| `holdings_revisions` | `storage` | none found |
| `jobs` | `job_runtime` | `cli`, `orchestration` |
| `legacy_companies` | `domains.data_hub`, `storage` | `domains.stewardiq` |
| `portfolio_events` | `storage` | `domains.data_hub` |
| `portfolio_observations` | `storage` | `domains.data_hub`, `stewardship` |
| `portfolios` | `storage` | `agent`, `domains.argus`, `domains.data_hub`, `domains.stewardiq` |
| `project_barrier_criteria` | `domains.transition` | none found |
| `project_benchmarks` | `domains.transition` | none found |
| `project_indicators` | `domains.transition` | none found |
| `projects` | `domains.argus` | none found |
| `published_facts` | `publish` | `db`, `domains.data_hub` |
| `releases` | `publish` | none found |
| `research_sessions` | `domains.transition` | none found |
| `scorecards` | `domains.transition` | none found |
| `section_hits` | `db` | `retrieval` |
| `securities` | `domains.data_hub`, `storage` | `db`, `domains.argus`, `domains.stewardiq` |
| `security_resolutions` | `domains.data_hub`, `storage` | `domains.stewardiq` |
| `signal_items` | `emerging_themes` | none found |
| `signal_scans` | `emerging_themes` | none found |
| `stw_activities` | `storage` | `domains.stewardiq`, `stewardship` |
| `stw_client_exceptions` | `domains.stewardiq` | none found |
| `stw_commitments` | `storage` | `domains.stewardiq`, `stewardship` |
| `stw_companies` | `domains.stewardiq`, `stewardship`, `storage` | `db`, `domains.data_hub` |
| `stw_contacts` | `storage` | `stewardship` |
| `stw_engagements` | `db`, `domains.stewardiq`, `storage` | `api`, `domains.data_hub`, `stewardship` |
| `stw_events` | `stewardship`, `storage` | `domains.stewardiq` |
| `stw_evidence_assessments` | `domains.stewardiq` | none found |
| `stw_evidence_suggestions` | none found | `stewardship`, `storage` |
| `stw_objective_library` | none found | `domains.stewardiq` |
| `stw_objective_vote_links` | `domains.stewardiq` | none found |
| `stw_objectives` | `domains.stewardiq`, `storage` | `stewardship` |
| `stw_policy_activations` | `stewardship` | none found |
| `stw_policy_versions` | `stewardship` | none found |
| `stw_programme_assessments` | none found | `domains.stewardiq` |
| `stw_programme_expectations` | `domains.stewardiq` | none found |
| `stw_programme_lifecycle_events` | none found | `domains.stewardiq` |
| `stw_programmes` | none found | `domains.stewardiq` |
| `stw_report_runs` | `domains.stewardiq` | none found |
| `stw_sector_material_risks` | none found | `domains.stewardiq` |
| `stw_selection_reviews` | none found | none found |
| `stw_transitions` | `storage` | `domains.stewardiq`, `stewardship` |
| `stw_validation_events` | `domains.stewardiq` | none found |
| `stw_watch_topics` | `storage` | `stewardship` |
| `theme_graph_edges` | `domains.rd_lab` | none found |
| `theme_graph_nodes` | `domains.rd_lab` | `db`, `domains.data_hub`, `research` |
| `theme_graphs` | `domains.rd_lab` | `research` |
| `theme_knowledge_entries` | `domains.rd_lab` | none found |
| `theme_node_codes` | `domains.rd_lab` | none found |
| `value_chain_link_rules` | `storage` | none found |
| `vote_decisions` | `db`, `domains.data_hub`, `domains.stewardiq`, `stewardship` | none found |
| `vote_documents` | `domains.stewardiq` | none found |
| `vote_funds` | `domains.stewardiq` | none found |
| `vote_governance_facts` | `domains.stewardiq` | none found |
| `vote_items` | `db`, `domains.data_hub`, `domains.stewardiq` | `api`, `stewardship` |
| `vote_meeting_freezes` | `domains.stewardiq` | none found |
| `vote_meeting_funds` | `domains.stewardiq` | none found |
| `vote_meetings` | `domains.data_hub`, `domains.stewardiq`, `stewardship` | `api`, `db` |
| `vote_npx_rows` | `stewardship` | `domains.stewardiq` |
| `vote_provider_recommendations` | `domains.stewardiq` | none found |
| `vote_recommendation_events` | `domains.stewardiq` | none found |
| `vote_recommendations` | `domains.stewardiq` | `api` |
| `vote_shadow_disagreements` | `domains.stewardiq` | none found |

### `backend/arp/db/models.py`

| Table | Written by | Also read by |
| --- | --- | --- |
| `app_documents` | `db` | `domains.data_hub`, `domains.stewardiq`, `stewardship` |
| `backbone_codes` | `domains.data_hub` | `domains.rd_lab` |
| `backbone_links` | `domains.data_hub` | none found |
| `barrier_choices` | `transition_barrier` | none found |
| `barrier_documents` | `transition_barrier` | none found |
| `barrier_extractions` | `transition_barrier` | none found |
| `barrier_facts` | `transition_barrier` | none found |
| `barrier_source_documents` | `transition_barrier` | none found |
| `change_journal` | none found | `db` |
| `companies` | `argus`, `db`, `domains.data_hub` | `agent`, `api`, `domains.argus`, `domains.rd_lab`, `domains.stewardiq` and 7 more |
| `company_classifications` | `db` | `domains.rd_lab`, `retrieval` |
| `company_facts` | `db` | `api`, `domains.argus`, `domains.data_hub`, `domains.stewardiq`, `domains.transition` and 4 more |
| `company_identifiers` | `argus`, `db`, `domains.argus`, `domains.data_hub`, `retrieval` and 1 more | `api`, `domains.rd_lab`, `domains.stewardiq`, `domains.transition`, `research_desk` and 1 more |
| `company_relations` | `company_graph`, `db` | none found |
| `data_changes` | `db` | `api`, `domains.data_hub` |
| `data_schema_fields` | `db` | none found |
| `data_schemas` | `db` | `domains.data_hub` |
| `data_sources` | `db` | `api`, `domains.data_hub`, `domains.stewardiq`, `publish` |
| `desk_chats` | `api`, `research_desk` | none found |
| `desk_scope` | `api`, `research_desk` | none found |
| `desk_turns` | `api`, `research_desk` | none found |
| `desk_uploads` | `research_desk` | `api` |
| `documents` | `db`, `retrieval`, `risk_view` | `api`, `domains.argus`, `domains.data_hub`, `domains.rd_lab`, `domains.transition` |
| `field_definitions` | `db` | `domains.argus`, `domains.data_hub`, `domains.stewardiq`, `domains.transition` |
| `field_observations` | `db` | `api`, `domains.argus`, `domains.data_hub`, `domains.stewardiq`, `domains.transition` and 2 more |
| `fields` | `db` | `domains.data_hub`, `domains.stewardiq`, `domains.transition`, `research`, `schemas` |
| `provider_metric_codes` | `db` | `domains.data_hub`, `provider_benchmark` |
| `refine_turns` | `refine` | `api` |
| `review_cosigns` | `db` | none found |
| `review_decisions` | `db` | `research_desk` |
| `review_item_observations` | `db` | `domains.data_hub`, `provider_benchmark` |
| `review_items` | `db` | `domains.data_hub`, `provider_benchmark`, `research_desk` |
| `rfp_library_entries` | `rfp` | `api`, `domains.stewardiq` |
| `rfp_projects` | `api`, `rfp` | `runtime` |
| `rfp_questions` | `rfp` | `api`, `refine` |
| `rfp_reference_documents` | `api` | `rfp` |
| `run_companies` | `db` | `domains.argus`, `domains.data_hub` |
| `run_errors` | `db` | `domains.argus` |
| `run_held_documents` | `db` | none found |
| `run_results` | `db` | `domains.argus`, `domains.rd_lab`, `provider_benchmark` |
| `runs` | `db`, `refine` | `api`, `domains.argus`, `domains.data_hub`, `domains.rd_lab`, `job_runtime` and 4 more |
| `semantic_metric_overlays` | none found | `domains.data_hub` |
| `source_loads` | `db` | none found |
| `value_citations` | `db` | `domains.data_hub`, `domains.transition`, `provider_benchmark` |

### `backend/arp/db/agent_models.py`

| Table | Written by | Also read by |
| --- | --- | --- |
| `agent_artifacts` | `agent` | `agent_board` |
| `agent_board_blocks` | `agent_board` | none found |
| `agent_board_versions` | `agent_board` | none found |
| `agent_explorations` | `agent` | `agent_board`, `orchestration` |
| `agent_threads` | `agent` | none found |
| `agent_turns` | `agent` | none found |
| `ontology_action_logs` | `domains.data_hub` | none found |
| `sandbox_execution_calls` | `agent` | none found |
| `sandbox_executions` | `agent` | none found |

### `backend/arp/db/trace_models.py`

| Table | Written by | Also read by |
| --- | --- | --- |
| `model_call_chunks` | `db` | `api` |
| `model_calls` | `db` | `api`, `run_review` |
| `run_attempts` | `db` | `run_review` |
| `run_inputs` | `db` | none found |
| `run_log` | `db` | none found |
| `run_snapshots` | `db` | none found |
| `run_traces` | `db` | none found |
| `scheduled_runs` | `api` | `argus`, `db` |
| `stage_events` | `db` | `run_review` |

### `backend/arp/db/plan_models.py`

| Table | Written by | Also read by |
| --- | --- | --- |
| `agent_asks` | `orchestration` | `agent` |
| `research_plan_calls` | `orchestration` | `agent_board` |
| `research_plan_templates` | `orchestration` | none found |
| `research_plans` | `orchestration` | `agent_board` |

## 11. Modules everything depends on

A change here reaches many places. Run the whole backend suite, not single files.

| Module | Imported by | Packages that import it |
| --- | --- | --- |
| `arp.schemas.common` | 319 | 49 |
| `arp.config` | 307 | 40 |
| `arp.db.session` | 253 | 31 |
| `arp.db.models` | 134 | 24 |
| `arp.schemas.datapoints` | 130 | 24 |
| `arp.platform.llm.base` | 129 | 29 |
| `arp.db.runs` | 121 | 29 |
| `arp.db.postgres_models` | 117 | 16 |
| `arp.api.deps` | 108 | 2 |
| `arp.api.auth` | 91 | 2 |
| `arp.core.errors` | 74 | 26 |
| `arp.db.json_document_repo` | 67 | 16 |
| `arp.job_runtime.jobs` | 62 | 19 |
| `arp.schemas.thematic` | 61 | 10 |
| `arp.db.companies` | 56 | 20 |
| `arp.core.auth` | 51 | 19 |
| `arp.schemas.review` | 50 | 18 |
| `arp.llm.factory` | 47 | 16 |
| `arp.core.safe_path` | 45 | 16 |
| `arp.schemas.reporting` | 44 | 9 |

## 12. Where to start for a typical change

| You want to | Start here | Then |
| --- | --- | --- |
| Add a route | The router in `backend/arp/api/routers` that owns the path (section 8) | Put the logic in the domain, not in the router. Export the API contract with `backend/scripts/export_openapi.py`, then run `npm run gen:api` in `frontend` |
| Add a screen | `frontend/src/App.tsx` for the address, the `index.ts` of the domain under `frontend/src/features` | Read data with `frontend/src/api/typedClient.ts` and TanStack Query |
| Use data of another domain | `backend/arp/domains/<other>/public.py` (section 5) | If the name is missing there, add it to `public.py`; never import the inside of the other domain |
| Let a shared package call a domain | `backend/arp/platform/hooks.py` | Fill the slot in `backend/arp/runtime/container.py` |
| Add long-running work | `backend/arp/runtime/job_kinds.py` and `backend/arp/runtime/job_handlers.py` (section 9) | Add the job with `enqueue` from `backend/arp/job_runtime/jobs.py`; say what happens when the worker is lost |
| Add or change a table | The ORM module that holds its neighbours (section 10) | One new revision in `backend/migrations/versions`, safe to run twice, exactly one head |
| Add a field to an extraction | A schema in `backend/arp/presets`, or the Schema Workbench in the app | Checks on the value are in `backend/arp/checks`, units in `backend/arp/normalise` |
| Change how a value is found or verified | `backend/arp/extraction/pipeline.py`, `backend/arp/retrieval` | Run the golden set, because results can change without a failing test |
| Change who may do something | `backend/arp/api/auth.py`, `backend/arp/core/auth.py` | Test with every role |
| Add a setting | `backend/arp/config.py` | Give it a safe default; secrets only in the environment file |
| Give the agent a new read | `backend/arp/platform/semantic` for the port, the domain's `semantic` module for the data | Register it in `wire()` |

Before you start, look the package up in section 4 to see who uses it. A package with many users needs the whole test suite.

## 13. How to read and renew this file

- **Imports** are exact: every `import` in the code is counted, also the ones inside functions.
- **Routes** are exact: the list is compared with the API contract, and the script stops when one is missing.
- **Flows and tables** follow the calls in the code. A call on an object is matched by the name of the method, so a table can be listed that one request does not touch. Calls through hooks and database triggers are not followed.
- **Descriptions** of packages and flows are written by hand. The script stops when a package has no description or when a screen, route or handler of a flow is gone.

