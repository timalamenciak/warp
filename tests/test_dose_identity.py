"""Dose and dose_level in causal proposition identity (warp-prop-identity/6).

All statements, nodes, doses, and assessments below are synthetic test data.
"""

import copy

import yaml

import derive_propositions as dp
import export_outputs as eo
import project_owl
from conftest import EXAMPLES, SCHEMA, load_yaml

SYNTH_NODES = [
    {
        "id": "node:synthetic_driver",
        "name": "Planting of synthetic driver",
        "entity_type": "management_intervention",
        "entity_term": "synthetic driver planting",
    },
    {
        "id": "node:synthetic_rosettes",
        "name": "Density of rosettes",
        "entity_type": "taxon",
        "entity_term": "synthetic rosettes",
    },
]


def synth_statement(sid, **kw):
    stmt = {
        "id": sid,
        "type": "CausalStatement",
        "subject": "node:synthetic_driver",
        "predicate": "decreases",
        "object": "node:synthetic_rosettes",
        "negated": False,
        "scope": "prototypical",
        "modality": "observed",
    }
    stmt.update(kw)
    return stmt


def synth_set(statements, propositions=None, assessments=None):
    data = {
        "id": "warp:set/synthetic-dose-test",
        "nodes": copy.deepcopy(SYNTH_NODES),
        "causal_statements": statements,
    }
    if propositions is not None:
        data["causal_propositions"] = propositions
    if assessments is not None:
        data["assessments"] = assessments
    return data


def test_rule_version_and_group_conditions():
    assert dp.RULE_VERSION == "warp-prop-identity/6"
    groups = {g["group"]: g for g in dp.load_groups(SCHEMA)}
    assert groups["causal"]["extras"] == []
    assert groups["causal"]["conditions"] == ["dose", "dose_level"]
    assert groups["causal"]["ranges"]["dose"] == "QuantityValue"
    assert groups["causal"]["ranges"]["dose_level"] == "DoseLevelEnum"
    assert groups["interaction"]["extras"] == []
    assert groups["interaction"]["conditions"] == []


def test_registry_reads_identity_conditions_group_agnostically(tmp_path):
    """Any group can declare warp_identity_conditions in schema annotations."""
    src = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
    src["classes"]["InteractionStatement"]["annotations"]["warp_identity_conditions"] = "place"
    upstream_src = SCHEMA.parent / "src" / "warp" / "schema" / "upstream"
    upstream_dst = tmp_path / "src" / "warp" / "schema" / "upstream"
    upstream_dst.mkdir(parents=True, exist_ok=True)
    for f in upstream_src.glob("*.yaml"):
        (upstream_dst / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    schema_copy = tmp_path / "warp.yaml"
    schema_copy.write_text(yaml.safe_dump(src, sort_keys=False), encoding="utf-8")
    groups = {g["group"]: g for g in dp.load_groups(schema_copy)}
    assert groups["interaction"]["conditions"] == ["place"]
    assert groups["interaction"]["extras"] == []


def test_no_dose_gives_old_six_field_key_and_stable_id():
    groups = {g["group"]: g for g in dp.load_groups(SCHEMA)}
    causal = groups["causal"]
    s = synth_statement("warp:statement/synth-nodose")
    key, missing = dp.identity_key(causal, s, False, "prototypical")
    assert key == "causal|node:synthetic_driver|decreases|node:synthetic_rosettes|affirmed|prototypical"
    assert missing == []

    # Verify worked example without dose produces exact unchanged key and ID.
    bloodroot = load_yaml(EXAMPLES / "bloodroot_statements.yaml")
    dp.derive_all(bloodroot, SCHEMA)
    ids = {p["id"] for p in bloodroot["causal_propositions"]}
    assert ids == {"warp:prop/6a8b39e1c03f", "warp:prop/question-bloodroot-garlic-mustard"}


def test_equivalent_dose_spellings_group_and_store_canonical_form(validator):
    """Synthetic equivalent dose spellings collapse to one canonical proposition."""
    s1 = synth_statement(
        "warp:statement/synth-eq-1",
        dose={
            "numeric_value": 5,
            "unit_text": "ramets/m²",
            "verbatim": "five ramets per sq m",
            "counted_entity": {
                "entity_term": "  synthetic\u00a0plants ",
                "entity_type": "taxon",
                "life_stage": "ramet_or_clonal_unit",
                "life_stage_term": "  synthetic\u00a0ramets  ",
            },
        },
    )
    s2 = synth_statement(
        "warp:statement/synth-eq-2",
        dose={
            "numeric_value": 5.0,
            "unit_text": "  ramets/m2\t ",
            "verbatim": "5.0 ramets/m2",
            "counted_entity": {
                "entity_term": "synthetic plants",
                "entity_type": "taxon",
                "life_stage": "ramet_or_clonal_unit",
                "life_stage_term": "synthetic ramets",
            },
        },
    )
    s3 = synth_statement(
        "warp:statement/synth-eq-3",
        dose={
            "minimum_value": 5,
            "maximum_value": 5.0,
            "unit_text": "ramets/m2",
            "verbatim": "5-5 ramets/m2",
            "counted_entity": {
                "entity_term": "synthetic plants",
                "entity_type": "taxon",
                "life_stage": "ramet_or_clonal_unit",
                "life_stage_term": "synthetic ramets",
            },
        },
    )
    data = synth_set([s1, s2, s3])
    dp.derive_all(data, SCHEMA)
    assert len(data["causal_propositions"]) == 1
    prop = data["causal_propositions"][0]
    assert prop["derived_from_statements"] == [
        "warp:statement/synth-eq-1",
        "warp:statement/synth-eq-2",
        "warp:statement/synth-eq-3",
    ]
    assert prop["dose"] == {
        "numeric_value": 5.0,
        "unit_text": "ramets/m2",
        "counted_entity": {
            "entity_term": "synthetic plants",
            "entity_type": "taxon",
            "life_stage": "ramet_or_clonal_unit",
            "life_stage_term": "synthetic ramets",
        },
    }
    assert "verbatim" not in prop["dose"]
    assert "at a dose of 5 ramets/m2 of synthetic plants (synthetic ramets)" in prop["propositionText"]
    assert not validator.validate(data, "StatementSet").results


def test_dose_zero_is_a_real_value_not_missing():
    """Synthetic dose of 0 is distinct from no dose and kept as 0.0."""
    no_dose = synth_statement("warp:statement/synth-none")
    zero_int = synth_statement("warp:statement/synth-zero-int", dose={"numeric_value": 0, "unit_text": "ramets/m2"})
    zero_eq = synth_statement(
        "warp:statement/synth-zero-eq",
        dose={"minimum_value": 0, "maximum_value": 0.0, "unit_text": "ramets/m²"},
    )
    zero_unitless = synth_statement("warp:statement/synth-zero-bare", dose={"numeric_value": 0})
    data = synth_set([no_dose, zero_int, zero_eq, zero_unitless])
    dp.derive_all(data, SCHEMA)

    assert zero_int["proposition"] == zero_eq["proposition"]
    assert zero_int["proposition"] != no_dose["proposition"]
    assert zero_unitless["proposition"] != no_dose["proposition"]
    assert zero_unitless["proposition"] != zero_int["proposition"]

    by_id = {p["id"]: p for p in data["causal_propositions"]}
    assert "dose" not in by_id[no_dose["proposition"]]
    assert by_id[zero_int["proposition"]]["dose"] == {"numeric_value": 0.0, "unit_text": "ramets/m2"}
    assert "at a dose of 0 ramets/m2." in by_id[zero_int["proposition"]]["propositionText"]
    assert by_id[zero_unitless["proposition"]]["dose"] == {"numeric_value": 0.0}
    assert "at a dose of 0." in by_id[zero_unitless["proposition"]]["propositionText"]


def test_different_ranges_open_bounds_units_and_levels_split():
    """Synthetic doses with distinct ranges, open bounds, units, entities or levels never merge."""
    variants = [
        ("no-dose", {}),
        ("range-5-20", {"dose": {"minimum_value": 5, "maximum_value": 20, "unit_text": "ramets/m2"}}),
        ("range-10-25-overlap", {"dose": {"minimum_value": 10, "maximum_value": 25, "unit_text": "ramets/m2"}}),
        ("range-1-3", {"dose": {"minimum_value": 1, "maximum_value": 3, "unit_text": "ramets/m2"}}),
        ("open-min-5", {"dose": {"minimum_value": 5, "unit_text": "ramets/m2"}}),
        ("open-max-20", {"dose": {"maximum_value": 20, "unit_text": "ramets/m2"}}),
        ("single-5", {"dose": {"numeric_value": 5, "unit_text": "ramets/m2"}}),
        ("unit-m-5", {"dose": {"numeric_value": 5, "unit": "unit:M"}}),
        ("unit-cm-500", {"dose": {"numeric_value": 500, "unit": "unit:CentiM"}}),
        ("counted-a", {"dose": {"numeric_value": 5, "unit": "unit:PER-M2",
                                "counted_entity": {"entity_term": "synthetic taxon A"}}}),
        ("counted-b", {"dose": {"numeric_value": 5, "unit": "unit:PER-M2",
                                "counted_entity": {"entity_term": "synthetic taxon B"}}}),
        ("level-low", {"dose_level": "low"}),
        ("level-high", {"dose_level": "high"}),
        ("level-absent", {"dose_level": "absent"}),
        ("single-5-and-high", {"dose": {"numeric_value": 5, "unit_text": "ramets/m2"}, "dose_level": "high"}),
    ]
    stmts = [synth_statement(f"warp:statement/synth-{name}", **extra) for name, extra in variants]
    data = synth_set(stmts)
    dp.derive_all(data, SCHEMA)

    prop_ids = [s["proposition"] for s in data["causal_statements"]]
    assert len(set(prop_ids)) == len(variants)

    by_stmt = {s["id"].split("synth-", 1)[1]: p for s in data["causal_statements"]
               for p in data["causal_propositions"] if p["id"] == s["proposition"]}
    assert "at a dose of at least 5 ramets/m2." in by_stmt["open-min-5"]["propositionText"]
    assert "at a dose of at most 20 ramets/m2." in by_stmt["open-max-20"]["propositionText"]
    assert "at high driver level." in by_stmt["level-high"]["propositionText"]
    assert "at a dose of 5 ramets/m2 (high driver level)." in by_stmt["single-5-and-high"]["propositionText"]


def test_affirmed_and_negated_findings_at_different_doses():
    """Motivating synthetic case: 5-20 ramets/m2 reduces rosettes; 1-3 ramets/m2 does not."""
    high = synth_statement(
        "warp:statement/synth-high-dose",
        negated=False,
        causal_language="direct_causal",
        dose={"minimum_value": 5, "maximum_value": 20, "unit_text": "ramets/m²", "verbatim": "5-20 ramets/m²"},
    )
    low_null = synth_statement(
        "warp:statement/synth-low-dose",
        negated=True,
        causal_language="no_relationship",
        dose={"minimum_value": 1, "maximum_value": 3, "unit_text": "ramets/m2", "verbatim": "1-3 ramets/m2"},
    )
    low_level_null = synth_statement(
        "warp:statement/synth-low-level",
        negated=True,
        causal_language="no_relationship",
        dose_level="low",
    )
    data = synth_set([high, low_null, low_level_null])
    dp.derive_all(data, SCHEMA)

    assert len(data["causal_propositions"]) == 3
    by_id = {p["id"]: p for p in data["causal_propositions"]}

    p_high = by_id[high["proposition"]]
    assert p_high["negated"] is False
    assert p_high["dose"] == {"minimum_value": 5.0, "maximum_value": 20.0, "unit_text": "ramets/m2"}
    assert p_high["propositionText"] == (
        "Typically, planting of synthetic driver decreases density of rosettes at a dose of 5 to 20 ramets/m2."
    )

    p_low = by_id[low_null["proposition"]]
    assert p_low["negated"] is True
    assert p_low["dose"] == {"minimum_value": 1.0, "maximum_value": 3.0, "unit_text": "ramets/m2"}
    assert p_low["propositionText"] == (
        "Typically, it is not the case that planting of synthetic driver decreases density of rosettes "
        "at a dose of 1 to 3 ramets/m2."
    )

    p_level = by_id[low_level_null["proposition"]]
    assert p_level["negated"] is True
    assert p_level["dose_level"] == "low"
    assert p_level["propositionText"] == (
        "Typically, it is not the case that planting of synthetic driver decreases density of rosettes "
        "at low driver level."
    )


def test_open_question_with_dose_matches_statements_and_reverts(validator):
    """A synthetic open question carrying a dose matches statements with equivalent dose."""
    question = {
        "id": "warp:prop/question-synthetic-dose",
        "type": "CausalProposition",
        "subject": "node:synthetic_driver",
        "predicate": "decreases",
        "object": "node:synthetic_rosettes",
        "negated": False,
        "scope": "prototypical",
        "dose": {"minimum_value": 5, "maximum_value": 20, "unit_text": "ramets/m²", "verbatim": "5–20 ramets/m²"},
        "status": "open_question",
        "propositionText": "Does synthetic driver planting at 5-20 ramets/m2 reduce rosettes?",
    }
    matching = synth_statement(
        "warp:statement/synth-match",
        dose={"minimum_value": 5.0, "maximum_value": 20.0, "unit_text": "ramets/m2", "verbatim": "5 to 20 ramets/m2"},
    )
    unmatched_general = synth_statement("warp:statement/synth-general")
    unmatched_other_dose = synth_statement(
        "warp:statement/synth-other-dose",
        dose={"minimum_value": 1, "maximum_value": 3, "unit_text": "ramets/m2"},
    )

    data = synth_set([matching, unmatched_general, unmatched_other_dose], propositions=[copy.deepcopy(question)])
    dp.derive_all(data, SCHEMA)
    assert not validator.validate(data, "StatementSet").results

    assert matching["proposition"] == "warp:prop/question-synthetic-dose"
    assert unmatched_general["proposition"] != "warp:prop/question-synthetic-dose"
    assert unmatched_other_dose["proposition"] != "warp:prop/question-synthetic-dose"

    q_prop = next(p for p in data["causal_propositions"] if p["id"] == "warp:prop/question-synthetic-dose")
    assert q_prop["status"] == "asserted"
    assert q_prop["raised_as_question"] is True
    assert q_prop["dose"] == {"minimum_value": 5.0, "maximum_value": 20.0, "unit_text": "ramets/m2"}
    assert "verbatim" not in q_prop["dose"]
    assert q_prop["description"] == (
        "Raised as an open question: Does synthetic driver planting at 5-20 ramets/m2 reduce rosettes?"
    )
    assert q_prop["propositionText"] == (
        "Typically, planting of synthetic driver decreases density of rosettes at a dose of 5 to 20 ramets/m2."
    )

    # Re-deriving is idempotent.
    snapshot = copy.deepcopy(data)
    dp.derive_all(data, SCHEMA)
    assert data == snapshot

    # Removing the matching statement reverts the open question to open_question.
    data["causal_statements"] = [unmatched_general]
    dp.derive_all(data, SCHEMA)
    reverted = next(p for p in data["causal_propositions"] if p["id"] == "warp:prop/question-synthetic-dose")
    assert reverted["status"] == "open_question"
    assert reverted["derived_from_statements"] == []


def test_result_is_independent_of_statement_order():
    """Reversing statement order with differently spelled equivalent doses gives the same proposition."""
    s_a = synth_statement(
        "warp:statement/synth-order-a",
        dose={"numeric_value": 5, "unit_text": "ramets/m²", "verbatim": "five ramets per m²"},
    )
    s_b = synth_statement(
        "warp:statement/synth-order-b",
        dose={"minimum_value": 5.0, "maximum_value": 5, "unit_text": "  ramets/m2 ", "verbatim": "5.0 ramets/m2"},
    )
    forward = synth_set([copy.deepcopy(s_a), copy.deepcopy(s_b)])
    backward = synth_set([copy.deepcopy(s_b), copy.deepcopy(s_a)])
    dp.derive_all(forward, SCHEMA)
    dp.derive_all(backward, SCHEMA)

    pa = forward["causal_propositions"][0]
    pb = backward["causal_propositions"][0]
    assert set(pa["derived_from_statements"]) == set(pb["derived_from_statements"])
    pa_cmp = {k: v for k, v in pa.items() if k != "derived_from_statements"}
    pb_cmp = {k: v for k, v in pb.items() if k != "derived_from_statements"}
    assert pa_cmp == pb_cmp


def test_rederiving_dosed_set_is_idempotent(validator):
    data = synth_set([
        synth_statement(
            "warp:statement/synth-idem-1",
            dose={"minimum_value": 5, "maximum_value": 20, "unit_text": "ramets/m²", "verbatim": "5-20 ramets/m²"},
            dose_level="high",
        ),
        synth_statement("warp:statement/synth-idem-2", dose_level="low"),
    ])
    dp.derive_all(data, SCHEMA)
    assert not validator.validate(data, "StatementSet").results
    once = copy.deepcopy(data)
    dp.derive_all(data, SCHEMA)
    assert data == once


def test_dosed_proposition_still_fails_owl_gate(schemaview):
    """A universal, observed, supported causal proposition with dose/dose_level fails the OWL gate."""
    def run_gate(extra):
        stmt = synth_statement("warp:statement/synth-uni", scope="universal", modality="observed", **extra)
        data = synth_set([stmt])
        dp.derive_all(data, SCHEMA)
        pid = stmt["proposition"]
        data["assessments"] = [{
            "id": "warp:assessment/synth-uni",
            "type": "SynthesisAssessment",
            "proposition": pid,
            "direction": "supports",
            "strength": "high",
            "evidence_balance": "supportive",
        }]
        return project_owl.Projector(schemaview).run([data])

    # Control: without dose or dose_level, the universal supported proposition passes.
    _, report_plain = run_gate({})
    assert len(report_plain["passed"]) == 1

    # With quantitative dose (including dose=0), it fails the gate.
    for extra, expected_slot in (
        ({"dose": {"minimum_value": 5, "maximum_value": 20, "unit_text": "ramets/m2"}}, "dose"),
        ({"dose": {"numeric_value": 0, "unit_text": "ramets/m2"}}, "dose"),
        ({"dose_level": "high"}, "dose_level"),
    ):
        _, report = run_gate(extra)
        assert report["passed"] == []
        reasons = report["rejected"]["causal"][0][1]
        assert any(expected_slot in r for r in reasons), f"expected {expected_slot!r} in {reasons}"


def test_egm_splits_by_dose_and_exposes_canonical_dose_fields():
    """Synthetic EGM cells split on dose and dose_level and carry canonical dose fields."""
    data = synth_set([
        synth_statement("warp:statement/synth-egm-nodose"),
        synth_statement(
            "warp:statement/synth-egm-high-1",
            dose={"minimum_value": 5, "maximum_value": 20, "unit_text": "ramets/m²", "verbatim": "5-20 ramets/m²"},
        ),
        synth_statement(
            "warp:statement/synth-egm-high-2",
            dose={"minimum_value": 5.0, "maximum_value": 20.0, "unit_text": "ramets/m2", "verbatim": "5 to 20 ramets/m2"},
        ),
        synth_statement(
            "warp:statement/synth-egm-low",
            dose={"minimum_value": 1, "maximum_value": 3, "unit_text": "ramets/m2"},
        ),
        synth_statement("warp:statement/synth-egm-level", dose_level="high"),
    ])
    out = eo.export([data], "egm", {"id": "synthetic-egm", "version": "1", "counting_unit": "statements"})
    assert len(out["records"]) == 4

    by_stmts = {tuple(r["statements"]): r for r in out["records"]}
    assert by_stmts[("warp:statement/synth-egm-nodose",)]["dose"] is None
    assert by_stmts[("warp:statement/synth-egm-nodose",)]["dose_level"] is None

    high_cell = by_stmts[("warp:statement/synth-egm-high-1", "warp:statement/synth-egm-high-2")]
    assert high_cell["count"] == 2
    assert high_cell["dose"] == {"minimum_value": 5.0, "maximum_value": 20.0, "unit_text": "ramets/m2"}
    assert "verbatim" not in high_cell["dose"]
    assert high_cell["dose_level"] is None

    low_cell = by_stmts[("warp:statement/synth-egm-low",)]
    assert low_cell["dose"] == {"minimum_value": 1.0, "maximum_value": 3.0, "unit_text": "ramets/m2"}
    assert low_cell["dose_level"] is None

    level_cell = by_stmts[("warp:statement/synth-egm-level",)]
    assert level_cell["dose"] is None
    assert level_cell["dose_level"] == "high"
