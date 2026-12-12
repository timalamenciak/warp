# Decisions waiting for the maintainer

Each row works today as the second column says. The third is a recommendation,
not a decision. Answer with "accept all", or name the rows you would change.
Codes in brackets point to the questions in `docs/proposals/`.

## Would change the schema or a rule

| # | Today | Recommended |
|---|---|---|
| D1 | Opportunity and transaction costs look like any other cost (cost Q1). | Add an optional `cost_type` (financial, opportunity, transaction) to `CostQualifiers`, not a second predicate, and not to identity. |
| D2 | "Burn or mow" has no field; "mow until cover exceeds 50%" is text in `repeat.until` (strategy Q3). | Record alternatives as two strategies. Keep the condition as text until several real examples show a shared structure. |
| D3 | Guidance about filling a knowledge gap has to take a node as its object (recommendation Q3). | Keep. Write the gap as an open-question proposition and cite it in `justified_by`. |
| D4 | Conditions on guidance go in `context` (recommendation Q4). | Keep until real guidance does not fit. |

## Confirm what is already built

| # | Today | Recommended |
|---|---|---|
| D5 | A government document's claimant is the issuing department (recommendation Q1). | Keep. Credit Indigenous contributors in `care` and as contributors. |
| D6 | Each agency's priority scale is kept, with no shared scale (recommendation Q2). | Keep: the steps are not equivalent across agencies. |
| D7 | The group is called tolerance (tolerance Q1). | Keep. "Niche" claims more than the sources do. |
| D8 | No database has been imported (tolerance Q4, Q6). | For the first import: the database is the claimant, an evidence line cites what it compiled, and scope is prototypical with a review flag. Check the licence first. |
| D9 | `payment_rate` is accepted as a cost basis and flagged (cost Q5). | Keep. A payment shows what a program pays, not what the landowner bears. |
| D10 | A cost's `care` access level decides whether outputs may use it (cost Q2). | Keep: exports leave restricted records out. |
| D11 | Two site records are the same place only if they share an ID (sites Q2). | Keep. Overlap detection would need a geometry library. |
| D12 | Ecosystem attributes are SER's six, marked provisional (sites Q4). | Keep until a federal process names its own. |
| D13 | `degraded_area` and `effective_restoration` stay local terms, because each is defined only by the criteria set applied (D14). | Confirm. |
| D14 | ENVO ecoregions are allowed in `place`; RESOLVE is not registered. | Keep until a source uses another scheme. |
| D15 | A `reviewer` contribution is allowed on any record. | Keep. |
| D16 | No mapping to CMP Open Standards, Miradi, FERM or Cook et al. 2017 (recommendation Q6, strategy Q7, cost Q6, sites Q7). | Wait for a named registry or plan to import, then map only that one. |
| D17 | Sentence templates are not published as Rosetta statement types. | Wait until reviewers have read the sentences. |

## Choose before real use

The example policies in `config/` are illustrations. No output runs without one.

| # | Choice | Starting point |
|---|---|---|
| D18 | What an evidence gap map counts: statements, studies or study results. | Studies. |
| D19 | Evidence-type weights. | None, until the calibration set exists. |
| D20 | How tolerance ranges combine: union, intersection or envelope. | Union: it keeps gaps visible. |
| D21 | Target 2: planned work, contested sites, automated verdicts, restricted records. | Planned work, automated verdicts and restricted records left out; contested sites reported separately. |
| D22 | Price index, exchange rates and wage series for cost transfer. | Statistics Canada series, each named and dated in the rule. The shipped numbers are made up. |
