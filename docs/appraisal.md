# Critical appraisal

WARP records how far a study's design and conduct can be trusted, following
the Collaboration for Environmental Evidence (CEE) Guidelines, Section 7, and
the CEE Critical Appraisal Tool (CEECAT) v0.3. Appraisal is added in 0.8.0;
the decisions behind it are in
[proposals/warp-0.8-appraisal.md](proposals/warp-0.8-appraisal.md).

The effort matches the need. Annotators record six plain facts about every
study's design. Trained appraisers rate a study's seven CEECAT criteria, each
with a one-line reason, only when its findings enter a synthesis. CEECAT's
full questions are used for calibration and to settle disagreements.

## 1. Three judgements, three records

| Judgement | What it describes | Where WARP records it |
|---|---|---|
| Risk of bias (internal validity) | A study | `StudyAppraisal`, about an `EcoStudy` |
| Applicability (external validity) | A finding's fit to a proposition | An evidence line (not built yet) |
| Certainty | A body of evidence | `SynthesisAssessment.strength` |

None is copied into another. An evidence line's `strengthOfEvidenceProvided`
draws on the appraisals of the studies behind it and cites them in
`appraisal_refs`; it is still a judgement of its own.

An appraisal never changes a statement. An annotated statement reports what
its source says; a high risk of bias lowers the weight of its evidence in
synthesis, and does not edit, hide or re-word the statement. Appraisals are
records, exported as RDF individuals. They never become OWL axioms.

## 2. Three levels

| Level | Who | When | What is recorded |
|---|---|---|---|
| 0. Design facts | The annotator | Every study, during annotation | Six yes/no/unclear facts on `EcoStudy` |
| 1. Criterion ratings | Two trained appraisers, blind, then reconciled | When the study's findings enter a synthesis | Each criterion: low, medium, high or not_applicable, and a reason |
| 2. Full CEECAT | Trained appraisers | The calibration set; any criterion two appraisers rate differently | That criterion's signalling questions; the rule gives the proposed rating |

Annotators never appraise. Every appraisal records its `level`.

## 3. Studies and the design facts (Level 0)

A study is what CEE appraises: all the documents that report one study are
appraised together. `EcoStudy` groups them (`reportedIn`), lists the study
results it produced (`study_results`), and holds six facts:

| Fact | Plain question | What it settles |
|---|---|---|
| `has_comparator` | Was there a control or comparison group? | No: WARP proposes high for confounding |
| `has_before_period` | Were data collected before the intervention or exposure? | With the facts either side, the design |
| `randomised` | Were treatments assigned to sites, plots or subjects at random? | Yes: WARP proposes low for confounding |
| `treatments_applied` | Did the researchers or managers apply the treatment, rather than observe it? | Yes: criterion 3 is not_applicable. No: criterion 4 is |
| `units_lost` | Were any sites, plots or subjects dropped or lost after the start? | Yes: criterion 2 cannot be low |
| `inferential_statistics` | Were statistical tests or models used to estimate the effect? | No: questions 7.3 and 7.4 are not asked |

Each answer is `yes`, `no` or `unclear`. The design is derived, never chosen
(`warp-study-design/1`):

| has_comparator | has_before_period | randomised | `study_design` |
|---|---|---|---|
| no | no | | `after_only` (After) |
| no | yes | | `before_after` (BA) |
| yes | no | no | `control_impact` (CI) |
| yes | yes | no | `before_after_control_impact` (BACI) |
| yes | no | yes | `randomised_control_impact` (R-CI) |
| yes | yes | yes | `randomised_before_after_control_impact` (R-BACI) |
| no | | yes | `other` (the facts contradict each other) |

A fact the design needs that is unclear or missing gives no design.

`EcoStudy` and `StudyAppraisal` build on SEPIO's `InformationEntity`, so each
record carries `type: EcoStudy` or `type: StudyAppraisal`, as statements and
evidence lines do.

### Study identity

Every document gets a local study, `warp:study/<document>/s1`; add `s2` and
so on when one paper reports separate experiments or sites. Nobody mints a
canonical study by hand. When two local studies turn out to be related, a
person records a `StudyLink`: the two studies, the `relation`, the `basis`
(the signal or statement behind it) and who decided it.

| `relation` | Meaning | Effect |
|---|---|---|
| `same_study` | Same data, reported more than once | Merged into one canonical study; appraised once |
| `overlapping_data` | Part of the data is shared | Kept apart; a synthesis using both is flagged |
| `continuation` | Same site and design, later years | Kept apart, linked |
| `distinct` | Checked and found to be different | Recorded so the pair is not raised again |

`derive_studies.py` (`warp-study-identity/1`) merges same_study groups. The
canonical study is the one already in a group when another joins, so adding
a paper never moves a study's ID; each local study gets `canonical_study`,
and the canonical one lists the others in `merged_studies`. Appraisals are
made of canonical studies.

## 4. Appraising a study (Levels 1 and 2)

A `StudyAppraisal` names the study (`appraises`), the `scheme`
(`warp:scheme/ceecat/0.3`), the `level`, its `appraisal_status`, whether a
person or a pipeline made it (`assertion_method`: manual is ECO:0000218,
automatic ECO:0000203), the documents read (`documents_considered`) and the
appraisers (contributions with role `appraiser`). It has one
`CriterionJudgement` per criterion:

- `criterion` and `rating` (low, medium, high; not_applicable for criteria 3
  and 4 only);
- `justification`, required: a line is enough, and it may cite
  `source_spans` as statements do;
- `answers`, at Level 2: the criterion's signalling questions, each a
  `QuestionAnswer` (`yes`, `seemingly_yes`, `seemingly_no`, `no`, `unclear`,
  `not_applicable`). Unclear is stored as unclear; the scheme says which
  branch it follows, so a later rule version can treat it differently;
- `predicted_bias`, optional: CEECAT's question on the bias's direction and
  size.

### Proposals and departures

`derive_appraisals.py` writes a proposal beside each rating, never over it:

- from the answers, where a criterion has them (`warp-ceecat-0.3/1`, CEECAT's
  seven flowcharts as written in `vocab/appraisal/source/ceecat-0.3-rules.csv`);
- otherwise from the design facts (`warp-design-prefill/1`, WARP's own rule,
  tested on the calibration set).

Each proposal records `proposed_rating`, `proposed_by` (the rule version) and
`proposal_basis` (the fact or the answers). The overall rating is suggested by
`warp-appraisal-overall/1`: any high gives high, otherwise any medium gives
medium, otherwise low. As CEECAT allows, an appraiser may depart from any
proposal in either direction, with a `deviation_reason`; every departure is
reported. No numeric score is ever computed.

### Findings that differ

A Level 1 appraisal covers the study and all its findings. Where detection,
reporting or statistics differ for one outcome, add a `FindingOverride`: the
finding (a statement, or the study results it compares) and ratings for
criteria 5, 6 or 7 only. The finding's other ratings are the study's, and its
suggested overall rating is derived from both.

### Dual appraisal and consensus

Two appraisers each make an `independent` appraisal, blind to the other.
Matching ratings go straight into a `consensus` appraisal that `reconciles`
both; a criterion rated differently is settled with its Level 2 questions. A
third person's settlement is `adjudicated`. An appraisal replaced later is
`superseded`, not deleted. A model is not one of the two independent
appraisers by default; once a person confirms a model's suggestion it is a
manual assertion with the model as a contributor.

### What starts a Level 1 appraisal

`report_appraisals.py` lists the work queue: canonical studies with no
current consensus appraisal whose findings sit in a SynthesisAssessment's
evidence lines. Nothing else is appraised beyond Level 0.

## 5. What is never appraised

CEECAT is for comparative quantitative studies of interventions and
exposures. Applied to other evidence it would rate everything high or
unclear and push it out of synthesis: a category error, not an appraisal.
Each scheme lists the evidence types it applies to
(`applies_to_evidence_types`), and `check_appraisals.py` rejects an appraisal
of a study whose evidence has any other type.

| `evidence_type` | Appraised for risk of bias? | Where confidence is recorded instead |
|---|---|---|
| randomized_experiment, quasi_experiment, natural_experiment, observational_* | Yes: CEECAT | |
| systematic_review, meta_analysis | Not yet (CEESAT is planned) | Evidence-line strength, with a reason |
| mechanistic_study, structural_equation_model, modeling_simulation | No scheme chosen | Evidence-line strength, with a reason |
| case_study, practitioner_experience | No | Evidence-line strength; relevance and adequacy at synthesis |
| expert_judgment | No | Evidence-line strength; the elicitation method on the line |
| indigenous_knowledge | No | See below |
| theoretical, not_stated | No | Evidence-line strength |

**Indigenous knowledge governance (pending consultation).** The wording and
governance approach for this section will be settled in partnership with
knowledge holders ([handoffs.md](handoffs.md), packet 5). Until then, WARP
applies no risk-of-bias scheme to Indigenous knowledge, and `check_appraisals.py`
enforces that rule.

## 6. Checks, reports and outputs

| What | Where |
|---|---|
| Rules the schema cannot express | `scripts/check_appraisals.py`, in `make validate` (its docstring lists every check) |
| Stale appraisals, possible double counting | Warnings from the same script |
| Work queue, ratings table, agreement (Cohen's kappa), departures, Level 1 against Level 2, lines with no appraisal | `project/reports/appraisals.md` (`make reports`) |
| Appraisals as RDF individuals | `project/statements.ttl` |
| The scheme as SKOS (help text) | `project/appraisal_schemes.ttl` |
| Plain-language rendering | `config/rosetta.yaml` (`EcoStudy`, `StudyAppraisal`, ...) |

An appraisal is stale when its study's documents differ from those it
considered (a paper was added to the study): someone checks whether the new
paper changes any rating. Double counting is the costlier failure: a
synthesis whose evidence reaches one canonical study through two items, or
two studies linked by `overlapping_data`, looks more certain than it is.

SEPIO's `informationQuality` is never written in data. `export_rdf.py`
fills it on each canonical study with a current consensus appraisal: an
`EcoCoding` whose code is the overall rating and whose system is the
scheme's IRI.

## 7. Adding a scheme or a version

A scheme is a versioned record, not code. To add CEECAT 0.4, or another tool:

1. Put its questions and rules CSVs in `vocab/appraisal/source/`, named
   `<tool>-<version>-questions.csv` and `<tool>-<version>-rules.csv`, with
   the columns of the CEECAT 0.3 files.
2. Add its citation, evidence types and rule names to `SCHEMES` in
   `scripts/build_scheme.py`, and a `build_scheme.py` line and the file to
   `SCHEMES` in the `Makefile`.
3. Add any new criteria to `AppraisalCriterionEnum` in `warp.yaml`.
4. Write its answer rule in `scripts/appraisal_lib.py` with its own version
   constant, register it in `ANSWER_RULES`, and test it against every row
   of its rules CSV.
5. `make all`. Existing appraisals keep their scheme and their IDs.

## 8. Worked example

`examples/murphy2005_appraisal.yaml` (illustrative: every fact and rating is
a placeholder) records the study behind the bloodroot example's Murphy 2005
statement, merges a second report of it, and has two independent Level 1
appraisals and their consensus, which settles detection with CEECAT's
questions. `examples/bloodroot_assessment.yaml` cites the consensus from its
experimental evidence line.
