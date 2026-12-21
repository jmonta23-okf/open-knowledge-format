#!/usr/bin/env python3
"""Deterministic coverage auditor and attester for educational OKF bundles.

Checks that every statutory criterion anchor (<a id="ac..."></a>) declared in
the curriculum catalog is covered by at least one active (non-deprecated)
Learning Activity's ``x-okfedu-covers-criteria`` list.

Uses only the Python standard library. Never calls an LLM or the network.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

_ANCHOR_RE = re.compile(r'<a\s+id=["\']([^"\']+)["\']\s*>\s*</a>')
_RESERVED = frozenset({"index.md", "log.md"})


def _parse_simple_frontmatter(text: str) -> dict[str, Any]:
    """Minimal YAML subset parser for type, status, and x-okfedu-covers-criteria."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {}
    meta: dict[str, Any] = {}
    i = 1
    while i < end:
        line = lines[i]
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            i += 1
            continue
        key, raw = m.group(1), m.group(2).strip()
        if key == "x-okfedu-covers-criteria":
            if raw.startswith("[") and raw.endswith("]"):
                inner = raw[1:-1].strip()
                meta[key] = (
                    [item.strip().strip('"').strip("'") for item in inner.split(",") if item.strip()]
                    if inner
                    else []
                )
            else:
                items: list[str] = []
                i += 1
                while i < end:
                    sub = lines[i]
                    sm = re.match(r"^\s+-\s+(.+?)\s*$", sub)
                    if not sm:
                        break
                    val = re.sub(r"\s+#.*$", "", sm.group(1)).strip().strip('"').strip("'")
                    if val:
                        items.append(val)
                    i += 1
                meta[key] = items
                continue
        elif key in ("type", "status"):
            val = re.sub(r"\s+#.*$", "", raw).strip().strip('"').strip("'")
            meta[key] = val
        i += 1
    return meta


def compute_coverage(catalog_file: Path, bundle_dir: Path) -> dict[str, Any]:
    """Compute a deterministic coverage receipt for a bundle."""
    catalog_bytes = catalog_file.read_bytes()
    catalog_sha256 = "sha256:" + hashlib.sha256(catalog_bytes).hexdigest()
    expected = sorted(set(_ANCHOR_RE.findall(catalog_bytes.decode("utf-8"))))

    active_activities: list[str] = []
    covered: set[str] = set()
    catalog_resolved = catalog_file.resolve()

    for md in sorted(bundle_dir.rglob("*.md")):
        rel = md.relative_to(bundle_dir)
        if md.name in _RESERVED or any(part.startswith(".") for part in rel.parts):
            continue
        if md.resolve() == catalog_resolved:
            continue
        meta = _parse_simple_frontmatter(md.read_text(encoding="utf-8"))
        if meta.get("type") != "Learning Activity":
            continue
        status = meta.get("status") or "stable"
        if status == "deprecated":
            continue
        active_activities.append(rel.as_posix())
        for cid in meta.get("x-okfedu-covers-criteria", []):
            covered.add(cid)

    expected_set = set(expected)
    covered_sorted = sorted(expected_set & covered)
    orphan_sorted = sorted(expected_set - covered)
    return {
        "catalog_sha256": catalog_sha256,
        "active_activities": active_activities,
        "covered_criteria": covered_sorted,
        "orphan_criteria": orphan_sorted,
        "ok": len(orphan_sorted) == 0,
    }


def attest(
    *,
    catalog_file: Path,
    bundle_dir: Path,
    receipt: dict[str, Any],
    claimed_orphan_criteria: list[str],
) -> dict[str, Any]:
    """Independently recompute coverage and verify a receipt + claimed verdict."""
    actual = compute_coverage(catalog_file, bundle_dir)
    if receipt.get("catalog_sha256") != actual["catalog_sha256"]:
        return {
            "ok": False,
            "reason": "receipt catalog_sha256 does not match catalog on disk",
            "details": {"expected": actual["catalog_sha256"], "got": receipt.get("catalog_sha256")},
        }
    if sorted(receipt.get("orphan_criteria", [])) != actual["orphan_criteria"]:
        return {
            "ok": False,
            "reason": "receipt orphan_criteria does not match recomputed coverage",
            "details": {"expected": actual["orphan_criteria"], "got": receipt.get("orphan_criteria")},
        }
    if sorted(claimed_orphan_criteria) != actual["orphan_criteria"]:
        return {
            "ok": False,
            "reason": "claimed orphan criteria do not match recomputed coverage",
            "details": {"expected": actual["orphan_criteria"], "claimed": claimed_orphan_criteria},
        }
    return {"ok": True, "reason": None, "details": actual}


if __name__ == "__main__":
    bundle_root = Path(__file__).resolve().parent.parent
    catalog = bundle_root / "01-curriculum-catalog.md"
    rcpt = compute_coverage(catalog, bundle_root)
    verdict = attest(
        catalog_file=catalog,
        bundle_dir=bundle_root,
        receipt=rcpt,
        claimed_orphan_criteria=rcpt["orphan_criteria"],
    )
    print(json.dumps(verdict, indent=2))
    raise SystemExit(0 if verdict["ok"] and not rcpt["orphan_criteria"] else 1)
