"""Proposition and project text names nodes across files and reads enum
values as words; text is not identity, so no ID moves."""

import copy

import derive_projects as dpj
import derive_propositions as dp
from conftest import EXAMPLES, SCHEMA, load_yaml


def test_names_from_keeps_the_first_name():
    a = {"nodes": [{"id": "node:x", "name": "X from a"}, {"id": "node:y"}]}
    b = {"nodes": [{"id": "node:x", "name": "X from b"}, {"id": "node:y", "name": "Y"}]}
    assert dp.names_from(a, b) == {"node:x": "X from a", "node:y": "Y"}


def test_word():
    names = {"node:x": "Planting"}
    assert dp.word("node:x", names) == "Planting"
    assert dp.word("degraded_area", names) == "degraded area"
    assert dp.word("UO:0010010", names) == "UO:0010010"


def test_measured_object_wording_preserves_taxon_capital_and_identity():
    data = load_yaml(EXAMPLES / "kramer1995_statements.yaml")
    dp.derive_all(data)
    assert any("decreases larval density" in p["propositionText"] for p in data["causal_propositions"])
    assert dp.render({"prefers": "{subject} prefers {object}"},
                     {"node:s": "Spartina pectinata", "node:o": "Wet meadow"},
                     "node:s", "prefers", "node:o", False, "prototypical") == "Typically, Spartina pectinata prefers wet meadow."


def test_enum_objects_read_as_words():
    text = dp.render({"qualifies_as": "{subject} qualifies as {object}"}, {"wsite:1": "Site 1"},
                     "wsite:1", "qualifies_as", "effective_restoration", False, "assertional")
    assert text == "In a particular case, site 1 qualifies as effective restoration."


def test_a_node_in_another_file_is_named():
    data = load_yaml(EXAMPLES / "bloodroot_statements.yaml")
    own = copy.deepcopy(data)
    own["nodes"] = [n for n in own["nodes"] if n["id"] != "node:planting_of_sanguinaria_canadensis"]
    alone, named = copy.deepcopy(own), copy.deepcopy(own)
    dp.derive_all(alone, SCHEMA)
    dp.derive_all(named, SCHEMA, {"node:planting_of_sanguinaria_canadensis": "Planting of Sanguinaria canadensis"})
    text = {p["id"]: p["propositionText"] for p in named["causal_propositions"]}
    assert any("planting of Sanguinaria canadensis" in t for t in text.values())
    assert not any("node:planting_of_sanguinaria_canadensis" in t for t in text.values())
    # Text only: the same propositions, the same IDs.
    assert [p["id"] for p in alone["causal_propositions"]] == list(text)


def test_own_nodes_win_over_names():
    data = load_yaml(EXAMPLES / "bloodroot_statements.yaml")
    names = {"node:planting_of_sanguinaria_canadensis": "Something else"}
    dp.derive_all(data, SCHEMA, names)
    texts = " ".join(p["propositionText"] for p in data["causal_propositions"])
    assert "planting of Sanguinaria canadensis" in texts
    assert "Something else" not in texts


def test_cli_names(tmp_path):
    data = load_yaml(EXAMPLES / "bloodroot_statements.yaml")
    other = tmp_path / "nodes.yaml"
    other.write_text(__import__("yaml").safe_dump({"nodes": data["nodes"]}), encoding="utf-8")
    stripped = copy.deepcopy(data)
    stripped["nodes"] = []
    src = tmp_path / "bloodroot.yaml"
    src.write_text(__import__("yaml").safe_dump(stripped), encoding="utf-8")
    out = tmp_path / "bloodroot.derived.yaml"
    dp.main([str(src), str(out), "--names", str(other)])
    assert "node:planting_of_sanguinaria_canadensis" not in "".join(
        p["propositionText"] for p in load_yaml(out)["causal_propositions"])
