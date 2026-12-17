# Changelog

All notable changes to WARP.

## Unreleased

- **Annotator ergonomics & causal qualifier hardening:**
  - Tiered `CausalPredicateQualifiers` by marking seven near-zero-variance / redundant CAMO Layer 2–3 slots (`necessity`, `sufficiency`, `specificity`, `determinism`, `proximate_distal`, `contributing_sole`, `proportionality`) with `loom_role: hidden` so authoring tools and LLM fit digests omit them by default while retaining backward compatibility.
  - Added `WarpMediationAnnotation`, `WarpModerationAnnotation`, and `WarpComparatorAnnotation` specializing `mediator_node_ids`, `moderator_node_ids`, and `comparator_node_id` to `range: CausalNode` (`inlined: false`, with dedicated `warp:` `slot_uri`s) so form generators draw node pickers and `check_refs.py` verifies them.
  - Hardened `scripts/check_statements.py` (with new tests in `tests/test_check_statements.py`) to enforce node resolution on mediation/moderation/comparator node IDs, associational predicate × `causal_language` rules, `no_relationship` qualifier hygiene, `effect_strength` status consistency, mediation × `proximate_distal` consistency, and warnings for isolated nodes, empty asserted moderation, empty asserted effect strength, and `associational` claims with `experimental` direction evidence.
  - Added [docs/hard-cases-decision-guide.md](docs/hard-cases-decision-guide.md) (linked from [docs/annotation-tests.md](docs/annotation-tests.md)) codifying variable granularity, inclusion rules, contrasts vs. covariate correlations, dose/time/site vs. moderation routing, and null vs. non-significant tests.
- **Dose in causal proposition identity (`warp-prop-identity/6`):** Added the optional `warp_identity_conditions` class annotation (set to `dose dose_level` on `CausalStatement`, read group-agnostically by `load_groups()`) and mirrored `dose` and `dose_level` onto `CausalProposition` with the same ranges and `camo:` `slot_uri`s. Conditions enter the identity key only when present, so statements without a dose keep the unchanged six-field key and no existing derived proposition ID moves. Quantitative doses (`QuantityValue`) are canonicalized before hashing and proposition storage (dropping `verbatim`, normalizing numbers to floats, collapsing equal `minimum_value`/`maximum_value` to `numeric_value`, applying NFKC and collapsing whitespace in text, keeping open bounds/units/`counted_entity`, preserving `0` as a real value, and never converting units or merging overlapping ranges), included in `propositionText`, matched on open questions, and surfaced as canonical `dose`/`dose_level` fields on evidence gap map cells in `scripts/export_outputs.py`. A causal proposition without a dose remains the general proposition, which dose-specific statements can support as evidence in a `SynthesisAssessment`.
- Added interactive HTML node-types catalog ([docs/html/nodes.html](docs/html/nodes.html)) documenting all 22 DOSDP node templates with human-understandable names, filled examples, allowed ontology prefixes, plain-English OWL readings, DOSDP Manchester syntax, and RDF/OWL 2 EL Turtle translations.
- Documentation and schema prose audit: characterized WARP clearly as a general-purpose ecological knowledge schema reusable across multiple independent KG instances (private/internal or public, with EcoWeaver as a separate downstream repository), removed `.github/ISSUE_TEMPLATE/evidence-suggestion.yml` and all EcoWeaver data-submission workflows, foregrounded the two core predicate types (`causal` and `interaction`), tucked proposed extensions and `docs/proposals/` into advanced sections, and reorganized `docs/decisions.md` to separate core WARP decisions from proposed predicate-extension decisions.
- Moved the core WARP schema from `src/warp/schema/warp.yaml` to the repository root (`warp.yaml`), updating schema imports, extension imports, build scripts, tests, and documentation.

## 0.8.1 (2026-12-12)

### Modular Core / Extensions split

- **Core WARP** (`src/warp/schema/warp.yaml`, 34 classes, 22 enums, 7 slots)
  now focuses on the shared core, critical appraisal, and the **causal** and
  **interaction** predicate groups, with `CoreSetMixin` holding shared
  `StatementSet` slots so extension modules can re-attach cleanly without
  altering any WARP IRI.
- **Parked extension modules** (`src/warp/schema/extensions/`):
  `warp_values.yaml`, `warp_strategies.yaml`, `warp_recommendation.yaml`,
  `warp_tolerance.yaml`, `warp_cost.yaml`, `warp_implementation.yaml`,
  `warp_criteria.yaml`, and the composed `warp_full.yaml`. Matching OWL
  relations live in `src/warp/owl/extensions/` (`warp-relations-extensions.ttl`
  and `warp-relations-full.ttl`), worked examples in `extensions/examples/`,
  and pytest suites in `extensions/tests/`.
- **Build & validation**: `make all` / `python scripts/build.py all` builds,
  validates, checks OWL 2 EL/DL, and tests core WARP (`bloodroot`,
  `kramer1995`, `murphy2005_appraisal`, plus the `causal` profile of 31 of 34
  classes). `make extensions` / `python scripts/build.py extensions` builds,
  validates, checks OWL 2 EL/DL, and tests all parked extensions together into
  `build/extensions/`.
- **Prefix and causal predicate cleanup**: renamed colliding internal prefixes
  (`doc:` → `wdoc:`, `org:` → `worg:`, `person:` → `wperson:`,
  `site:` → `wsite:`, `comp:` → `wcomp:`, `place:` → `wplace:`), retired
  `camo:prevents` in favor of WARP-owned `WarpCausalPredicateEnum`, integrated
  `docs/html/schema-map.html`, and captured deferred Lars Vogt semantic-unit
  enhancements in `TODOS.md`.
- **ecoskos vocabulary prefix**: re-added `ecoskos:` (`https://w3id.org/ecoskos/ECOSKOS_`)
  to `src/warp/schema/warp.yaml`, `templates/node_templates.yaml` (all non-taxon,
  non-membership template variables), and generated patterns/profiles.

## 0.8.0

### Critical appraisal

Critical appraisal of studies, following CEE Guidelines Section 7 and the CEE
Critical Appraisal Tool (CEECAT) v0.3. Schema version 0.8.0; examples'
`profile_version` 0.8.0. User guide: `docs/appraisal.md`; decisions and
departures from the plan: `docs/proposals/warp-0.8-appraisal.md`.

### Schema

- `EcoStudy`: one study, grouping the documents that report it, with six
  design facts (Level 0 appraisal) and a derived `study_design`
  (`StudyDesignEnum`: After, BA, CI, BACI, R-CI, R-BACI, other).
- `StudyLink`: a recorded decision that two local studies are the same
  study, share data, continue one another or are distinct.
- `StudyAppraisal`, `CriterionJudgement`, `FindingOverride`, `QuestionAnswer`:
  risk-of-bias appraisals (Levels 1 and 2), independent, consensus or
  adjudicated, with a reason for every rating. Information records, not a
  predicate group; never OWL axioms.
- `AppraisalScheme`, `SchemeCriterion`, `SchemeQuestion`: versioned appraisal
  tools.
- New enums: `YesNoUnclearEnum`, `StudyDesignEnum`, `AppraisalLevelEnum`,
  `AppraisalCriterionEnum`, `RiskOfBiasRatingEnum`, `SignallingResponseEnum`,
  `PredictedBiasEnum`, `AppraisalStatusEnum`, `StudyLinkRelationEnum`,
  `AssertionMethodEnum` (manual `ECO:0000218`, automatic `ECO:0000203`).
- `ContributionRoleEnum` gains `appraiser`; `EcoEvidenceLine` gains
  `appraisal_refs`.
- `StatementSet` gains `studies`, `study_links`, `study_appraisals` and
  `appraisal_schemes`. They are in every profile's shared core, because any
  evidence line may cite an appraisal. `config/profiles.yaml` gains
  `schemes`; `build_profile.py` runs the two appraisal passes and
  `check_appraisals.py`, and the causal-interaction profile is checked on
  the Murphy set too.

### Vocabulary

- `vocab/appraisal/source/`: CEECAT v0.3 (workbook of 24 October 2021) as
  CSVs of questions, rules and a recording sheet.
- `vocab/appraisal/ceecat-0.3.yaml`, generated by `scripts/build_scheme.py`;
  `gen_vocab.py --appraisal` writes it as SKOS to
  `project/appraisal_schemes.ttl`.

### Derivation

- `make derive` gains two passes after propositions:
  `derive_studies.py` (`warp-study-design/1`, `warp-study-identity/1`) and
  `derive_appraisals.py` (`warp-design-prefill/1`, `warp-ceecat-0.3/1`,
  `warp-appraisal-overall/1`). Proposals sit beside the appraiser's ratings
  and never replace them.
- The appraisal work changed no derived ID. The committed derived files of the earlier
  examples differ only in `profile_version`.

### Checks, reports, RDF

- `scripts/check_appraisals.py` in `make validate`: scheme applicability (no
  risk-of-bias scheme on Indigenous knowledge, practitioner or expert
  evidence), complete ratings with reasons, reasons for every departure,
  Level 2 answers following the question conditions, finding ratings for
  criteria 5 to 7 only, consensus reconciling two independent appraisals,
  conflict of interest, canonical studies; warnings for stale appraisals and
  possible double counting. `build_scheme.py --check` keeps the scheme
  record current.
- `scripts/report_appraisals.py` in `make reports`:
  `project/reports/appraisals.md`.
- `export_rdf.py` exports appraisals as individuals and fills SEPIO's
  `informationQuality` on a canonical study from its consensus overall
  rating; `project_owl.py` projects nothing from them.
- `config/rosetta.yaml`: plain-language entries for the new classes.

### Examples

- `examples/murphy2005_appraisal.yaml` (illustrative placeholders): the
  Murphy 2005 study, a second report merged into it, two independent
  appraisals and a consensus. The bloodroot assessment's experimental line
  cites the consensus.

### Documentation

- `docs/appraisal.md`; README, CLAUDE.md, `docs/rdf-owl.md`,
  `docs/predicate-groups.md`, `docs/values.md` and the HTML guides updated.
- TODOS §1.1 to §1.3 updated: the scheme chosen and modelled, the certainty
  grade decision, and the open questions for CEECAT's authors and CEE.

### Backlog work (`docs/todo-execution-plan.md`, packages P1 to P8)

Every item of the old `TODOS.md` that did not need a person. What is left is
in `TODOS.md` (who does what), `docs/decisions.md` (choices, each with a
recommendation) and `docs/handoffs.md` (drafts for people outside).

- **Schema.** `assertion_method` on `EcoStatement` and `EcoEvidenceLine`
  (manual or automatic); `source_reported_certainty` (the source's own grade,
  unconverted); `EcoRecordMetadata` gains `annotation_confidence`,
  `annotation_notes` and `review_flags`; `EcoStudy` gains reported study
  metadata (datasets, data reuse, period, coordinates, country, duration,
  source design, sample size, sampling effort). Contribution roles map to CRO,
  and appraisal criteria to SEVCO 3.0 (close or related, never exact), with
  definitions paraphrased from Konno et al. 2024.
- **No unresolved terms.** `TODO:` placeholders are now errors wherever they
  appear, and no slot or template variable allows them. Examples use verified
  NCBITaxon, ENVO, ELMO, AGRO, PATO and UO terms (`config/verified-terms.yaml`),
  registered local classes (`vocab/local/illustrative-classes.yaml`) or source
  text. `kramer1995_statements.yaml` no longer defines
  `node:tidal_restoration_of_marsh`, which has no verified action term.
- **Vocabulary.** `warp-scales/2`: EIVE reaction is continuous, without WARP's
  five bins; soil texture classes carry no rank. `warp-local-terms/2`: when a
  term is accepted upstream the local IRI stays valid and gains a mapping,
  rather than being deprecated. Places reviewed one by one.
- **Rules.** `warp-prop-identity/5` and `warp-rosetta/3` keep the capitals of
  proper names and say "reduces", not "prevents", of a measured quantity; the
  identity key is unchanged. `warp-cost-transfer/2` prices labour by the hour
  (`UO:0000032`), because no verified person-day unit exists.
- **Derived IDs that changed.** Two strategy cost propositions, because their
  place is now `place:illustrative-project-x-site` and place is part of the
  key: `9797650932b3` and `b8a8f3da7637` became `30b7a37a8805` and
  `8096b55d8ac7`. Three transferred cost statements, because the rule version
  is in their ID: `warp-cost-transfer-1/…` became `warp-cost-transfer-2/…`.
- **OWL.** `clean_owl.py` repairs the generator output that broke OWL DL, and
  `check_profiles.py` runs ROBOT's EL and DL profile checks on any platform.
- **Tools.** `build.py` (the build without make), `find_term.py`,
  `merge_statements.py`, `report_study_candidates.py` (suggests links, never
  makes them), `report_terminology.py` (fails on unresolved terms) and
  `export_outputs.py` (five prototype outputs, driven by
  `config/output-policy.example.yaml`). The derivation
  scripts refuse to overwrite an authored file. `report_target2.py` now requires `--policy`, and stops on mixed area
  units or a treated area larger than its site.
- **Documentation.** `docs/execution-guide.md`, `docs/release-checklist.md`, an
  evidence-suggestion issue template, and HTML guides corrected against the
  schema. The CAMO page's side-by-side edge now validates against CAMO 0.10.0.

### Schema, OWL, pipeline and documentation hardening

- **Causal predicates owned by WARP (`WarpCausalPredicateEnum`).** Replaced
  CAMO's `CausalPredicateEnum` on `CausalStatement` and `CausalProposition`
  with WARP's own `WarpCausalPredicateEnum` (`implements: [owl:ObjectProperty]`,
  declared in `src/warp/owl/warp-relations.ttl`). Retired `camo:prevents` in
  favor of explicit `warp:increases`, `warp:decreases`, and `warp:inhibits`,
  and removed the `prevents` → `reduces` rendering workaround.
- **Prefix de-collision.** Renamed six internal CURIE prefixes (`doc:` → `wdoc:`,
  `org:` → `worg:`, `person:` → `wperson:`, `site:` → `wsite:`, `comp:` →
  `wcomp:`, `place:` → `wplace:`) to clear all `linkml-lint` `canonical_prefixes`
  warnings without altering underlying expanded IRIs.
- **OWL and BFO fixes.** Restated `multivalued: true` on `slot_usage` overrides
  (`EcoStatement.contributions`, `EcoEvidenceLine.contributions`,
  `EcoRecordMetadata.contributions`, `EcoDocument.urls`) to eliminate erroneous
  `owl:maxCardinality 1` axioms; set `range: float` on `EcoStatement.score`;
  assigned `slot_uri: warp:unit_iri` on `Quantity.unit` and `QuantityRange.unit`
  to avoid colliding with `EcoDataItem.unit`; added missing descriptions on all
  20 WARP-owned elements flagged by `linkml-lint`. Replaced `RO:0001025` (*located
  in*) with `BFO:0000066` (*occurs in*) on project individuals (`projects.ttl`)
  and `RO:0002491` with `BFO:0000056` (*participates in*) in life-stage node
  templates (`templates/node_templates.yaml`). Hardened `project_owl.py` gate
  (`warp-projection-gate/2`) to block disputed/weak/conflicting assessments,
  spatially/contextually/dose-scoped propositions, and existential projection of
  `inhibits`. `expand_nodes.py` now errors on conflicting duplicate
  `node_definitions` across files and renders human-readable depth unit labels.
- **Pipeline and checker fixes.** `report_target2.py` selects the latest
  `assessed_period` on or before the reporting year, validates claimant area unit
  consistency before taking `max()`, excludes `assertion_method: automatic` when
  `automated_verdicts: exclude`, and normalizes `ISO3166-2:` jurisdictions.
  `transfer_costs.py` guards against inflation double-adjustment (using
  `adjustment_base_year` or refusing), sets `assertion_method: automatic`, and
  preserves `care` metadata. `check_appraisals.py` checks `not_applicable`
  against `treatments_applied`, deduplicates `reconciles`, and requires distinct
  independent appraisers (and an independent adjudicator). `derive_projects.py`
  sorts cluster members deterministically and guards missing claimants;
  `derive_studies.py` parses link dates via `warp_time.bounds()`.
  `export_outputs.py` fixes `restricted_closure()` so restricted statements no
  longer taint unrelated open statements sharing a proposition.
  `check_statements.py` enforces neutral node qualifiers across all groups
  (except `RecommendationStatement.object`); `check_sites.py` requires `care` on
  `indigenous`/`private` sites; `check_tolerance.py` validates organism subject
  templates and requires `range` units for `response_curve`. Wired
  `report_terminology.py` into `Makefile` reports with POSIX paths.
- **Derived IDs that changed.** Replacing `prevents` with `decreases` moved
  derived causal proposition IDs: `warp:prop/aea4ac8269ae` → `warp:prop/6a8b39e1c03f`
  (`bloodroot_statements`), `warp:prop/9f0b068ca33b` → `warp:prop/3c7266b4622e`
  (`kramer1995_statements`), `warp:prop/4f9905a0d7a2` → `warp:prop/23b2343891b4`,
  `warp:prop/c16be9de6aa6` → `warp:prop/9e1e586a60ed`, and
  `warp:prop/247fc9907bf5` → `warp:prop/e9485857e31c`
  (`recommendation_statements`). Renaming `site:0517` → `wsite:0517` moved the
  unnumbered project ID `proj:71e3dff9f480` → `proj:b8e70e93ac26`
  (`implementation_statements`).
- **Documentation.** Cleaned internal execution wording and local paths from
  external docs, fixed stale counts and contradictions across Markdown and HTML
  guides, and integrated the interactive `docs/html/schema-map.html` into the
  documentation site navigation.

## 0.7.0 (superseded by 0.8.0 draft)

Draft 0.7.0 baseline (never tagged separately; rolled into 0.8.0). Schema version 0.7.0; examples' `profile_version` 0.7.0.

### Schema

- Declare the `ecoskos:` prefix (`https://w3id.org/ecoskos/ECOSKOS_`).
- Re-vendor CAMO **0.10.0** unchanged from release tag `v0.10.0`, commit
  `9a89dcbaa393c21828e5c74137201b2c1d8b5f71`; keep SEPIO pinned unchanged.
  Imported node classes now support life stages, intervention components,
  sampling grain and assemblage composition. Effect statistics include
  significance, analysis method, metric and uncertainty intervals; comparator
  doses and time since intervention are also available.
- Expose CAMO `dose` and `dose_level` on `CausalStatement`, with plain-language
  rendering for these and the newly imported qualifier/value fields. No
  proposition identity rule changes.
- Migrate the Kramer example's free-text season window: retain "May-October"
  in its existing duration text rather than treating it as a `SeasonEnum`
  value. CAMO's explicit `causal_mosaic:` class IRIs are honoured in generated
  outputs. Scope keeps WARP's existing enum; CAMO claim certainty is not
  automatically mapped to an evidence-line or synthesis assessment.
- A direct ROBOT audit confirms the logical layer is OWL EL. It also confirms
  existing OWL DL generator issues in the schema, reproduced against the
  pre-upgrade output; these remain release work in TODOS §8.3. The Windows
  build's skipped ROBOT step must not be read as a passing DL check.
- A LinkML profile of the SEPIO Core Information Model
  (`src/warp/schema/warp.yaml`), with SEPIO and the Causal Mosaic (CAMO)
  vendored unchanged at pinned commits in `src/warp/schema/upstream/` and
  every change made by `is_a` and `slot_usage`.
- Statements in SEPIO Assertion Mode (`EcoStatement`), propositions
  (`EcoProposition`), evidence lines (`EcoEvidenceLine`, with
  `evidence_type`, `evidence_object` and references to evidence items by ID)
  and synthesis assessments (`SynthesisAssessment`, Proposition Assessment
  Mode).
- Provenance as SEPIO contributions: `EcoAgent` (with `agent_kind`),
  `EcoContribution` (with `role`: author, evidence_assessor, annotator,
  reviewer) and `EcoRecordMetadata`. `CareMetadata` for knowledge holders,
  community, consent, access level and Local Contexts labels.
- Scope (`SemanticUnitScopeEnum`: assertional, contingent, prototypical,
  universal, unclear) on statements and propositions.
- Shared statement slots: `modality`, `context`, `ecosystem_context`,
  `place`, `temporal_extent`, `specified_in`, `justified_by`,
  `explained_by`.
- Shared value types: `Quantity`, `QuantityRange`, `ScaledValue`,
  `CurvePoint`, `Count`, `Period`. Units are CURIEs, source scales are SKOS
  schemes (`vocab/scales.yaml`), dates are ISO 8601 strings.
- Seven predicate groups, each a statement class, a qualifiers class and a
  proposition class, discovered from `warp_*` schema annotations:
  **causal** (CAMO predicates and causal features), **interaction** (RO),
  **recommendation**, **tolerance**, **cost**, **implementation** and
  **criteria**. See `docs/predicate-groups.md`.
- Versioned definitions (`CriteriaSet`) that criteria statements apply, with
  criteria concepts as SKOS (`vocab/local/criteria-concepts.yaml`).

### Nodes

- Every node template variable except taxa and assemblage membership accepts
  `ecoskos:` fillers, which become OWL classes in the node expressions. Taxa
  use NCBITaxon, never ECOSKOS.
- Node templates in LinkML (`templates/node_templates.yaml`), compiled to
  DOSDP patterns and to OWL classes. Three kinds: class expressions,
  composites (`management_strategy`) and particulars (`site`). Refinements
  (depth, season) make a refined node a subclass of its template's
  expression.
- Management strategies: ordered bundles of action nodes with lag, repeat,
  role and optional parts, canonicalized to `node:strategy-<hash>`.
- Sites: OWL individuals under `site:`, with geometry and its precision
  recorded but never exported.

### Derivation

- `derive_strategies.py` (`warp-strategy-identity/1`): canonical strategy
  nodes; superseded IDs recorded in `replaces` and deprecated in OWL.
- `derive_propositions.py` (`warp-prop-identity/4`): propositions for every
  group, keyed on group, subject, predicate, object, negation and scope plus
  each group's declared extras. Criteria use the same engine under their own
  rule name, `warp-criteria-identity/1`.
- `derive_projects.py` (`warp-impl-identity/1`): projects from
  implementation statements, as grouping records about `proj:` individuals.
- `transfer_costs.py`: explicit, versioned transfer of costs to another
  place, year or currency (`config/cost_transfer/`).

### RDF and OWL

- Two layers, kept apart (`docs/rdf-owl.md`): a logical layer
  (`nodes.ttl`, `axioms.ttl`, `sites.ttl`, `projects.ttl`, OWL 2 EL) and a
  reification layer (`statements.ttl`, every statement, proposition,
  evidence line, agent and document as RDF).
- The schema as OWL 2 DL (`project/warp.owl.ttl`, `gen-owl` then
  `clean_owl.py`) and every predicate WARP mints, declared once
  (`src/warp/owl/warp-relations.ttl`).
- A projection gate: a proposition becomes an OWL axiom only when its scope
  is universal, it is not negated, every statement under it is observed and
  a synthesis assessment supports it. `project/reports/projection.md` says
  why each proposition did or did not pass.
- One IRI, one kind of thing, checked by `check_owl.py`.

### Profiles

- WARP restricted to some predicate groups, for projects that need fewer:
  `config/profiles.yaml` declares them, `scripts/subset_schema.py`
  (`make profiles`) writes each schema and a matching relations file to
  `project/profiles/`, and `scripts/build_profile.py` (`make profile
  PROFILE=<name>`) builds and checks one on its example sets. Two profiles
  ship: `causal`, and `causal-interaction`.
- A profile is a strict subset with WARP's own IRIs: its data validates
  against the full profile, with the same derived IDs and RDF. `make all`
  checks every profile, including that its derived records equal the full
  build's.

### Checks and reports

- Checks: schema validation, `check_statements.py`, `check_refs.py`,
  `check_values.py`, `check_tolerance.py`, `check_cost.py`,
  `check_sites.py`, `check_owl.py`, and ROBOT profile checks
  (`make owl-check`, skipped with a warning where ROBOT is not installed).
- Reports in `project/reports/`: projection, guidance, tolerance, cost
  completeness (after Iacona et al.'s five standards) and Target 2.
- Statements in plain language (Rosetta Statements, rule `warp-rosetta/2`):
  `scripts/render_statements.py` says every statement as one English
  sentence with everything it records, next to the source's own words and
  the study results its evidence cites, in `project/reports/statements.md`.
  How each slot reads is set by class in `config/rosetta.yaml`, inherited
  along `is_a`; predicates use their `rosetta_template` words, put in the
  negative or past tense from a verb table. `--check` (in `make check` and
  every profile build) fails on a slot with no place in the config, a
  template naming a missing slot, a predicate with no tenses, or a value the
  sentence leaves out. See `docs/rosetta.md`. No schema change; no derived ID
  changes.
- Proposition and project text names nodes from other files and reads enum
  values as words: `derive_propositions.py` and `derive_projects.py` take
  `--names` (other statement sets whose nodes give names), `make derive`
  runs in three passes over every set (strategies, then projects, then
  propositions; projects now come before propositions so criteria
  propositions name the projects they are about), and `transfer_costs.py`
  names from the sets it reads. "node:strategy-f38f3a2661ee incurs labour
  cost" now reads "earthworks then seeding then mowing incurs labour cost",
  and "qualifies as degraded_area" reads "qualifies as degraded area".
  Only `propositionText` and project node names change, in
  `cost_statements.derived.yaml`, `cost_statements.transferred.yaml` and
  `implementation_statements.derived.yaml`; no ID moves, and no identity
  rule changes (text is not part of identity).

### Terminology

- A ranked order for choosing a term (`docs/terminology.md`): an ontology
  term; else a local term with a plan to upstream it; else a local term that
  stays local, with the reason; plain text only in slots that allow it.
  `TODO:` placeholders are a pending lookup, not a tier.
- The local term register, `vocab/local/`, one file per scheme, each term
  with a label, a definition and its upstream status (`not_checked`,
  `to_request`, `requested`, `accepted`, `not_appropriate`).
  `gen_vocab.py` (`warp-local-terms/1`) writes concept schemes (`concept:`,
  `place:`) as SKOS to `project/local_terms.ttl` and class schemes (`term:`,
  a new prefix) as OWL classes to `project/local_classes.ttl`, so a local
  term used as a template filler is a class, never a punned concept. An
  accepted term is written `owl:deprecated`, replaced by (`IAO:0100001`) its
  upstream term.
- The criteria concepts moved into the register
  (`vocab/criteria_concepts.yaml` → `vocab/local/criteria-concepts.yaml`;
  `project/criteria_concepts.ttl` → `project/local_terms.ttl`). Their IRIs
  are unchanged.
- The five locally minted places (`place:europe`,
  `place:mediterranean-coastal-israel`, `place:northern-great-plains`,
  `place:nwpl-great-plains`, `place:nwpl-midwest`) are registered in
  `vocab/local/places.yaml`, upstream status `not_checked`. Their IRIs are
  unchanged, so no derived ID changed.
- `check_values.py` refuses a `concept:`, `place:` or `term:` IRI that is not
  in the register, and a deprecated one, naming its replacement.

### Examples and docs

- Seven worked example sets in `examples/` (bloodroot, Kramer et al. 1995,
  recommendations, strategies, tolerance, cost, implementation), each with
  its derived file. Citations, quotes and figures are placeholders unless a
  comment says otherwise.
- How-to guides in `docs/`: node templates, predicate groups, terminology, values, the
  RDF and OWL contract, and annotator's tests. Introductory pages in
  `docs/html/`.

### Known limitations

- Neither OWL profile has yet been confirmed by ROBOT on the development
  machine.
- Ontology terms not yet verified are `TODO:` placeholders, listed in
  `TODOS.md`.
- SEPIO's own classes still use upstream's placeholder namespace; WARP gives
  the SEPIO slots it uses WARP IRIs until SEPIO grounds its terms.
