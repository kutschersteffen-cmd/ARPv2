"""Reads the code (never a hand-kept list) and answers: who imports whom, what a function reaches, which tables it touches.

Method: Python is parsed with `ast`. Calls on objects are resolved by name: a method counts as reached when its class is
referenced and its name is used somewhere on the way (rapid type analysis). That can add a table too many; it does not
follow calls made through strings or hooks.
"""
from __future__ import annotations

import ast
import importlib.util
import re
import sys
from collections import defaultdict
from functools import cached_property
from pathlib import Path

Sym = tuple[str, str]  # (module, top-level name) or (module, "Class.method")
SQL = re.compile(r"\b(insert\s+into|update|delete\s+from|from|join)\s+(?:only\s+)?\"?([a-z_][a-z0-9_]*)\"?", re.I)
DML = {"insert", "update", "delete", "pg_insert", "merge"}


def load_guard(repo: Path):
    spec = importlib.util.spec_from_file_location("arch_guard", repo / ".github/scripts/arch_guard.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["arch_guard"] = mod
    spec.loader.exec_module(mod)
    return mod


class Body:
    """What one symbol's code mentions."""

    __slots__ = ("refs", "attrs", "sql", "line", "writes", "strings", "passes", "builds")

    def __init__(self, line: int):
        self.refs: set[Sym] = set()
        self.attrs: set[str] = set()
        self.sql: set[tuple[str, bool]] = set()
        self.writes: set[Sym] = set()
        self.strings: set[str] = set()
        self.passes: set[tuple[Sym, Sym]] = set()  # (function, name given to it)
        self.builds = False  # calls or inserts one of its own arguments: a helper that makes rows of any class
        self.line = line


class CodeGraph:
    def __init__(self, repo: Path):
        self.repo = repo
        self.guard = load_guard(repo)
        self.pkg = repo / "backend/arp"
        self.mods = self.guard.discover_modules(self.pkg)
        self.trees = {m: ast.parse(p.read_text(encoding="utf-8")) for m, (p, _) in self.mods.items()}
        self.loc = {m: p.read_text(encoding="utf-8").count("\n") for m, (p, _) in self.mods.items()}
        self.imports = {m: self.guard.extract_imports(m, p, i, self.mods, "arp") for m, (p, i) in self.mods.items()}
        self.bodies: dict[Sym, Body] = {}
        self.aliases: dict[Sym, Sym] = {}  # imported name -> where it comes from
        self.methods: dict[Sym, list[str]] = defaultdict(list)
        self.tables: dict[Sym, str] = {}  # ORM class -> table
        self.fks: set[tuple[str, str]] = set()
        for m in self.mods:
            self._index(m)
        self.table_names = set(self.tables.values())
        for m in self.mods:
            self._scan(m)

    def rel(self, mod: str) -> str:
        return str(self.mods[mod][0].relative_to(self.repo))

    def doc(self, mod: str) -> str:
        text = ast.get_docstring(self.trees[mod]) or ""
        return " ".join(text.split("\n\n")[0].split())

    # ---- index
    def _imported(self, m: str, node: ast.AST) -> dict[str, Sym]:
        out: dict[str, Sym] = {}
        parts = m.split(".") if self.mods[m][1] else m.split(".")[:-1]
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] == "arp":
                    out[a.asname or a.name] = (a.name, "")
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                base = ".".join(parts[: len(parts) - node.level + 1] + ([node.module] if node.module else []))
            if base.split(".")[0] == "arp":
                for a in node.names:
                    sub = f"{base}.{a.name}"
                    out[a.asname or a.name] = (sub, "") if sub in self.mods else (base, a.name)
        return out

    def _index(self, m: str) -> None:
        for node in ast.walk(self.trees[m]):
            if isinstance(node, ast.Import | ast.ImportFrom):
                for name, target in self._imported(m, node).items():
                    self.aliases.setdefault((m, name), target)
        for node in self.trees[m].body:
            if isinstance(node, ast.ClassDef):
                for sub in node.body:
                    if isinstance(sub, ast.FunctionDef | ast.AsyncFunctionDef):
                        self.methods[(m, node.name)].append(sub.name)
                    if isinstance(sub, ast.Assign) and any(getattr(t, "id", "") == "__tablename__" for t in sub.targets):
                        if isinstance(sub.value, ast.Constant):
                            self.tables[(m, node.name)] = sub.value.value
                if (m, node.name) in self.tables:
                    for c in ast.walk(node):
                        if isinstance(c, ast.Call) and getattr(c.func, "id", getattr(c.func, "attr", "")) == "ForeignKey":
                            if c.args and isinstance(c.args[0], ast.Constant):
                                self.fks.add((self.tables[(m, node.name)], str(c.args[0].value).split(".")[0]))

    def _scan(self, m: str) -> None:
        for node in self.trees[m].body:
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                self.bodies[(m, node.name)] = self._body(m, node)
            elif isinstance(node, ast.ClassDef):
                shell = Body(node.lineno)
                for sub in node.body:
                    if isinstance(sub, ast.FunctionDef | ast.AsyncFunctionDef):
                        self.bodies[(m, f"{node.name}.{sub.name}")] = self._body(m, sub)
                    else:
                        self._fill(m, sub, shell)
                for b in node.bases:
                    self._fill(m, b, shell)
                self.bodies[(m, node.name)] = shell
            elif isinstance(node, ast.Assign | ast.AnnAssign):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in [e for t in targets for e in (t.elts if isinstance(t, ast.Tuple) else [t])]:  # also `A, B = 1, 2`
                    if isinstance(t, ast.Name):
                        self.bodies[(m, t.id)] = self._body(m, node)

    def _body(self, m: str, node: ast.AST) -> Body:
        b = Body(node.lineno)
        self._fill(m, node, b)
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            params = {(m, a.arg) for a in [*node.args.args, *node.args.kwonlyargs]}
            b.builds = bool(params & b.writes)
        return b

    def _fill(self, m: str, root: ast.AST, b: Body) -> None:
        for n in ast.walk(root):
            if isinstance(n, ast.Name):
                b.refs.add((m, n.id))
            elif isinstance(n, ast.Attribute):
                b.attrs.add(n.attr)
                if isinstance(n.value, ast.Name):
                    b.refs.add((m, f"{n.value.id}.{n.attr}"))
                elif isinstance(n.value, ast.Attribute) and isinstance(n.value.value, ast.Name):
                    b.refs.add((m, f"{n.value.value.id}.{n.value.attr}.{n.attr}"))
            elif isinstance(n, ast.Constant) and isinstance(n.value, str):
                if len(n.value) < 60:
                    b.strings.add(n.value)
                for verb, table in SQL.findall(n.value):
                    if table.lower() in self.table_names:
                        b.sql.add((table.lower(), verb.lower() not in ("from", "join")))
            elif isinstance(n, ast.Call):
                name = getattr(n.func, "id", getattr(n.func, "attr", ""))
                if isinstance(n.func, ast.Name):
                    b.writes.add((m, n.func.id))  # Model(...) builds a row
                elif isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
                    b.writes.add((m, f"{n.func.value.id}.{n.func.attr}"))
                if name not in ("select", "get"):
                    f = n.func.id if isinstance(n.func, ast.Name) else f"{n.func.value.id}.{n.func.attr}" if isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) else ""
                    b.passes |= {((m, f), (m, a.id)) for a in n.args if f and isinstance(a, ast.Name)}
                if name in DML and n.args:
                    a = n.args[0]
                    if isinstance(a, ast.Name):
                        b.writes.add((m, a.id))
                    elif isinstance(a, ast.Attribute) and isinstance(a.value, ast.Name):
                        b.writes.add((m, f"{a.value.id}.{a.attr}"))

    # ---- resolve
    def resolve(self, sym: Sym) -> Sym | None:
        """The definition behind a name, through imports and re-exports."""
        m, name = sym
        for _ in range(12):
            if (m, name) in self.bodies:
                return (m, name)
            head, _, rest = name.partition(".")
            target = self.aliases.get((m, head))
            if target is None:
                return (m, head) if rest and (m, head) in self.bodies else None
            tm, tn = target
            if tn == "":
                if not rest:
                    return None
                nm, nn = tm, rest
                while f"{nm}.{nn.split('.')[0]}" in self.mods and "." in nn:
                    first, _, nn = nn.partition(".")
                    nm = f"{nm}.{first}"
            else:
                nm, nn = tm, tn + (f".{rest}" if rest else "")
            if nm not in self.mods or (nm, nn) == (m, name):
                return None
            m, name = nm, nn
        return None

    def reach(self, start: Sym, stop: frozenset[str] = frozenset()) -> dict[Sym, int]:
        """Every symbol reached from `start`, with its number of steps. Modules in `stop` are not entered."""
        seen: dict[Sym, int] = {}
        classes: dict[Sym, int] = {}
        attrs: set[str] = set()
        todo = [(start, 0)]
        while todo:
            nxt = []
            for sym, d in todo:
                r = self.resolve(sym)
                if r is None or r in seen or r[0] in stop:
                    continue
                seen[r] = d
                b = self.bodies[r]
                attrs |= b.attrs
                nxt += [(s, d + 1) for s in b.refs]
                if r in self.methods:
                    classes[r] = d
                    nxt += [((r[0], f"{r[1]}.{x}"), d + 1) for x in ("__init__", "__enter__", "__call__") if x in self.methods[r]]
            for c, d in classes.items():
                nxt += [((c[0], f"{c[1]}.{x}"), d + 1) for x in self.methods[c] if x in attrs and (c[0], f"{c[1]}.{x}") not in seen]
            todo = nxt
        return seen

    def touched(self, syms) -> tuple[set[str], set[str]]:
        """(tables written, tables only read) by these symbols."""
        w, r = set(), set()
        for s in syms:
            b = self.bodies[s]
            for t, is_w in b.sql:
                (w if is_w else r).add(t)
            for ref in b.refs:
                d = self.resolve(ref)
                if d in self.tables:
                    r.add(self.tables[d])
            for ref in b.writes:
                d = self.resolve(ref)
                if d in self.tables:
                    w.add(self.tables[d])
            for fn, arg in b.passes:
                d = self.resolve(arg)
                if d in self.tables and (f := self.resolve(fn)) and self.bodies[f].builds:
                    w.add(self.tables[d])
        return w, r - w

    @cached_property
    def packages(self) -> dict[str, list[str]]:
        out = defaultdict(list)
        for m in self.mods:
            if m != "arp":
                out[self.guard.package_key(m)].append(m)
        return dict(out)
