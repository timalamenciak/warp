# WARP: Weaving Assertions, Reasons and Provenance

**WARP** is EcoWeaver's schema for recording **sourced, scoped statements** about ecological
relationships, the **evidence** behind them, and **syntheses** across them.
It builds on the [SEPIO](https://github.com/sepio-framework/sepio-linkml)
Core Information Model and reuses the
[Causal Mosaic (CAMO)](https://github.com/timalamenciak/causalmosaic) for
causal statements.

Status: draft 0.8.1. **Core WARP** (`src/warp/schema/warp.yaml`, 34 classes, 22 enums)
focuses on **causal** and **interaction** statements, node templates,
critical appraisal of studies (CEECAT v0.3, [docs/appraisal.md](docs/appraisal.md)),
and an RDF and OWL output with a projection gate. Five additional predicate
groups (**recommendation**, **tolerance**, **cost**, **implementation**,
**criteria**) plus **strategies** and **sites** are temporarily parked as
modular LinkML extensions under `src/warp/schema/extensions/` (composed in
`warp_full.yaml`, with examples and tests under `extensions/`, built via
`make extensions` or `python scripts/build.py extensions`) so core WARP can
be exercised and stabilized on causal and interaction knowledge first. The
worked examples are illustrative: their citations, quotes and numbers are
placeholders unless a comment says otherwise. The design proposals behind the
schema, the build guide and a reference for every slot and enum are in
[docs/proposals/](docs/proposals/) (`warp-proposals-0.4.html`,
`warp-0.4-dev-guide.md`, `warp-0.4-reference.html`; the "0.4" in their names
labels the proposal round, not a release). Decision codes such as Q13 or D17
in the docs refer to the questions and decisions in those documents.

**Start here:** [docs/html/index.html](docs/html/index.html) (draft; open it in
a browser) has a page each for contributors, CAMO annotators, advanced users,
maintainers, and an interactive [schema map](docs/html/schema-map.html). What
is still open is in [TODOS.md](TODOS.md).

**How-to guides**
- [Building, merging, provenance and outputs](docs/execution-guide.md): the
  commands, and the policy each output needs.
- [Adding a node template](docs/node-templates.md): define a fillable node
  shape in LinkML and get DOSDP patterns and OWL classes from it.
- [Adding a predicate group](docs/predicate-groups.md): add a new kind of
  statement (its predicates, qualifiers, statement and proposition classes).
- [Terminology](docs/terminology.md): which term to use, in order: an
  ontology term, a local term with a plan to upstream it, a local term alone,
  and text as a last resort; and the register where local terms live.
- [Units, counts, scales, places and dates](docs/values.md): which IRI to
  use for a unit, a source's scale or a place, and how dates are written.
- [WARP in RDF and OWL](docs/rdf-owl.md): what each generated file may be read
  as, which IRI denotes what, and the gate a statement passes before a reasoner
  is allowed to use it. The contract every group follows.
- [Annotator's tests](docs/annotation-tests.md): one question per group (and
  for strategies) that tells you where a sentence belongs, with an example
  each.
- [Statements in plain language](docs/rosetta.md): each statement as one
  English sentence with everything it records, for review, and how each slot
  is given its words (Rosetta Statements).

Open work, including draft ECO term requests: [TODOS.md](TODOS.md).

**Why "WARP"?** On a loom, the warp is the set of threads held fixed under
tension; everything else is woven across it. WARP is that fixed structure for
EcoWeaver: statements, propositions, evidence and scope stay the same, while node
templates and predicate groups are the weft that changes with each kind of
statement.

---

## 1. The idea in one paragraph

A statement is **who said it** (a contribution by an agent), plus
**subject → predicate → object**, plus **what backs it**. Annotators record statements. Statements that say the same thing
are grouped into a shared **proposition** by a script, under a versioned
rule. Evidence for and against a proposition is organized into **evidence
lines**, and a **synthesis assessment** is itself a statement, made by EcoWeaver,
whose evidence is other people's statements.

## 2. Architecture

| Part | What it is | Where it lives |
|---|---|---|
| **Node shapes** | Fillable templates for what statements are about, e.g. *rate of a process of a population of a taxon* | Templates in `templates/node_templates.yaml` (LinkML-validated), compiled to DOSDP patterns and OWL; CAMO `CausalNode` stays the annotation record |
| **Predicate groups** | Controlled predicates plus the qualifiers that say what *kind* of relation is asserted | **Core WARP**: **causal** (WARP's `WarpCausalPredicateEnum` and CAMO features) and **interaction** (RO). **Parked extensions** (`src/warp/schema/extensions/`): **recommendation** (guidance: do, avoid, consider), **tolerance** (ranges and optima on environmental variables), **cost** (what an action took), **implementation** (work carried out at a site; derives projects), and **criteria** (a site or project meets a versioned definition). See [predicate-groups.md](docs/predicate-groups.md) |
| **Strategies and sites** *(parked extensions)* | Nodes that are not single filled templates | `management_strategy` (`warp_strategies.yaml`, canonicalized by `derive_strategies.py`) and `site` (`warp_implementation.yaml`, an OWL individual under `wsite:`) |
| **Definitions** *(parked extension)* | What "degraded" or "effective" means, per body and version | `CriteriaSet` (`warp_criteria.yaml`), an information record that criteria statements name, never an OWL definition |
| **Overall shape** | Statement, proposition, evidence line | SEPIO `Statement`, `Proposition`, `EvidenceLine`, upstream |
| **Scope** | What a statement is about: one case, some cases, typical cases, all cases | `SemanticUnitScopeEnum` (Vogt's semantic unit types), here |
| **Evidential basis** | Study design, evidence object, practitioner and Indigenous knowledge as evidence | `EcoEvidenceLine`, here |

Other statement types (occurrence, composition, TEK statements via IUS) get their own
node templates and predicate groups and slot into the same SEPIO frame, the
same way the seven groups do. The scripts discover groups
from annotations in the schema, so adding one needs no code changes.

```
StatementSet (Core WARP: src/warp/schema/warp.yaml)
├── agents                    EcoAgent               (← SEPIO Agent) people, communities, software
├── nodes                     CausalNode             (CAMO) what statements are about
├── node_definitions          NodeDefinition         node → template + fillers (→ OWL, DOSDP)
├── causal_statements         CausalStatement        (EcoStatement ← SEPIO Statement, Assertion Mode)
│     ├── subject / predicate / object      → nodes, WARP causal predicate
│     ├── predicate_qualifiers              → accounts + causal features
│     ├── scope, causal_language, comparator, context   (statement level)
│     ├── contributions     EcoContribution → who made it (role author)
│     ├── recordMetadata                    → who annotated it, and when
│     ├── care                              → consent, access, knowledge holders
│     ├── proposition                       → DERIVED, never annotated
│     └── hasEvidenceLines  EcoEvidenceLine → evidence_type, evidence_object,
│                                             direction, strength, item refs,
│                                             targetProposition (DERIVED)
├── causal_propositions       CausalProposition      (EcoProposition ← SEPIO Proposition)
├── interaction_statements    InteractionStatement   (and interaction_propositions)
├── assessments               SynthesisAssessment    (EcoStatement, SEPIO Proposition Assessment Mode)
├── study_results             EcoStudyResult         (← SEPIO StudyResult) summarized data
├── documents                 EcoDocument            (← SEPIO Document) sources
└── studies / study_links / study_appraisals / appraisal_schemes  (critical appraisal)

Parked extensions (src/warp/schema/extensions/, composed in warp_full.yaml via mixins):
├── warp_strategies.yaml      strategy_definitions
├── warp_recommendation.yaml  recommendation_statements / _propositions
├── warp_tolerance.yaml       tolerance_statements / _propositions
├── warp_cost.yaml            cost_statements / _propositions
├── warp_implementation.yaml  site_definitions, implementation_statements / _propositions
├── warp_criteria.yaml        criteria_sets, criteria_statements / _propositions
└── warp_values.yaml          Quantity, ScaledValue, CurvePoint, Count
```

## 3. Import, don't fork

The upstream schemas are **vendored unchanged** at pinned commits in
`src/warp/schema/upstream/` (see `UPSTREAM.md`) and imported by
`warp.yaml`. Every EcoWeaver change is made in the profile by
subclassing (`is_a`) and narrowing (`slot_usage`), never by editing upstream
files. This means:

- **Updating is mechanical.** `scripts/update_upstream.sh [SEPIO_REF] [CAMO_REF]`
  re-vendors and records commit hashes; `make validate` tells you if anything
  broke.
- **A real fork is only for contributing back.** Fork `sepio-linkml` on
  GitHub when preparing a pull request (section 9), not to carry EcoWeaver
  changes.
- **CAMO is treated the same way**, even though you maintain it. That keeps
  the statements layer honest about what it needs from CAMO, and makes the
  CAMO refactors in section 9 visible as explicit changes.

Vendoring rather than importing by URL is deliberate: LinkML URL imports are
not pinned, and an upstream change should never silently change what your
data means.

The CAMO dependency is **0.10.0**, pinned to release tag `v0.10.0` (commit
`9a89dcbaa393c21828e5c74137201b2c1d8b5f71`). SEPIO's pin is unchanged.
The vendored CAMO file is byte-for-byte upstream. Its new node fields,
quantity types, effect statistics, comparator doses and measurement times
are available through the imported classes; `CausalStatement` also exposes
`dose` and `dose_level`. These fields do not change proposition identity.

When updating existing data, `TemporalExtent.observation_seasons` now takes
`SeasonEnum` keys. A calendar window such as "May-October" is not a season:
retain the wording in the appropriate temporal text field, without guessing
season membership. The Kramer example already preserves that exact window in
`duration_text`. CAMO now pins its class IRIs explicitly under
`causal_mosaic:`, which the generated WARP schema and RDF honour.

## 4. What the profile adds or changes

| Profile class | Builds on | Changes |
|---|---|---|
| `EcoStatement` (abstract) | SEPIO `Statement` | Annotated statements are in SEPIO Assertion Mode (no `direction` / `strength`). IDs become identifiers; `direction` constrained to supports / disputes / neutral; adds `scope`, `original_text`, `source_spans`, `care`. Who made it: `contributions` (role author); who recorded it: `recordMetadata`. `proposition` is marked as derived. |
| `CausalStatement` | `EcoStatement` | Subject and object must be CAMO nodes; predicate must be in WARP's `WarpCausalPredicateEnum`. Adds `negated`, `causal_language`, `predicate_qualifiers`, `comparator`, `dose`, `dose_level`, `camo_edge_id`. |
| Shared statement slots | `EcoStatement` | `modality` (observed / inferred / anticipated), `context`, `ecosystem_context` (CAMO functional group), `place` (a region, as an IRI), `temporal_extent`, `specified_in` (plan documents). See [docs/values.md](docs/values.md). |
| `Quantity`, `QuantityRange`, `ScaledValue`, `CurvePoint`, `Count`, `Period` | (new) | Shared value types. Units are CURIEs; scales are SKOS schemes in `vocab/scales.yaml`; dates are ISO 8601 strings. |
| `CausalPredicateQualifiers` | (new) | CAMO's philosophical accounts and causal features, grouped. CAMO's `direction` → `causal_direction` and `strength` → `effect_strength`, so they cannot be confused with SEPIO's evidential direction and strength. |
| `EcoProposition` (abstract) | SEPIO `Proposition` | Adds `scope`, `status` (asserted / open question), `raised_as_question`, `identity_key`, `identity_rule_version`, `derived_from_statements`. |
| `CausalProposition` | `EcoProposition` | Subject, predicate and object constrained as for `CausalStatement`. |
| `InteractionStatement`, `InteractionQualifiers`, `InteractionProposition` | `EcoStatement`, (new), `EcoProposition` | The biotic interaction group: RO predicates (eats, pollinates, parasite of, biotically interacts with) and the sign of the effect on each partner. |
| `NodeDefinition`, `TemplateFiller` | (new) | Which node template a CAMO node fills, and with which terms. |
| `RecommendationStatement`, `RecommendationQualifiers`, `RecommendationProposition` | `EcoStatement`, (new), `EcoProposition` | Guidance: `suggested_to`, with `guidance` (do / avoid / consider, in the key), `deontic_force`, `priority`, `timing_of_influence`, `contribution`; `justified_by` cites propositions. |
| `ToleranceStatement`, `ToleranceQualifiers`, `ToleranceProposition` | `EcoStatement`, (new), `EcoProposition` | `tolerates`, `prefers`, `intolerant_of`, `has_habitat` (RO); `range`, `optimum`, `class_value`, `response`, `response_curve`; `place` in the key; `explained_by`. |
| `CostStatement`, `CostQualifiers`, `CostProposition`, `MonetaryAmount`, `CostRatio` | `EcoStatement`, (new), `EcoProposition` | `incurs_cost` (object a category) and `costs_relative_to` (object a node); amount, effort, ratio, scale, phase, reporting level and basis, after Iacona et al.'s five standards; `place`, `phase` and `reporting_level` in the key; explicit, versioned transfer. |
| `ImplementationStatement`, `ImplementationQualifiers`, `ImplementationProposition`, `ExternalId` | `EcoStatement`, (new), `EcoProposition` | `carried_out_at` a site, with period, status, area treated, implementers, funders, external IDs; projects derived, each about a `proj:` individual. |
| `CriteriaSet`, `CriteriaStatement`, `CriteriaQualifiers`, `CriteriaProposition` | (new), `EcoStatement`, (new), `EcoProposition` | Versioned definitions, and statements applying them: `qualifies_as` a concept under a criteria set for a period, the verdict in `direction`. |
| `StrategyDefinition`, `StrategyComponent`, `Recurrence` | `NodeDefinition`, (new), (new) | A management strategy: at least two ordered parts with lag, repeat, role and optional flag; derived canonical node. |
| `SiteDefinition` | `NodeDefinition` | A site: geometry (never exported) and its precision, area, ecosystem types, jurisdiction, tenure, CARE. |
| `EcoDataItem`, `EcoDataSet`, `EcoCoding` | SEPIO `DataItem`, `DataSet`, `Coding` | Only give SEPIO's slots WARP IRIs (Q13). |
| `EcoEvidenceLine` | SEPIO `EvidenceLine` | Direction and strength constrained to enums; who judged them is a contribution (role evidence_assessor). Adds `evidence_type` (`WarpEvidenceTypeEnum`: CAMO's values plus `not_stated`; specializes `subtype`), `evidence_object` (Russo-Williamson: correlation, mechanism, both), and `evidence_item_refs` (by ID instead of SEPIO's inlined objects). |
| `SynthesisAssessment` | `EcoStatement` | SEPIO Proposition Assessment Mode: `proposition`, `direction` and `strength` (CAMO certainty grade) required. Adds `evidence_balance`. Replaces CAMO `EvidenceBaseAssessmentEdge`. |
| `EcoAgent`, `EcoContribution`, `EcoRecordMetadata` | SEPIO `Agent`, `Contribution`, `RecordMetadata` | Agents get identifiers and an `agent_kind` (researcher, practitioner, Indigenous knowledge holder, …). Contributions reference agents by id and carry a `role` (author, evidence_assessor, annotator, reviewer, appraiser; specializes `activityType`). |
| `CareMetadata` | (new) | Knowledge holders (agent ids), community, consent, access level, Local Contexts labels, protocols. |
| `EcoStudyResult`, `EcoDocument` | SEPIO `StudyResult`, `Document` | IDs become identifiers so evidence lines can point at them. `EcoStudyResult` adds `stated_goal`, the aim as the source states it. |
| `EcoStudy`, `StudyLink` | SEPIO `InformationEntity`, (new) | Critical appraisal ([docs/appraisal.md](docs/appraisal.md)): one study, grouping the documents that report it, with six design facts (Level 0) and a derived `study_design`; links record that two local studies are the same study, share data, continue or are distinct. |
| `StudyAppraisal`, `CriterionJudgement`, `FindingOverride`, `QuestionAnswer` | SEPIO `InformationEntity`, (new) | A risk-of-bias appraisal of a study under a scheme: a rating and a reason per criterion, Level 2 answers, finding ratings for criteria 5 to 7, the overall rating; independent, consensus or adjudicated. Information records, not statements; never OWL axioms. `EcoEvidenceLine.appraisal_refs` cites them; `informationQuality` is filled only at export. |
| `AppraisalScheme`, `SchemeCriterion`, `SchemeQuestion` | (new) | A versioned appraisal tool (CEECAT v0.3, `vocab/appraisal/`): criteria, signalling questions, the evidence types it applies to, its rule names. |

## 5. WARP fields for readers familiar with CAMO

WARP succeeds CAMO. This table explains the vocabulary; no CAMO dataset
migration is planned. The pinned definitions remain an implementation dependency.

Most of CAMO is the **predicate layer** of a statement. Two kinds of field are not:
hedging and scope belong to whoever is speaking, and evidence type belongs to
the evidence.

| CAMO `CausalEdge` field | In this profile |
|---|---|
| `subject`, `predicate`, `object`, `negated` | `CausalStatement`, same names |
| `philosophical_accounts`, `necessity`, `sufficiency`, `temporal_ordering`, `mediation`, `moderation`, `specificity`, `stability`, `determinism`, `proximate_distal`, `contributing_sole`, `reversibility`, `proportionality` | `CausalStatement.predicate_qualifiers`, same names |
| `direction`, `strength` | `predicate_qualifiers.causal_direction`, `predicate_qualifiers.effect_strength` (renamed) |
| `causal_language` | `CausalStatement.causal_language` (statement-level hedging) |
| `scope` (CAMO 0.10.0) | `scope`, the same five values; WARP retains `SemanticUnitScopeEnum` |
| Legacy `token_or_type` | Historical vocabulary only. Assign `scope` from the source meaning; no automatic conversion. |
| `context_dependence` | `CausalStatement.context` |
| `comparator`, `ecosystem_context`, `temporal_extent` | `CausalStatement`, same names |
| `dose`, `dose_level` | `CausalStatement`, same names and CAMO ranges; statement conditions, outside proposition identity |
| `original_sentence`, `source_spans`, `source_document` | `original_text`, `source_spans`, `reportedIn` |
| `evidential_basis.evidence_types` / `evidence_objects` | `EcoEvidenceLine.evidence_type` / `evidence_object` (one evidence line per type) |
| `certainty_grade` | `EcoStatement.source_reported_certainty`, the source's own grade: kept as source-reported, never converted. `SynthesisAssessment.strength` assesses a proposition; `EcoEvidenceLine.strengthOfEvidenceProvided` assesses a line of evidence and has a different enum; a study's risk of bias is a `StudyAppraisal` ([docs/appraisal.md](docs/appraisal.md)). |
| `annotator`, `annotation_timestamp` | `recordMetadata`: a contribution with role annotator, and `dateRecordCreated` |
| `annotation_confidence`, `annotation_notes` | `EcoRecordMetadata`, with `review_flags` for unresolved annotation decisions |
| `fcm_weight`, `fcm_weight_source` | not in the statements layer: rendering metadata, derived downstream |
| `EvidenceBaseAssessmentEdge` | `SynthesisAssessment`; `included_edge_ids` → evidence lines' `evidence_item_refs`. Counts and effect summaries are computed outputs; further appraisal models require a separate scope decision. |

## 6. Derived records

Annotators never write derived records. These rules derive them, each
versioned, each recording its version on what it makes:

| Rule | Script | Derives | Same when | Not in the key |
|---|---|---|---|---|
| `warp-strategy-identity/1` | `derive_strategies.py` | Canonical strategy nodes (`node:strategy-<hash>`) | The sorted (step, action) pairs of required parts match, after flattening one level of nesting | Lags, repeats, roles, labels, optional parts |
| `warp-prop-identity/5` | `derive_propositions.py` | Propositions, for every group not derived by another script | Group, subject, predicate, object, negated and scope match, plus the group's extras: guidance (recommendation); place (tolerance); place, phase, reporting level (cost) | Hedging, priority, ranges, amounts, scale, year |
| `warp-criteria-identity/1` | `derive_propositions.py` (its rule name, through the same engine) | Criteria propositions | Subject, concept, criteria set and assessed period match | Assessment method, assessor, verdict |
| `warp-impl-identity/1` | `derive_projects.py` | Projects: a grouping record about a `proj:` individual | A shared external ID; or the same strategy, the same site and overlapping periods | Status, area treated, implementers |
| `warp-study-design/1`, `warp-study-identity/1` | `derive_studies.py` | A study's design from its facts; canonical studies | Local studies joined by `same_study` links; the group formed first keeps its ID | Every other link relation |
| `warp-design-prefill/1`, `warp-ceecat-0.3/1`, `warp-appraisal-overall/1` | `derive_appraisals.py` | Proposed ratings (from the design facts, or from CEECAT answers) beside the appraiser's own, and the suggested overall rating | (not grouping rules) | The appraiser's ratings, which are never changed |

`make derive` runs them in that order for each statement set, so statements
about two descriptions of one strategy meet in one proposition, and projects
are derived over canonical strategies. Appraisals come last and depend on no
proposition. `transfer_costs.py` also derives cost
statements, explicitly, under a versioned rule in `config/cost_transfer/`.

Proposition IDs are hashes of the identity key, so they are stable across
runs; the rule version is recorded on each proposition, never hashed. Causal
and interaction declare no extras, so their key is the six shared fields
alone.

Consequences worth knowing:

- **Scope splits propositions.** "Bloodroot reduced garlic mustard on this
  plot" (assertional) and "bloodroot typically reduces garlic mustard"
  (prototypical) are different propositions. The particular statement enters as
  **evidence for** the general one, in a synthesis assessment. That is how a
  case report supports a generalization.
- **Statements with scope missing or `unclear` are not grouped**, and the script
  reports them. Scope is part of what a proposition says.
- **Open questions are propositions with no statements yet**: an empty evidence
  gap map cell, or a practitioner's question in TREK. People write them with
  `status: open_question`; they keep their ID, become `asserted` when a statement
  matches, and revert if those statements go away.
- **A missing identity extra** groups with others missing it, and is counted
  in the derivation report.
- **Changing a rule regroups records.** Bump its version whenever it changes.

## 7. Practitioners and Indigenous knowledge holders as agents making statements

Practitioner reports and Indigenous knowledge appear in two roles:

1. **As statements in their own right.** The knowledge holder is an
   `EcoAgent` (`agent_kind: practitioner` or `indigenous_knowledge_holder`)
   and the statement's author contribution names them. `care` metadata
   records consent, community authority, access level and the knowledge
   holders, who may differ from the author (knowledge relayed by a community
   member may be held by an elder or by the community). `check_statements.py`
   refuses a statement authored by an Indigenous knowledge holder or community
   member without `care`.
2. **As evidence for other statements.** Their statements can be evidence items in
   evidence lines, typed as `practitioner_experience` or
   `indigenous_knowledge`.

Recording them only as evidence would make knowledge holders sources for
other people's statements, never agents making their own. The worked example records the
notebook entry as a practitioner's statement. TEK statements should come through IUS
once that is aligned with this profile.

## 8. Worked example

```
make all        # templates → DOSDP patterns, scales → SKOS, nodes → OWL,
                # derive propositions, schema → JSON Schema and OWL,
                # statements → RDF, propositions → OWL axioms, validate
                # (shapes, references, OWL lint), checks, OWL profiles, tests
```

The core examples live in `examples/`, one set per file with its derived file next to it; parked extension examples live in `extensions/examples/` (built and tested with `make extensions` / `python scripts/build.py extensions`):

| Set | Where | Shows |
|---|---|---|
| `bloodroot_statements.yaml` (+ `bloodroot_assessment.yaml`) | `examples/` (core) | Causal and interaction statements, an open question, a synthesis assessment |
| `kramer1995_statements.yaml` (+ `kramer1995_assessment.yaml`) | `examples/` (core) | One real finding (Kramer et al. 1995), the case-report pattern |
| `murphy2005_appraisal.yaml` | `examples/` (core) | Critical appraisal: a study's design facts, two reports merged into one study, two blind appraisals and their consensus, a Level 2 criterion, a finding rated apart |
| `recommendation_statements.yaml` | `extensions/examples/` | Guidance from recovery strategies; predictions as causal statements; do and avoid on one action |
| `strategy_statements.yaml` | `extensions/examples/` | Management strategies: merging, parallel and optional parts, nesting |
| `tolerance_statements.yaml` | `extensions/examples/` | Ranges, class values on SKOS scales, regional ratings, a suitability curve, a habitat |
| `cost_statements.yaml` (+ generated `cost_statements.transferred.yaml`) | `extensions/examples/` | Costings after Iacona et al., a relative cost, strategy costs, explicit transfer |
| `implementation_statements.yaml` | `extensions/examples/` | Sites, two reports of one project, criteria sets and verdicts, Target 2 |

The bloodroot set in detail:

1. `examples/bloodroot_statements.yaml`: what annotators produce. Four nodes with
   their template fillings, a type-level published causal statement, a
   token-level practitioner causal statement, a practitioner interaction statement,
   and one open question raised before any annotation.
2. `examples/bloodroot_statements.derived.yaml`: after derivation. Two causal
   propositions (the open question, now asserted by the published statement, and
   an assertional proposition for the notebook statement) and one interaction
   proposition.
3. `examples/bloodroot_assessment.yaml`: a synthesis assessment of the
   general proposition, with one evidence line from the experiment and one
   from practitioner experience. The experimental line cites the Murphy
   2005 study's consensus appraisal (`murphy2005_appraisal.yaml`).

All three validate against the profile, and `make check` runs
`scripts/check_statements.py` over the derived set and the assessment
together: Assertion Mode, negation, contribution roles, CARE, and every
reference resolving. `make nodes` also writes
`project/nodes.ttl`, the four nodes as OWL classes (meant to be OWL 2 EL;
`make owl-check` confirms it with ROBOT where ROBOT is installed), and
`patterns/data/*.tsv`, the same fillings as DOSDP input.

Every set validates against the profile; `make validate` and `make check`
also run the reference, value, OWL, tolerance, cost and site checks over all
of them together, and check that every value of every statement is said in
its plain-language sentence (`render_statements.py --check`,
[docs/rosetta.md](docs/rosetta.md)).

### Reports

Findings, not validation errors, written to `project/reports/` by
`make reports` (and `make owl`):

| Report | Script | Says |
|---|---|---|
| `statements.md` | `render_statements.py` | Every statement as one English sentence with everything it records, next to the source's own words, for review ([docs/rosetta.md](docs/rosetta.md)) |
| `projection.md` | `project_owl.py` | Which propositions reached `axioms.ttl`, and why each other one did not |
| `guidance.md`, `.csv` | `report_guidance.py` | Unsupported and self-supporting guidance, and how well what it cites is assessed |
| `tolerance.md` | `report_tolerance.py` | Ranges per proposition by claimant and response; non-overlapping ranges, unit mismatches |
| `cost_completeness.md`, `.csv` | `report_cost_completeness.py` | Each costing against Iacona et al.'s five standards |
| `target2.md` | `report_target2.py` | Degraded and effectively restored area under chosen definitions, in three buckets, compared across definitions |
| `appraisals.md` | `report_appraisals.py` | The Level 1 work queue, ratings by study and criterion, agreement between appraisers (Cohen's kappa), departures from proposals, Level 1 against Level 2 on the calibration set ([docs/appraisal.md](docs/appraisal.md)) |
| `terminology.md` | `report_terminology.py` | Unresolved ontology placeholders, local term register status, retained source-text fallbacks, and enum values without external meanings |

### What comes out as RDF and OWL

Two layers, and nothing mixes them. The contract is
[docs/rdf-owl.md](docs/rdf-owl.md).

| File | Layer | Holds | Profile |
|---|---|---|---|
| `project/nodes.ttl` | logical | Node classes from templates | OWL 2 EL |
| `project/axioms.ttl` | logical | Class axioms projected from propositions that pass the gate | OWL 2 EL |
| `project/sites.ttl`, `project/projects.ttl` | logical | Site and project **individuals** (no geometry, ever) | OWL 2 EL |
| `project/statements.ttl` | reification | Every statement, proposition, evidence line, qualifier, agent and document | RDF, for SPARQL |
| `project/warp.owl.ttl` | schema | The profile itself, after `clean_owl.py` | OWL 2 DL |
| `src/warp/owl/warp-relations.ttl` | schema | Every predicate WARP mints, declared once (hand-maintained) | OWL 2 DL |
| `project/scales.ttl`, `project/local_terms.ttl` | vocabulary | Source scales, and the local terms (criteria concepts, local places) as SKOS | SKOS |
| `project/local_classes.ttl` | logical | Local classes no ontology has yet (written only when the register has some) | OWL 2 EL |

The IRI spaces: `node:` IRIs are OWL classes everywhere; `wsite:` and `proj:`
IRIs are individuals everywhere; `stmt:`, `prop:`, `wdoc:`, `crit:`, `wcomp:`
and `warp:el/` are reification-layer individuals; enum values are
individuals of their enum. `check_owl.py` fails the build if one IRI is two
kinds of thing.

A proposition becomes an OWL axiom only when its scope is universal, it is not
negated, every statement under it is `modality: observed`, neither the
proposition nor its statements carry spatial/contextual/dose scoping, and an
undisputed synthesis assessment (not `very_low`/`not_assessed` or
`conflicting`) supports it. On the examples nothing passes, which is correct:
they are assertional or prototypical, and OWL cannot say "typically".
`project/reports/projection.md` lists every proposition and why it was or was
not projected.

### Profiles and parked extensions

Core WARP (`src/warp/schema/warp.yaml`, 34 classes, 22 enums) contains the
shared core, critical appraisal, and the `causal` and `interaction` predicate
groups. A project that only records causal statements can use the generated
`causal` profile in `project/profiles/` (`config/profiles.yaml`,
`scripts/subset_schema.py`, `make profiles`):

| File | Holds |
|---|---|
| `warp_causal.yaml` | The core schema restricted to the shared core and the causal group (31 of 34 classes) |
| `warp-relations_causal.ttl` | `warp-relations.ttl` without the predicates of the groups left out |

A profile keeps the shared core (statements, propositions, evidence lines,
agents, contributions, CARE, assessments, appraisals, the shared slots) and
the groups it names. Every IRI is WARP's own, so a profile is a strict subset:
data valid against a profile is valid against `warp.yaml`, and gives the same
derived IDs and the same RDF as a full core build. The scripts take the profile
with `--schema`:

```
make profile PROFILE=causal     # build and check the causal profile on its examples
                                # (output in build/profiles/causal/)
python scripts/derive_propositions.py in.yaml out.yaml --schema project/profiles/warp_causal.yaml
```

The temporarily parked predicate groups (`recommendation`, `tolerance`, `cost`,
`implementation`, `criteria`, plus `strategies` and `values`) live as modular
LinkML schemas under `src/warp/schema/extensions/` with OWL relations under
`src/warp/owl/extensions/`, examples under `extensions/examples/`, and tests
under `extensions/tests/`. Each extension defines a `<Group>SetMixin` that
`src/warp/schema/extensions/warp_full.yaml` composes onto `StatementSet`
without changing any WARP IRI. To build, validate, and test core + all parked
extensions together (output in `build/extensions/`, not committed):

```
make extensions
# or without make:
python scripts/build.py extensions --require-robot
```

## 9. Known gaps and upstream contributions

**In SEPIO (candidate pull requests):**
- No `class_uri` or mappings to the SEPIO OWL ontology, and the default
  prefix is a placeholder (`https://example.org/sepio-model/`), so generated
  OWL is not yet grounded. Contributing mappings is the single most valuable
  PR. Until then, `EcoStatement` and `EcoProposition` have no
  `exact_mappings`.
- `direction` is a free string; an enum (supports / disputes / neutral) would help everyone.
- `hasEvidenceItems` inlines whole objects; referencing by ID is needed for
  statement networks (here: `evidence_item_refs`).
- `evidence_object` (correlation / mechanism / both) is a genuine addition to
  offer upstream.

**In CAMO** (known limits; WARP succeeds CAMO and no longer waits for these):
- `CausalEdge` defines its fields as inline `attributes`. Promoting them to
  top-level `slots` would let this profile reuse them instead of re-listing
  them, and clears many of the "ambiguous attribute" warnings from `gen-owl`.
- Rename edge `direction` and `strength` to match the names used here.
- CAMO 0.10.0 already replaces `token_or_type` with `scope`; WARP keeps its
  existing scope enum and IRIs for compatibility.

**Elsewhere:**
- Semantic unit definitions are working glosses; confirm against Vogt.
- ECO lacks ecological study designs (natural experiment, BACI, case study,
  practitioner experience, Indigenous knowledge): a joint ECO term request.
  `StudyDesignEnum`'s values are candidates.
- Critical appraisal: CEECAT v0.3 is a prototype, with open questions for its
  authors and CEE.
- LinkML's OWL generator needs post-processing (`clean_owl.py`); most of the
  fixes are now in progress upstream.

The prepared material for each is in [docs/handoffs.md](docs/handoffs.md).
- SEPIO's slots have WARP IRIs until SEPIO grounds its own (Q13).

## 10. Next: the annotation workflow

Questions this design raises for Loom:

- **What annotators see.** Can Loom keep presenting a CAMO edge form and
  write `CausalStatement`s behind it, with predicate qualifiers as a collapsible
  section?
- **Scope.** CAMO 0.10.0 and WARP use four substantive scopes plus unclear. Is the four-way
  scope choice teachable to undergraduate annotators, or should Loom ask a
  simpler question ("about one place and time, or in general?") and map it?
- **Evidence lines.** Who creates them: annotators (one per evidence type
  per statement) or a post-processing step from study design fields?
- **Statements from non-literature sources.** Field notebooks, interviews,
  monitoring databases: what does the intake form look like, and where is
  consent captured?
- **When derivation runs.** On every export, nightly, or before each
  synthesis? Who reviews statements left ungrouped because scope is unclear?
- **Appraisal.** `studies`, `study_links` and `study_appraisals` appear as
  supporting records in Loom with no Loom code. An appraisal task (queue,
  blinding, reconciliation, conflict-of-interest check) is Loom's phase 2
  ([docs/appraisal.md](docs/appraisal.md)).

## Layout

```
src/warp/schema/
  warp.yaml                   core WARP profile: causal + interaction + appraisal (edit this)
  warp_templates.yaml         schema for node templates
  extensions/                 parked modular extensions (warp_values, warp_strategies,
                              warp_recommendation, warp_tolerance, warp_cost,
                              warp_implementation, warp_criteria, warp_full)
  upstream/                   vendored SEPIO and CAMO (never edit)
src/warp/owl/
  warp-relations.ttl          core WARP predicates, declared once (edit this)
  extensions/                 parked extension predicates (warp-relations-extensions.ttl,
                              warp-relations-full.ttl)
  catalog-v001.xml            resolves owl:imports for ROBOT
templates/
  node_templates.yaml         node templates (edit this)
vocab/
  scales.yaml                 source scales (edit this) → SKOS
  local/                      local term register (edit this): criteria concepts,
                              local places → SKOS; local classes → OWL
  appraisal/source/           appraisal tool CSVs (edit these: CEECAT v0.3)
  appraisal/*.yaml            GENERATED scheme records (build_scheme.py) → SKOS
config/cost_transfer/         versioned cost transfer rules and selections (edit this)
config/profiles.yaml          predicate-group profiles (edit this)
config/rosetta.yaml           how each slot reads in a statement's English sentence (edit this)
patterns/                     GENERATED DOSDP patterns, prefixes, fill tables
scripts/
  derive_strategies.py        canonical strategy nodes (warp-strategy-identity/1)
  derive_propositions.py      propositions, all groups (warp-prop-identity/5, group rule names)
  derive_projects.py          projects from implementation statements (warp-impl-identity/1)
  derive_studies.py           study designs and canonical studies (warp-study-design/1, warp-study-identity/1)
  derive_appraisals.py        proposed and suggested appraisal ratings (warp-ceecat-0.3/1, ...)
  appraisal_lib.py            appraisal rules shared by the appraisal scripts
  build_scheme.py             appraisal tool CSVs → vocab/appraisal/<tool>-<version>.yaml
  transfer_costs.py           explicit cost transfer under a versioned rule
  check_statements.py         Assertion Mode, negation, roles, CARE, references by name
  check_refs.py               every reference resolves (schema-driven)
  check_values.py             CURIEs, units, places, scales, dates
  check_tolerance.py          tolerance object kinds and curves
  check_cost.py               per-predicate cost rules
  check_sites.py              sites, implementation objects, criteria statements
  check_appraisals.py         appraisals against their scheme and CEE's rules
  check_owl.py                OWL lint over every generated Turtle file
  expand_nodes.py             nodes → OWL classes, strategies, site individuals, DOSDP fill tables
  gen_dosdp.py                templates → DOSDP patterns
  gen_vocab.py                vocab/ → SKOS (scales, local terms, appraisal schemes) and local OWL classes
  clean_owl.py                gen-owl output → OWL 2 DL schema (project/warp.owl.ttl)
  export_rdf.py               statement sets → project/statements.ttl (reification layer)
  project_owl.py              the gate → project/axioms.ttl; project individuals → projects.ttl
  report_*.py                 guidance, tolerance, cost completeness, Target 2, appraisals
  report_terminology.py       unresolved terms, local terms, text fallbacks, unmapped enum values
  report_study_candidates.py  possible same-study pairs, for a person to judge
  export_outputs.py           evidence gap map, FCM, Bayesian, TREK, tolerance prototypes (policy required)
  merge_statements.py         merge authored statement sets before derivation
  find_term.py                search local ontology files and OLS
  build.py                    the whole build without make
  check_profiles.py           ROBOT EL and DL checks
  render_statements.py        statements → English sentences (config/rosetta.yaml); coverage check
  subset_schema.py            profiles: the schema restricted to some groups
  build_profile.py            build and check one profile on its examples
  templates_lib.py            shared template code
  warp_schema.py              schema-driven helpers (prefixes, walking records)
  warp_time.py                ISO 8601 dates → xsd:dateTime bounds, overlap
  update_upstream.sh          re-vendor upstream at pinned commits
docs/                         how-to guides and the RDF/OWL contract
tests/                        core pytest suite (make test)
examples/                     core worked examples (inputs; *.derived.yaml GENERATED)
extensions/
  examples/                   parked extension worked examples (make extensions)
  tests/                      parked extension pytest suite (make extensions)
project/                      GENERATED core JSON Schema, OWL, RDF, SKOS, reports, profiles
build/                        GENERATED profile & extension builds (not committed)
```

Requires Python 3.10+ with `pip install -r requirements.txt`. The optional
`make owl-dosdp` route needs [dosdp-tools](https://github.com/INCATools/dosdp-tools)
(and Java). `make owl-check` needs [ROBOT](https://robot.obolibrary.org/); without
it the profile checks are reported as not run. Releases need them:
`python scripts/build.py all --require-robot`, which also works without `make`.

## Changes

See [CHANGELOG.md](CHANGELOG.md).
