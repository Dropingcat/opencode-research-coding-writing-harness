#!/usr/bin/env python3
"""
verify_chain.py — Верификация hash-целостности EventEnvelope chain.

Читает .dom-memory директорию (или другую, переданную аргументом),
проверяет hash-связность цепочки событий. fail-open: только отчёт.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def verify_chain(dom_memory_dir: Path) -> dict:
    """
    Проверяет hash-связность цепочки событий.

    Returns:
        dict: {"chain": "OK"|"BROKEN"|"EMPTY", "events": n, "error": str|None}
    """
    events_file = dom_memory_dir / "events" / "events.jsonl"

    if not events_file.exists():
        return {"chain": "EMPTY", "events": 0, "error": f"{events_file} not found"}

    prev_hash = ""
    count = 0
    broken = 0

    for line in events_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
            event_hash = event.get("hash", "")
            expected = hashlib.sha256(
                (
                    json.dumps(event.get("body", event), sort_keys=True)
                    + prev_hash
                ).encode("utf-8")
            ).hexdigest()

            if event_hash and event_hash != expected:
                broken += 1

            prev_hash = event_hash or expected
            count += 1
        except (json.JSONDecodeError, KeyError):
            broken += 1

    status = "OK" if broken == 0 else "BROKEN"
    return {
        "chain": status,
        "events": count,
        "broken_links": broken,
    }


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".dom-memory")
    result = verify_chain(target)

    print(f"verify_chain: {result['chain']}")
    print(f"  events: {result['events']}")
    if result["broken_links"]:
        print(f"  broken links: {result['broken_links']}")
    if result.get("error"):
        print(f"  error: {result['error']}")

    return 1 if result["chain"] == "BROKEN" else 0


if __name__ == "__main__":
    sys.exit(main())