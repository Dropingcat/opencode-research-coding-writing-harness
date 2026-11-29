#!/usr/bin/env python3
"""scripts/leaf_gate.py — CI-гейт для AST Leaf Evaluator.

Читает leaves.json (--json вывод static_leaf_evaluator.py), проверяет
средний score и максимальный blocker. По умолчанию advisory (exit 0).
--strict только на защищённой ветке (main/master).

Использование:
  python scripts/static_leaf_evaluator.py hooks/ --json > .dom-memory/leaves.json
  python scripts/leaf_gate.py .dom-memory/leaves.json
  python scripts/leaf_gate.py .dom-memory/leaves.json --strict --min-score 0.60
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CI gate for AST Leaf Evaluator")
    p.add_argument("leaves_json", type=Path, help="JSON output from static_leaf_evaluator.py --json")
    p.add_argument("--min-avg", type=float, default=0.60, help="minimum average score (default 0.60)")
    p.add_argument("--max-blocker", type=int, default=2, help="maximum allowed blocker level (default 2)")
    p.add_argument("--strict", action="store_true", help="exit 1 on breach (default: advisory only)")
    args = p.parse_args(argv)

    if not args.leaves_json.exists():
        print(f"leaf_gate: SKIPPED — {args.leaves_json} not found")
        return 0

    data = json.loads(args.leaves_json.read_text(encoding="utf-8"))
    leaves = data.get("leaves", [])
    if not leaves:
        print(f"leaf_gate: no leaves to evaluate")
        return 0

    avg = sum(l.get("score", 0.0) for l in leaves) / len(leaves)
    worst = max(l.get("blocker", 0) for l in leaves)
    worst_name = max((l for l in leaves), key=lambda l: l.get("blocker", 0)).get("qualname", "?")
    total_nodes = sum(l.get("n_nodes", 0) for l in leaves)

    lines = [
        f"leaf_gate: {len(leaves)} functions, {total_nodes} AST nodes",
        f"  avg_score: {avg:.3f}  (threshold: {args.min_avg})",
        f"  worst_blocker: B={worst} at {worst_name}  (max allowed: {args.max_blocker})",
    ]

    breaches = []
    if avg < args.min_avg:
        breaches.append(f"avg score {avg:.3f} < {args.min_avg}")
    if worst > args.max_blocker:
        breaches.append(f"blocker B={worst} > {args.max_blocker} at {worst_name}")

    if breaches:
        lines.append(f"  BREACHES: {'; '.join(breaches)}")
        if args.strict:
            lines.append("  VERDICT: FAIL (exiting 1)")
            print("\n".join(lines))
            return 1
        else:
            lines.append("  VERDICT: ADVISORY (not blocking — use --strict to enforce)")
    else:
        lines.append("  VERDICT: PASS")

    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())