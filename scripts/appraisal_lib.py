"""Critical appraisal rules shared by WARP's appraisal scripts.

Used by derive_studies.py, derive_appraisals.py, check_appraisals.py and
report_appraisals.py. docs/appraisal.md explains the model; in short:

- Level 0: six design facts on EcoStudy (yes, no, unclear).
- Level 1: a rating and a reason per criterion. WARP proposes some ratings
  from the facts (rule warp-design-prefill/1).
- Level 2: the scheme's signalling questions answered; the scheme's rule
  proposes the rating (warp-ceecat-0.3/1 for CEECAT v0.3).
- The suggested overall rating: any high gives high, else any medium gives
  medium, else low; not_applicable is left out (warp-appraisal-overall/1).

Every rule has a version constant. Changing what a rule proposes means
bumping its version; the version is stored with every proposal.
"""

import re
from pathlib import Path

import yaml

DESIGN_RULE = "warp-study-design/1"
IDENTITY_RULE = "warp-study-identity/1"
PREFILL_RULE = "warp-design-prefill/1"
CEECAT_03_RULE = "warp-ceecat-0.3/1"
OVERALL_RULE = "warp-appraisal-overall/1"

CEECAT_03 = "warp:scheme/ceecat/0.3"
FACTS = ("has_comparator", "has_before_period", "randomised",
         "treatments_applied", "units_lost", "inferential_statistics")
# Finding-level ratings are allowed for these criteria only (A2).
FINDING_CRITERIA = ("detection", "outcome_reporting", "outcome_assessment")
# Criteria that may be rated not_applicable, and the design that makes them so.
NOT_APPLICABLE_WHEN = {"misclassified_comparison": ("treatments_applied", "yes"),
                       "performance": ("treatments_applied", "no")}
RANK = {"low": 0, "medium": 1, "high": 2}
CONSENSUS = ("consensus", "adjudicated")


# --- schemes -------------------------------------------------------------------

def load_schemes(paths):
    """{scheme id: scheme dict} from StatementSet files holding appraisal_schemes."""
    schemes = {}
    for p in paths:
        data = yaml.safe_load(Path(p).read_text(encoding="utf-8")) or {}
        for s in data.get("appraisal_schemes") or []:
            schemes[s["id"]] = s
    return schemes


def schemes_in(*sets):
    out = {}
    for data in sets:
        for s in (data or {}).get("appraisal_schemes") or []:
            out[s["id"]] = s
    return out


def questions(scheme):
    """{question number: question dict}, with its criterion under `criterion`."""
    out = {}
    for c in scheme.get("criteria") or []:
        for q in c.get("questions") or []:
            out[str(q["question"])] = dict(q, criterion=c["criterion"])
    return out


def criteria(scheme):
    return [c["criterion"] for c in scheme.get("criteria") or []]


# --- reading answers -------------------------------------------------------------

def raw(response):
    """An answer as yes, no or unclear (not_applicable and missing are None)."""
    if response in ("yes", "seemingly_yes"):
        return "yes"
    if response in ("no", "seemingly_no"):
        return "no"
    if response == "unclear":
        return "unclear"
    return None


def read(response, question):
    """An answer as the rules read it: yes or no, with unclear following the
    branch the question names (CEECAT's "Unclear (No)"). None when the
    question was not answered, or answered not_applicable."""
    r = raw(response)
    if r == "unclear":
        return question.get("unclear_counts_as")
    return r


def answer_map(judgement):
    """{question number: response} for a criterion judgement."""
    return {str(a["question"]): a["response"] for a in judgement.get("answers") or []}


# --- when a question is asked -----------------------------------------------------

DESIGN_CONDITIONS = {
    "observational study": ("treatments_applied", "no"),
    "experimental treatments applied": ("treatments_applied", "yes"),
    "inferential statistics used": ("inferential_statistics", "yes"),
}
COMPARISON = re.compile(r"^(\d+\.\d+)\s*=\s*(yes|no|unclear)$")
ANSWERED = re.compile(r"^(\d+\.\d+) was answered$")


class ConditionError(ValueError):
    pass


def condition(ask_when, answers, study):
    """Whether a question is asked: True, False, or None for optional
    questions (the predicted-bias question on each criterion). `answers` is
    {question: response}; `study` the EcoStudy (its design facts). A design
    fact that is unclear or missing counts as met, so the question is asked."""
    text = (ask_when or "").strip()
    if text == "always":
        return True
    if text == "optional":
        return None
    if text in DESIGN_CONDITIONS:
        fact, wanted = DESIGN_CONDITIONS[text]
        value = (study or {}).get(fact)
        return value in (wanted, "unclear", None)
    for disjunct in text.split(", or "):
        current, values = None, []
        tests = []
        for token in [t.strip() for t in disjunct.split(" or ")]:
            m = COMPARISON.match(token)
            a = ANSWERED.match(token)
            if m:
                if current:
                    tests.append((current, values))
                current, values = m.group(1), [m.group(2)]
            elif a:
                if current:
                    tests.append((current, values))
                current, values = None, []
                tests.append((a.group(1), "answered"))
            elif token in ("yes", "no", "unclear") and current:
                values.append(token)
            else:
                raise ConditionError(f"cannot read condition {ask_when!r}")
        if current:
            tests.append((current, values))
        for q, vals in tests:
            if vals == "answered":
                if raw(answers.get(q)) is not None:
                    return True
            elif raw(answers.get(q)) in vals:
                return True
    return False


# --- design (warp-study-design/1) ------------------------------------------------

def design(study):
    """The study design from has_comparator, has_before_period and randomised,
    or None when a fact it needs is unclear or missing."""
    comp, before, rand = (study.get(f) for f in ("has_comparator", "has_before_period", "randomised"))
    if comp == "no":
        if rand == "yes":
            return "other"
        if before == "yes":
            return "before_after"
        if before == "no":
            return "after_only"
        return None
    if comp != "yes" or before not in ("yes", "no") or rand not in ("yes", "no"):
        return None
    if rand == "yes":
        return "randomised_before_after_control_impact" if before == "yes" else "randomised_control_impact"
    return "before_after_control_impact" if before == "yes" else "control_impact"


# --- proposals from the facts (warp-design-prefill/1) ------------------------------

def prefill(criterion, study):
    """(rating, basis) that the design facts propose for a criterion, or
    (None, None). WARP's rule, not CEECAT's: the calibration set tests it."""
    s = study or {}
    if criterion == "confounding":
        if s.get("has_comparator") == "no":
            return "high", "has_comparator = no"
        if s.get("randomised") == "yes" and s.get("has_comparator") == "yes":
            return "low", "randomised = yes"
    if criterion in NOT_APPLICABLE_WHEN:
        fact, value = NOT_APPLICABLE_WHEN[criterion]
        if s.get(fact) == value:
            return "not_applicable", f"{fact} = {value}"
    return None, None


def not_low_reason(criterion, study):
    """A fact that rules out a low rating (CEECAT's own rule), or None."""
    if criterion == "post_selection" and (study or {}).get("units_lost") == "yes":
        return "units_lost = yes"
    return None


# --- proposals from the answers (warp-ceecat-0.3/1) ---------------------------------

def _get(answers, qindex, q):
    return read(answers.get(q), qindex[q])


def ceecat_03(criterion, answers, qindex):
    """The rating CEECAT v0.3's rule gives for one criterion's answers
    (vocab/appraisal/source/ceecat-0.3-rules.csv), or None when an answer the
    rule needs is missing. All-not_applicable answers give not_applicable."""
    given = {q: r for q, r in answers.items() if q in qindex and qindex[q]["criterion"] == criterion}
    rating_qs = [q for q, r in given.items() if qindex[q].get("changes_rating")]
    if rating_qs and all(given[q] == "not_applicable" for q in rating_qs):
        return "not_applicable"

    def a(q):
        return _get(given, qindex, q)

    if criterion == "confounding":
        if a("1.1") == "no":
            return "low"
        if a("1.1") is None:
            return None
        if a("1.2") == "yes":
            return None if a("1.5") is None else ("low" if a("1.5") == "yes" else "medium")
        if a("1.2") == "no":
            if a("1.3") == "no":
                return "high"
            if a("1.3") is None or a("1.5") is None:
                return None
            return "low" if a("1.5") == "yes" else "high"
        return None
    if criterion == "post_selection":
        if a("2.1") is None or a("2.3") is None:
            return None
        if a("2.1") == "yes" and a("2.3") == "no":
            return "low"
        for q, medium_if in (("2.4", "yes"), ("2.5", "no"), ("2.6", "yes")):
            if a(q) is None:
                return None
            if a(q) == medium_if:
                return "medium"
        return "high"
    if criterion == "misclassified_comparison":
        if None in (a("3.1"), a("3.2"), a("3.3")):
            return None
        both = a("3.1") == "yes" and a("3.2") == "yes"
        if a("3.3") == "yes":
            return "medium" if both else "high"
        return "low" if both else "medium"
    if criterion == "performance":
        if a("4.2") is None or a("4.4") is None:
            return None
        if a("4.2") == "no" and a("4.4") == "yes":
            return "low"
        if a("4.5") is None:
            return None
        return "medium" if a("4.5") == "yes" else "high"
    if criterion == "detection":
        if a("5.3") == "yes":
            if a("5.1") is None or a("5.2") is None:
                return None
            return "low" if a("5.1") == "no" and a("5.2") == "yes" else "medium"
        if a("5.3") == "no":
            if a("5.4") is None:
                return None
            return "medium" if a("5.4") == "yes" else "high"
        return None
    if criterion == "outcome_reporting":
        vals = [a(q) for q in ("6.1", "6.2", "6.3")]
        if None in vals:
            return None
        n = vals.count("yes")
        return "low" if n == 0 else "medium" if n == 1 else "high"
    if criterion == "outcome_assessment":
        stats = [a(q) for q in ("7.2", "7.3", "7.4")]
        if "yes" in stats:
            return "high"
        if a("7.2") is None or a("7.1") is None:
            return None
        for q in ("7.3", "7.4"):
            if a(q) is None and given.get(q) != "not_applicable":
                return None
        return "medium" if a("7.1") == "yes" else "low"
    raise ValueError(f"no CEECAT v0.3 rule for criterion {criterion!r}")


ANSWER_RULES = {CEECAT_03: (CEECAT_03_RULE, ceecat_03)}


# --- overall (warp-appraisal-overall/1) ----------------------------------------------

def overall(ratings):
    """Any high gives high, else any medium gives medium, else low.
    not_applicable and missing ratings are left out; None if none is left."""
    rated = [r for r in ratings if r in RANK]
    if not rated:
        return None
    return max(rated, key=RANK.get)


# --- studies -------------------------------------------------------------------

def studies_in(*sets):
    """{study id: study dict} over every set given (later sets win)."""
    out = {}
    for data in sets:
        for s in (data or {}).get("studies") or []:
            out[s["id"]] = s
    return out


def canonical(study_id, studies):
    s = studies.get(study_id) or {}
    return s.get("canonical_study") or study_id


def members(canon_id, studies):
    """Every local study merged into a canonical one, itself included."""
    return sorted(sid for sid in studies if canonical(sid, studies) == canon_id)


def documents_of(canon_id, studies):
    docs = set()
    for sid in members(canon_id, studies):
        docs.update(studies[sid].get("reportedIn") or [])
    return docs


def is_current(appraisal):
    return appraisal.get("appraisal_status") != "superseded"
