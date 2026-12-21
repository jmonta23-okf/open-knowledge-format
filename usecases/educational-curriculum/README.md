# Educational Curricula (Two-Layer Graph)

This use case shows how to pair **OKF v0.3** with statutory curriculum decrees. The same two-layer pattern can be aligned with competency and learning-resource standards such as 1EdTech CASE (Competencies and Academic Standards Exchange) and LRMI (Learning Resource Metadata Initiative), but the worked bundle below demonstrates the statutory-decree layer only: it contains no CASE identifiers or LRMI properties.

It is distilled from [OKF Starter Kit](https://github.com/jmonta23-okf/okf-starter-kit) (V1.3.1, DOI: `10.5281/zenodo.24392765`), an open-source curriculum operating system developed for public vocational and secondary education in Catalonia.

---

## 1. Where the boundary sits

Educational institutions maintain two distinct kinds of knowledge that change at completely different speeds:

- **Normative framework (Decrees, CASE, LRMI):** Official learning outcomes (`LO`), assessment criteria (`AC`), credit hours, and legal constraints belong in government decrees or formal competency schemas. Teachers cannot alter them arbitrarily, and they only change when a new education law is enacted. (Only decrees are demonstrated in the sample bundle; CASE/LRMI alignment is left to the implementer.)
- **Pedagogical layer (OKF):** Lesson plans, classroom activities, evaluation rubrics, teacher handoffs, and curriculum-coverage tracking belong in OKF Markdown nodes.

Keeping the two layers separate solves the classic "syllabus drift" problem: teachers adapt classroom activities every term without duplicating or corrupting the official decree, while deterministic scripts and AI agents can audit whether every statutory criterion is actually covered.

---

## 2. How to link the two

1. **Link external decrees/standards in `sources`:** Catalog nodes cite the authoritative government decree (URL or PDF) in `sources` with `last_modified` and an institutional actor (e.g. `team:departament-educacio-gencat`). When pairing with 1EdTech CASE or LRMI, put the CASE framework/item URI in `sources` and map alignment metadata under `x-okfedu-*`:

   ```yaml
   sources:
     - id: case-item
       resource: https://opensalt.example/uri/cfitem/3f6c8a20-...
       title: "CASE CFItem — Classify a clinical record"
   x-okfedu-lrmi-alignment: { alignmentType: assesses, targetName: "AC1.1" }
   ```
2. **Link classroom activities to the catalog via file-relative paths:** Every learning-activity node cites the local catalog node in `sources` and uses relative Markdown links in the body (`./01-curriculum-catalog.md#ac11`) to reference specific criteria.
3. **Use `x-okfedu-*` extensions for domain semantics:** Statutory metadata (legal framework, module code, and covered criteria IDs) live cleanly under `x-okfedu-*` keys so generic OKF consumers preserve them without schema collisions.
4. **Separate human sign-off from AI collaboration level (dual-track disclosure):** OKF v0.3 `verified[].by: human:<id>` already records who confirmed a node (`SPEC.md §5.3`). When transparency frameworks such as MIAE v2.1 or EU AI Act Art. 50 apply, record *how* AI participated separately via optional `x-okfedu-*` keys (`SPEC.md §4.1`):
   - `x-okfedu-ai-level` (`0`–`5`, teacher production level) + `x-okfedu-ai-note` (short process statement).
   - `x-okfedu-learner-ai-level` (`0`–`5`, permitted AI use for learners completing the task).

   | Level | Meaning (MIAE v2.1) | Typical classroom role |
   |:---:|:---|:---|
   | `0` | **No AI** | Traditional work, closed exams, manual lookup |
   | `1` | **Reformulation** | Spelling, style, or translation polish on human text |
   | `2` | **Planning** | Outlining or brainstorming; final prose written by human |
   | `3` | **Drafting** | AI drafts; human reconstructs, verifies, and signs off |
   | `4` | **Co-creation** | Iterative bidirectional collaboration under human direction |
   | `5` | **Autonomous draft + human review** | AI generates from spec; human audits against criteria (never autonomous grading) |

   Exported classroom handouts should render this disclosure visibly (the export pipeline is responsible for enforcing visible rendering).
5. **Use `status: deprecated` + `superseded_by` for law transitions:** when a curriculum decree is repealed (in the worked example, the LOGSE title RD 543/1995 and its Catalan deployment Decret 180/1998, both expressly repealed), retired units stay traceable with `superseded_by` pointing to the new relative path.
6. **Enforce human sign-off with v0.3 trust rules:** When an AI agent drafts an activity (`generated.by: okf-agent/1.3.1`), it carries no `human:` verification until a teacher reviews and confirms it (`verified[].by: human:<teacher_id>` with `verified[].at >= generated.at`).

---

## 3. What an agent should do with the combination

An AI agent operating over an educational OKF bundle (for instance, using `okf-consume` and `okf-generate`) follows a four-step loop:

1. **Route via `index.md`:** Read the bundle root `index.md` to identify the subject, module, and license before loading nodes.
2. **Treat the catalog as read-only truth:** Load official learning outcomes and assessment criteria from the catalog node (`status: stable`). Never invent or silently rewrite statutory criteria.
3. **Draft activities with explicit traceability:** When asked to create a lesson or lab activity, populate `x-okfedu-covers-criteria`, link to the catalog using file-relative paths, set `generated.by` to the agent identifier in `<producer>/<version>` form, and omit any `human:` verification entry so the human-in-the-loop gate stays intact.
4. **Delegate coverage and domain checks to deterministic code (`Attested Computation`):** Compare the catalog criteria against `x-okfedu-covers-criteria` across all active learning activities using a deterministic attester (no LLM), such as [03 — Coverage audit](./sample-bundle/03-coverage-audit.md), to flag **orphan criteria**, and flag any node whose `verified[].at < generated.at` for teacher re-approval. The same pattern applies to grade calculations and domain-code validators.

### Operational patterns for real classrooms

Three lightweight practices keep long-running educational bundles coherent across terms:

- **Compiled prompt packet and closing delta:** In long-context chat workflows, compile the current bundle rules into a single self-contained prompt artifact. When pedagogical or assessment rules evolve during a session, export a short *closing delta* (what changed, scope, target node) and reconcile it back into the canonical OKF nodes, paired with a read-only drift check for outdated internal version citations and stale living nodes.
- **Artifact separation and zero meta-noise:** Generate separate learner-facing materials, answer keys, and grading rubrics. Strip internal IDs, solutions, and LLM meta-commentary from learner views before publication (checkable by deterministic script).
- **Strict bundle isolation across legal frameworks:** Use `status: deprecated` + `superseded_by` only inside a single transition bundle (because `superseded_by` resolves within the bundle per `SPEC.md §6`). Keep live bundles for incompatible legal frameworks isolated without cross-linking; across separate bundles, record lineage via external URLs or identifiers in `sources`.

### Optional: hard enforcement beyond frontmatter

OKF v0.3 trust tiers (`verified[].at >= generated.at`) are advisory signals (`SPEC.md §5.3`). When an agent has write access to the bundle and an institution requires cryptographic proof that only a human approved a concept, layer an external append-only ledger alongside the bundle (e.g., canonical JSON per RFC 8785 signed with Ed25519 keys stored outside the agent's mount). The OKF Markdown files remain plain, readable, and unchanged.

---

## 4. Worked example

The [sample-bundle/](./sample-bundle/index.md) directory next to this guide contains a minimal, self-contained OKF v0.3 curriculum bundle demonstrating:

- [index.md](./sample-bundle/index.md): Self-describing v0.3 bundle entry point.
- [00-legacy-unit.md](./sample-bundle/00-legacy-unit.md): Retired unit illustrating `status: deprecated` and `superseded_by`.
- [01-curriculum-catalog.md](./sample-bundle/01-curriculum-catalog.md): Normative catalog node referencing an official decree in `sources`.
- [02-learning-activity.md](./sample-bundle/02-learning-activity.md): Agent-drafted, human-verified classroom lab using `x-okfedu-*` extensions, dual-track AI levels, and relative links.
- [03-coverage-audit.md](./sample-bundle/03-coverage-audit.md) + [attesters/audit_coverage.py](./sample-bundle/attesters/audit_coverage.py): Deterministic `Attested Computation` verifying zero orphan criteria without an LLM.

---

## References

- **Reference implementation (Catalan curriculum profile & deterministic auditor):** [jmonta23-okf/okf-starter-kit](https://github.com/jmonta23-okf/okf-starter-kit)
- **Human-in-the-loop AI transparency framework (MIAE):** De Haro, J. J. (2026). *MIAE v2.1*.
