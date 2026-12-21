---
okf_version: "0.3"
title: Educational Curriculum — Two-Layer Graph (Sample Bundle)
description: "Minimal OKF v0.3 bundle pairing a normative curriculum catalog with classroom learning activities and a deterministic coverage audit. Demonstrates x-okfedu-* extensions, file-relative catalog links, Attested Computation, and the status: deprecated + superseded_by lifecycle."
license: CC-BY-4.0
---

# Concepts

- [00 — Legacy unit](00-legacy-unit.md) — Retired unit under a previous vocational framework.
- [01 — Curriculum catalog](01-curriculum-catalog.md) — Normative learning outcomes and assessment criteria from the official decree.
- [02 — Learning activity](02-learning-activity.md) — Agent-drafted, teacher-verified classroom lab with dual-track AI transparency metadata.
- [03 — Coverage audit](03-coverage-audit.md) — Deterministic `Attested Computation` verifying catalog criteria coverage.

# Assets

- [attesters/audit_coverage.py](attesters/audit_coverage.py) — Standard-library coverage auditor and attester (no LLM).

# How to read this bundle

1. Start at the [curriculum catalog](01-curriculum-catalog.md): it is the read-only normative layer.
2. Read the [learning activity](02-learning-activity.md) to see how a classroom lab cites the catalog with file-relative links, `x-okfedu-covers-criteria`, and dual-track AI levels.
3. Open the [legacy unit](00-legacy-unit.md) to see the `status: deprecated` + `superseded_by` law-transition pattern.
4. Run `python3 attesters/audit_coverage.py` (documented in [03 — Coverage audit](03-coverage-audit.md)) to verify there are no orphan criteria.
