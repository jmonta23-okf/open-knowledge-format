#!/usr/bin/env python3
# Copyright 2026 Josep Montañà Piqué
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Deterministic coverage auditor and attester for educational OKF bundles.

Checks three invariants without calling an LLM or the network:
  1. Every statutory criterion anchor (<a id="ac..."></a>) in the catalog is
     covered by at least one active, human-reviewed Learning Activity.
  2. Every criterion ID claimed in ``x-okfedu-covers-criteria`` actually exists
     in the catalog (no dangling or invented criteria such as ``ac99``).
  3. Every active Learning Activity has a current ``human:`` verification
     event (``verified[].at >= generated.at``, per OKF v0.3 §5.3).

Uses only the Python standard library.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
from typing import Any

_ANCHOR_RE = re.compile(r'<a\s+id=["\']([^"\']+)["\']\s*>\s*</a>')
_RESERVED = frozenset({"index.md", "log.md"})
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    v = value.strip().strip('"').strip("'")
    try:
        if _DATE_RE.match(v):
            return datetime.fromisoformat(v + "T00:00:00+00:00")
        dt = datetime.fromisoformat(v.replace("Z", "+00:00").replace("z", "+00:00"))
        return dt if dt.tzinfo is not None else None
    except ValueError:
        return None


def _parse_inline_mapping(raw: str) -> dict[str, str]:
    inner = raw.strip().lstrip("{").rstrip("}")
    out: dict[str, str] = {}
    for key in ("by", "at"):
        m = re.search(rf'\b{key}:\s*(?:"([^"]*)"|\'([^\']*)\'|([^,\}}]+))', inner)
        if m:
            out[key] = (m.group(1) or m.group(2) or m.group(3) or "").strip()
    return out


def _parse_simple_frontmatter(text: str) -> dict[str, Any]:
    """Minimal stdlib YAML subset parser for OKF educational concepts."""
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
                    [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]
                    if inner
                    else []
                )
            else:
                items: list[str] = []
                i += 1
                while i < end:
                    sm = re.match(r"^\s+-\s+(.+?)\s*$", lines[i])
                    if not sm:
                        break
                    val = re.sub(r"\s+#.*$", "", sm.group(1)).strip().strip('"').strip("'")
                    if val:
                        items.append(val)
                    i += 1
                meta[key] = items
                continue
        elif key == "generated":
            if raw.startswith("{"):
                meta[key] = _parse_inline_mapping(raw)
            else:
                gen: dict[str, str] = {}
                i += 1
                while i < end and re.match(r"^\s+\S", lines[i]):
                    sm = re.match(r"^\s+(by|at):\s*(.+)$", lines[i])
                    if sm:
                        gen[sm.group(1)] = sm.group(2).strip().strip('"').strip("'")
                    i += 1
                meta[key] = gen
                continue
        elif key == "verified":
            if raw.startswith("{"):
                meta[key] = [_parse_inline_mapping(raw)]
            else:
                events: list[dict[str, str]] = []
                i += 1
                current: dict[str, str] | None = None
                while i < end and re.match(r"^\s+\S", lines[i]):
                    sub = lines[i]
                    if re.match(r"^\s+-\s*\{", sub):
                        events.append(_parse_inline_mapping(sub.split("-", 1)[1]))
                        current = None
                    elif re.match(r"^\s+-\s*(by|at):", sub):
                        sm = re.match(r"^\s+-\s*(by|at):\s*(.+)$", sub)
                        if sm:
                            current = {sm.group(1): sm.group(2).strip().strip('"').strip("'")}
                            events.append(current)
                    elif current is not None:
                        sm = re.match(r"^\s+(by|at):\s*(.+)$", sub)
                        if sm:
                            current[sm.group(1)] = sm.group(2).strip().strip('"').strip("'")
                    i += 1
                meta[key] = events
                continue
        elif key in ("type", "status"):
            val = re.sub(r"\s+#.*$", "", raw).strip().strip('"').strip("'")
            meta[key] = val
        i += 1
    return meta


def _is_human_reviewed(meta: dict[str, Any]) -> bool:
    """Apply OKF v0.3 §5.3 currency rule for ``human:`` verification events."""
    gen = meta.get("generated")
    gen_at_raw = gen.get("at") if isinstance(gen, dict) else None
    gen_at = _parse_ts(gen_at_raw)
    if gen_at_raw and gen_at is None:
        return False
    for ev in meta.get("verified", []):
        if not isinstance(ev, dict):
            continue
        by = ev.get("by", "")
        at = _parse_ts(ev.get("at"))
        if not by.startswith("human:") or at is None:
            continue
        if gen_at is None or at >= gen_at:
            return True
    return False


def compute_coverage(catalog_file: Path, bundle_dir: Path) -> dict[str, Any]:
    """Compute a deterministic coverage receipt for an educational OKF bundle."""
    catalog_bytes = catalog_file.read_bytes()
    catalog_sha256 = "sha256:" + hashlib.sha256(catalog_bytes).hexdigest()
    expected = sorted(set(_ANCHOR_RE.findall(catalog_bytes.decode("utf-8"))))

    active_activities: list[str] = []
    unverified_activities: list[str] = []
    claimed_criteria: set[str] = set()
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
        rel_str = rel.as_posix()
        active_activities.append(rel_str)
        if not _is_human_reviewed(meta):
            unverified_activities.append(rel_str)
            continue
        for cid in meta.get("x-okfedu-covers-criteria", []):
            claimed_criteria.add(cid)

    expected_set = set(expected)
    covered_sorted = sorted(expected_set & claimed_criteria)
    orphan_sorted = sorted(expected_set - claimed_criteria)
    unknown_sorted = sorted(claimed_criteria - expected_set)
    ok = (
        len(orphan_sorted) == 0
        and len(unknown_sorted) == 0
        and len(unverified_activities) == 0
    )
    return {
        "catalog_sha256": catalog_sha256,
        "active_activities": active_activities,
        "unverified_activities": unverified_activities,
        "covered_criteria": covered_sorted,
        "orphan_criteria": orphan_sorted,
        "unknown_criteria": unknown_sorted,
        "ok": ok,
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
    for field in ("orphan_criteria", "unknown_criteria", "unverified_activities"):
        if sorted(receipt.get(field, [])) != actual[field]:
            return {
                "ok": False,
                "reason": f"receipt {field} does not match recomputed coverage",
                "details": {"expected": actual[field], "got": receipt.get(field)},
            }
    if sorted(claimed_orphan_criteria) != actual["orphan_criteria"]:
        return {
            "ok": False,
            "reason": "claimed orphan criteria do not match recomputed coverage",
            "details": {"expected": actual["orphan_criteria"], "claimed": claimed_orphan_criteria},
        }
    if not actual["ok"]:
        return {
            "ok": False,
            "reason": "coverage gate failed (orphan, unknown, or unverified activities present)",
            "details": actual,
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
    raise SystemExit(0 if verdict["ok"] else 1)
