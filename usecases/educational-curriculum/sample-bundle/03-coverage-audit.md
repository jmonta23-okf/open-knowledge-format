---
type: Attested Computation
title: Curriculum Coverage Audit
description: Deterministic check verifying that every criterion anchor in the normative catalog is covered by at least one active learning activity.
tags: [audit, coverage, attested]
status: stable
runtime: python
parameters:
  - { name: catalog_file, type: string, required: true }
  - { name: bundle_dir, type: string, required: true }
executor:
  resource: /attesters/audit_coverage.py
  receipt: [catalog_sha256, active_activities, unverified_activities, covered_criteria, orphan_criteria, unknown_criteria, ok]
attester:
  resource: /attesters/audit_coverage.py
stale_after: "2027-08-31T00:00:00Z"
generated: { by: "okf-agent/1.3.1", at: "2026-09-05T08:00:00Z" }
verified:
  - { by: "human:teacher-07", at: "2026-09-05T09:00:00Z" }
sources:
  - id: curriculum-catalog
    resource: /01-curriculum-catalog.md
    title: Module catalog — learning outcomes and assessment criteria
    author: "human:teacher-07"
    last_modified: "2026-09-02T09:00:00Z"
---

# Curriculum Coverage Audit

An LLM should never self-report "100% of criteria covered" by inspection alone. This `Attested Computation` checks coverage deterministically against the statutory anchors in [01 — Curriculum catalog](./01-curriculum-catalog.md),[^curriculum-catalog] includes active units such as [02 — Lab — Classify and Validate a Clinical Record](./02-learning-activity.md), and counts only active units with a current `human:` verification (`SPEC.md §5.3`), rejects unknown criteria IDs, and ignores deprecated units such as [00 — Legacy unit](./00-legacy-unit.md).

# Computation

```python
from pathlib import Path
from attesters.audit_coverage import compute_coverage

receipt = compute_coverage(Path(catalog_file), Path(bundle_dir))
```

# Execution

Run the deterministic attester directly from the repository root:

`python3 usecases/educational-curriculum/sample-bundle/attesters/audit_coverage.py`

Consumers MUST reject any coverage claim if `attesters/audit_coverage.py` returns `ok: false`.

[^curriculum-catalog]: Module catalog — learning outcomes and assessment criteria
