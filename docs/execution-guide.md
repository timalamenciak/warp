# Working with the existing WARP model

Operational guide to building, merging, validating and exporting WARP datasets
for any ecological knowledge graph instance (whether an organization's private
internal store or a shared public graph). Core WARP centers on **causal** and
**interaction** statements; optional parked extensions are built separately
with `make extensions`. WARP succeeds CAMO; the pinned CAMO definitions are an
implementation dependency, not a dataset migration requirement. No CAMO import
script is provided.

## Build and merge

Install the existing requirements, then run:

```powershell
python scripts/build.py all --require-robot
```

This runs the Makefile's generators, validation, reports, profiles and tests.
ROBOT must be installed for the required EL and DL checks; Windows launchers
with an adjacent JAR are supported. `make all` remains the canonical check.

For a combined core dataset (`causal` + `interaction` + appraisal), merge
**authored** inputs first and run the three core derivation passes:

```powershell
python scripts/merge_statements.py a.yaml b.yaml --id warp:set/combined --out build/combined.yaml
python scripts/derive_propositions.py build/combined.yaml build/combined.derived.yaml
python scripts/derive_studies.py build/combined.derived.yaml build/combined.derived.yaml
python scripts/derive_appraisals.py build/combined.derived.yaml build/combined.derived.yaml --schemes vocab/appraisal/ceecat-0.3.yaml
```

If you are using the optional parked extension modules (`warp_full.yaml`), run
`derive_strategies.py` and `derive_projects.py` before `derive_propositions.py`.

Identical repeated records are deduplicated; conflicting IDs or node definitions
fail with their source locations. Container IDs are replaced by the requested
ID; scalar metadata must agree. Authored files cannot be overwritten by these
commands. Generated YAML does not preserve comments. Put durable annotations in
the model's text fields, and retain the authored inputs for their comments.
Open-question propositions survive derivation; handwritten asserted propositions
produce a warning when rebuilt. Missing/unclear scope remains ungrouped.

## Provenance and study metadata

`EcoStatement.assertion_method` and `EcoEvidenceLine.assertion_method` separately
record manual or automatic assertion. A human-confirmed extraction is manual;
credit the extraction pipeline as a contributor. Unreviewed pipeline output is
automatic. Do not infer an evidence line's method from the statement's method.

`source_reported_certainty` preserves the source's own grade. It is never
converted into study appraisal, evidence strength or synthesis certainty.
`EcoRecordMetadata` holds annotation confidence (0–1), notes and review flags.

`EcoStudy` holds source design, sample size and unit, sampling-effort reporting,
coordinates, country/province, study period and duration. Source-reported design
does not replace the derived design. Dataset DOIs and explicit data reuse are
review signals, not permission to merge studies automatically:

```powershell
python scripts/report_study_candidates.py build/combined.derived.yaml --out build/study-candidates.json
```

The report distinguishes stronger signals from shared-document or place-only
signals. Even a shared dataset can support different studies. Existing link
decisions are respected; only a reviewed `StudyLink` changes study identity.

## Output prototypes and scientific policies

```powershell
python scripts/export_outputs.py examples/bloodroot_statements.derived.yaml --format egm --policy config/output-policy.example.yaml --out build/egm.json
```

Formats are documented JSON prototypes, not a claim of native compatibility
with an unspecified EGM, FCM, Bayesian or TREK application. Each output records
the rule and the required policy ID/version. The example policy is illustrative.
Restricted records and records depending on them are excluded conservatively,
as are statements carrying annotation review flags. Policy weight tables are
not echoed into outputs. This filter is not a consent-management service.

| Format | Explicit policy | Result and limit |
|---|---|---|
| `egm` | `counting_unit`: statements, studies or study_results | Counts distinct IDs using full group identity keys; unresolved provenance is reported, never replaced by an invented count. Study arms are not a separate model entity. |
| `fcm` | `causal_predicates`, per-statement `statement_weights` in [-1,1] | Parallel claims retained; no confidence-to-effect conversion or implicit aggregation. |
| `bayesian` | `causal_predicates` | Directed structure, with cycles rejected. States and conditional probabilities require a separate model policy. |
| `trek` | policy ID/version | Reviewable recommendations with provenance and CARE metadata; consumer contract remains external. |
| `tolerance` | `tolerance_aggregation`: union, intersection or envelope | Compatible units, scope, place and qualifiers only; gaps preserved by union, negative claims excluded, no implicit unit conversion. |

`assertion_method: manual` selects evidence lines explicitly recorded as manual.
Optional `evidence_type_weights` must supply a finite nonnegative weight for
every included evidence type. Outputs preserve those policy weights per line;
they do not silently turn them into a scientific conclusion. Change the policy
version whenever its choices change. Production cost-transfer tables likewise
need named, versioned sources; the bundled cost transfer is synthetic.

## Terminology and identity

```powershell
python scripts/find_term.py planting --online --ontology elmo
python scripts/report_terminology.py --check
```

Local search supports RDF files with `--local`; local imports are subsets.
A failed search cannot prove a term is absent from every ontology; mint new
external `ecoskos` concepts only after verifying that no standard ontology
covers them. Verified terms are recorded in `config/verified-terms.yaml`.
Scenario-specific local classes describe the fictional seed mix and vegetation
target; they are not proposed replacements for general ontology terms.

No unresolved ontology identifiers are allowed in example inputs or positive
test fixtures. Text-capable fields can preserve source wording. The tidal
restoration node retains its evidence but has no incomplete OWL definition.
The larval template is explicitly broader than the fourth-instar source wording.

Upstreaming a registered concept preserves its local IRI and adds a mapping.
Do not mass-rewrite statements or proposition IDs. Local classes and SKOS
concepts remain distinct kinds; an exact SKOS mapping does not make a concept
usable as an OWL class filler. `gen_vocab.py` retains accepted local terms as
valid and emits their mappings.

Non-neutral node-state qualifiers on participants in any statement group are
errors, except for desired target states in `RecommendationStatement.object`.
Causal context remains outside proposition identity. Causal language and
philosophical accounts remain optional. WARP owns its causal predicates in
`WarpCausalPredicateEnum` (including explicit `increases`, `decreases`, and
`inhibits`; CAMO's `prevents` is retired). Rendering normalizes common-noun
initials conservatively and preserves genus names. These wording rules do not
alter identity keys.
