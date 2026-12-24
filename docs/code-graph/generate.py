"""Writes CODEGRAPH.md from the code. Run: python3 generate.py <path to the repository> <output file>

Needs Python 3.11 or newer and nothing else. Stops with a message when the hand-written part (curated.py) no longer
fits the code or when a word that must not leave the team is in the text."""
from __future__ import annotations

import ast
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from curated import FLOWS, MAIN_TABLES, PURPOSE  # noqa: E402
from engine import CodeGraph  # noqa: E402
from frontend import Frontend, norm  # noqa: E402

BANNED = re.compile(r"strata|claude|\bbanks?\b|github|demo\b|_demo|holdout|pull request", re.I)
VERBS = {"get", "post", "put", "patch", "delete"}
LABEL = {"argus": "Argus View", "rd_lab": "Theme Lab", "stewardiq": "StewardIQ", "transition": "Design Studio", "data_hub": "Data Hub"}
problems: list[str] = []


def n(x: int) -> str:
    return f"{x:,}"


def table(head: list[str], rows: list[list]) -> str:
    esc = lambda c: str(c).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    return "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)] + ["| " + " | ".join(map(esc, r)) + " |" for r in rows])


def codes(items, limit: int = 99) -> str:
    items = list(items)
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{i}`" for i in items[:limit]) + more


# ---- API routes, read from the decorators
def const(g: CodeGraph, m: str, node) -> str:
    """The text of a string, an f-string or a string constant of a module."""
    if isinstance(node, ast.Constant):
        return str(node.value)
    if isinstance(node, ast.JoinedStr):
        return "".join(const(g, m, v.value) if isinstance(v, ast.FormattedValue) else str(v.value) for v in node.values)
    if isinstance(node, ast.BinOp):
        return const(g, m, node.left) + const(g, m, node.right)
    if isinstance(node, ast.Name | ast.Attribute):
        name = node.id if isinstance(node, ast.Name) else f"{node.value.id}.{node.attr}"
        r = g.resolve((m, name))
        for st in g.trees[r[0]].body if r else ():
            if isinstance(st, ast.Assign | ast.AnnAssign):
                t = st.targets[0] if isinstance(st, ast.Assign) else st.target
                if isinstance(t, ast.Name) and t.id == r[1]:
                    return const(g, r[0], st.value)
                if isinstance(t, ast.Tuple) and isinstance(st.value, ast.Tuple):  # `A, B = "a", "b"`
                    for e, v in zip(t.elts, st.value.elts):
                        if isinstance(e, ast.Name) and e.id == r[1]:
                            return const(g, r[0], v)
    return ""


def routes(g: CodeGraph) -> list[tuple[str, str, str, str]]:
    prefix, found, parent = {}, [], {}
    for m, tree in g.trees.items():
        if not m.startswith("arp.api"):
            continue
        for st in ast.walk(tree):
            if isinstance(st, ast.Assign) and isinstance(st.value, ast.Call) and getattr(st.value.func, "id", "") in ("APIRouter", "FastAPI"):
                kw = {k.arg: k.value for k in st.value.keywords}
                prefix[(m, st.targets[0].id)] = const(g, m, kw["prefix"]) if "prefix" in kw else ""
            elif isinstance(st, ast.Call) and getattr(st.func, "attr", "") == "include_router" and st.args:
                a = st.args[0]
                name = a.id if isinstance(a, ast.Name) else f"{a.value.id}.{a.attr}"
                head, _, rest = name.partition(".")
                target = g.aliases.get((m, head), (m, head))
                child = (target[0], rest or target[1] or head)
                kw = {k.arg: k.value for k in st.keywords}
                parent[child] = ((m, st.func.value.id), const(g, m, kw["prefix"]) if "prefix" in kw else "")
            elif isinstance(st, ast.FunctionDef | ast.AsyncFunctionDef):
                for d in st.decorator_list:
                    if isinstance(d, ast.Call) and getattr(d.func, "attr", "") in VERBS and isinstance(d.func.value, ast.Name) and d.args:
                        found.append((d.func.attr.upper(), (m, d.func.value.id), const(g, m, d.args[0]), m, st.name))
    out = []
    for verb, router, path, m, fn in found:
        full, r, hops = prefix.get(router, "") + path, router, 0
        while r in parent and hops < 5:
            r, extra = parent[r]
            full = prefix.get(r, "") + extra + full
            hops += 1
        out.append((verb, full, m, fn))
    return out


def job_kinds(g: CodeGraph) -> dict[str, tuple[str, str]]:
    """Kind -> handler, from register_job_kinds()."""
    m, out = "arp.runtime.job_kinds", {}
    fn = next(x for x in g.trees[m].body if getattr(x, "name", "") == "register_job_kinds")
    dotted = lambda e: e.id if isinstance(e, ast.Name) else f"{e.value.id}.{e.attr}"  # noqa: E731
    for x in ast.walk(fn):
        if isinstance(x, ast.Dict):
            out |= {k.value: g.resolve((m, dotted(v))) for k, v in zip(x.keys, x.values)}
        elif isinstance(x, ast.For) and isinstance(x.iter, ast.Tuple):
            call = next(c for c in ast.walk(x) if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "JobKind")
            out |= {e.value: g.resolve((m, dotted(call.args[1]))) for e in x.iter.elts}
        elif isinstance(x, ast.Call) and getattr(x.func, "id", "") == "JobKind" and (kind := const(g, m, x.args[0])):
            out[kind] = g.resolve((m, dotted(x.args[1])))
    return out


def main(repo: Path, target: Path) -> None:
    g, f = CodeGraph(repo), Frontend(repo)
    guard, pkgs = g.guard, g.packages
    out: list[str] = []
    w = out.append

    size = {p: sum(g.loc[m] for m in ms) for p, ms in pkgs.items()}
    for p in sorted(set(pkgs) ^ set(PURPOSE)):
        problems.append(f"curated.py PURPOSE and the code disagree on {p}")

    def owner(p: str) -> str:
        layer, dom = guard.layer_of(p)
        return dom or guard.domain_of(p, guard.LEGACY_DOMAINS) or {"entrypoint": "entry", "legacy": "shared", "domain": "shared"}.get(layer, layer)

    edges: Counter = Counter()  # package -> package, in importing modules
    for m, targets in g.imports.items():
        if m != "arp":
            for q in {guard.package_key(t) for t in targets if t != "arp"} - {guard.package_key(m)}:
                edges[(guard.package_key(m), q)] += 1
    own: Counter = Counter()
    for m, targets in g.imports.items():
        for q in {owner(guard.package_key(t)) for t in targets if t != "arp"}:
            if m != "arp" and q != owner(guard.package_key(m)):
                own[(owner(guard.package_key(m)), q)] += 1
    uses, used = defaultdict(set), defaultdict(set)
    for a, b in edges:
        uses[a].add(b)
        used[b].add(a)
    groups = defaultdict(list)
    for p in pkgs:
        groups[owner(p)].append(p)

    api = routes(g)
    spec = json.loads((repo / "frontend/src/api/openapi.json").read_text())["paths"]
    want = {(v.upper(), norm(p)) for p, vs in spec.items() for v in vs}
    have = {(v, norm(p)) for v, p, _, _ in api}
    for x in sorted(want - have):
        problems.append(f"route in the API contract but not found in the code: {x}")
    kinds = job_kinds(g)
    for k, h in kinds.items():
        if h is None:
            problems.append(f"job kind without a handler: {k}")

    direct = {s: g.touched([s]) for s in g.bodies}
    writers, readers = defaultdict(set), defaultdict(set)
    for (m, _), (wr, rd) in direct.items():
        for t in wr:
            writers[t].add(guard.package_key(m))
        for t in rd:
            readers[t].add(guard.package_key(m))

    # ---- 1 overview
    front = sum(t.count("\n") for t in f.text.values())
    w("# ARP code graph\n")
    w("This file shows how the code is built and how its parts are connected. Everything in the tables and diagrams is read "
      "from the code itself; only the short descriptions are written by hand. Each diagram is followed by a table with the same "
      "content, so the file also works in a viewer that does not draw diagrams.\n")
    w("**Contents:** " + " · ".join(f"[{i}. {t}](#{i}-{re.sub(r'[^a-z0-9 -]', '', t.lower()).replace(' ', '-')})" for i, t in enumerate(
        ["The system in one picture", "The layers", "The five domains", "Packages", "How domains talk to each other", "Main flows",
         "Screens and the routes they call", "API routers", "Background jobs", "Tables", "Modules everything depends on",
         "Where to start for a typical change", "How to read and renew this file"], 1)) + "\n")
    w("## 1. The system in one picture\n")
    w("ARP is one backend codebase with three entrances (web API, worker, command line), one browser app and one Postgres database.\n")
    w("```mermaid\nflowchart LR\n  UI[\"Browser app<br/>frontend/src\"] -->|HTTP| API[\"Web API<br/>arp/api\"]\n  CLI[\"Command line<br/>arp/cli\"] --> D\n"
      "  API --> D[\"Five domains<br/>and shared packages\"]\n  API -->|writes a job row| DB[(Postgres)]\n  W[\"Worker<br/>arp/worker\"] -->|claims jobs| DB\n"
      "  W --> D\n  D --> DB\n  D --> EXT[\"Model gateway, filings,<br/>company websites\"]\n```\n")
    w(table(["Part", "Where", "Size"], [
        ["Backend", "`backend/arp`", f"{n(sum(g.loc.values()))} lines, {n(len(g.mods))} modules, {len(pkgs)} packages"],
        ["Browser app", "`frontend/src`", f"{n(front)} lines, {n(len(f.text))} files"],
        ["API", "`backend/arp/api/routers`", f"{len(want)} routes in {len({m for _, _, m, _ in api})} modules"],
        ["Background jobs", "`backend/arp/runtime/job_kinds.py`", f"{len(kinds)} kinds of job"],
        ["Database", "`backend/arp/db`, `backend/migrations`", f"{len(g.table_names)} tables"]]) + "\n")

    # ---- 2 layers
    w("## 2. The layers\n")
    w("An import may only point downwards. The architecture guard `arch_guard.py --strict` checks this in a few seconds and also finds import cycles.\n")
    order = [("entry", "Entrances"), ("runtime", "Runtime (`wire()`)"), ("domains", "Domains"), ("shared", "Shared packages"), ("platform", "Platform"), ("core", "Core")]
    dom = [d for d in LABEL]
    members = {k: ([p for d in dom for p in groups[d]] if k == "domains" else groups[k]) for k, _ in order}
    may = {"entry": "everything (the worker not the API)", "runtime": "everything except the entrances", "domains": "own code, shared, platform, core; another domain only through its `public.py`",
           "shared": "shared, platform, core", "platform": "platform, core", "core": "only core"}
    w("```mermaid\nflowchart TB\n" + "\n".join(f"  {k}[\"{t.replace('`', '')}<br/>{n(sum(size[p] for p in members[k]))} lines\"]" for k, t in order) + "\n  entry --> runtime --> domains --> shared --> platform --> core\n```\n")
    w(table(["Layer", "Packages", "Lines", "May import"], [[t, codes((p.removeprefix("arp.") for p in sorted(members[k])), 12), n(sum(size[p] for p in members[k])), may[k]] for k, t in order]) + "\n")

    # ---- 3 domains
    w("## 3. The five domains\n")
    w("Each domain has a new home in `arp/domains/<name>/` and older packages next to it. Both belong to the domain; new code goes into the new home.\n")
    w("```mermaid\nflowchart LR\n" + "\n".join(f"  {d}[\"{LABEL[d]}<br/>{n(sum(size[p] for p in groups[d]))} lines\"]" for d in dom) + "\n"
      + "\n".join(f"  {a} -->|{c}| {b}" for (a, b), c in sorted(own.items()) if a in LABEL and b in LABEL) + "\n```\n")
    w("The number on an arrow is how many modules of the first domain import something from the second.\n")
    w(table(["Domain", "Screen area", "New home", "Older packages", "Imports from", "Imported by"], [[
        f"`{d}`", LABEL[d], f"`arp/domains/{d}` ({n(size[f'arp.domains.{d}'])} lines)",
        codes((p.removeprefix("arp.") for p in sorted(groups[d]) if not p.startswith("arp.domains."))),
        ", ".join(f"{b} {c}" for (a, b), c in own.most_common() if a == d and b in LABEL) or "none",
        ", ".join(f"{a} {c}" for (a, b), c in own.most_common() if b == d and a in LABEL) or "none"] for d in dom]) + "\n")

    # ---- 4 packages
    w("## 4. Packages\n")
    w("\"Uses\" and \"Used by\" count packages. The names are the ones with the most importing modules.\n")
    top = lambda p, i: [q.removeprefix("arp.") for q, _ in sorted((((b if i == 0 else a), c) for (a, b), c in edges.items() if (a if i == 0 else b) == p), key=lambda x: (-x[1], x[0]))]  # noqa: E731
    for k in [*dom, "shared", "platform", "core", "runtime", "entry"]:
        w(f"### {LABEL.get(k) or dict(order).get(k, k).replace('`', '')}\n")
        w(table(["Package", "What it does", "Lines", "Uses most", "Used most by"], [[
            f"`{p}`", PURPOSE.get(p, "?"), n(size[p]), codes(top(p, 0)[:4]) + (f" (of {len(uses[p])})" if len(uses[p]) > 4 else ""),
            codes(top(p, 1)[:4]) + (f" (of {len(used[p])})" if len(used[p]) > 4 else "")]
            for p in sorted(groups[k], key=lambda p: (not p.startswith("arp.domains."), -size[p]))]) + "\n")

    # ---- 5 connections
    w("## 5. How domains talk to each other\n")
    w("There are two ways. A domain may import `arp.domains.<other>.public`. Or it uses a hook: a slot in `arp/platform/hooks.py` that `wire()` in `arp/runtime/container.py` fills at start, so neither side imports the other.\n")
    w("### Public interfaces\n")
    rows = []
    for d in dom:
        pub = f"arp.domains.{d}.public"
        names = sorted({x for (m, x) in set(g.aliases) | set(g.bodies) if m == pub and "." not in x and not x.startswith("_") and x not in ("annotations", "DOMAIN_NAME")})
        by = Counter(owner(guard.package_key(m)) for m, t in g.imports.items() if pub in t)
        rows.append([f"`{pub}`", len(names), codes([x for x in names if not BANNED.search(x)], 8), ", ".join(f"{a} {c}" for a, c in by.most_common())])
    w(table(["Interface", "Names", "Examples", "Imported by (modules)"], rows) + "\n")
    w("### Hooks\n")
    hooks = []
    for m, name in sorted(g.bodies):
        if m == "arp.platform.hooks" and name.startswith("get_"):
            slot = "register_" + name[4:]
            callers = sorted({x[0] for x, b in g.bodies.items() if x[0] != m and any(g.resolve(r) == (m, name) for r in b.refs if r[1].endswith(name))})
            hooks.append([f"`{slot}`", codes(callers, 5) or "not read directly"])
    w(table(["Slot, filled in `wire()`", "Read by"], hooks) + "\n")
    base = json.loads((repo / ".github/arch_domain_baseline.json").read_text())["cross_domain_edges"]
    pairs = Counter()
    for e in base:
        a, b = (owner(guard.package_key(x)) for x in e.split(" -> "))
        pairs[(a, b)] += 1
    w("### Old direct imports\n")
    w(f"{len(base)} direct imports between domains are older than the rule. The list may only get shorter; a new one fails the check.\n")
    w(table(["From", "To", "Imports"], [[a, b, c] for (a, b), c in pairs.most_common()]) + "\n")

    # ---- 6 flows
    w("## 6. Main flows\n")
    w("Each flow goes from the screen through the API and the code to the tables. The tables are found by following the calls in the code; where a call depends on data, a table may be listed that a single request does not touch.\n")
    lookup = {(v, norm(p)): (p, m, fn) for v, p, m, fn in api}

    def steps(start, skip=("arp.core", "arp.schemas", "arp.config", "arp.platform.hooks", "arp.db")) -> tuple[list[list], set, set]:
        r = g.reach(start)
        first: dict[str, tuple[int, str]] = {}
        count: Counter = Counter()
        for (m, name), d in r.items():
            p = guard.package_key(m)
            if p in skip or BANNED.search(f"{m}{name}"):
                continue
            count[p] += 1
            fn_like = name[0].islower() or "." in name and not name.rsplit(".", 1)[1].startswith("_")
            if fn_like and (m, name.split(".")[0]) not in g.tables and (p not in first or d < first[p][0]):
                first[p] = (d, f"{g.rel(m)}: {name}")
        rows = [[f"`{p}`", f"`{node.removeprefix('backend/')}`", count[p]] for p, (d, node) in sorted(first.items(), key=lambda x: x[1])]
        return rows, *g.touched(r)

    for title, screen, verb, path, jobs, text in FLOWS:
        w(f"### {title}\n\n{text}\n")
        s, hit = repo / screen, lookup.get((verb, norm(path)))
        chain = f.chain(s, verb, path) if s in f.text else None
        if hit is None or chain is None:
            problems.append(f"flow '{title}': " + ("no such route" if hit is None else "the screen does not reach the route"))
            continue
        full, m, fn = hit
        rows, wr, rd = steps((m, fn))
        now, later = MAIN_TABLES[title]
        problems.extend(f"flow '{title}': the route does not write {t}" for t in now if t not in wr)
        parts = [f"Screen<br/>{chain[0].name}"] + ([f"Calls the API<br/>{chain[-1].name}"] if len(chain) > 1 else []) + [f"{verb} {full}<br/>{m.split('.')[-1]}.{fn}"]
        dia = [f"  s{i}[\"{x}\"]" for i, x in enumerate(parts)] + ["  " + " --> ".join(f"s{i}" for i in range(len(parts)))]
        last = f"s{len(parts) - 1}"
        shown = now or sorted(t for t in rd if t.startswith("vote_"))[:4]  # a flow that only reads shows what it reads
        dia += [f"  t0[(\"{'<br/>'.join(shown)}\")]", f"  {last} --> t0" if now else f"  t0 --> {last}"]
        body = [["Screen", " → ".join(f"`{f.rel(c).removeprefix('frontend/src/')}`" for c in chain) + f" (`{f.how(chain[-1], verb, path)}`)"],
                ["Route", f"`{verb} {full}`, `{g.rel(m)}`: `{fn}`"],
                ["Writes", codes(sorted(t for t in wr if not BANNED.search(t)), 14) or "nothing"], ["Reads", codes(sorted(t for t in rd if not BANNED.search(t)), 10) or "nothing else"]]
        extra = []
        for k, inner in jobs.items():
            if k not in kinds or inner and tuple(inner.split(":")) not in g.bodies:
                problems.append(f"flow '{title}': no job kind {k}")
                continue
            work = tuple(inner.split(":")) if inner else kinds[k]
            jr, jw, _ = steps(work)
            problems.extend(f"flow '{title}': the job does not write {t}" for t in later if t not in jw)
            dia += [f"  j_{k}[\"Worker: job {k}<br/>{work[1]}\"]", f"  t0 -.->|job row| j_{k}", f"  tj_{k}[(\"{'<br/>'.join(later)}\")]", f"  j_{k} --> tj_{k}"]
            body += [["Job", f"`{k}`, `{g.rel(work[0])}`: `{work[1]}`"], ["The job writes", codes(sorted(t for t in jw if not BANNED.search(t)), 18)]]
            extra = jr
        w("```mermaid\nflowchart LR\n" + "\n".join(dia) + "\n```\n")
        w(table(["Step", "Where"], body) + "\n")
        w("Packages on the way, nearest first:\n")
        w(table(["Package", "First function reached", "Definitions reached"], (extra or rows)[:12]) + "\n")

    # ---- 7 screens
    w("## 7. Screens and the routes they call\n")
    w("`frontend/src/App.tsx` maps an address to a screen. \"Calls\" lists the route groups used by the screen's file and the files it imports, without what every screen loads.\n")
    labels, screens = f.screens()
    shared_files = Counter(p for _, _, s in screens for p in f.closure(s))
    prefixes = lambda s: Counter("/".join(p.split("/")[:3]) for q in f.closure(s) if shared_files[q] <= len(screens) / 3 for _, p in f.calls.get(q, {}))  # noqa: E731
    w(table(["Address", "Area", "Screen", "File", "Calls"], [[f"`{a}`", labels.get(a.split("/")[1], ""), c, f"`{f.rel(s).removeprefix('frontend/src/')}`",
        codes([p for p, _ in prefixes(s).most_common()], 6)] for a, c, s in screens]) + "\n")

    # ---- 8 routers
    w("## 8. API routers\n")
    w("One row per module in `backend/arp/api/routers`. \"Passes on to\" lists the packages its routes call first; database, settings and shared models are left out.\n")
    by = defaultdict(list)
    for v, p, m, fn in api:
        by[m].append((v, p, fn))
    rows = []
    for m, rs in sorted(by.items(), key=lambda x: min(p for _, p, _ in x[1])):
        to = Counter(guard.package_key(t) for t in g.imports[m])
        to = [p.removeprefix("arp.") for p, _ in to.most_common() if owner(p) not in ("entry", "core") and p not in ("arp.db", "arp.config", "arp.schemas", "arp.job_runtime", "arp")]
        parts = [p.split("/") for _, p, _ in rs]
        common = []
        for seg in zip(*parts):
            if len(set(seg)) > 1:
                break
            common.append(seg[0])
        if common == ["", "api"]:
            path = codes(sorted({"/".join(x[:3]) for x in parts}), 3)
        else:
            path = f"`{'/'.join(common)}`"
        rows.append([path, f"`{m.removeprefix('arp.api.')}`", len(rs), codes(to, 5)])
    w(table(["Path", "Module", "Routes", "Passes on to"], rows) + "\n")

    # ---- 9 jobs
    w("## 9. Background jobs\n")
    w("Long work never runs inside a request. The route adds a row to `jobs`; the worker claims it with a lease, runs the handler and renews the lease while it works. If a worker dies, the row is given to another one or its owner is marked as failed.\n\n`run`, `theme_run` and `identity_run` share one handler that picks the pipeline by the type of the run, so their tables are those of all pipelines together.\n")
    w(table(["Kind", "Handler", "Tables it writes"], [[f"`{k}`", f"`{h[0].removeprefix('arp.')}`: `{h[1]}`",
        codes(sorted(t for t in g.touched(g.reach(h))[0] if t not in ("jobs", "runs", "run_log", "run_errors", "app_log_rows") and not BANNED.search(t)), 7) or "only its run"] for k, h in sorted(kinds.items()) if h]) + "\n")

    # ---- 10 tables
    w("## 10. Tables\n")
    w("The ORM classes sit in several modules on one base class. The diagram shows the tables most others point to. \"none found\" under \"Written by\" means that no code in `backend/arp` writes the table through its class: a database trigger, a migration or a data load fills it, or it is no longer used.\n")
    inc = Counter(b for a, b in g.fks if a != b)
    hub = {t for t, _ in inc.most_common(9)}
    w("```mermaid\nflowchart LR\n" + "\n".join(f"  {a} --> {b}" for a, b in sorted(g.fks) if a in hub and b in hub and a != b) + "\n```\n")
    w(table(["Table", "Tables that point to it"], [[f"`{t}`", codes(sorted(a for a, b in g.fks if b == t and not BANNED.search(a)), 10)] for t, _ in inc.most_common(9)]) + "\n")
    where = defaultdict(list)
    for (m, _), t in g.tables.items():
        where[m].append(t)
    for m, ts in sorted(where.items(), key=lambda x: -len(x[1])):
        w(f"### `{g.rel(m)}`\n")
        short = lambda s: codes(sorted(p.removeprefix("arp.") for p in s), 5) or "none found"  # noqa: E731
        w(table(["Table", "Written by", "Also read by"], [[f"`{t}`", short(writers[t]), short(readers[t] - writers[t])] for t in sorted(ts) if not BANNED.search(t)]) + "\n")

    # ---- 11 hubs
    w("## 11. Modules everything depends on\n")
    w("A change here reaches many places. Run the whole backend suite, not single files.\n")
    fan = Counter(t for m, ts in g.imports.items() for t in ts)
    w(table(["Module", "Imported by", "Packages that import it"], [[f"`{m}`", c, len({guard.package_key(a) for a, ts in g.imports.items() if m in ts})] for m, c in fan.most_common(40) if m not in pkgs or g.loc[m] > 20][:20]) + "\n")

    text = "\n".join(out)
    text += "\n<!-- SECTIONS 12 AND 13 -->\n"
    extra_file = Path(__file__).parent / "closing.md"
    if extra_file.exists():
        text = text.replace("<!-- SECTIONS 12 AND 13 -->", extra_file.read_text())
        for ref in re.findall(r"`((?:backend|frontend|docs)/[^`*<>]+)`", extra_file.read_text()):
            if not (repo / ref).exists():
                problems.append(f"closing.md names a path that is not there: {ref}")
    for i, ln in enumerate(text.splitlines(), 1):
        if b := BANNED.search(ln):
            problems.append(f"line {i} has '{b[0]}': {ln[max(0, b.start() - 60):b.end() + 40]}")
    if text.count("| ? |"):
        problems.append("a package has no description")
    target.write_text(text, encoding="utf-8")
    print(f"{target}: {text.count(chr(10))} lines, {len(text) // 1024} KB")
    for p in problems:
        print("PROBLEM", p)
    sys.exit(bool(problems))


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # the same code gives the same file, byte for byte
        os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, "PYTHONHASHSEED": "0"})
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
