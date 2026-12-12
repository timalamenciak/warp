"""Whole statements in plain language (scripts/render_statements.py,
config/rosetta.yaml): every slot has a place, every value is rendered."""

import copy
from pathlib import Path

import pytest
import yaml

import render_statements as rs
from conftest import EXAMPLES, ROOT, load_yaml

CONFIG = ROOT / "config" / "rosetta.yaml"
FILES = sorted(EXAMPLES.glob("*.derived.yaml")) + sorted(EXAMPLES.glob("*_assessment.yaml"))


def renderer(config=CONFIG, schema=rs.ws.DEFAULT_SCHEMA):
    r = rs.Renderer(schema, config)
    r.add_files(load_yaml(f) for f in FILES)
    return r


@pytest.fixture(scope="module")
def r():
    return renderer()


def statement(sid):
    for f in FILES:
        data = load_yaml(f)
        for key, items in data.items():
            if key.endswith("_statements"):
                for st in items:
                    if st.get("id") == sid:
                        return copy.deepcopy(st)
    raise KeyError(sid)


def render(r, sid, **changes):
    st = statement(sid)
    st.update(changes)
    return r.render_statement(st, st["type"])


def edited_config(tmp_path, edit):
    data = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    edit(data)
    path = tmp_path / "rosetta.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return path


# --- coverage --------------------------------------------------------------------

def test_config_covers_every_slot(r):
    assert rs.check_config(r) == []


@pytest.mark.parametrize("profile", sorted((ROOT / "project" / "profiles").glob("warp_*.yaml")),
                         ids=lambda p: p.stem)
def test_config_covers_every_profile(profile):
    assert rs.check_config(renderer(schema=profile)) == []


def test_every_example_value_is_rendered(r):
    count = 0
    for f in FILES:
        for g, cls, st in rs.statement_sets(r, f, load_yaml(f)):
            res = r.render_statement(st, cls)
            assert res["missing"] == [], (st["id"], res["missing"])
            assert res["sentence"].endswith(".")
            count += 1
    assert count >= 4


def test_cited_study_results_are_rendered(r):
    st = statement("warp:statement/kramer1995-c1")
    refs = list(rs.evidence_items(r, st))
    assert "warp:result/kramer1995-site-1992" in refs
    cls, obj = r.index["warp:result/kramer1995-site-1992"]
    out = r.render_object(obj, cls, "")
    assert "mean 0.05 larvae per dip" in out.text
    assert [p for p in rs.leaves(obj, "") if p not in out.used] == []


def test_a_slot_without_a_place_is_reported(tmp_path):
    def drop_place(data):
        data["classes"]["EcoStatement"]["sentence"].remove("in {place}")
    problems = rs.check_config(renderer(config=edited_config(tmp_path, drop_place)))
    assert any(p.startswith("CausalStatement.place:") for p in problems)


def test_a_template_naming_no_slot_is_reported(tmp_path):
    def typo(data):
        data["classes"]["QuantityRange"]["template"] = "[from {mni}][ to {max}][ {unit}]"
    problems = rs.check_config(renderer(config=edited_config(tmp_path, typo)))
    assert any("'mni'" in p for p in problems)


def test_a_predicate_without_tenses_is_reported(tmp_path):
    def forget(data):
        del data["verbs"]["decreases"]
    problems = rs.check_config(renderer(config=edited_config(tmp_path, forget)))
    assert any("predicate decreases" in p for p in problems)


def test_a_value_in_an_unused_slot_is_not_rendered(r):
    res = render(r, "warp:statement/murphy2005-c1", score=0.5, description="a note")
    assert {"score", "description"} <= set(res["missing"])


# --- templates ----------------------------------------------------------------------

def test_optional_segments_defaults_and_filters(r):
    qr = {"min": 0, "max": 15, "unit": "UO:0000015"}
    assert r.render_object(qr, "QuantityRange", "").text == "from 0 to 15 UO:0000015"
    assert r.render_object({"min": 5}, "QuantityRange", "").text == "from 5"
    meta = {"contributions": [{"role": "annotator", "contributor": "orcid:0000-0000-0000-0000"},
                              {"role": "reviewer", "contributor": "orcid:0000-0000-0000-0000"}]}
    text = r.render_object(meta, "EcoRecordMetadata", "").text
    assert text.startswith("annotated by TODO: annotator; reviewed by TODO: annotator")


@pytest.mark.parametrize("bad", ["{a", "[{a}", "{a}]", "{a b}"])
def test_malformed_templates_are_refused(bad):
    with pytest.raises((rs.RosettaError, ValueError)):
        rs.parse(bad)


# --- the claim ------------------------------------------------------------------------

def test_verb_forms(r):
    f = r.forms("decreases", "{subject} decreases {object}")
    assert f["negative"] == "{subject} does not decrease {object}"
    assert f["past"] == "{subject} decreased {object}"
    assert f["past_negative"] == "{subject} did not decrease {object}"
    f = r.forms("intolerant_of", "{subject} is intolerant of {object}")
    assert (f["negative"], f["past"]) == ("{subject} is not intolerant of {object}",
                                          "{subject} was intolerant of {object}")


def test_a_particular_case_is_in_the_past(r):
    s = render(r, "warp:statement/kramer1995-c1")["sentence"]
    assert "in a particular case tidal restoration of marsh decreased larval density" in s
    assert "compared with a pre-treatment baseline" in s


def test_a_typical_case_is_in_the_present(r):
    s = render(r, "warp:statement/murphy2005-c1")["sentence"]
    assert "typically planting of Sanguinaria canadensis decreases population growth rate" in s


def test_an_anticipated_case_is_not_put_in_the_past(r):
    s = render(r, "warp:statement/kramer1995-c1", modality="anticipated")["sentence"]
    assert "decreases larval density" in s


def test_negated_statements(r):
    assert "does not eat" in render(r, "warp:statement/notebook-i1")["sentence"]
    assert "did not decrease" in render(r, "warp:statement/kramer1995-c1", negated=True)["sentence"]


def test_only_node_labels_lose_their_capital(r, monkeypatch):
    assert r.label("node:planting_of_sanguinaria_canadensis", rs.Out()).startswith("planting")
    doc = ("EcoDocument", {"id": "wdoc:water-plan", "title": "Water plan for a region"})
    monkeypatch.setitem(r.index, "wdoc:water-plan", doc)
    assert r.label("wdoc:water-plan", rs.Out()) == "Water plan for a region"


# --- labels and the report ----------------------------------------------------------

def test_references_read_by_label(r):
    res = render(r, "warp:statement/kramer1995-c1")
    assert "tidal restoration of marsh" in res["sentence"]
    assert "Reduction of Aedes dorsalis" in res["sentence"]


def test_quoted_and_elsewhere_values_are_kept_out_of_the_sentence(r):
    res = render(r, "warp:statement/kramer1995-c1")
    assert res["aside"]["original_text"][0] == "quoted"
    assert "98.7" in str(res["aside"]["predicate_qualifiers.effect_strength.quantitative_numeric"][1])
    assert "(results)" in res["aside"]["source_spans"][1]


def test_cli_writes_the_report(tmp_path, capsys):
    out = tmp_path / "statements.md"
    rs.main([*map(str, FILES), "--check", "--out", str(out)])
    text = out.read_text(encoding="utf-8")
    assert "### `warp:statement/kramer1995-c1` (CausalStatement)" in text
    assert "Evidence item `warp:result/kramer1995-site-1991`" in text
    assert "Not rendered" not in text
    assert "every slot covered" in capsys.readouterr().out
