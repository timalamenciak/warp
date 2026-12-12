"""Proposition IDs of the worked examples must not move without a reason.

Groups which declare no identity extras keep their proposition IDs across
identity-rule versions (decision D4). If one changes, the change must be
deliberate, explained in CHANGELOG.md, and this list updated in the same
commit.
"""

import copy

import pytest

from conftest import EXAMPLES, SCHEMA, load_yaml

EXPECTED = {
    "bloodroot_statements": {
        "causal_propositions": {"warp:prop/6a8b39e1c03f", "warp:prop/question-bloodroot-garlic-mustard"},
        "interaction_propositions": {"warp:prop/6ac6fc0d7703"},
    },
    "kramer1995_statements": {
        "causal_propositions": {"warp:prop/3c7266b4622e", "warp:prop/question-tidal-restoration-aedes-dorsalis"},
    },
}


def derive(name):
    import derive_propositions as dp
    data = load_yaml(EXAMPLES / f"{name}.yaml")
    groups = dp.load_groups(SCHEMA)
    node_names = {n["id"]: n.get("name", n["id"]) for n in data.get("nodes") or []}
    for g in groups:
        dp.derive_group(data, g, node_names)
    return data


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_proposition_ids_are_stable(name):
    data = derive(name)
    for slot, ids in EXPECTED[name].items():
        assert {p["id"] for p in data.get(slot) or []} == ids


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_committed_derived_file_is_current(name):
    """examples/*.derived.yaml is what derivation produces today."""
    fresh = derive(name)
    committed = load_yaml(EXAMPLES / f"{name}.derived.yaml")
    for slot in EXPECTED[name]:
        assert copy.deepcopy(fresh.get(slot)) == committed.get(slot), f"re-run make derive ({slot})"


INPUTS = sorted([*EXAMPLES.glob("*_statements.yaml"), EXAMPLES / "murphy2005_appraisal.yaml"])
SCHEMES = [EXAMPLES.parent / "vocab" / "appraisal" / "ceecat-0.3.yaml"]


@pytest.mark.parametrize("path", INPUTS, ids=lambda p: p.name)
def test_every_derived_file_is_current(schemaview, path):
    """Every committed *.derived.yaml is exactly what make derive produces:
    strategies first, then projects, then propositions, then studies and
    appraisals, naming nodes from every derived set (make derive passes them
    all with --names)."""
    import appraisal_lib as al
    import derive_appraisals as dap
    import derive_projects as dpj
    import derive_studies as dst
    import derive_strategies as ds
    import derive_propositions as dp
    derived = path.with_name(path.stem + ".derived.yaml")
    assert derived.exists(), f"missing {derived.name}: run make derive"
    committed = load_yaml(derived)
    all_derived = [load_yaml(p.with_name(p.stem + ".derived.yaml")) for p in INPUTS]
    others = [d for p, d in zip(INPUTS, all_derived) if p != path]
    names = dp.names_from(*all_derived)
    fresh = load_yaml(path)
    ds.derive(fresh, schemaview, previous=committed)
    dpj.derive(fresh, previous=committed, names=names)
    dp.derive_all(fresh, SCHEMA, names)
    dst.derive(fresh, others)
    dap.derive(fresh, others, al.load_schemes(SCHEMES))
    assert fresh == committed, f"{derived.name} is stale: run make derive"
