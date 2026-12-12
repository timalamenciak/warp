#!/usr/bin/env python3
"""Derive proposed and suggested ratings for study appraisals (WARP).

    python scripts/derive_appraisals.py IN.yaml OUT.yaml --schemes SCHEME.yaml ... \
        [--names SET.yaml ...]

Runs last in make derive, after derive_studies.py (the design facts are read
from the appraised study; with --names, from a study in another set).
Appraisals depend on no proposition, so no existing derived ID moves. For
each StudyAppraisal (docs/appraisal.md):

- Each criterion judgement gets `proposed_rating`, `proposed_by` and
  `proposal_basis` when a rule proposes one. Level 2 answers take precedence
  (the scheme's answer rule: warp-ceecat-0.3/1 for CEECAT v0.3); otherwise
  the design facts (warp-design-prefill/1). The appraiser's own `rating` is
  never changed: a departure from the proposal needs a reason, which
  check_appraisals.py enforces.
- `suggested_overall` from the appraiser's ratings (warp-appraisal-overall/1):
  any high gives high, else any medium gives medium, else low.
- Each finding override gets `suggested_overall` from its own ratings for
  criteria 5 to 7 and the study's for the rest: the finding's effective
  rating.
- `derived_by` lists the rule versions applied.
"""

import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import appraisal_lib as al  # noqa: E402

JUDGEMENT_FIELDS = ("proposed_rating", "proposed_by", "proposal_basis")


def propose(judgement, study, scheme_id, qindex):
    """Fill one judgement's derived fields; return the rule used, or None."""
    for f in JUDGEMENT_FIELDS:
        judgement.pop(f, None)
    crit = judgement.get("criterion")
    answers = al.answer_map(judgement)
    if answers and scheme_id in al.ANSWER_RULES and qindex:
        rule, fn = al.ANSWER_RULES[scheme_id]
        rating = fn(crit, answers, qindex)
        if rating is not None:
            judgement["proposed_rating"] = rating
            judgement["proposed_by"] = rule
            judgement["proposal_basis"] = "answers " + ", ".join(sorted(answers, key=_qkey))
            return rule
    rating, basis = al.prefill(crit, study)
    if rating is not None:
        judgement["proposed_rating"] = rating
        judgement["proposed_by"] = al.PREFILL_RULE
        judgement["proposal_basis"] = basis
        return al.PREFILL_RULE
    return None


def _qkey(q):
    return tuple(int(p) for p in q.split(".") if p.isdigit())


def derive_appraisal(app, studies, schemes):
    for f in ("suggested_overall", "derived_by"):
        app.pop(f, None)
    study = studies.get(al.canonical(app.get("appraises"), studies)) or studies.get(app.get("appraises")) or {}
    scheme_id = app.get("scheme")
    qindex = al.questions(schemes[scheme_id]) if scheme_id in schemes else {}
    used = set()
    study_ratings = {}
    for j in app.get("criterion_judgements") or []:
        rule = propose(j, study, scheme_id, qindex)
        if rule:
            used.add(rule)
        study_ratings[j.get("criterion")] = j.get("rating")
    suggestion = al.overall(study_ratings.values())
    if suggestion:
        app["suggested_overall"] = suggestion
    used.add(al.OVERALL_RULE)
    for fo in app.get("finding_overrides") or []:
        fo.pop("suggested_overall", None)
        ratings = dict(study_ratings)
        for j in fo.get("criterion_judgements") or []:
            rule = propose(j, study, scheme_id, qindex)
            if rule:
                used.add(rule)
            ratings[j.get("criterion")] = j.get("rating")
        s = al.overall(ratings.values())
        if s:
            fo["suggested_overall"] = s
    order = [al.PREFILL_RULE, *(r for r, _ in al.ANSWER_RULES.values()), al.OVERALL_RULE]
    app["derived_by"] = [r for r in order if r in used]


def derive(data, others=(), schemes=None):
    studies = al.studies_in(*others, data)
    schemes = dict(schemes or {})
    schemes.update(al.schemes_in(*others, data))
    apps = data.get("study_appraisals") or []
    for app in apps:
        derive_appraisal(app, studies, schemes)
    return {"appraisals": len(apps)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--schemes", type=Path, nargs="*", default=[],
                        help="appraisal scheme files (vocab/appraisal/*.yaml)")
    parser.add_argument("--names", type=Path, nargs="*", default=[],
                        help="other statement sets whose studies are seen (pass every derived file)")
    args = parser.parse_args(argv)
    from statement_io import protect_source
    protect_source(args.input, args.output)
    data = yaml.safe_load(args.input.read_text(encoding="utf-8")) or {}
    others = [yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in args.names
              if p.exists() and p.resolve() != args.output.resolve()]
    report = derive(data, others, al.load_schemes(args.schemes))
    text = args.input.read_text(encoding="utf-8")
    header = text.splitlines()[0] if text.startswith("# GENERATED") else \
        "# GENERATED by scripts/derive_*.py. Do not edit derived records by hand."
    args.output.write_text(header + "\n" + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100),
                           encoding="utf-8")
    if report["appraisals"]:
        print(f"appraisals: {report['appraisals']} under {al.PREFILL_RULE}, "
              f"{al.CEECAT_03_RULE}, {al.OVERALL_RULE}")


if __name__ == "__main__":
    main()
