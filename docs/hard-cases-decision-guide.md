# Hard-Cases Decision Guide for Ecological Causal Annotation

This one-page reference resolves the five recurring judgment calls that most often split annotators when translating ecological and restoration articles into WARP statements. Every rule below is grounded in real inter-annotator comparisons (Desserud & Naeth 2013, Stover et al. 2017, McLachlan & Knispel 2005, Onuferko et al. 2018, Woosaree et al. 2018).

---

## 1. Variable Granularity — When to Split vs. Aggregate Nodes

* **Never lump variables that have distinct or opposing responses.**
  If a paper tests individual nutrients or soil variables separately ($\text{NH}_4^+$, $\text{NO}_3^-$, $\text{K}$, pH, EC) and reports different or opposite effects, create **separate neutral variable nodes** (e.g., *Soil ammonium concentration*, *Soil potassium concentration*), never a single generic *Soil nutrients* node.
  * *Example (Desserud & Naeth 2013):* *Festuca hallii* shoot biomass correlated positively with $\text{NH}_4^+$ ($r^2 = 0.14$) but negatively with $\text{K}$ ($r^2 = 0.19$). Lumping both into *Soil nutrients* produces false, contradictory statements.
* **Separate anatomical/response metrics when analyzed separately.**
  Keep *shoot biomass*, *root biomass*, *leaf length*, and *percent cover* as distinct nodes when the paper tests them separately (they frequently differ in statistical significance and sign).
* **Use `composite_variable` + `composition` for assemblages and seed mixes.**
  When an experiment compares multi-species mixes or reports community-level cover/richness (e.g., Woosaree et al. 2018's 18-species diverse mix), model the assemblage/mix as a composite node rather than exploding 5 treatments $\times$ 20 species into 95 low-value `associated_with` statements.
* **Keep nodes neutral.**
  Put direction on the **predicate** (`increases`, `decreases`, `inhibits`), not on the node (`Festuca hallii leaf length`, never `Increased leaf length of Festuca hallii`).

---

## 2. Inclusion & Stopping Rule — What Gets a `CausalStatement`?

* **Include:** tested hypotheses, manipulated treatment contrasts vs. a comparator, statistically evaluated relationships (including non-significant and null findings), and explicitly stated mechanisms.
* **Exclude from `CausalStatement`:**
  * Bare descriptive species presence/absence lists across sites or age classes without a tested contrast or causal/associational claim (e.g., McLachlan & Knispel 2005's 18-species inventory table). Record those as `EcoStudyResult` records rather than dangling/isolated nodes.
  * **Controls and reference arms are comparators, never causal subjects.** Record *"no-straw control"* or *"undisturbed reference prairie"* in `comparator` (`untreated_control`, `reference_undisturbed`), never as a subject node with outgoing edges.
  * **Uniform experimental preconditions** applied equally to every plot (e.g., seeding both treatments identically in Desserud 2013, or rototilling both straw and control strips) explain no between-arm difference and do not get isolated treatment nodes.

---

## 3. Per-Statement Evidence — Randomized Contrasts vs. Covariate Correlations

A randomized field experiment often reports **two completely different kinds of findings**:

| Finding inside the paper | `predicate` | `causal_language` | `evidence_type` | `causal_direction` |
|---|---|---|---|---|
| **Manipulated treatment contrast** (e.g., high straw vs. no straw on *F. hallii* cover) | `increases` / `decreases` / `contributes_to` | `direct_causal` or `uncertain_causal` (or `no_relationship` if null) | `randomized_experiment` | `asserted` (`experimental`) |
| **Unmanipulated covariate regression** across plots/sites (e.g., ambient soil K, pH, EC, or $\text{NO}_3^-$ vs. biomass) | `correlated_with` (or `associated_with` if no stat) | `associational` | `observational_cross_sectional` (or `observational_longitudinal` if lagged/prior-year) | `uncertain` or `not_addressed` (never `experimental`) |

* **Always check the Discussion for reverse causality before orienting a correlation.**
  * *Example (Desserud & Naeth 2013):* *Poa pratensis* leaf length correlated negatively with current-year $\text{NO}_3^-$ ($r^2 = 0.24$, $p = 0.001$). In the Discussion (p. 545), the authors interpret this as **plant uptake depleting soil $\text{NO}_3^-$** (*"leaf growth incorporated $\text{NO}_3^-$"*), not high $\text{NO}_3^-$ inhibiting leaf length.
* **Always cross-check Abstract summaries against Results tables and figures.**
  * *Example (Desserud & Naeth 2013):* The Abstract states both species were *"positively affected by ... potassium"*, whereas Section 4.3 and Fig. 4b report negative correlations with current-year K ($r^2 = 0.19$ and $r^2 = 0.50$). Results text, tables, and figures take precedence over an Abstract summary.

---

## 4. The 4-Way Routing Rule — Dose vs. Time vs. Site vs. Moderation

Never place ontology terms (such as PATO *mass*, *duration*, *time*, or *age*) into `moderation.moderator_node_ids`. Route each source of variation to its dedicated WARP slot:

| Source of variation in the paper | Where it goes in WARP | Never put it in |
|---|---|---|
| **Multiple levels of the subject treatment** (e.g., `0.5 kg/m²` low straw vs. `1 kg/m²` high straw) | `dose` (`QuantityValue`) and/or `dose_level`, `comparator.comparator_dose`, and `effect_strength.dose_response: true` | `moderation` |
| **Time since intervention, restoration age, or season** (e.g., effects disappearing by year 3 in Stover 2017; spring vs. summer bees in Onuferko 2018; young/mid/old prairies in McLachlan 2005) | `temporal_extent.time_since_intervention_months` / `_text`, `observation_seasons` (`SeasonEnum`), and `stability: explicitly_denied` when a treatment effect fades out | `moderation` (`PATO:0001309` / `PATO:0000011`) |
| **Site-specific sign flips or single-site effects** (e.g., glyphosate increased native forbs at Site 1 but decreased them at Site 3 in Stover 2017) | Separate statements with `scope: assertional` + `place`/`context` (one per site), or a pooled `scope: contingent` statement noting site dependence | `moderation` with a PATO term |
| **True third-variable interaction** (e.g., straw effect depends on soil texture, or treatment A $\times$ treatment B) | `predicate_qualifiers.moderation` with `moderator_node_ids` pointing to an **actual `CausalNode` ID** in the statement set | Free text or PATO CURIEs |

---

## 5. Null Results vs. Non-Significant Tests

WARP separates **statistical non-significance** from an **explicitly asserted null relationship**:

1. **Tested and not statistically significant ($p > \alpha$):** Record the direction tested with `effect_strength.significance: not_significant` and `p_value` (e.g., *F. hallii* all-sites leaf length across straw levels, $p = 0.817$ in Table 1).
2. **Authors explicitly conclude no relationship / no effect** (e.g., *"straw treatments had little effect on P. pratensis"*):
   * Set **`negated: true`** and **`causal_language: no_relationship`** (WARP enforces `negated` $\iff$ `no_relationship`).
   * Record `effect_strength.significance: not_significant` (and `p_value` if given), and **leave `qualitative_descriptor` empty** (never rate a null relationship as `weak` or `strong`).
   * Keep `scope` at the study's actual scope (`prototypical` for multi-site experiments, `assertional` for single-site observations—never flip a multi-site experiment to `assertional` merely because the result was null).

---

## Quick Checklist Before Marking Complete

* **Core fields first:** `subject`, `predicate`, `object`, `scope`, `modality`, `causal_language`, `comparator`, `dose`/`dose_level` (if applicable), `temporal_extent`, `effect_strength` (`significance`, stats), and `hasEvidenceLines`.
* **Advanced qualifiers (`stability`, `reversibility`, `temporal_ordering`, `philosophical_accounts`):** Leave **omitted** unless the source explicitly discusses them.
* **Read the Rosetta readback sentence:** If the generated English sentence contradicts the paper or drops a key condition, fix the statement before accepting it.
