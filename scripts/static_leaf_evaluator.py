#!/usr/bin/env python3
"""scripts/static_leaf_evaluator.py — детерминированная AST-оценка листьев (Level-0).

Зависимости: stdlib Python 3.11+. PyYAML — только если передан YAML-конфиг.

Инварианты:
  I1 детерминизм: один вход -> один выход (порядок findings стабилен);
  I2 без замалчивания: подавление возможно только с reason, иначе waiver_errors;
  I3 fail-open: exit 0 по умолчанию; ненулевой код только при --strict;
  I4 без двойного счёта: вложенные функции/классы исключены из метрик родителя.
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterator, Sequence

SCHEMA_VERSION = "leaf-eval/2"
AXIS_OF = {"A": "sig", "B": "wire", "C": "block", "P": "block", "W": "block"}
DEFAULT_WEIGHTS = {"sig": 0.30, "wire": 0.25, "block": 0.45}
BLOCKER_PENALTY = {0: 0.0, 1: 0.10, 2: 0.40, 3: 0.90}

KNOWN_CODES = {
    "A1", "A2", "A3", "A4", "A5", "A6",
    "B1", "B2", "B3", "B4", "B5",
    "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "P0", "W0"
}
LOG_CALLS = {"debug", "info", "warning", "warn", "error", "critical", "exception",
             "write", "log_record", "tell_agent", "print"}
SIDE_EFFECT_CALLS = {"insert", "append", "mkdir", "write_text", "write_bytes", "remove",
                     "unlink", "replace", "chdir", "putenv", "system", "popen", "run",
                     "print", "exit", "rmdir"}
DIR_FUNC = re.compile(r"#\s*leaf-eval:\s*allow-([A-Za-z0-9,\s]+?)(?:\s+reason=(.*))?\s*$")
DIR_FILE = re.compile(r"#\s*leaf-eval-file:\s*allow-([A-Za-z0-9,\s]+?)(?:\s+reason=(.*))?\s*$")


@dataclass(frozen=True)
class Finding:
    code: str
    msg: str
    penalty: float
    blocker: int = 0
    lineno: int = 0
    @property
    def axis(self) -> str:
        return AXIS_OF.get(self.code[0], "block")


@dataclass
class LeafEvaluation:
    file: str
    qualname: str
    lineno: int
    n_nodes: int = 0
    cc: int = 1
    sig_score: float = 1.0
    wiring_score: float = 1.0
    block_score: float = 1.0
    score: float = 1.0
    blocker: int = 0
    findings: list[dict] = field(default_factory=list)
    waived: list[dict] = field(default_factory=list)
    waiver_errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["schema"] = SCHEMA_VERSION
        return d


def own_nodes(func: ast.AST) -> Iterator[ast.AST]:
    """Узлы тела функции БЕЗ тел вложенных функций/классов/лямбд."""
    stack: list[ast.AST] = list(getattr(func, "body", []))
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def annotation_nodes(func: ast.FunctionDef | ast.AsyncFunctionDef) -> Iterator[ast.AST]:
    parts: list[ast.AST] = []
    a = func.args
    for arg in [*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg]:
        if arg is not None and arg.annotation is not None:
            parts.append(arg.annotation)
    if func.returns is not None:
        parts.append(func.returns)
    for p in parts:
        yield from ast.walk(p)


def iter_functions(tree: ast.Module) -> Iterator[tuple[ast.AST, str]]:
    def walk(body: Sequence[ast.stmt], prefix: str) -> Iterator[tuple[ast.AST, str]]:
        for stmt in body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qn = f"{prefix}{stmt.name}"
                yield stmt, qn
                yield from walk(stmt.body, f"{qn}.<locals>.")
            elif isinstance(stmt, ast.ClassDef):
                yield from walk(stmt.body, f"{prefix}{stmt.name}.")
            else:
                for child in ast.iter_child_nodes(stmt):
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        yield from walk([child], prefix)
    yield from walk(tree.body, "")


def check_signature(func: ast.FunctionDef | ast.AsyncFunctionDef) -> list[Finding]:
    out: list[Finding] = []
    a = func.args
    positional = [*a.posonlyargs, *a.args]
    for arg in [*positional, *a.kwonlyargs]:
        if arg.arg in ("self", "cls"):
            continue
        if arg.annotation is None:
            out.append(Finding("A1", f"аргумент '{arg.arg}' без type hint", 0.15, 0, arg.lineno))
    for node in annotation_nodes(func):
        if (isinstance(node, ast.Name) and node.id == "Any") or \
           (isinstance(node, ast.Attribute) and node.attr == "Any"):
            out.append(Finding("A2", "typing.Any в аннотации", 0.20, 0, getattr(node, "lineno", 0)))
    if func.returns is None:
        out.append(Finding("A3", "нет аннотации return", 0.15, 0, func.lineno))
    if not (func.body and isinstance(func.body[0], ast.Expr)
            and isinstance(func.body[0].value, ast.Constant)
            and isinstance(func.body[0].value.value, str)):
        out.append(Finding("A4", "нет docstring", 0.10, 0, func.lineno))
    if a.vararg:
        out.append(Finding("A5", f"*{a.vararg.arg} снижает строгость контракта", 0.10, 0, func.lineno))
    if a.kwarg:
        out.append(Finding("A5", f"**{a.kwarg.arg} снижает строгость контракта", 0.10, 0, func.lineno))
    n = len(positional) + len(a.kwonlyargs)
    if n > 5:
        out.append(Finding("A6", f"{n} аргументов (>5)", 0.05 * (n - 5), 0, func.lineno))
    return out


def check_wiring(nodes: Sequence[ast.AST]) -> list[Finding]:
    out: list[Finding] = []
    for node in nodes:
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            kw = "global" if isinstance(node, ast.Global) else "nonlocal"
            out.append(Finding("B1", f"'{kw} {', '.join(node.names)}' — скрытое состояние", 0.25, 1, node.lineno))
        if isinstance(node, ast.ImportFrom) and any(al.name == "*" for al in node.names):
            out.append(Finding("B2", f"from {node.module} import *", 0.20, 1, node.lineno))
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) \
                and node.value.id == "os" and node.attr == "environ":
            out.append(Finding("B3", "прямое чтение os.environ", 0.10, 0, node.lineno))
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) \
                and node.value.id == "sys" and node.attr == "argv":
            out.append(Finding("B4", "sys.argv внутри функции", 0.15, 0, node.lineno))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "input":
            out.append(Finding("B4", "input() внутри функции", 0.15, 0, node.lineno))
    return out


def check_module_side_effects(tree: ast.Module) -> list[Finding]:
    out: list[Finding] = []
    for stmt in tree.body:
        if isinstance(stmt, (ast.Import, ast.ImportFrom, ast.FunctionDef,
                             ast.AsyncFunctionDef, ast.ClassDef, ast.AnnAssign)):
            continue
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            continue
        if isinstance(stmt, ast.If):
            test = ast.dump(stmt.test)
            if "__name__" in test and "__main__" in test:
                continue
        for node in ast.walk(stmt):
            if isinstance(node, ast.Call):
                name = node.func.attr if isinstance(node.func, ast.Attribute) else \
                    (node.func.id if isinstance(node.func, ast.Name) else "")
                if name in SIDE_EFFECT_CALLS:
                    out.append(Finding("B5", f"сайд-эффект на уровне модуля: {name}()", 0.10, 0, node.lineno))
                    break
    return out


def _is_broad(node: ast.expr | None) -> bool:
    if isinstance(node, ast.Name):
        return node.id in ("Exception", "BaseException")
    if isinstance(node, ast.Tuple):
        return any(isinstance(e, ast.Name) and e.id in ("Exception", "BaseException") for e in node.elts)
    return False


def _has_signal(body: Sequence[ast.stmt]) -> bool:
    for stmt in body:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Raise):
                return True
            if isinstance(node, ast.Call):
                name = node.func.attr if isinstance(node.func, ast.Attribute) else \
                    (node.func.id if isinstance(node.func, ast.Name) else "")
                if name in LOG_CALLS:
                    return True
    return False


def _max_depth(body: Sequence[ast.stmt], depth: int = 1) -> int:
    best = depth
    for stmt in body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for attr in ("body", "orelse", "finalbody", "handlers"):
            child = getattr(stmt, attr, None)
            if isinstance(child, list) and child:
                best = max(best, _max_depth(child, depth + 1))
    return best


def check_blocks(func: ast.FunctionDef | ast.AsyncFunctionDef,
                 nodes: Sequence[ast.AST]) -> tuple[list[Finding], int]:
    out: list[Finding] = []
    cc = 1
    for node in nodes:
        if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)):
            cc += 1
        elif isinstance(node, ast.BoolOp):
            cc += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            cc += 1 + len(node.ifs)
    if cc > 7:
        out.append(Finding("C1", f"цикломатическая сложность = {cc} (>7)", 0.10 * (cc - 7), 0, func.lineno))
    for node in nodes:
        if not isinstance(node, ast.ExceptHandler):
            continue
        if node.type is None:
            out.append(Finding("C2", "bare 'except:' — перехватывает всё, включая KeyboardInterrupt", 0.30, 3, node.lineno))
        elif _is_broad(node.type) and not _has_signal(node.body):
            out.append(Finding("C3", "широкий except без логирования/проброса", 0.15, 1, node.lineno))
        if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
            out.append(Finding("C4", "'pass' в except — молчаливое проглатывание", 0.25, 2, node.lineno))
    depth = _max_depth(func.body)
    if depth > 4:
        out.append(Finding("C5", f"глубина вложенности = {depth} (>4)", 0.05 * (depth - 4), 0, func.lineno))
    n_nodes = len(nodes)
    if n_nodes > 80:
        out.append(Finding("C6", f"размер тела = {n_nodes} AST-узлов (>80)", 0.10 * ((n_nodes - 80) // 20 + 1), 0, func.lineno))
    has_return = any(isinstance(n, ast.Return) and n.value is not None for n in nodes)
    returns_none = isinstance(func.returns, ast.Constant) and func.returns.value is None
    if func.returns is not None and not returns_none and not has_return:
        out.append(Finding("C7", "аннотация return есть, return со значением отсутствует", 0.20, 0, func.lineno))
    for node in nodes:
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Name):
            out.append(Finding("C8", f"'raise {node.exc.id}' без сообщения", 0.05, 0, node.lineno))
    return out, cc


def _parse_codes(raw: str) -> list[str]:
    return [c.strip().upper() for c in raw.split(",") if c.strip()]


def collect_directives(source: str) -> tuple[dict[int, dict[str, str]], dict[str, str], list[str]]:
    per_line: dict[int, dict[str, str]] = {}
    file_w: dict[str, str] = {}
    errors: list[str] = []
    for i, line in enumerate(source.splitlines(), start=1):
        for rx, sink in ((DIR_FILE, "file"), (DIR_FUNC, "line")):
            m = rx.search(line)
            if not m:
                continue
            codes, reason = _parse_codes(m.group(1)), (m.group(2) or "").strip()
            for code in codes:
                if code not in KNOWN_CODES:
                    errors.append(f"L{i}: неизвестный код директивы {code}")
                    continue
                if not reason:
                    errors.append(f"L{i}: allow-{code} без reason= — директива отклонена (контракт 09)")
                    continue
                if sink == "file":
                    file_w[code] = reason
                else:
                    per_line.setdefault(i, {})[code] = reason
    return per_line, file_w, errors


def waivers_for_function(func: ast.AST, per_line: dict[int, dict[str, str]],
                         file_w: dict[str, str], path_rules: dict[str, str]) -> dict[str, str]:
    merged = dict(file_w)
    merged.update(path_rules)
    start = min([getattr(d, "lineno", func.lineno) for d in getattr(func, "decorator_list", [])] + [func.lineno])
    for ln in range(max(1, start - 6), start + 1):
        merged.update(per_line.get(ln, {}))
    return merged


def _score(findings: Sequence[Finding], weights: dict[str, float]) -> tuple[float, float, float, float, int]:
    per_axis = {"sig": 0.0, "wire": 0.0, "block": 0.0}
    blocker = 0
    for f in findings:
        per_axis[f.axis] += f.penalty
        blocker = max(blocker, f.blocker)
    sig = max(0.0, 1.0 - per_axis["sig"])
    wire = max(0.0, 1.0 - per_axis["wire"])
    block = max(0.0, 1.0 - per_axis["block"])
    base = weights["sig"] * sig + weights["wire"] * wire + weights["block"] * block
    return sig, wire, block, max(0.0, base * (1.0 - BLOCKER_PENALTY[blocker])), blocker


class LeafEvaluator:
    def __init__(self, weights: dict[str, float] | None = None, config_rules: Sequence[dict] = ()):
        w = dict(weights or DEFAULT_WEIGHTS)
        total = sum(w.values())
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"сумма весов осей должна быть 1.0, получено {total}")
        self.weights = w
        self.config_rules = list(config_rules)

    def _path_rules(self, path: str) -> dict[str, str]:
        out: dict[str, str] = {}
        for rule in self.config_rules:
            if fnmatch.fnmatch(path.replace("\\", "/"), rule.get("path", "*")):
                reason = (rule.get("reason") or "").strip()
                if not reason:
                    continue
                for code in rule.get("allow", []):
                    out[str(code).upper()] = f"[config] {reason}"
        return out

    def evaluate_file(self, path: Path) -> list[LeafEvaluation]:
        rel = str(path)
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=rel)
        except (SyntaxError, UnicodeDecodeError, OSError) as exc:
            ev = LeafEvaluation(file=rel, qualname="<parse-error>", lineno=0)
            ev.findings = [asdict(Finding("P0", f"{type(exc).__name__}: {exc}", 1.0, 3, 0))]
            ev.sig_score = ev.wiring_score = ev.block_score = ev.score = 0.0
            ev.blocker = 3
            return [ev]
        per_line, file_w, dir_errors = collect_directives(source)
        path_rules = self._path_rules(rel)
        results: list[LeafEvaluation] = []
        mod_findings = check_module_side_effects(tree)
        if mod_findings:
            results.append(self._assemble(rel, "<module>", 0, mod_findings, len(tree.body), 1,
                                          {**file_w, **path_rules}, dir_errors))
        for func, qn in iter_functions(tree):
            nodes = list(own_nodes(func))
            findings = check_signature(func) + check_wiring(nodes) + check_blocks(func, nodes)[0]
            cc = check_blocks(func, nodes)[1]
            waivers = waivers_for_function(func, per_line, file_w, path_rules)
            results.append(self._assemble(rel, qn, func.lineno, findings, len(nodes), cc, waivers, dir_errors))
        return results

    def _assemble(self, file: str, qualname: str, lineno: int,
                  findings: Sequence[Finding], n_nodes: int, cc: int,
                  waivers: dict[str, str], dir_errors: Sequence[str]) -> LeafEvaluation:
        active: list[Finding] = []
        waived: list[dict] = []
        for f in findings:
            if f.code in waivers:
                d = asdict(f)
                d["waiver_reason"] = waivers[f.code]
                waived.append(d)
            else:
                active.append(f)
        active.sort(key=lambda f: (f.code, f.lineno, f.msg))
        waived.sort(key=lambda d: (d["code"], d["lineno"]))
        sig, wire, block, score, blocker = _score(active, self.weights)
        return LeafEvaluation(
            file=file, qualname=qualname, lineno=lineno, n_nodes=n_nodes, cc=cc,
            sig_score=round(sig, 4), wiring_score=round(wire, 4),
            block_score=round(block, 4), score=round(score, 4), blocker=blocker,
            findings=[asdict(f) for f in active], waived=waived,
            waiver_errors=list(dir_errors),
        )


def format_report(evals: Sequence[LeafEvaluation], top_n: int = 10) -> str:
    if not evals:
        return "Нет объектов для оценки."
    ordered = sorted(evals, key=lambda e: (e.score, e.file, e.lineno))
    avg = sum(e.score for e in evals) / len(evals)
    lines = ["=" * 72, f"LEAF EVALUATION ({SCHEMA_VERSION})", "=" * 72,
             f"объектов: {len(evals)}   средний score: {avg:.3f}   "
             f"B3: {sum(e.blocker == 3 for e in evals)}   B2: {sum(e.blocker == 2 for e in evals)}   "
             f"B1: {sum(e.blocker == 1 for e in evals)}", ""]
    for e in ordered[:top_n]:
        lines.append(f"\n[{e.score:.3f}] B={e.blocker}  {e.file}:{e.lineno} {e.qualname}  (cc={e.cc}, nodes={e.n_nodes})")
        lines.append(f"    sig={e.sig_score:.2f} wire={e.wiring_score:.2f} block={e.block_score:.2f}")
        for f in e.findings[:6]:
            lines.append(f"    • {f['code']} L{f['lineno']}: {f['msg']}")
        if len(e.findings) > 6:
            lines.append(f"    … ещё {len(e.findings) - 6}")
        for w in e.waived[:3]:
            lines.append(f"    (w) {w['code']}: {w['waiver_reason']}")
        for err in e.waiver_errors[:2]:
            lines.append(f"    ! {err}")
    return "\n".join(lines)


def to_dendroid_json(evals: Sequence[LeafEvaluation]) -> dict:
    return {
        "schema": SCHEMA_VERSION,
        "weights": None,
        "leaves": [e.to_dict() for e in evals]
    }


def load_config(path: Path | None) -> tuple[dict[str, float], list[dict]]:
    if path is None:
        return dict(DEFAULT_WEIGHTS), []
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".yaml", ".yml"):
        import yaml
        data = yaml.safe_load(text) or {}
    else:
        data = json.loads(text)
    weights = {**DEFAULT_WEIGHTS, **(data.get("axis_weights") or {})}
    return weights, list(data.get("waivers") or [])


def main(argv: Sequence[str] | None = None) -> int:
    # Fix Windows cp1251 encoding for Unicode output
    if sys.stdout.encoding and sys.stdout.encoding.lower().startswith("cp"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="AST-оценка листьев дендроида (Level-0)")
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--json", action="store_true")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--config", type=Path, default=None)
    p.add_argument("--strict", action="store_true", help="ненулевой exit при нарушении порогов")
    p.add_argument("--min-avg", type=float, default=0.60)
    p.add_argument("--max-blocker", type=int, default=2)
    args = p.parse_args(argv)
    try:
        weights, rules = load_config(args.config)
        evaluator = LeafEvaluator(weights, rules)
    except Exception as exc:
        print(f"leaf-eval: config error {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2 if args.strict else 0
    evals: list[LeafEvaluation] = []
    for path in args.paths:
        files = sorted(path.rglob("*.py")) if path.is_dir() else ([path] if path.is_file() else [])
        if not files:
            print(f"leaf-eval: skip {path}", file=sys.stderr)
        for f in files:
            evals.extend(evaluator.evaluate_file(f))
    if args.json:
        print(json.dumps(to_dendroid_json(evals), ensure_ascii=False, indent=2))
    else:
        print(format_report(evals, args.top))
    if args.strict and evals:
        avg = sum(e.score for e in evals) / len(evals)
        worst = max(e.blocker for e in evals)
        if avg < args.min_avg or worst > args.max_blocker:
            print(f"leaf-eval: GATE BREACH avg={avg:.3f} worst_blocker={worst}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())