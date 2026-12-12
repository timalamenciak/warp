# WARP TODO execution plan

Approved scope and decisions, 11 December 2026. Packages P1 to P8 were finished
on 12 December 2026. What remains needs people: [TODOS.md](../TODOS.md), with
the open decisions in [decisions.md](decisions.md) and the material to send in
[handoffs.md](handoffs.md). Section numbers below refer to `TODOS.md` at commit
`5cd7510`.

## Scope and decisions

- WARP first; related repositories receive handoff specifications.
- WARP succeeds CAMO completely. No CAMO import dataset or migration helper is
  needed. Conflicting node-state qualifiers are validation errors, not conversions.
- Upstreaming preserves local vocabulary IRIs and adds mappings; it does not
  rewrite statements or proposition IDs. Examples and positive test fixtures must
  contain no unresolved ontology placeholders. Explicit invalid-input tests remain
  tests of rejected values, not unresolved examples.
- Improve the existing model. Phase 3 appraisal, feedback-model additions,
  ThreatAssessment, a rate-of-interaction template and a valuation group are
  excluded; they need a separate scope decision.
- Merge authored StatementSets before derivation. Identical repeated IDs are
  acceptable; conflicting records fail. Preserve authored inputs and open questions.
- Keep causal context outside proposition identity and causal-language fields
  optional. Human-confirmed extraction is manual, with pipeline credit.
- Comment loss is acceptable in generated outputs, never as an implicit rewrite
  of authored source files.
- Use synthetic, clearly labelled fixtures; real annotations are not prerequisites
  for schema functionality, migration or output prototypes.
- Scientific/reporting policies are explicit, versioned configuration. Preserve
  source values and provenance; require a policy where no default is justified.
- Documentation stays in the repository. Add an issue template; describe intake
  as proposed and remove promises of an undefined private route.

## Execution packages

| Package | Work | TODO sections | Acceptance |
|---|---|---|---|
| P1 | Reconcile decisions, stale assumptions and task ownership | all | Every open item has a disposition |
| P2 | OWL DL repair, Windows build entry point, profile dependencies | 0.4, 7.1b–7.2, 8.3–8.4 | Actual ROBOT EL/DL plus full build pass |
| P3 | Merge, cross-file IDs, authored proposition protection | 7.1–7.2 | Conflict, preservation, order and idempotence tests |
| P4 | Assertion provenance, source certainty, annotation/study metadata, migration, candidate report | 1, 4–5 | Synthetic migrations validate; no automatic study merge |
| P5 | Terminology report/tools, verified mappings, scale and placeholder audit | 1.2, 4, 7.3, 8.1–8.2 | Source-backed decisions and explicit unresolved terms |
| P6 | Rendering, four output prototypes, explicit policies | 6, 8.5–8.9 | Provenance and missing-policy tests |
| P7 | Existing-model proposals and external protocol comparisons | 4, 8.5–8.9 | Concrete proposals for decisions; accepted rules implemented |
| P8 | HTML audit, issue template, release checklist, upstream/consultation packets | 0, 2–3, 8.4, 8.10 | Docs match behaviour; handoffs are reviewable |

Dependencies: P2 and P3 establish the build and input contract; P4 precedes P6;
P5 feeds examples and mappings; P8 incorporates all changes. Research and drafting
may proceed while a human decision is pending. No external messages are authorized.

## Verification and delivery

Edit authoritative inputs only; regenerate all generated files. New rules and
scripts have meaningful tests. Version changed derivation rules; document ID
changes. Update the changelog and behavioural documentation. Run `make all`,
including real ROBOT validation, and review generated diffs before committing.

Baseline: 591 tests passed; logical OWL EL passed; schema/relations OWL DL failed.
The initial checkout was clean. No new Python dependency is authorized without
asking (CLAUDE.md).

Only completed, verified tasks are checked off. Human/external blockers must name
the decision, person, source, permission or upstream result needed. Excluded
proposals are labelled as scope exclusions, not technical blockers.
