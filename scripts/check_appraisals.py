#!/usr/bin/env python3
"""Check WARP study appraisals against their schemes and CEE's rules.

    python scripts/check_appraisals.py FILE.yaml [FILE.yaml ...] --schemes SCHEME.yaml ...

Pass every derived set and assessment together (make validate does), so
studies, statements and appraisals in different files meet. What the schema
cannot express (docs/appraisal.md):

Errors (exit 1)
- The scheme is known, and applies to the study: every evidence type behind
  the study is one the scheme lists. No risk-of-bias scheme is used on
  Indigenous knowledge, practitioner reports or expert judgement.
- The appraised study exists and is canonical (merged studies are appraised
  once, as their canonical study).
- Every criterion of the scheme is rated once, with a reason; not_applicable
  only for the criteria a design can rule out (CEECAT 3 and 4).
- A rating that differs from its proposal has a deviation_reason; so does a
  low rating that a design fact rules out (units lost: criterion 2), and an
  overall rating that differs from the suggested one.
- Answers (Level 2): each question belongs to its criterion; a question the
  scheme asks (given the earlier answers and the design) is answered, one it
  does not ask is absent or not_applicable, and optional questions go in
  predicted_bias, not answers. At Level 2 every rated criterion is answered.
- Finding ratings only for criteria 5 to 7, about findings that resolve.
- A consensus or adjudicated appraisal reconciles at least two independent
  appraisals of the same study, and is a manual assertion.
- An appraiser (role appraiser, required) is not an author of a statement
  reported in the study's documents.
- informationQuality is never written on a study (export_rdf.py fills it).
- Study links join two different known studies, with one relation per pair.

Warnings
- Stale: the study's documents are not the documents the appraisal
  considered (a paper was added or removed). Someone checks it; it is not
  deleted.
- Double counting: a synthesis assessment whose evidence reaches one
  canonical study through two items, or two studies linked by
  overlapping_data.
- An independent appraisal made by a pipeline (automatic assertion): models
  are not one of the two independent appraisers by default.
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import appraisal_lib as al  # noqa: E402


class Index:
    """Everything the checks look up, across all files given."""

    def __init__(self, sets, schemes):
        self.schemes = dict(schemes)
        self.schemes.update(al.schemes_in(*sets))
        self.studies = al.studies_in(*sets)
        self.links = list({lk["id"]: lk for d in sets for lk in d.get("study_links") or []}.values())
        self.appraisals = list({a["id"]: a for d in sets for a in d.get("study_appraisals") or []}.values())
        self.statements = {}
        self.assessments = []
        self.ids = set()
        for d in sets:
            for key, val in d.items():
                if not isinstance(val, list):
                    continue
                for obj in val:
                    if isinstance(obj, dict) and isinstance(obj.get("id"), str):
                        self.ids.add(obj["id"])
                if key.endswith("_statements"):
                    for s in val:
                        self.statements[s["id"]] = s
                if key == "assessments":
                    self.assessments.extend(val)
        self.study_of_result = {}
        self.studies_of_doc = defaultdict(set)
        for sid, s in self.studies.items():
            for r in s.get("study_results") or []:
                self.study_of_result[r] = sid
            for doc in s.get("reportedIn") or []:
                self.studies_of_doc[doc].add(sid)

    def canonical(self, sid):
        return al.canonical(sid, self.studies)

    def studies_of_item(self, item, depth=0):
        """Canonical studies an evidence item (statement, result, document) reaches."""
        found = set()
        if item in self.study_of_result:
            found.add(self.study_of_result[item])
        found |= self.studies_of_doc.get(item, set())
        st = self.statements.get(item)
        if st is not None and depth < 3:
            for doc in st.get("reportedIn") or []:
                found |= self.studies_of_doc.get(doc, set())
            for line in st.get("hasEvidenceLines") or []:
                for ref in line.get("evidence_item_refs") or []:
                    found |= self.studies_of_item(ref, depth + 1)
        return {self.canonical(s) for s in found}

    def statements_of_study(self, canon):
        """Statements reported in the study's documents, or citing its results."""
        docs = al.documents_of(canon, self.studies)
        results = {r for sid in al.members(canon, self.studies)
                   for r in self.studies[sid].get("study_results") or []}
        out = []
        for st in self.statements.values():
            if set(st.get("reportedIn") or []) & docs:
                out.append(st)
                continue
            refs = {r for line in st.get("hasEvidenceLines") or [] for r in line.get("evidence_item_refs") or []}
            if refs & results:
                out.append(st)
        return out


def authors(statements):
    return {c.get("contributor") for st in statements for c in st.get("contributions") or []
            if c.get("role") == "author"}


def evidence_types(statements):
    return {line.get("evidence_type") for st in statements for line in st.get("hasEvidenceLines") or []
            if line.get("evidence_type")}


def check_judgement(j, where, study, qindex, crit_names, level, err):
    crit = j.get("criterion")
    if crit not in crit_names:
        err(f"{where}: criterion {crit!r} is not in the scheme")
        return
    if not (j.get("justification") or "").strip():
        err(f"{where}: no justification")
    rating = j.get("rating")
    if rating == "not_applicable":
        if crit not in al.NOT_APPLICABLE_WHEN:
            err(f"{where}: {crit} cannot be not_applicable")
        else:
            fact, expected = al.NOT_APPLICABLE_WHEN[crit]
            actual = study.get(fact)
            if actual in ("yes", "no") and actual != expected and not j.get("deviation_reason"):
                err(f"{where}: {crit} rated not_applicable although {fact} is {actual} "
                    f"(only not_applicable when {fact} is {expected}); give a deviation_reason")
    proposed = j.get("proposed_rating")
    if proposed and rating != proposed and not j.get("deviation_reason"):
        err(f"{where}: rated {rating} but {j.get('proposed_by')} proposes {proposed} "
            f"({j.get('proposal_basis')}); give a deviation_reason")
    blocker = al.not_low_reason(crit, study)
    if rating == "low" and blocker and not j.get("deviation_reason"):
        err(f"{where}: rated low although {blocker}; give a deviation_reason")
    answers = al.answer_map(j)
    if not answers:
        if level == "full" and rating != "not_applicable":
            err(f"{where}: Level 2 appraisal with no answers for {crit}")
        return
    for q in answers:
        if q not in qindex or qindex[q]["criterion"] != crit:
            err(f"{where}: question {q} is not a question of {crit}")
    for q, spec in qindex.items():
        if spec["criterion"] != crit:
            continue
        try:
            asked = al.condition(spec["ask_when"], answers, study)
        except al.ConditionError as e:
            err(f"{where}: {e}")
            continue
        if asked is None:
            if q in answers:
                err(f"{where}: {q} is the optional predicted-bias question; use predicted_bias")
        elif asked and q not in answers:
            err(f"{where}: question {q} is asked ({spec['ask_when']}) but not answered")
        elif not asked and answers.get(q) not in (None, "not_applicable"):
            err(f"{where}: question {q} is not asked ({spec['ask_when']}) but is answered {answers[q]}")


def check(sets, schemes):
    """Returns (errors, warnings)."""
    ix = Index(sets, schemes)
    errors, warnings = [], []
    err, warn = errors.append, warnings.append

    for sid, s in ix.studies.items():
        if s.get("informationQuality") is not None:
            err(f"{sid}: informationQuality is filled by export_rdf.py, never written")

    pairs = defaultdict(set)
    for lk in ix.links:
        a, b = lk.get("study"), lk.get("other_study")
        for x in (a, b):
            if x not in ix.studies:
                err(f"{lk['id']}: study {x!r} is not defined")
        if a == b:
            err(f"{lk['id']}: links a study to itself")
        pairs[frozenset((a, b))].add(lk.get("relation"))
    for pair, rels in pairs.items():
        if len(rels) > 1:
            err(f"study links {sorted(pair)}: conflicting relations {sorted(rels)}")

    by_id = {a["id"]: a for a in ix.appraisals}
    for app in ix.appraisals:
        aid = app["id"]
        scheme = ix.schemes.get(app.get("scheme"))
        if scheme is None:
            err(f"{aid}: scheme {app.get('scheme')!r} is not known (pass --schemes)")
            continue
        sid = app.get("appraises")
        if sid not in ix.studies:
            err(f"{aid}: study {sid!r} is not defined")
            continue
        canon = ix.canonical(sid)
        if canon != sid:
            err(f"{aid}: {sid} is merged into {canon}; appraise the canonical study")
        study = ix.studies[canon]
        statements = ix.statements_of_study(canon)

        allowed = set(scheme.get("applies_to_evidence_types") or [])
        outside = evidence_types(statements) - allowed
        if outside:
            err(f"{aid}: {scheme['id']} does not apply to evidence of type {sorted(outside)}")

        appraisers = [c.get("contributor") for c in app.get("contributions") or [] if c.get("role") == "appraiser"]
        if not appraisers:
            err(f"{aid}: no contribution with role appraiser")
        conflicted = set(appraisers) & authors(statements)
        if conflicted:
            err(f"{aid}: {sorted(conflicted)} authored statements from this study (conflict of interest)")

        qindex = al.questions(scheme)
        crit_names = al.criteria(scheme)
        level = app.get("level")
        seen = defaultdict(int)
        for i, j in enumerate(app.get("criterion_judgements") or []):
            seen[j.get("criterion")] += 1
            check_judgement(j, f"{aid} criterion_judgements[{i}]", study, qindex, crit_names, level, err)
        for c in crit_names:
            if seen[c] == 0:
                err(f"{aid}: criterion {c} is not rated")
            elif seen[c] > 1:
                err(f"{aid}: criterion {c} is rated {seen[c]} times")

        for k, fo in enumerate(app.get("finding_overrides") or []):
            for f in fo.get("findings") or []:
                if f not in ix.ids:
                    err(f"{aid} finding_overrides[{k}]: finding {f!r} does not resolve")
            for i, j in enumerate(fo.get("criterion_judgements") or []):
                where = f"{aid} finding_overrides[{k}].criterion_judgements[{i}]"
                if j.get("criterion") not in al.FINDING_CRITERIA:
                    err(f"{where}: finding ratings are for {', '.join(al.FINDING_CRITERIA)} only")
                check_judgement(j, where, study, qindex, crit_names, None, err)

        suggested = app.get("suggested_overall")
        if suggested and app.get("overall_rating") != suggested and not app.get("deviation_reason"):
            err(f"{aid}: overall {app.get('overall_rating')} differs from the suggested {suggested}; "
                f"give a deviation_reason")

        status = app.get("appraisal_status")
        if status in al.CONSENSUS:
            rec_ids = list(dict.fromkeys(app.get("reconciles") or []))
            recs = [by_id.get(r) for r in rec_ids]
            good = [r for r in recs if r and r.get("appraisal_status") == "independent"
                    and ix.canonical(r.get("appraises")) == canon
                    and r.get("scheme") == app.get("scheme")]
            if len(good) < 2:
                err(f"{aid}: a {status} appraisal reconciles at least two distinct independent appraisals of {canon} under the same scheme")
            rec_appraisers = {
                c.get("contributor") for r in good
                for c in r.get("contributions") or [] if c.get("role") == "appraiser" and c.get("contributor")
            }
            if len(good) >= 2 and len(rec_appraisers) < 2:
                err(f"{aid}: a {status} appraisal must reconcile appraisals by at least two distinct appraisers")
            if status == "adjudicated" and (set(appraisers) & rec_appraisers):
                err(f"{aid}: an adjudicated appraisal's appraiser cannot be one of the reconciled independent appraisers")
            if app.get("assertion_method") != "manual":
                err(f"{aid}: a {status} appraisal is a manual assertion")
        elif app.get("reconciles"):
            err(f"{aid}: only consensus or adjudicated appraisals reconcile others")
        if status == "independent" and app.get("assertion_method") == "automatic":
            warn(f"{aid}: independent appraisal by a pipeline; models are not one of the two "
                 f"independent appraisers by default")

        if al.is_current(app):
            considered = set(app.get("documents_considered") or [])
            now = al.documents_of(canon, ix.studies)
            if considered != now:
                warn(f"{aid}: STALE: study documents {sorted(now)} differ from those considered "
                     f"{sorted(considered)}")

    overlapping = {frozenset((ix.canonical(lk["study"]), ix.canonical(lk["other_study"])))
                   for lk in ix.links if lk.get("relation") == "overlapping_data"}
    for sa in ix.assessments:
        reached = defaultdict(set)
        for line in sa.get("hasEvidenceLines") or []:
            for item in line.get("evidence_item_refs") or []:
                for canon in ix.studies_of_item(item):
                    reached[canon].add(item)
        for canon, items in reached.items():
            if len(items) > 1:
                warn(f"{sa['id']}: DOUBLE COUNTING? {canon} is reached through {sorted(items)}")
        found = set(reached)
        for pair in overlapping:
            if pair <= found:
                warn(f"{sa['id']}: DOUBLE COUNTING? {sorted(pair)} share data (overlapping_data)")
    return errors, warnings, len(ix.appraisals), len(ix.studies)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--schemes", type=Path, nargs="*", default=[])
    args = parser.parse_args(argv)
    sets = [yaml.safe_load(f.read_text(encoding="utf-8")) or {} for f in args.files]
    errors, warnings, n_app, n_studies = check(sets, al.load_schemes(args.schemes))
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    for e in errors:
        print("error:", e, file=sys.stderr)
    print(f"check_appraisals: {n_studies} study(ies), {n_app} appraisal(s): "
          f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
