"""Tests for WARP statement consistency checks and qualifier tiering."""

from pathlib import Path

import pytest
import yaml

import check_statements as cs
from conftest import SCHEMA, load_yaml


def _base_set(stmt_overrides=None, extra_nodes=None):
    nodes = [
        {"id": "node:straw", "name": "Straw amendment", "entity_type": "management_intervention"},
        {"id": "node:fescue_biomass", "name": "Festuca hallii shoot biomass", "entity_type": "taxon"},
        {"id": "node:soil_nh4", "name": "Soil ammonium concentration", "entity_type": "environmental_variable"},
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    stmt = {
        "id": "warp:statement/test-1",
        "type": "CausalStatement",
        "subject": "node:straw",
        "predicate": "increases",
        "object": "node:fescue_biomass",
        "scope": "prototypical",
        "modality": "observed",
        "causal_language": "direct_causal",
        "contributions": [
            {"id": "warp:contrib/a1", "type": "EcoContribution", "role": "author", "contributor": "warp:agent/a"}
        ],
        "recordMetadata": {
            "contributions": [
                {"id": "warp:contrib/r1", "type": "EcoContribution", "role": "annotator", "contributor": "warp:agent/a"}
            ]
        },
        "reportedIn": ["warp:doc/d1"],
    }
    if stmt_overrides:
        stmt.update(stmt_overrides)
    return {
        "id": "warp:statementset/test",
        "agents": [{"id": "warp:agent/a", "type": "EcoAgent", "name": "Tester", "agent_kind": "researcher"}],
        "documents": [{"id": "warp:doc/d1", "type": "EcoDocument", "title": "Test Paper"}],
        "nodes": nodes,
        "causal_statements": [stmt],
    }


def _run_check(tmp_path: Path, data: dict):
    path = tmp_path / "test_set.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    # Run via Checker directly to inspect exact errors and warnings
    groups = cs.load_groups(SCHEMA, all_groups=True)
    known, agents, node_ids = set(), {}, set()
    found = []
    cs.walk_ids(data, found)
    for i, _ in found:
        known.add(i)
    for a in data.get("agents") or []:
        agents[a["id"]] = a
    for n in data.get("nodes") or []:
        node_ids.add(n["id"])
    checker = cs.Checker(known, agents, cs.object_enum_values(SCHEMA, groups), node_ids=node_ids)
    checker.verdict_slots = cs.verdict_slots(SCHEMA, groups)
    for s in data.get("causal_statements") or []:
        checker.statement(s, annotated=True)
    for nid in sorted(node_ids - checker.referenced_nodes):
        checker.warn(nid, "isolated node: not referenced by any statement, proposition, or study result")
    rc = cs.main([str(path), "--schema", str(SCHEMA)])
    return rc, checker.errors, checker.warnings


def test_hidden_low_variance_qualifiers_in_schema(schemaview):
    hidden_expected = {
        "necessity", "sufficiency", "specificity", "determinism",
        "proximate_distal", "contributing_sole", "proportionality",
    }
    authorable_expected = {
        "effect_strength", "causal_direction", "mediation", "moderation",
        "temporal_ordering", "stability", "reversibility", "philosophical_accounts",
    }
    cls = schemaview.get_class("CausalPredicateQualifiers")
    for slot_name in hidden_expected:
        slot = schemaview.induced_slot(slot_name, cls.name)
        assert "loom_role" in slot.annotations and slot.annotations["loom_role"].value == "hidden", slot_name
    for slot_name in authorable_expected:
        slot = schemaview.induced_slot(slot_name, cls.name)
        assert "loom_role" not in slot.annotations or slot.annotations["loom_role"].value != "hidden", slot_name


def test_mediation_moderation_comparator_node_refs_are_causal_nodes(schemaview):
    for cls_name, slot_name in (
        ("WarpMediationAnnotation", "mediator_node_ids"),
        ("WarpModerationAnnotation", "moderator_node_ids"),
        ("WarpComparatorAnnotation", "comparator_node_id"),
    ):
        slot = schemaview.induced_slot(slot_name, cls_name)
        assert slot.range == "CausalNode", (cls_name, slot_name)
        assert not slot.inlined, (cls_name, slot_name)


def test_moderator_node_ids_rejects_pato_curie(tmp_path):
    data = _base_set({
        "predicate_qualifiers": {
            "moderation": {
                "status": "explicitly_asserted",
                "interaction_type": "quantitative",
                "moderator_node_ids": ["PATO:0000125"],
            }
        }
    })
    rc, errors, _ = _run_check(tmp_path, data)
    assert rc == 1
    assert any("moderation.moderator_node_ids" in e and "PATO:0000125" in e for e in errors)


def test_mediator_node_ids_valid_and_proximate_conflict(tmp_path):
    valid = _base_set({
        "predicate_qualifiers": {
            "mediation": {
                "status": "implicitly_assumed",
                "mediator_node_ids": ["node:soil_nh4"],
            }
        }
    })
    rc, errors, warnings = _run_check(tmp_path, valid)
    assert rc == 0
    assert not errors
    assert not warnings  # node:soil_nh4 is referenced via mediation

    conflict = _base_set({
        "predicate_qualifiers": {
            "mediation": {
                "status": "implicitly_assumed",
                "mediator_node_ids": ["node:soil_nh4"],
            },
            "proximate_distal": "proximate",
        }
    })
    rc, errors, _ = _run_check(tmp_path, conflict)
    assert rc == 1
    assert any("proximate_distal" in e for e in errors)


def test_associational_predicate_rejects_direct_causal(tmp_path):
    data = _base_set({
        "predicate": "correlated_with",
        "causal_language": "direct_causal",
    })
    rc, errors, _ = _run_check(tmp_path, data)
    assert rc == 1
    assert any("associational" in e for e in errors)


def test_causes_rejects_associational(tmp_path):
    data = _base_set({
        "predicate": "causes",
        "causal_language": "associational",
    })
    rc, errors, _ = _run_check(tmp_path, data)
    assert rc == 1
    assert any("causes" in e for e in errors)


def test_no_relationship_rejects_strong_or_contributing_cause(tmp_path):
    data = _base_set({
        "negated": True,
        "causal_language": "no_relationship",
        "predicate_qualifiers": {
            "effect_strength": {"status": "explicitly_asserted", "qualitative_descriptor": "weak"},
            "contributing_sole": "contributing_cause",
        },
    })
    rc, errors, _ = _run_check(tmp_path, data)
    assert rc == 1
    assert any("qualitative_descriptor" in e for e in errors)
    assert any("contributing_sole" in e for e in errors)


def test_effect_strength_not_addressed_contradiction(tmp_path):
    data = _base_set({
        "predicate_qualifiers": {
            "effect_strength": {"status": "not_addressed", "dose_response": True},
        },
    })
    rc, errors, _ = _run_check(tmp_path, data)
    assert rc == 1
    assert any("not_addressed" in e for e in errors)


def test_warnings_for_orphan_node_empty_moderation_and_assoc_experimental(tmp_path):
    data = _base_set({
        "predicate": "correlated_with",
        "causal_language": "associational",
        "predicate_qualifiers": {
            "causal_direction": {"status": "asserted", "evidence_for_direction": "experimental"},
            "moderation": {"status": "explicitly_asserted", "interaction_type": "quantitative"},
            "effect_strength": {"status": "explicitly_asserted"},
        },
    })
    rc, errors, warnings = _run_check(tmp_path, data)
    assert rc == 0
    assert not errors
    assert any("isolated node" in w and "node:soil_nh4" in w for w in warnings)
    assert any("without moderator_node_ids" in w for w in warnings)
    assert any("evidence_for_direction" in w for w in warnings)
    assert any("explicitly_asserted" in w for w in warnings)
