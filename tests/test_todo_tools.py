from pathlib import Path
import json
import pytest
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDFS
import find_term
import report_terminology
import check_profiles
import build
from conftest import ROOT


def test_local_term_search_is_explicit_about_errors(tmp_path):
    p = tmp_path / "subset.ttl"
    g = Graph()
    g.add((URIRef("http://purl.obolibrary.org/obo/ELMO_3620601"), RDFS.label, Literal("planting")))
    g.serialize(p)
    rows, errors = find_term.search_local("Plant", [p, tmp_path / "missing.ttl"])
    assert rows[0]["label"] == "planting"
    assert len(errors) == 1


def test_terminology_check_distinguishes_invalid_fixture_and_narrative(tmp_path):
    p = tmp_path / "input.yaml"
    p.write_text('id: warp:set/test\nnodes:\n- id: node:a\n  entity_term: source wording\n  name: "TODO: review wording"\nnode_definitions:\n- node: node:a\n  fillers: [{var: taxon, value: "TODO:unresolved"}]\n')
    text, unresolved = report_terminology.inventory([p])
    assert len(unresolved) == 1
    assert "source wording" in text


def test_example_ontology_terms_are_resolved():
    files = [p for directory in ("examples", "templates", "config") for p in (ROOT / directory).rglob("*.yaml") if not p.name.endswith((".derived.yaml", ".transferred.yaml"))]
    _, unresolved = report_terminology.inventory(files)
    assert unresolved == []


def test_windows_robot_jar_and_required_missing(tmp_path, monkeypatch):
    launcher = tmp_path / "robot.bat"
    launcher.write_text("@echo off")
    launcher.with_suffix(".jar").write_bytes(b"")
    assert check_profiles.robot_command(str(launcher)) == ["java", "-jar", str(launcher.with_suffix(".jar"))]
    monkeypatch.setattr(check_profiles, "robot_command", lambda command: None)
    assert check_profiles.main(["--require"]) == 1


def test_portable_build_uses_actual_authored_inputs():
    statements, assessments, schemes = build.inputs()
    assert statements and schemes
    assert all((ROOT / path).is_file() for path in statements + assessments + schemes)
    assert all(not path.endswith(".derived.yaml") for path in statements)
