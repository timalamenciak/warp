# WARP: Weaving Assertions, Reasons and Provenance

**WARP** is an open, general-purpose schema for recording 
statements about ecological relationships and the evidence behind them.

WARP is designed to be the backbone to a knowledge graph. Anyone who 
wants to create a graph of ecological knowledge can use WARP to structure 
it.

WARP shares some qualities with a conventional knowledge graph but is
best thought of as a complex, layered knowledge base. There are three layers:

* **Propositions** - The core of the statement (*subject → predicate → object*). Can be supported or refuted by multiple statements.
* **Statements** - A statement is who said it (a contribution by an agent), plus
*subject → predicate → object*, plus what backs it.
* **Evidence lines** - Full metadata for evidence that supports or disputes statements.

This repository contains the schema, validation checks, derivation rules,
and RDF/OWL export pipeline; it is not a repository for any
specific knowledge graph.

It builds on the [SEPIO](https://github.com/sepio-framework/sepio-linkml)
Core Information Model, reuses the
[Causal Mosaic Schema (CAMO)](https://github.com/timalamenciak/causalmosaic) for
causal statements, and models biotic interactions after [Global Biotic Interactions (GloBI)](https://github.com/globalbioticinteractions/globalbioticinteractions).

Status: draft 0.8.1. **Core WARP** (`warp.yaml`, 37 classes, 22 enums) focuses on **two core predicate types**:

- **Causal (`CausalStatement`)**: how one ecological variable, management
  action, or stressor changes or influences another (`causes`, `increases`,
  `decreases`, `inhibits`, etc., with qualifiers).
- **Interaction (`InteractionStatement`)**: how organisms of one population
  interact directly with organisms of another (`eats`, `pollinates`,
  `parasite_of`, `biotically_interacts_with`).

Around those two core statement types, WARP provides fillable node templates,
governance metadata, critical appraisal of studies (CEECAT v0.3,
[docs/appraisal.md](docs/appraisal.md)), and an RDF and OWL output. The worked examples in `examples/` are illustrative: their citations, quotes and numbers are placeholders unless a comment says otherwise.

**Docs here:** [docs/html/index.html](docs/html/index.html) has a page each for basics, CAMO annotators,
[node types](docs/html/nodes.html), advanced users, maintainers, and an interactive
[schema map](docs/html/schema-map.html).

Requires Python 3.10+ (`pip install -r requirements.txt`); without `make`, run `python scripts/build.py all`:

```
make all        # templates → DOSDP patterns, scales → SKOS, nodes → OWL,
                # derive propositions, schema → JSON Schema and OWL,
                # statements → RDF, propositions → OWL axioms, validate
                # (shapes, references, OWL lint), checks, OWL profiles, tests
```

## Usage examples

The core examples live in `examples/`, one set per file with its derived file next to it:

| Set | Shows |
|---|---|
| `bloodroot_statements.yaml` (+ `bloodroot_assessment.yaml`) | Causal and interaction statements, an open question, a synthesis assessment |
| `kramer1995_statements.yaml` (+ `kramer1995_assessment.yaml`) | One real finding (Kramer et al. 1995), the case-report pattern |
| `murphy2005_appraisal.yaml` | Critical appraisal: a study's design facts, two reports merged into one study, two blind appraisals and their consensus, a Level 2 criterion, a finding rated apart |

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

## How-to guides

- [Building, merging, provenance and outputs](docs/execution-guide.md): the
  commands, and the policy each output needs.
- [Adding a node template](docs/node-templates.md): define a fillable node
  shape in LinkML and get DOSDP patterns and OWL classes from it.
- [Adding a predicate group](docs/predicate-groups.md): add a new kind of
  statement (its predicates, qualifiers, statement and proposition classes).
- [Terminology workflow](docs/terminology.md): which term to use, in order: an
  ontology term, a local term with a plan to upstream it, a local term alone,
  and text as a last resort; and the register where local terms live.
- [Units, counts, scales, places and dates](docs/values.md): which IRI to
  use for a unit, a source's scale or a place, and how dates are written.
- [WARP in RDF and OWL](docs/rdf-owl.md): more detail on how each generated file looks in RDF, 
  which IRI denotes what, and the gate a statement passes before a reasoner
  is allowed to use it. 
- [Statements in plain language](docs/rosetta.md): each statement type as one
  English sentence with everything it records, for review, and how each slot
  is given its words (Rosetta Statements).
- [Hard-Cases Decision Guide](docs/hard-cases-decision-guide.md): one-page
  reference resolving node granularity, controls vs. subjects, contrasts vs.
  covariate correlations, dose/time/site vs. moderation, and null vs.
  non-significant findings.

## Architecture highlights

| Part | What it is | Where it lives |
|---|---|---|
| **Core predicate groups** | Controlled predicates plus the qualifiers that say what *kind* of relation is asserted | **Causal** (WARP's `WarpCausalPredicateEnum` and CAMO features) and **interaction** (RO predicates + partner effect signs). See [predicate-groups.md](docs/predicate-groups.md) |
| **Node shapes** | Fillable templates for what statements are about, e.g. *rate of a process of a population of a taxon* | Templates in `templates/node_templates.yaml` (LinkML-validated), compiled to DOSDP patterns and OWL; CAMO `CausalNode` stays the annotation record |
| **Overall shape** | Statement, proposition, evidence line | SEPIO `Statement`, `Proposition`, `EvidenceLine`, upstream |
| **Scope** | What a statement is about: one case, some cases, typical cases, all cases | `SemanticUnitScopeEnum` (Vogt's semantic unit types), here |
| **Evidential basis & appraisal** | Study design, evidence object, practitioner and Indigenous knowledge as evidence, CEECAT v0.3 risk-of-bias appraisal | `EcoEvidenceLine`, `EcoStudy`, `StudyAppraisal`, here |
| **Governance (CARE)** | Knowledge holders, community authority, consent reference, access levels, protocols | `CareMetadata`, here — supports private/internal, community-restricted, and open graphs |

## Practitioners and Indigenous knowledge holders as agents making statements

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
notebook entry as a practitioner's statement.

## What comes out as RDF and OWL

| File | Layer | Holds | Profile |
|---|---|---|---|
| `project/nodes.ttl` | logical | Node classes from templates | OWL 2 EL |
| `project/axioms.ttl` | logical | Class axioms projected from propositions that pass the gate | OWL 2 EL |
| `project/statements.ttl` | reification | Every statement, proposition, evidence line, qualifier, agent and document | RDF, for SPARQL |
| `project/warp.owl.ttl` | schema | The profile itself, after `clean_owl.py` | OWL 2 DL |
| `src/warp/owl/warp-relations.ttl` | schema | Every core predicate WARP mints, declared once (hand-maintained) | OWL 2 DL |
| `project/scales.ttl`, `project/local_terms.ttl`, `project/appraisal_schemes.ttl` | vocabulary | Source scales, local terms, and appraisal schemes as SKOS | SKOS |
| `project/local_classes.ttl` | logical | Local classes no ontology has yet (written only when the register has some) | OWL 2 EL |

The IRI spaces: `node:` IRIs are OWL classes everywhere; `stmt:`, `prop:`,
`wdoc:`, and `warp:el/` are reification-layer individuals; enum values are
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

## Profiles

Core WARP (`warp.yaml`, 37 classes, 22 enums) contains the
shared core, critical appraisal, and the `causal` and `interaction` predicate
groups. A project that only records causal statements can use the generated
`causal` profile in `project/profiles/` (`config/profiles.yaml`,
`scripts/subset_schema.py`, `make profiles`):

| File | Holds |
|---|---|
| `warp_causal.yaml` | The core schema restricted to the shared core and the causal group (34 of 37 classes) |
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

## Advanced: proposed extensions and design archive

<details>
<summary>Show optional parked extension modules and historical design proposals</summary>

Five proposed additional predicate groups (**recommendation**, **tolerance**,
**cost**, **implementation**, **criteria**) plus **strategies**, **sites**, and
extra value types are temporarily parked outside core `warp.yaml` as modular
LinkML extensions under `src/warp/schema/extensions/` (composed in
`warp_full.yaml` via `StatementSet` mixins without changing any WARP IRI), with
OWL relations under `src/warp/owl/extensions/`, examples under
`extensions/examples/`, and tests under `extensions/tests/`.

To build, validate, and test core + all parked extensions together (output in
`build/extensions/`, not committed):

```
make extensions
# or without make:
python scripts/build.py extensions --require-robot
```

The historical design proposals written during early development ("0.4" labels
the proposal round, not a release), the early build guide (Q/D/R decision
codes), and the critical appraisal design record live in
[docs/proposals/](docs/proposals/) (`warp-proposals-0.4.html`,
`warp-0.4-dev-guide.md`, `warp-0.4-reference.html`, `warp-0.8-appraisal.md`).

</details>

## Known gaps and upstream contributions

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
- SEPIO's slots carry WARP IRIs until SEPIO grounds its own.

**In CAMO** (known limits; WARP succeeds CAMO and no longer waits for these):
- `CausalEdge` defines its fields as inline `attributes`. Promoting them to
  top-level `slots` would let this profile reuse them instead of re-listing
  them, and clears many of the "ambiguous attribute" warnings from `gen-owl`.
- Rename edge `direction` and `strength` to match the names used here.
- CAMO 0.10.0 already replaces `token_or_type` with `scope`; WARP keeps its
  existing scope enum and IRIs for compatibility.

**Elsewhere:**
- Semantic unit definitions are working glosses pending confirmation with Lars Vogt.
- ECO lacks ecological study designs (natural experiment, BACI, case study,
  practitioner experience, Indigenous knowledge): a joint ECO term request.
  `StudyDesignEnum`'s values are candidates.
- Critical appraisal: CEECAT v0.3 is a prototype, with open questions for its
  authors and CEE.
- LinkML's OWL generator needs post-processing (`clean_owl.py`); most of the
  fixes are now in progress upstream.

The prepared material for each is in [docs/handoffs.md](docs/handoffs.md).

## Repo layout

```
warp.yaml                     core WARP profile: causal + interaction + appraisal (edit this)
src/warp/schema/
  warp_templates.yaml         schema for node templates
  extensions/                 parked modular extensions (warp_full.yaml + group modules)
  upstream/                   vendored SEPIO and CAMO (never edit)
src/warp/owl/
  warp-relations.ttl          core WARP predicates, declared once (edit this)
  extensions/                 parked extension predicates
  catalog-v001.xml            resolves owl:imports for ROBOT
templates/
  node_templates.yaml         node templates (edit this)
vocab/
  scales.yaml                 source scales (edit this) → SKOS
  local/                      local term register (edit this): local places → SKOS; local classes → OWL
  appraisal/source/           appraisal tool CSVs (edit these: CEECAT v0.3)
  appraisal/*.yaml            GENERATED scheme records (build_scheme.py) → SKOS
config/
  profiles.yaml               predicate-group profiles (edit this)
  rosetta.yaml                how each slot reads in a statement's English sentence (edit this)
patterns/                     GENERATED DOSDP patterns, prefixes, fill tables
scripts/                      build, derivation, validation, RDF/OWL export, profiles, and reports
                              (see docs/execution-guide.md for commands and scripts/build.py)
docs/                         how-to guides, HTML docs (docs/html/), and design archive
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