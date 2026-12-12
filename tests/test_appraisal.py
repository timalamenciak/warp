"""Critical appraisal (docs/appraisal.md): rules, derivation, checks, reports.

The CEECAT v0.3 rule (warp-ceecat-0.3/1) is tested against every yes/no
combination of the answers that decide each criterion's rating, with the
expected rating written here straight from the sentences in
vocab/appraisal/source/ceecat-0.3-rules.csv.
"""

import copy
import itertools

import pytest

from conftest import EXAMPLES, ROOT, load_yaml

import appraisal_lib as al

SCHEME_FILE = ROOT / "vocab" / "appraisal" / "ceecat-0.3.yaml"
EXAMPLE = EXAMPLES / "murphy2005_appraisal.yaml"
DERIVED = sorted(EXAMPLES.glob("*.derived.yaml"))
ASSESSMENTS = [EXAMPLES / "bloodroot_assessment.yaml", EXAMPLES / "kramer1995_assessment.yaml"]


@pytest.fixture(scope="module")
def scheme():
    return al.load_schemes([SCHEME_FILE])[al.CEECAT_03]


@pytest.fixture(scope="module")
def qindex(scheme):
    return al.questions(scheme)


# --- the scheme record -------------------------------------------------------------

def test_scheme_record_is_current_and_complete(scheme):
    import build_scheme
    fresh = build_scheme.render(build_scheme.build(ROOT / "vocab/appraisal/source", "ceecat", "0.3"),
                                "ceecat", "0.3")
    assert SCHEME_FILE.read_text(encoding="utf-8") == fresh, "run make vocab"
    assert al.criteria(scheme) == ["confounding", "post_selection", "misclassified_comparison",
                                   "performance", "detection", "outcome_reporting", "outcome_assessment"]
    assert len(al.questions(scheme)) == 37
    assert "indigenous_knowledge" not in scheme["applies_to_evidence_types"]
    assert "practitioner_experience" not in scheme["applies_to_evidence_types"]


def test_scheme_validates(validator):
    report = validator.validate(load_yaml(SCHEME_FILE), "StatementSet")
    assert not report.results, [r.message for r in report.results]


def test_every_condition_in_the_scheme_parses(qindex):
    for q, spec in qindex.items():
        al.condition(spec["ask_when"], {}, {})


def test_unclear_follows_the_question_branch(qindex):
    assert al.read("unclear", qindex["1.2"]) == "no"      # Unclear (No)
    assert al.read("unclear", qindex["2.3"]) == "yes"     # Unclear (Yes)
    assert al.read("seemingly_yes", qindex["1.1"]) == "yes"
    assert al.read("not_applicable", qindex["1.2"]) is None


@pytest.mark.parametrize("ask_when,answers,study,expected", [
    ("always", {}, {}, True),
    ("optional", {}, {}, None),
    ("1.1 = yes", {"1.1": "seemingly_yes"}, {}, True),
    ("1.1 = yes", {"1.1": "no"}, {}, False),
    ("1.2 = no or unclear", {"1.2": "unclear"}, {}, True),
    ("1.2 = yes or 1.3 = yes", {"1.2": "no", "1.3": "yes"}, {}, True),
    ("1.4 was answered", {"1.4": "no"}, {}, True),
    ("1.4 was answered", {"1.4": "not_applicable"}, {}, False),
    ("2.1 = no or unclear, or 2.3 = yes or unclear", {"2.1": "yes", "2.3": "unclear"}, {}, True),
    ("2.1 = no or unclear, or 2.3 = yes or unclear", {"2.1": "yes", "2.3": "no"}, {}, False),
    ("observational study", {}, {"treatments_applied": "yes"}, False),
    ("observational study", {}, {"treatments_applied": "unclear"}, True),
    ("inferential statistics used", {}, {"inferential_statistics": "no"}, False),
])
def test_condition(ask_when, answers, study, expected):
    assert al.condition(ask_when, answers, study) is expected


# --- warp-ceecat-0.3/1 against the rule sentences ---------------------------------------

def yn(v):
    return "yes" if v else "no"


# Each criterion: the questions that decide its rating, and the rule as the
# CSV words it, over booleans (True = yes).
ORACLES = {
    "confounding": (("1.1", "1.2", "1.3", "1.5"),
                    lambda a11, a12, a13, a15: "low" if not a11 else
                    ("low" if a15 else "medium") if a12 else
                    "high" if not a13 else ("low" if a15 else "high")),
    "post_selection": (("2.1", "2.3", "2.4", "2.5", "2.6"),
                       lambda a21, a23, a24, a25, a26: "low" if a21 and not a23 else
                       "medium" if (a24 or not a25 or a26) else "high"),
    "misclassified_comparison": (("3.1", "3.2", "3.3"),
                                 lambda a31, a32, a33: ("medium" if a31 and a32 else "high") if a33 else
                                 ("low" if a31 and a32 else "medium")),
    "performance": (("4.2", "4.4", "4.5"),
                    lambda a42, a44, a45: "low" if not a42 and a44 else ("medium" if a45 else "high")),
    "detection": (("5.1", "5.2", "5.3", "5.4"),
                  lambda a51, a52, a53, a54: ("low" if not a51 and a52 else "medium") if a53 else
                  ("medium" if a54 else "high")),
    "outcome_reporting": (("6.1", "6.2", "6.3"),
                          lambda *a: ["low", "medium", "high", "high"][sum(a)]),
    "outcome_assessment": (("7.1", "7.2", "7.3", "7.4"),
                           lambda a71, a72, a73, a74: "high" if (a72 or a73 or a74) else
                           ("medium" if a71 else "low")),
}
CASES = [(crit, combo) for crit, (qs, _) in ORACLES.items()
         for combo in itertools.product((True, False), repeat=len(qs))]


@pytest.mark.parametrize("crit,combo", CASES, ids=lambda x: x if isinstance(x, str) else "".join(
    "y" if v else "n" for v in x))
def test_ceecat_rule_matches_the_rule_sentences(qindex, crit, combo):
    qs, oracle = ORACLES[crit]
    answers = {q: yn(v) for q, v in zip(qs, combo)}
    assert al.ceecat_03(crit, answers, qindex) == oracle(*combo)


def test_ceecat_rule_reads_unclear_as_its_branch(qindex):
    # 1.2 Unclear (No) and 1.3 = no: high, as 1.2 = no would.
    assert al.ceecat_03("confounding", {"1.1": "yes", "1.2": "unclear", "1.3": "no"}, qindex) == "high"
    # 2.6 Unclear (Yes): the authors get the benefit of the doubt (A11).
    answers = {"2.1": "no", "2.3": "no", "2.4": "no", "2.5": "yes", "2.6": "unclear"}
    assert al.ceecat_03("post_selection", answers, qindex) == "medium"


def test_ceecat_rule_needs_its_answers(qindex):
    assert al.ceecat_03("confounding", {"1.1": "yes"}, qindex) is None
    assert al.ceecat_03("outcome_reporting", {"6.1": "no", "6.2": "no"}, qindex) is None
    # 7.3 and 7.4 not applicable without inferential statistics.
    answers = {"7.1": "no", "7.2": "no", "7.3": "not_applicable", "7.4": "not_applicable"}
    assert al.ceecat_03("outcome_assessment", answers, qindex) == "low"
    na = {"3.1": "not_applicable", "3.2": "not_applicable", "3.3": "not_applicable"}
    assert al.ceecat_03("misclassified_comparison", na, qindex) == "not_applicable"


# --- design and prefill ------------------------------------------------------------------

VALUES = ("yes", "no", "unclear")


@pytest.mark.parametrize("comp,before,rand", list(itertools.product(VALUES, repeat=3)))
def test_design_from_every_combination(comp, before, rand):
    got = al.design({"has_comparator": comp, "has_before_period": before, "randomised": rand})
    if comp == "no":
        expected = "other" if rand == "yes" else {"yes": "before_after", "no": "after_only"}.get(before)
    elif comp == "yes" and before != "unclear" and rand != "unclear":
        expected = {("yes", "yes"): "randomised_before_after_control_impact",
                    ("no", "yes"): "randomised_control_impact",
                    ("yes", "no"): "before_after_control_impact",
                    ("no", "no"): "control_impact"}[(before, rand)]
    else:
        expected = None
    assert got == expected


def test_prefill_on_every_combination_of_the_six_facts():
    for combo in itertools.product(VALUES, repeat=6):
        study = dict(zip(al.FACTS, combo))
        conf = al.prefill("confounding", study)[0]
        if study["has_comparator"] == "no":
            assert conf == "high"
        elif study["has_comparator"] == "yes" and study["randomised"] == "yes":
            assert conf == "low"
        else:
            assert conf is None
        mis = al.prefill("misclassified_comparison", study)[0]
        perf = al.prefill("performance", study)[0]
        assert (mis == "not_applicable") == (study["treatments_applied"] == "yes")
        assert (perf == "not_applicable") == (study["treatments_applied"] == "no")
        assert (al.not_low_reason("post_selection", study) is not None) == (study["units_lost"] == "yes")
        for crit in ("post_selection", "detection", "outcome_reporting", "outcome_assessment"):
            assert al.prefill(crit, study) == (None, None)


def test_overall():
    assert al.overall(["low", "medium", "not_applicable"]) == "medium"
    assert al.overall(["low", "high", "medium"]) == "high"
    assert al.overall(["low", "low"]) == "low"
    assert al.overall(["not_applicable"]) is None


# --- study identity ------------------------------------------------------------------------

def link(i, a, b, date, relation="same_study"):
    return {"id": f"warp:studylink/{i}", "study": a, "other_study": b, "relation": relation,
            "contributions": [{"role": "author", "contributor": "x", "date": date}]}


def test_canonical_study_is_stable_when_a_paper_joins():
    import derive_studies as dst
    studies = {s: {"id": s} for s in ("s:a", "s:b", "s:c")}
    first = dst.canonical_map(studies, [link(1, "s:a", "s:b", "2026-01-01")])
    assert first == {"s:a": "s:a", "s:b": "s:a", "s:c": "s:c"}
    later = dst.canonical_map(studies, [link(1, "s:a", "s:b", "2026-01-01"),
                                        link(2, "s:c", "s:b", "2026-02-01")])
    assert set(later.values()) == {"s:a"}, "the canonical study does not move"


def test_older_group_survives_a_merge_of_groups():
    import derive_studies as dst
    studies = {s: {"id": s} for s in ("s:a", "s:b", "s:c", "s:d")}
    links = [link(1, "s:c", "s:d", "2026-01-01"), link(2, "s:a", "s:b", "2026-02-01"),
             link(3, "s:a", "s:d", "2026-03-01")]
    assert set(dst.canonical_map(studies, links).values()) == {"s:c"}


def test_only_same_study_links_merge():
    import derive_studies as dst
    studies = {s: {"id": s} for s in ("s:a", "s:b")}
    for rel in ("overlapping_data", "continuation", "distinct"):
        assert dst.canonical_map(studies, [link(1, "s:a", "s:b", "2026", rel)]) == {"s:a": "s:a", "s:b": "s:b"}


# --- derivation on the example --------------------------------------------------------------

@pytest.fixture(scope="module")
def derived_example():
    return load_yaml(EXAMPLES / "murphy2005_appraisal.derived.yaml")


def test_example_derivation(derived_example):
    studies = {s["id"]: s for s in derived_example["studies"]}
    s1 = studies["warp:study/murphy2005/s1"]
    assert s1["study_design"] == "randomised_control_impact"
    assert s1["merged_studies"] == ["warp:study/murphy-thesis/s1"]
    assert studies["warp:study/murphy-thesis/s1"]["canonical_study"] == "warp:study/murphy2005/s1"
    apps = {a["id"]: a for a in derived_example["study_appraisals"]}
    cons = apps["warp:appraisal/murphy2005/consensus"]
    j = {x["criterion"]: x for x in cons["criterion_judgements"]}
    assert j["confounding"]["proposed_by"] == al.PREFILL_RULE
    assert j["detection"]["proposed_rating"] == "low"
    assert j["detection"]["proposed_by"] == al.CEECAT_03_RULE
    assert cons["suggested_overall"] == "medium"
    assert cons["finding_overrides"][0]["suggested_overall"] == "medium"
    assert cons["derived_by"] == [al.PREFILL_RULE, al.CEECAT_03_RULE, al.OVERALL_RULE]


def test_derivation_never_changes_a_rating():
    import derive_appraisals as dap
    import derive_studies as dst
    data = load_yaml(EXAMPLE)
    before = [[j["rating"] for j in a["criterion_judgements"]] for a in data["study_appraisals"]]
    dst.derive(data)
    dap.derive(data, schemes=al.load_schemes([SCHEME_FILE]))
    after = [[j["rating"] for j in a["criterion_judgements"]] for a in data["study_appraisals"]]
    assert before == after


# --- checks ------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def all_sets():
    return [load_yaml(p) for p in [*DERIVED, *ASSESSMENTS]]


def run_check(sets):
    import check_appraisals as ca
    errors, warnings, _, _ = ca.check(sets, al.load_schemes([SCHEME_FILE]))
    return errors, warnings


def mutated(all_sets, fn):
    sets = copy.deepcopy(all_sets)
    data = next(d for d in sets if d.get("id") == "warp:statementset/murphy2005-appraisal")
    fn(data, sets)
    return run_check(sets)


def app(data, suffix):
    return next(a for a in data["study_appraisals"] if a["id"].endswith(suffix))


def test_examples_pass(all_sets):
    errors, warnings = run_check(all_sets)
    assert errors == [] and warnings == []


def has(msgs, text):
    return any(text in m for m in msgs)


def test_departure_needs_a_reason(all_sets):
    def fn(d, _):
        app(d, "consensus")["criterion_judgements"][0]["rating"] = "high"   # proposed low
    errors, _ = mutated(all_sets, fn)
    assert has(errors, "give a deviation_reason")


def test_overall_departure_needs_a_reason(all_sets):
    errors, _ = mutated(all_sets, lambda d, _: app(d, "consensus").update(overall_rating="low"))
    assert has(errors, "differs from the suggested")


def test_unrated_criterion(all_sets):
    errors, _ = mutated(all_sets, lambda d, _: app(d, "appraiser-1")["criterion_judgements"].pop())
    assert has(errors, "outcome_assessment is not rated")


def test_finding_overrides_only_for_criteria_5_to_7(all_sets):
    def fn(d, _):
        app(d, "consensus")["finding_overrides"][0]["criterion_judgements"][0]["criterion"] = "confounding"
    errors, _ = mutated(all_sets, fn)
    assert has(errors, "finding ratings are for")


def test_level_2_answers_follow_the_conditions(all_sets):
    def fn(d, _):
        det = next(j for j in app(d, "consensus")["criterion_judgements"] if j["criterion"] == "detection")
        det["answers"] = [a for a in det["answers"] if a["question"] != "5.2"]
        det["answers"].append({"question": "5.4", "response": "yes"})
    errors, _ = mutated(all_sets, fn)
    assert has(errors, "question 5.2 is asked")
    assert has(errors, "question 5.4 is not asked")


def test_consensus_reconciles_two(all_sets):
    errors, _ = mutated(all_sets, lambda d, _: app(d, "consensus").update(
        reconciles=["warp:appraisal/murphy2005/appraiser-1"]))
    assert has(errors, "reconciles at least two")

    # Duplicate ID in reconciles does not count as two independent appraisals
    errors_dup, _ = mutated(all_sets, lambda d, _: app(d, "consensus").update(
        reconciles=["warp:appraisal/murphy2005/appraiser-1", "warp:appraisal/murphy2005/appraiser-1"]))
    assert has(errors_dup, "reconciles at least two")

    # Two independent appraisals by the same appraiser must fail
    def same_appraiser(d, _):
        a1 = app(d, "appraiser-1")["contributions"][0]["contributor"]
        app(d, "appraiser-2")["contributions"][0]["contributor"] = a1
    errors_same, _ = mutated(all_sets, same_appraiser)
    assert has(errors_same, "two distinct appraisers")


def test_not_applicable_contradicting_treatments_applied_needs_deviation_reason(all_sets):
    def fn(d, _):
        perf = next(j for j in app(d, "consensus")["criterion_judgements"] if j["criterion"] == "performance")
        perf["rating"] = "not_applicable"
        perf.pop("deviation_reason", None)
    errors, _ = mutated(all_sets, fn)
    assert has(errors, "rated not_applicable although treatments_applied is yes")


def test_conflict_of_interest(all_sets):
    def fn(d, _):
        app(d, "appraiser-1")["contributions"][0]["contributor"] = "warp:agent/murphy2005-authors"
    errors, _ = mutated(all_sets, fn)
    assert has(errors, "conflict of interest")


def test_scheme_never_used_on_practitioner_or_indigenous_evidence(all_sets):
    def fn(d, sets):
        bl = next(s for s in sets if s.get("id") == "warp:statementset/bloodroot-example")
        st = next(s for s in bl["causal_statements"] if s["id"] == "warp:statement/murphy2005-c1")
        st["hasEvidenceLines"][0]["evidence_type"] = "indigenous_knowledge"
    errors, _ = mutated(all_sets, fn)
    assert has(errors, "does not apply to evidence of type ['indigenous_knowledge']")


def test_merged_study_is_appraised_as_its_canonical_study(all_sets):
    errors, _ = mutated(all_sets, lambda d, _: app(d, "appraiser-2").update(
        appraises="warp:study/murphy-thesis/s1"))
    assert has(errors, "appraise the canonical study")


def test_information_quality_is_never_written(all_sets):
    errors, _ = mutated(all_sets, lambda d, _: d["studies"][0].update(informationQuality={"code": "low"}))
    assert has(errors, "informationQuality")


def test_stale_appraisal_is_a_warning(all_sets):
    errors, warnings = mutated(all_sets, lambda d, _: app(d, "consensus").update(
        documents_considered=["warp:doc/murphy2005"]))
    assert errors == [] and has(warnings, "STALE")


def test_double_counting_is_flagged(all_sets):
    def fn(d, sets):
        sa = next(s for s in sets if s.get("id") == "warp:statementset/bloodroot-assessment")
        sa["assessments"][0]["hasEvidenceLines"][1]["evidence_item_refs"] = ["warp:result/murphy2005-planted"]
    _, warnings = mutated(all_sets, fn)
    assert has(warnings, "DOUBLE COUNTING")


def test_conflicting_links(all_sets):
    def fn(d, _):
        d["study_links"].append(dict(d["study_links"][0], id="warp:studylink/x", relation="distinct"))
    errors, _ = mutated(all_sets, fn)
    assert has(errors, "conflicting relations")


# --- report, vocabulary, RDF -------------------------------------------------------------------

def test_cohen_kappa():
    import report_appraisals as ra
    pairs = [("low", "low")] * 4 + [("low", "high")] + [("high", "high")] * 5
    # po = 0.9; pe = (5*4 + 5*6)/100 = 0.5; kappa = 0.8
    assert ra.cohen_kappa(pairs) == pytest.approx(0.8)
    assert ra.cohen_kappa([("low", "low")]) is None


def test_report_on_examples(all_sets):
    import report_appraisals as ra
    r = ra.analyse(all_sets, al.load_schemes([SCHEME_FILE]))
    assert "warp:study/murphy2005/s1" in r["consensus"]
    assert r["queue"] == {}
    assert r["agreement"]["detection"][1] == 0.0
    assert r["agreement"]["confounding"][1] == 1.0
    text = ra.render(r)
    assert "## 1. Work queue" in text and "warp:study/murphy2005/s1" in text


def test_scheme_skos():
    import gen_vocab
    import warp_schema as ws
    from rdflib.namespace import RDF, SKOS
    g, n = gen_vocab.build_appraisal_graph([SCHEME_FILE], ws.prefix_map(ws.load()))
    assert n == 1
    assert len(set(g.subjects(RDF.type, SKOS.Concept))) == 7 + 37


def test_information_quality_exported(all_sets):
    import export_rdf
    import warp_schema as ws
    from rdflib import URIRef
    g, counts = export_rdf.export(ws.load(), all_sets + [load_yaml(SCHEME_FILE)])
    q = URIRef("https://w3id.org/ecoweaver/warp/study/murphy2005/s1/informationQuality")
    code = URIRef("https://w3id.org/ecoweaver/warp/code")
    assert str(g.value(q, code)) == "medium"
    assert counts["quality"] == 1
