from copy import deepcopy
import pytest
from export_outputs import export


def statement(sid="stmt:a", **extra):
    return {"id": sid, "subject": "node:a", "predicate": "causes", "object": "node:b", "scope": "prototypical", **extra}


def policy(**extra):
    return {"id": "illustrative", "version": "1", **extra}


def test_explicit_policy_and_weight_required():
    data = [{"causal_statements": [statement()]}]
    with pytest.raises(ValueError, match="id and version"):
        export(data, "egm", {})
    with pytest.raises(ValueError, match="counting_unit"):
        export(data, "egm", policy())
    p = policy(causal_predicates=["causes"], statement_weights={})
    with pytest.raises(ValueError, match="missing FCM weight"):
        export(data, "fcm", p)
    for bad in (True, 1.1, float("nan")):
        p["statement_weights"]["stmt:a"] = bad
        with pytest.raises(ValueError, match="outside"):
            export(data, "fcm", p)
    p["statement_weights"]["stmt:a"] = .4
    assert export(data, "fcm", p)["records"][0]["weight"] == .4


def test_egm_identity_extras_and_unclear_scope():
    from conftest import ROOT
    full_schema = ROOT / "src" / "warp" / "schema" / "extensions" / "warp_full.yaml"
    a = statement(predicate="suggested_to", predicate_qualifiers={"guidance": "first"})
    b = statement("stmt:b", predicate="suggested_to", predicate_qualifiers={"guidance": "second"})
    out = export([{"recommendation_statements": [a, b]}], "egm", policy(counting_unit="statements"), schema=full_schema)
    assert len(out["records"]) == 2
    a, b = statement(scope="unclear"), statement("stmt:b", scope="unclear")
    assert len(export([{"causal_statements": [a, b]}], "egm", policy(counting_unit="statements"))["records"]) == 2


def test_transitive_restricted_evidence_and_policy_do_not_leak():
    a = statement(care={"access_level": "restricted"})
    b = statement("stmt:b", hasEvidenceLines=[{"id": "warp:line/b", "evidence_item_refs": ["stmt:a"]}])
    c = statement("stmt:c", hasEvidenceLines=[{"id": "warp:line/c", "evidence_item_refs": ["stmt:b"]}])
    out = export([{"causal_statements": [a, b, c]}], "egm", policy(counting_unit="statements", statement_weights={"stmt:a": .5}))
    assert out["records"] == []
    assert "stmt:a" not in str(out)


def test_shared_proposition_does_not_taint_unrelated_open_statement():
    a = statement("stmt:restricted", proposition="warp:prop/shared", care={"access_level": "restricted"})
    b = statement("stmt:open", proposition="warp:prop/shared")
    prop = {"id": "warp:prop/shared", "type": "CausalProposition", "subject": "node:a", "predicate": "causes",
            "object": "node:b", "scope": "prototypical", "derived_from_statements": ["stmt:restricted", "stmt:open"]}
    out = export([{"causal_statements": [a, b], "causal_propositions": [prop]}],
                 "egm", policy(counting_unit="statements"))
    assert len(out["records"]) == 1
    assert out["records"][0]["statements"] == ["stmt:open"]
    assert out["excluded_counts"]["restricted"] == 1


def test_manual_evidence_filter_and_deduplication():
    a = statement(hasEvidenceLines=[{"id": "warp:line/a", "assertion_method": "manual"}])
    b = statement("stmt:b", hasEvidenceLines=[{"id": "warp:line/b", "assertion_method": "automatic"}])
    data = {"causal_statements": [a, b]}
    out = export([data, deepcopy(data)], "egm", policy(counting_unit="statements", assertion_method="manual"))
    assert out["records"][0]["count"] == 1
    assert out["excluded_counts"]["no_evidence_with_requested_assertion_method"] == 1


def test_bayesian_cycle_is_not_silently_broken():
    a, b = statement(), statement("stmt:b", subject="node:b", object="node:a")
    with pytest.raises(ValueError, match="cycle"):
        export([{"causal_statements": [a, b]}], "bayesian", policy(causal_predicates=["causes"]))
    out = export([{"causal_statements": [a]}], "bayesian", policy(causal_predicates=["causes"]))
    assert out["topological_order"] == ["node:a", "node:b"]


def test_tolerance_policies_preserve_gaps_units_and_negation():
    from conftest import ROOT
    full_schema = ROOT / "src" / "warp" / "schema" / "extensions" / "warp_full.yaml"
    def r(sid, lo, hi, **extra):
        return statement(sid, predicate="tolerates", predicate_qualifiers={"range": {"min": lo, "max": hi, "unit": "UO:0000027"}}, **extra)
    data = [{"tolerance_statements": [r("stmt:a", 1, 2), r("stmt:b", 4, 5), r("stmt:no", 10, 20, negated=True)]}]
    out = export(data, "tolerance", policy(tolerance_aggregation="union"), schema=full_schema)
    assert out["records"][0]["intervals"] == [{"min": 1, "max": 2}, {"min": 4, "max": 5}]
    assert export(data, "tolerance", policy(tolerance_aggregation="intersection"), schema=full_schema)["records"][0]["intervals"] == []
    assert export(data, "tolerance", policy(tolerance_aggregation="envelope"), schema=full_schema)["records"][0]["intervals"] == [{"min": 1, "max": 5}]
