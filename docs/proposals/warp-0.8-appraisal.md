# WARP 0.8: critical appraisal

This records what WARP 0.8.0 builds from the plan "Critical appraisal in
WARP" (December 2026), which was written against WARP 0.7.0 (commit
711ae33). The user guide is [docs/appraisal.md](../appraisal.md). This file
keeps the decisions and the places where the code departs from the plan.

## Scope

0.8.0 is the plan's phase 1: the data model, the CEECAT v0.3 scheme, the
rules, checks and reports, an example, and the documentation. Loom needs no
code for it: `studies`, `study_links` and `study_appraisals` are authored
StatementSet lists, so they appear as supporting records once a project is
pinned to 0.8.0. Phases 2 (an appraisal task in Loom) and 3 (applicability,
GRADE certainty domains, CEESAT, model suggestions) are not built.

## Decisions (the plan's open questions)

Each question took the plan's recommended answer.

| # | Question | Decision in 0.8.0 |
|---|---|---|
| A1 | One scheme or several? | CEECAT v0.3 only. A second scheme adds a record, enum values and rules, not slots. |
| A2 | What does one appraisal cover? | One study, with finding-level ratings for criteria 5 to 7 only where they differ (`FindingOverride`). |
| A3 | Add a study record? | Yes: `EcoStudy`, holding the design facts and grouping the documents of one study. |
| A4 | Is Level 1 acceptable under CEE guidance? | Recorded as acceptable with calibration reported; to confirm with CEE before a published review uses it (handoffs.md, packet 3). |
| A5 | May an appraiser override a proposal? | Yes, either way, with a `deviation_reason`; the proposal and the rating are both kept, and every departure is reported. |
| A6 | Is an appraisal a SEPIO statement? | No: an information record, like `CriteriaSet`. It derives no proposition and is not a predicate group. |
| A7 | Evidence-line strength on annotated statements? | Unchanged; a line may cite appraisals in `appraisal_refs`. |
| A8 | Can a model be an independent appraiser? | Not by default: an independent appraisal made by a pipeline is a warning, and a consensus must be a manual assertion. |
| A9 | Who settles the Indigenous knowledge wording? | Knowledge holders. docs/appraisal.md carries a TODO in its place (handoffs.md, packet 5). |
| A10 | Graduate project? | Phases 2 and 3; nothing in 0.8.0 depends on it. |
| A11 | Unclear on 2.6 and 5.4 counts as yes? | Encoded as the workbook says; asking the authors is open (handoffs.md, packet 3). |
| A12 | Which v0.3 file is authoritative? | The 24 October 2021 workbook, cited by date in the scheme record, until CEE confirms. CEE's July 2024 package contains the same file (checked 2026-12-12). |
| A13 | Are the design-fact proposals sound? | They are WARP's rule (`warp-design-prefill/1`); the calibration report tests them. |
| A14 | What puts a study in the Level 1 queue? | Its findings sit in a SynthesisAssessment's evidence lines. Inclusion by a Loom review project is Loom's to add. |

## Where the code departs from the plan

1. **`AppraisalCriterionEnum`, not `CeecatCriterionEnum`.** One enum for the
   criteria of every scheme, so a second scheme adds values, not a slot.
2. **The appraisal lists are core, not optional.** `appraisal_refs` sits on
   `EcoEvidenceLine`, which every profile keeps, so every profile needs
   `StudyAppraisal`, and `subset_schema.py` refuses a profile that drops a
   list whose records a kept element uses. `studies`, `study_links`,
   `study_appraisals` and `appraisal_schemes` are in every profile.
3. **Studies have their own derivation pass.** `derive_studies.py` runs
   before `derive_appraisals.py` and holds two rules: `warp-study-design/1`
   (the design from three facts) and `warp-study-identity/1` (canonical
   studies). The plan put both in `derive_appraisals.py`.
4. **The canonical study does not depend on which side of a link a paper is
   on.** The plan says the canonical ID is the earliest local study's. The
   code takes links in date order and keeps the canonical study of the
   group formed first; a lone study never takes over a group. The members
   of a canonical study are listed in `merged_studies` (the plan's
   `replaces`).
5. **The scheme record is a StatementSet file.** `vocab/appraisal/ceecat-0.3.yaml`
   holds one `AppraisalScheme` in an `appraisal_schemes` list, so
   `linkml-validate` and `check_refs.py` check it like any other set. It is
   generated from the CEECAT CSVs by `scripts/build_scheme.py`, and
   `gen_vocab.py` writes it as SKOS to `project/appraisal_schemes.ttl`.
6. **"Units lost" is a check, not a proposal.** `units_lost = yes` rules out
   a low rating for criterion 2 (CEECAT's own rule) but proposes no rating;
   `check_appraisals.py` asks for a reason when such a study is rated low.
7. **Optional questions are not answers.** CEECAT's predicted-bias question
   on each criterion goes in `predicted_bias`; `answers` holds the
   signalling questions only. CEECAT's two-part question 2.1 records which
   part was answered in `variant`.
8. **The conflict-of-interest check uses author contributions.**
   `EcoDocument` has no author list, so `check_appraisals.py` compares the
   appraisers with the `author` contributors of statements reported in the
   study's documents. Matching ORCIDs against Crossref is Loom's (phase 2).
9. **Not built in 0.8.0**: `report_study_candidates.py` (candidate study
   pairs from signals), `applicability` on evidence lines,
   `certainty_domains` on SynthesisAssessment and `includes_studies` for
   reviews (phase 3). They are out of scope until proposed (TODOS.md).

## Rules and their versions

| Rule | Script | What it derives |
|---|---|---|
| `warp-study-design/1` | `derive_studies.py` | `EcoStudy.study_design` from has_comparator, has_before_period, randomised |
| `warp-study-identity/1` | `derive_studies.py` | `canonical_study`, `merged_studies` from same_study links |
| `warp-design-prefill/1` | `derive_appraisals.py` | Proposed ratings from the design facts |
| `warp-ceecat-0.3/1` | `derive_appraisals.py` | Proposed ratings from CEECAT v0.3 answers |
| `warp-appraisal-overall/1` | `derive_appraisals.py` | `suggested_overall`, for the study and for each finding |
| `warp-scheme-build/1` | `build_scheme.py` | The scheme record from the CSVs |
| `warp-appraisal-skos/1` | `gen_vocab.py` | The scheme as SKOS |

No existing derived ID changed: appraisals depend on no proposition, and the
only change to the committed derived files of earlier examples is
`profile_version`.
