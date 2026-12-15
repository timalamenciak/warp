# Handoff packets

Prepared material for work that needs somebody outside this repository. Nothing
here has been sent. [TODOS.md](../TODOS.md) says who acts on each packet.

## 1. ECO: ecological study designs

ECO has no terms for ecological study designs (searched 2026-10-10, release
2026-07-10). A search of its tracker on 2026-12-12 for "ecolog",
"observational", "environmental", "field experiment", "expert" and
"indigenous" found no related request. The request goes to
<https://github.com/evidenceontology/evidenceontology/issues> as one new
ecology and environmental evidence domain, with WARP's annotations as the
worked use case. `StudyDesignEnum` and `WarpEvidenceTypeEnum` then gain
`meaning:` IRIs.

Before sending: agree terms 1 to 11 with WARP collaborators. **Term 12 must
not be sent without knowledge holders** (packet 5).

### Draft terms

Definitions follow ECO's "A type of … evidence that …" style. Parents are
existing ECO terms.

| # | Proposed label | Proposed parent | Draft definition | CAMO value it would ground |
|---|---|---|---|---|
| 1 | field experiment evidence | ECO:0000006 experimental evidence | A type of experimental evidence resulting from a manipulation carried out in a natural or semi-natural setting, in which treatments are applied to field plots, sites or populations and compared with untreated or alternative-treatment controls. | randomized_experiment (field case) |
| 2 | randomized field experiment evidence | #1 | A type of field experiment evidence in which treatments are assigned to experimental units at random. | randomized_experiment |
| 3 | before-after-control-impact evidence | #1 (or ECO:0000006 if not judged a field experiment) | A type of evidence comparing a variable before and after an intervention or impact at affected and unaffected sites, so that change due to the intervention can be separated from background change. | quasi_experiment (BACI) |
| 4 | natural experiment evidence | ECO:0000006 experimental evidence | A type of evidence in which the comparison groups are created by an event or circumstance not controlled by the investigator (e.g. a wildfire, a flood, a policy boundary), analysed as if it were a treatment. | natural_experiment |
| 5 | observational study evidence | new branch under ECO:0000000 evidence, or under ECO:0000006 (to discuss with ECO) | A type of evidence obtained by measuring or recording variables in their natural setting without the investigator assigning treatments. | parent for #6–#8 |
| 6 | longitudinal observational study evidence | #5 | A type of observational study evidence in which the same units are measured repeatedly over time (e.g. monitoring plots, panel surveys). | observational_longitudinal |
| 7 | cross-sectional observational study evidence | #5 | A type of observational study evidence in which units are measured at a single point in time and compared across conditions. | observational_cross_sectional |
| 8 | case study evidence | #5 | A type of observational study evidence describing a single site, project or event in detail, without a comparison group designed in advance. | case_study |
| 9 | structural equation model evidence | ECO:0007672 computational evidence, or ECO:0000361 inferential evidence | A type of evidence in which hypothesised causal relationships among several variables are fitted to observational or experimental data as a system of equations. | structural_equation_model |
| 10 | practitioner statement evidence | ECO:0006151 documented statement evidence | A type of documented statement evidence in which a practitioner (e.g. a restoration practitioner, land manager or farmer) reports observations or outcomes from their own practice. Precedent: ECO:0006152 medical practitioner statement evidence. | practitioner_experience |
| 11 | expert elicitation evidence | ECO:0006151 documented statement evidence | A type of documented statement evidence obtained through a structured process of eliciting judgements from people with relevant expertise (e.g. Delphi, structured expert judgement). | expert_judgment |
| 12 | Indigenous knowledge evidence | **To be framed with knowledge holders. Do not submit without that.** | Placeholder. Should NOT be placed under "self-reported individual's statement evidence" (ECO:0006153): Indigenous knowledge is held and governed collectively, is often place- and practice-based, and is subject to community protocols (CARE). Consider whether ECO is the right home at all, and what governance any term would need. | indigenous_knowledge |

Not requested: meta_analysis and systematic_review map acceptably to
ECO:0000212 combinatorial evidence for now; modeling_simulation to
ECO:0007672 computational evidence; theoretical to ECO:0000361 inferential
evidence. Revisit if finer terms would change any output.

## 2. SEPIO: four pull requests

To `sepio-framework/sepio-linkml`, after contacting Matthew Brush, in this order:

1. `class_uri` and mappings from the LinkML classes to the SEPIO OWL terms, and
   a real default prefix in place of `https://example.org/sepio-model/`. Most
   valuable: `EcoStatement` and `EcoProposition` wait on it for `exact_mappings`.
2. `direction` as an enum: supports, disputes, neutral.
3. Evidence items by reference, not only inlined (`evidence_item_refs` here).
4. `evidence_object`: correlation, mechanism or both.

When the first is released, an agent adds
`src/warp/owl/warp-sepio-mapping.ttl`: one `owl:equivalentProperty` per slot
with a `slot_uri: warp:…` override (Q13).

## 3. CEE and CEECAT's authors

Three questions, for Ko Konno and CEE:

1. The workbook scores "Unclear" on questions 2.6 and 5.4 as "Yes". Is that
   intended? WARP follows it (`warp-ceecat-0.3/1`).
2. Is the 24 October 2021 workbook still the authoritative v0.3? The July 2024
   package contains that same file, and all its question texts match WARP's
   CSVs. (The workbook numbers two questions 5.4; WARP calls the second 5.5.)
3. May a published review use Level 1 appraisal: ratings per criterion, with the
   questions as guidance, and calibration reported?

## 4. Lars Vogt: one conversation

Send `docs/rdf-owl.md` and the generated `project/nodes.ttl`, `sites.ttl`,
`projects.ttl` and `axioms.ttl`, not the proposals. In this order:

1. Do particulars (sites, projects) belong in the node layer, or in a separate
   collection like documents? They are individuals today, never classes. Ask
   first: it is the only answer that could cause rework.
2. Is a tolerance a BFO disposition? Ranges stay in the reification layer, and
   only `has_habitat` projects. A disposition would need datatype facets, which
   leave OWL 2 EL.
3. Are part-to-part `precedes` relations wanted on strategies? Strategies use
   `BFO:0000051` (has part). `BFO:0000117` (has occurrent part) has been
   confirmed as a real term, so switching is possible if he prefers it.
4. What scope has forward-looking guidance about one named population? The
   example says `contingent`, `anticipated`.
5. Do the glosses on assertional, contingent, prototypical and universal
   (`SemanticUnitScopeEnum`) match his definitions? Are "sometimes" for
   contingent and the scope table in `docs/html/camo.html` fair?
6. In BFO 2020, qualities (`BFO:0000019`) inhere only in independent
   continuants, whereas processes have process profiles. Four WARP templates
   currently attach PATO qualities/characteristics to processes via
   `RO:0000052` (*characteristic of*) or `RO:0000053` (*has characteristic*):
   `quality_of_process_of_population`, `rate_of_ecosystem_process`,
   `intervention_with_level`, and `disturbance_or_stressor_with_intensity`.
   Should these move to BFO 2020 process profiles (or an OBO pattern he
   recommends)?

Not a question: whether prototypical statements project to OWL. OWL 2 has no
defaults, so they do not.

## 5. Knowledge holders

Nothing is drafted on their behalf. WARP is a schema rather than a hosted
intake service — each knowledge graph instance (private/internal or public)
governs its own consent and data-sovereignty workflow. To agree with knowledge
holders on the schema-level conventions, in one process:

- whether `CareMetadata` fields (`knowledge_holders`, `community`,
  `consent_reference`, `access_level`, `local_contexts_labels`, `protocols`)
  capture what communities need when using WARP internally or publicly;
- guidance on choosing between an ORCID, a pseudonym and no public identity;
- who authorizes the use of restricted records in aggregate totals
  (`authorization_reference` in a Target 2 output policy);
- how a territory is named in `place`, and when a broader place is used;
- the wording on Indigenous knowledge in `docs/appraisal.md`, section 5;
- whether ECO should have an Indigenous knowledge term at all.

Until then, no risk-of-bias scheme applies to Indigenous knowledge,
`check_statements.py` requires `care` metadata on statements authored by
Indigenous knowledge holders or community members, and exports leave restricted
records out by default.

## 6. Loom

WARP's side is ready. Loom needs to:

- fill `assertion_method` on statements and evidence lines: manual once a
  person confirms, with the pipeline as a contributor; automatic before that;
- write annotation confidence, notes and review flags to `EcoRecordMetadata`;
- run `manage.py warp contract` on the release, and confirm that `studies`,
  `study_links` and `study_appraisals` appear as supporting records;
- decide what annotators see, how scope is asked, who creates evidence lines,
  when derivation runs, and who reviews ungrouped statements (README, section 10);
- confirm that the five contribution roles cover its workflow;
- later: an appraisal task with blinding, a conflict-of-interest check and
  reconciliation.

## 7. LinkML's OWL generator

Nothing to file now. The maintainers are fixing most of what
`scripts/clean_owl.py` works around (checked 2026-12-12; WARP runs 1.11.1):

| Workaround | Upstream |
|---|---|
| restrictions on annotation properties | [#4158](https://github.com/linkml/linkml/pull/4158), merged after 1.12.1 |
| `slot_uri` in `slot_usage` never declared | [#4260](https://github.com/linkml/linkml/pull/4260), open |
| literal enums as classes | [#4279](https://github.com/linkml/linkml/pull/4279), open |
| one property, two kinds | [#4280](https://github.com/linkml/linkml/pull/4280), open |
| element `status` as a relative IRI | 1.12.0 no longer writes it |
| `xsd:date` outside OWL 2; `owl:oneOf` on named classes; predicate enums from an imported schema | no issue found |

After the release that contains these, an agent upgrades LinkML, removes each
job that has become unnecessary, and files whatever is left from the last row.

## 8. ELMO

`interventions.owl` has no tidal restoration action (checked 2026-12-12), so the
Kramer example's tidal restoration node has text and no OWL definition. Draft:
*tidal restoration process*, "an ecosystem management process in which tidal
flow to an area is re-established or increased".
