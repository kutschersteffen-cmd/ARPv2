"""Reads the frontend: which file imports which, which API route a file calls, which screen an address opens."""
from __future__ import annotations

import re
from pathlib import Path

IMPORT = re.compile(r"""(?:from\s+|import\(\s*|^import\s+)["'](\.[^"']+)["']""", re.M)
TYPED = re.compile(r"""\.(GET|POST|PUT|PATCH|DELETE)\(\s*["'`](/api/[^"'`]+)["'`]""")
LITERAL = re.compile(r"""["'`](?:\$\{API_BASE\})?(/api/(?:\$\{(?:[^{}`]|\{[^}]*\})*\}|[^"'`$])+)""")
METHOD = re.compile(r"""(?:method:\s*|jsonBody\(\s*)["'](POST|PUT|PATCH|DELETE)["']""")
BARREL = re.compile(r"""export const (\w+) = lazy\(\(\) => import\(["']([^"']+)["']\)""")


def norm(path: str) -> str:
    path = re.sub(r"\$\{(?:[^{}]|\{[^}]*\})*\}", "{}", path)
    path = re.sub(r"\{[^}]*\}", "{}", path.split("?")[0])
    return re.sub(r"(?<=[^/])\{\}$", "", path).rstrip("/")  # `/api/outputs${query}` is `/api/outputs`


def expand(text: str) -> str:
    """A path kept in a constant (`const V = "/api/..."`) written out where the file uses it."""
    for name, path in re.findall(r"""^(?:export )?const ([A-Z_]+) = ["'`](/api/[^"'`]+)["'`]""", text, re.M):
        text = text.replace("${" + name + "}", path)
        text = re.sub(rf"(\.(?:GET|POST|PUT|PATCH|DELETE)\(\s*){name}\b", lambda m, path=path: f'{m[1]}"{path}"', text)
    return text


class Frontend:
    def __init__(self, repo: Path):
        self.src = repo / "frontend/src"
        self.repo = repo
        self.text = {p: expand(p.read_text(encoding="utf-8")) for ext in ("*.ts", "*.tsx") for p in self.src.rglob(ext)
                     if ".test." not in p.name and p.name != "schema.gen.ts"}
        self.imports = {p: self._imports(p) for p in self.text}
        self.client = self.src / "api/client.ts"
        self.members = self._members()
        self.calls = {p: self._calls(p) for p in self.text if p != self.client}

    def rel(self, p: Path) -> str:
        return str(p.relative_to(self.repo))

    def resolve(self, base: Path, spec: str) -> Path | None:
        t = (base.parent / spec).resolve()
        for c in (t, Path(f"{t}.ts"), Path(f"{t}.tsx"), t / "index.ts", t / "index.tsx"):
            if c in self.text:
                return c
        return None

    def _imports(self, p: Path) -> list[Path]:
        return [r for s in IMPORT.findall(self.text[p]) if (r := self.resolve(p, s))]

    def _members(self) -> dict[str, set[tuple[str, str]]]:
        """`api.<name>` or `api.<group>.<name>` -> {(method, path)}."""
        lines = self.text[self.client].split("export const api = {", 1)[1].splitlines()
        blocks: dict[str, list[str]] = {}
        group = key = None
        for ln in lines:
            if m := re.match(r"  (\w+):", ln):
                group = m[1] if ln.rstrip().endswith("{") and "=>" not in ln else None
                key = m[1]
            elif group and (m := re.match(r"    (\w+):", ln)):
                key = f"{group}.{m[1]}"
            if key:
                blocks.setdefault(key, []).append(ln)
        out = {}
        for k, b in blocks.items():
            t = "\n".join(b)
            typed = {(m, norm(p)) for m, p in TYPED.findall(t)}
            known = {p for _, p in typed}
            m = METHOD.search(t)
            out[k] = typed | {(m[1] if m else "GET", norm(p)) for p in LITERAL.findall(t) if norm(p) not in known}
        return out

    def _calls(self, p: Path) -> dict[tuple[str, str], str]:
        """(method, path) -> how the file calls it."""
        t, out = self.text[p], {}
        for m, path in TYPED.findall(t):
            out[(m, norm(path))] = "typedApi"
        for a, b in re.findall(r"\bapi\s*\.\s*(\w+)(?:\s*\.\s*(\w+))?", t):
            k = f"{a}.{b}" if f"{a}.{b}" in self.members else a
            for c in self.members.get(k, ()):
                out.setdefault(c, f"api.{k}")
        known = {x for _, x in out}
        for path in LITERAL.findall(t):
            if norm(path) not in known:
                out.setdefault(("*", norm(path)), "direct")
        return out

    def _callers(self, p: Path, want: str) -> set[str]:
        """The exports or members of a file whose code names the route."""
        out, name, member = set(), "", ""
        for ln in self.text[p].splitlines():
            if m := re.match(r"export (?:async )?(?:const|function) (\w+)", ln):
                name, member = m[1], ""
            elif m := re.match(r"  (\w+): ", ln):
                member = m[1]
            if any(norm(x) == want for x in LITERAL.findall(ln)):
                out.add(member or name)
        return out - {""}

    def chain(self, screen: Path, method: str, path: str) -> list[Path] | None:
        """The shortest import path from a screen to the file that calls the route, if possible through a file that uses the
        very function that calls it (one `api.ts` serves many routes)."""
        return self._chain(screen, method, path, True) or self._chain(screen, method, path, False)

    def _chain(self, screen: Path, method: str, path: str, strict: bool) -> list[Path] | None:
        want, seen, todo = norm(path), {screen: None}, [screen]
        while todo:
            nxt = []
            for p in todo:
                if any(c in self.calls.get(p, {}) for c in ((method, want), ("*", want))):
                    out = [p]
                    while (p := seen[p]) is not None:
                        out.append(p)
                    return out[::-1]
                for q in self.imports[p]:
                    if q not in seen and q.name != "App.tsx":
                        calls = any(c in self.calls.get(q, {}) for c in ((method, want), ("*", want)))
                        if strict and calls and not any(re.search(rf"\b{n}\b", self.text[p]) for n in self._callers(q, want)):
                            continue
                        seen[q] = p
                        nxt.append(q)
            todo = nxt
        return None

    def how(self, p: Path, method: str, path: str) -> str:
        c = self.calls[p]
        return c.get((method, norm(path))) or c[("*", norm(path))]

    def closure(self, start: Path) -> set[Path]:
        seen, todo = {start}, [start]
        while todo:
            for q in self.imports[todo.pop()]:
                if q not in seen:
                    seen.add(q)
                    todo.append(q)
        return seen

    def components(self) -> dict[str, Path]:
        """Component name -> file, through the domain barrels."""
        out = {}
        for p, t in self.text.items():
            if p.name == "index.ts" and "features" in p.parts:
                for name, spec in BARREL.findall(t):
                    if r := self.resolve(p, spec):
                        out[name] = r
        app = self.src / "App.tsx"
        for names, spec in re.findall(r"import \{([^}]+)\} from [\"'](\.[^\"']+)[\"']", self.text[app]):
            r = self.resolve(app, spec)
            if r and r.name != "index.ts":
                for n in names.split(","):
                    out.setdefault(n.replace("type ", "").strip(), r)
        for names, spec in ((n, s) for p, t in self.text.items() if p.name == "index.ts"
                            for n, s in [(a, (p, b)) for a, b in re.findall(r"export \{([^}]+)\} from [\"'](\.[^\"']+)[\"']", t)]):
            r = self.resolve(*spec)
            for n in names.split(","):
                if r:
                    out.setdefault(n.strip().split(" as ")[-1], r)
        return out

    def screens(self) -> tuple[dict[str, str], list[tuple[str, str, Path]]]:
        """Labels of the addresses, and (address, component, file) as App.tsx mounts them."""
        t = self.text[self.src / "App.tsx"]
        labels = dict(re.findall(r'\{ id: "(\w+)", label: "([^"]+)" \}', t.split("] as const", 1)[0]))
        comp = self.components()
        out, current = [], None
        flags = dict(re.findall(r'const (\w+) = active === "(\w+)"', t))
        for ln in t.split("<Suspense", 1)[-1].splitlines():
            only = re.search(r'\{active === "(\w+)" \? <(\w+)', ln)  # one screen of a shared shell
            if only and only[2] in comp:
                out.append((f"#/{only[1]}", only[2], comp[only[2]]))
                continue
            if m := re.search(r'active === "(\w+)"', ln) or re.match(r"\s*\{(\w+) && \($", ln):
                current = flags.get(m[1], m[1])
            sub = re.search(r'route\.params\[0\] === "([\w-]+)"', ln)
            names = [x for x in re.findall(r"<([A-Z]\w+)[ />]", ln) if re.search(r"/(pages|features)/", str(comp.get(x)))]
            for x in names if current else ():
                addr = f"#/{current}" + (f"/{sub[1]}" if sub and len(names) == 1 else "")
                if (addr, x, comp[x]) not in out and x != "ThemeLabNav" and "Landing" not in x:
                    out.append((addr, x, comp[x]))
        return labels, out
