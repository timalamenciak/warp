# Decisions waiting for the maintainer

Each row works today as the second column says. The third is a recommendation,
not a decision. Answer with "accept all", or name the rows you would change.
Row IDs (`D1`–`D22`) are kept stable for cross-references; codes in brackets
point to questions in the advanced design archive (`docs/proposals/`).

---

## Core WARP (causal, interaction, and shared core)

There are currently **no pending schema-changing decisions** for the two core
predicate groups (**causal** and **interaction**). The seven items below cover
shared core conventions (`EcoAgent`, `CareMetadata`, `EcoStatement.place`,
`EcoContribution`, plain-language rendering) and output-policy choices that each
knowledge graph instance sets in its own configuration.

### Confirm what is already built

| # | Scope | Today | Recommended |
|---|---|---|---|
| D5 | Core (`EcoAgent`) | A government document's claimant is the issuing department (originally raised in recommendation Q1; applies to any statement citing a government report). | Keep. Credit Indigenous contributors in `care` and as contributors. |
| D10 | Core (`CareMetadata`) | A statement's `care` access level decides whether outputs and exports may include it (originally raised in cost Q2; applies across core WARP outputs). | Keep: exports leave restricted records out by default. |
| D14 | Core (`EcoStatement.place`) | ENVO ecoregions are allowed in `place`; RESOLVE is not registered. | Keep until a source uses another scheme. |
| D15 | Core (`EcoContribution`) | A `reviewer` contribution is allowed on any record. | Keep. |
| D17 | Core (rendering) | Plain-language sentence templates (`config/rosetta.yaml`) are not published as formal Rosetta statement types. | Wait until reviewers have read the sentences. |

### Choose per knowledge graph instance (output policies)

Each WARP-based knowledge graph sets its own explicit, versioned output policy.
The example policies in `config/` are illustrations; no output runs without one.

| # | Scope | Choice | Starting point |
|---|---|---|---|
| D18 | Core (EGM output) | What an evidence gap map counts: statements, studies or study results. | Studies. |
| D19 | Core (`EcoEvidenceLine`) | Evidence-type weights in synthesis or output policies. | None, until a calibration set exists. |

---

## Proposed / parked predicate extensions (advanced)

The remaining 15 rows concern the five proposed predicate groups temporarily
parked as optional extensions under `src/warp/schema/extensions/`
(**recommendation**, **tolerance**, **cost**, **implementation**, **criteria**)
plus **strategies** and **sites**. None of these affect core WARP (`causal` and
`interaction`).

<details>
<summary>Show decisions for proposed / parked extensions (D1–D4, D6–D9, D11–D13, D16, D20–D22)</summary>

### Would change an extension schema or rule

| # | Extension | Today | Recommended |
|---|---|---|---|
| D1 | Cost | Opportunity and transaction costs look like any other cost (cost Q1). | Add an optional `cost_type` (financial, opportunity, transaction) to `CostQualifiers`, not a second predicate, and not to identity. |
| D2 | Strategies | "Burn or mow" has no field; "mow until cover exceeds 50%" is text in `repeat.until` (strategy Q3). | Record alternatives as two strategies. Keep the condition as text until several real examples show a shared structure. |
| D3 | Recommendation | Guidance about filling a knowledge gap has to take a node as its object (recommendation Q3). | Keep. Write the gap as an open-question proposition and cite it in `justified_by`. |
| D4 | Recommendation | Conditions on guidance go in `context` (recommendation Q4). | Keep until real guidance does not fit. |

### Confirm what is already built in parked extensions

| # | Extension | Today | Recommended |
|---|---|---|---|
| D6 | Recommendation | Each agency's priority scale is kept, with no shared scale (recommendation Q2). | Keep: the steps are not equivalent across agencies. |
| D7 | Tolerance | The group is called tolerance (tolerance Q1). | Keep. "Niche" claims more than the sources do. |
| D8 | Tolerance | No database has been imported (tolerance Q4, Q6). | For the first import: the database is the claimant, an evidence line cites what it compiled, and scope is prototypical with a review flag. Check the licence first. |
| D9 | Cost | `payment_rate` is accepted as a cost basis and flagged (cost Q5). | Keep. A payment shows what a program pays, not what the landowner bears. |
| D11 | Implementation / Sites | Two site records are the same place only if they share an ID (sites Q2). | Keep. Overlap detection would need a geometry library. |
| D12 | Criteria / Sites | Ecosystem attributes are SER's six, marked provisional (sites Q4). | Keep until a federal process names its own. |
| D13 | Criteria | `degraded_area` and `effective_restoration` stay local terms, because each is defined only by the criteria set applied (D14). | Confirm. |
| D16 | Recommendation / Strategies / Cost / Sites | No mapping to CMP Open Standards, Miradi, FERM or Cook et al. 2017 (recommendation Q6, strategy Q7, cost Q6, sites Q7). | Wait for a named registry or plan to import, then map only that one. |

### Extension output-policy choices (before real use)

| # | Extension | Choice | Starting point |
|---|---|---|---|
| D20 | Tolerance | How tolerance ranges combine: union, intersection or envelope. | Union: it keeps gaps visible. |
| D21 | Implementation / Criteria | Target 2: planned work, contested sites, automated verdicts, restricted records. | Planned work, automated verdicts and restricted records left out; contested sites reported separately. |
| D22 | Cost | Price index, exchange rates and wage series for cost transfer. | Named, dated official series (e.g. Statistics Canada) in the transfer rule. The shipped numbers are placeholders. |

</details>
