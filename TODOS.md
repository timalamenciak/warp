# TODOs

What is left needs a person. The agent-doable work from the December 2026 plan
([docs/todo-execution-plan.md](docs/todo-execution-plan.md)) is done; what it
changed is in [CHANGELOG.md](CHANGELOG.md). Longer-term work is in
[ROADMAP.md](ROADMAP.md). The previous list, with its section numbers, is
`TODOS.md` at commit `5cd7510`.

## 1. Decide

- [ ] Go through [docs/decisions.md](docs/decisions.md): 22 rows, each with a
      recommendation. Answer "accept all", or name the ones to change. D1 is
      the only recommendation that changes the schema.

## 2. Review

- [ ] Read [docs/html/basic.html](docs/html/basic.html) as a newcomer. It is the
      page the public will see. Check the plain-language scope labels,
      especially "sometimes" for contingent.
- [ ] Read the sentences in
      [project/reports/statements.md](project/reports/statements.md), ideally with
      a reviewer. Are the order, the past tense for single cases, and "reduces"
      for `prevents` on measured quantities right?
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

- [ ] Knowledge holders: private intake, consent, attribution, territories, and
      the wording on Indigenous knowledge (packet 5). Blocks any community
      knowledge entering WARP.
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

## Waiting on others (no action)

- LinkML: after the release with the fixes in packet 7, an agent upgrades and
  trims `scripts/clean_owl.py`.
- SEPIO: after it grounds its terms, an agent adds the mapping file (packet 2).

## Out of scope

Each needs its own proposal first: phase 3 appraisal (applicability, certainty
domains, CEESAT), feedback-model additions, `ThreatAssessment`, a
rate-of-interaction template, a valuation group, bulk tolerance imports.
