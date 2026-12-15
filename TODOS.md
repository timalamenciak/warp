# TODOs

What is left needs a person. The agent-doable work from the December 2026 plan
([docs/todo-execution-plan.md](docs/todo-execution-plan.md)) is done; what it
changed is in [CHANGELOG.md](CHANGELOG.md). Longer-term work is in
[ROADMAP.md](ROADMAP.md). The previous list, with its section numbers, is
`TODOS.md` at commit `5cd7510`.

## 1. Decide

- [ ] Go through [docs/decisions.md](docs/decisions.md): 7 core rows (shared
      core, `causal`, and `interaction` — none require schema changes), plus 15
      rows for proposed/parked extensions. Answer "accept all", or name the ones
      to change. D1 (in the parked cost extension) is the only recommendation
      that changes a schema.

## 2. Review

- [ ] Read [docs/html/basic.html](docs/html/basic.html) as a newcomer. It is the
      plain-language entry point to the WARP schema. Check the plain-language
      scope labels, especially "sometimes" for contingent.
- [ ] Read the sentences in
      [project/reports/statements.md](project/reports/statements.md), ideally with
      a reviewer. Are the clause order, the past tense for single cases, and the
      new `WarpCausalPredicateEnum` verbs (`increases`, `decreases`, `inhibits`)
      reading naturally?
- [ ] Have a student translate two or three of their CAMO edges with
      [docs/html/camo.html](docs/html/camo.html). Where they guess is what to fix.

## 3. Send

Packets are ready in [docs/handoffs.md](docs/handoffs.md). Nothing has been sent.

- [ ] Lars Vogt: six questions (packet 4). The first could cause rework, so ask
      it soonest.
- [ ] CEE and Ko Konno: three questions (packet 3). Needed before a published
      review uses the appraisal ratings.
- [ ] ECO: agree terms 1 to 11 with colleagues, then file (packet 1).
- [ ] SEPIO: contact Matthew Brush, then four pull requests (packet 2).
- [ ] ELMO: add a tidal restoration action, or say what to use (packet 8).

## 4. Work with people

- [ ] Knowledge holders: CARE metadata guidance (consent references, attribution
      and identity options, naming territories in `place`, wording on Indigenous
      knowledge in `docs/appraisal.md`, and whether ECO should have an Indigenous
      knowledge term; packet 5). Individual KG instances govern their own intake
      and access controls.
- [ ] Loom: fill the new fields and settle the annotation workflow (packet 6).
- [ ] Appraisal pilot: two people appraise 10 to 20 restoration papers at
      Level 1, starting with Murphy 2005. This is also the calibration set for
      `warp-design-prefill/1` and for evidence weights.
- [ ] Practitioners: a transparency checklist for case reports, since no
      risk-of-bias scheme applies to them.

## 5. Supply a source

An agent can finish each of these once you provide the document.

- [ ] One real annotated paper, to replace the bloodroot placeholders (citation,
      quotation, numbers).
- [ ] The Mountain Sucker and Spring Salamander recovery strategies, to check
      the recommendation example's wording and the DFO and ECCC scales in
      `vocab/scales.yaml`.
- [ ] Iacona et al. 2018, Appendix S1 (the workbook), to compare with
      `CostQualifiers`.
- [ ] Oron and Hamod 2008 and the Florida program report, for the cost
      example's amounts and citations.

## 6. Phase 3: Vogt Alignment — Semantic Units, Rosetta Statements, and the Semantic Ladder

Deferred from the Phase 1/2/4 hardening pass so that core schema, OWL/BFO
hygiene, derivation rules, and documentation settle first. Implement in the
following order, referencing:

- Vogt, Kuhn & Hoehndorf (2024), *Semantic units*, J Biomed Semantics 15:7
  (`doi:10.1186/s13326-024-00310-5`)
- Vogt et al. (2025), *A Framework for FAIR and CLEAR Ecological Data and
  Knowledge* (`arXiv:2508.08959`)
- Vogt et al. (2026), *Rosetta Statements*

### 6.1 Research & Alignment Contract (`docs/semantic-units.md`)

- [ ] Extract exact definitions and RDF graph structures from Vogt 2024/2025/2026:
      statement unit types, compound unit types, named-graph separation of unit
      resource vs. data graph, and Rosetta Statement-type definitions.
- [ ] Write `docs/semantic-units.md` mapping every Vogt concept to its WARP
      counterpart (implemented, planned, or explicitly out of scope), with page
      references and unresolved questions for Lars Vogt (`docs/handoffs.md`,
      packet 4).
- [ ] Define the **Semantic Ladder** progression in WARP (from Rung 0 verbatim
      text / `original_text` → Rung 1 unlinked `EcoStatement` → Rung 2
      Rosetta statement unit with typed positions → Rung 3 template-backed
      `NodeDefinition` OWL classes → Rung 4 OWL 2 EL projected axioms), plus a
      lossless-climbing rule ensuring higher rungs never overwrite lower rungs.

### 6.2 `SemanticUnitScopeEnum` & Formal Scope Semantics (`docs/scope-semantics.md`)

- [ ] Verify `assertional`, `contingent`, `prototypical`, and `universal`
      against Vogt's statement unit types; replace working glosses in
      `warp.yaml` with cited definitions and `meaning` IRIs.
- [ ] Decide whether any additional Vogt statement unit types (e.g.,
      terminological, identification, or observation/measurement units) belong
      in WARP.
- [ ] Separate `unclear` from the ontological scope taxonomy (either move to a
      workflow review flag / explicit `scope_status`, or formally document it as
      a non-ontological curation sentinel excluded from RDF/OWL).
- [ ] Write `docs/scope-semantics.md` specifying the exact RDF/OWL pattern for
      every `(scope × negated)` combination:
      - `assertional` → ABox assertions / named-graph particulars;
      - `universal` (affirmed) → OWL 2 EL `SubClassOf (p some Y)` (when
        undisputed and unscoped);
      - `contingent` → non-universal existential pattern (or explicit reified
        non-entailing representation);
      - `prototypical` → explicitly non-OWL-entailing representation (since OWL
        2 has no non-monotonic defaults);
      - negated forms (`negated: true`) → explicit rules preventing unsound
        existential or universal negation entailments.
- [ ] Add valid & invalid fixtures plus automated tests for each `(scope ×
      negated)` combination.

### 6.3 Semantic Unit Schema Layer & Compound Units

- [ ] Introduce a `SemanticUnit` mixin/contract in `warp.yaml` carrying
      semantic-unit metadata (`semantic_unit_type`, `data_graph_iri`,
      `semantic_ladder_rung`, `rosetta_statement_type` + version).
- [ ] Decide and record the exact mapping between `EcoStatement` (discursive
      assertion by an agent), `EcoProposition` (content / data graph), and
      Vogt's statement unit resource.
- [ ] Model Vogt **compound units** explicitly where WARP already groups
      statements:
      - **Dataset / StatementSet unit** (`StatementSet` as a compound unit);
      - **Item / Entity unit** (all statements about a given node, taxon, site,
        or project);
      - **Granularity / Context unit** (grouping statements sharing spatial,
        temporal, or ecosystem context);
      - **Causal network / Item-group unit** (multi-step causal chains,
        mediation/moderation pathways, and synthesis clusters).
- [ ] Align per-unit access control (`CareMetadata`) with Vogt's compound-unit
      granularity so access boundaries apply cleanly at statement-unit and
      compound-unit levels.

### 6.4 Named-Graph RDF Export (`TriG`) & Discursive vs. Ontological Separation

- [ ] Upgrade `scripts/export_rdf.py` to support **RDF 1.1 Named Graphs
      (`TriG` / `N-Quads`, e.g., `project/statements.trig`)** following Vogt's
      and Nanopublication architecture:
      - Separate each statement unit's **assertion / data graph** from its
        **provenance / discursive metadata graph** (`contributions`,
        `reportedIn`, `hasEvidenceLines`, `recordMetadata`, `care`).
      - Remove bare default-graph `<subject_class> <predicate> <object_class>`
        relation triples from the flat graph (which risk class-as-individual
        punning if merged), placing them inside scoped named graphs instead.
      - Export `SiteDefinition` non-geometric metadata (area, tenure,
        precision, CARE) and `StrategyDefinition` metadata into named graphs
        rather than silently dropping them in `NOT_EXPORTED`.
- [ ] Add SPARQL / SHACL parity tests confirming the same corpus validates in
      YAML, JSON Schema, and RDF/SHACL with identical pass/fail outcomes, and
      round-trips without data loss.

### 6.5 Formal Rosetta Statement-Type Architecture

- [ ] Evolve `config/rosetta.yaml` from a flat rendering config into versioned,
      machine-readable **Rosetta Statement-Type schemas** (one per predicate
      group / statement class, with typed subject/object/qualifier positions,
      dynamic label templates, and explicit `rosetta_statement_type_id` +
      version IRIs).
- [ ] Implement the formal **Rosetta Statement RDF/OWL pattern** (connecting
      subject, verb/predicate, object, and optional positions via Vogt's
      statement-type structure) alongside the plain-language rendering in
      `scripts/render_statements.py`.
- [ ] Add a conformance test verifying every active predicate group has a
      complete Rosetta statement type, verbalization rules, RDF named-graph
      template, and OWL projection policy.

## Waiting on others (no action)

- LinkML: after the release with the fixes in packet 7, an agent upgrades and
  trims `scripts/clean_owl.py`.
- SEPIO: after it grounds its terms, an agent adds the mapping file (packet 2).

## Out of scope

Each needs its own proposal first: phase 3 appraisal (applicability, certainty
domains, CEESAT), feedback-model additions, `ThreatAssessment`, a
rate-of-interaction template, a valuation group, bulk tolerance imports.
