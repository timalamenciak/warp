#!/usr/bin/env python3
"""Report critical appraisal: the work queue, ratings, agreement, departures.

    python scripts/report_appraisals.py FILE.yaml [FILE.yaml ...] --schemes SCHEME.yaml ... \
        --out project/reports/appraisals.md

Pass every derived set and assessment together. Sections (docs/appraisal.md):

1. Work queue: canonical studies with no current consensus (or
   adjudicated) appraisal whose findings sit in a SynthesisAssessment's
   evidence lines. Only these get a Level 1 appraisal (A14); a study a Loom
   review project includes is queued by Loom, not here.
2. Ratings by study and criterion: CEE's reporting table, from the current
   consensus appraisals, with finding ratings where they differ.
3. Agreement between independent appraisers, per criterion: percent
   agreement and Cohen's kappa over the studies appraised twice.
4. Departures: every rating that differs from its proposal, and every
   overall rating that differs from the suggested one, with the reason.
5. Level 1 against Level 2 on the calibration set.
6. Synthesis evidence lines with no appraisal: lines whose items reach an
   appraised study but that cite no appraisal in appraisal_refs.

Findings, not errors: the script always exits 0.
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import appraisal_lib as al  # noqa: E402
from check_appraisals import Index  # noqa: E402

REPORT_VERSION = "warp-report-appraisals/1"
CATEGORIES = ("low", "medium", "high", "not_applicable")


def cohen_kappa(pairs):
    """Cohen's kappa for a list of (rating a, rating b); None when undefined."""
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa = defaultdict(int)
    pb = defaultdict(int)
    for a, b in pairs:
        pa[a] += 1
        pb[b] += 1
    pe = sum(pa[c] * pb[c] for c in set(pa) | set(pb)) / (n * n)
    if pe == 1:
        return None
    return (po - pe) / (1 - pe)


def ratings(app):
    return {j["criterion"]: j.get("rating") for j in app.get("criterion_judgements") or []}


def analyse(sets, schemes):
    ix = Index(sets, schemes)
    current = [a for a in ix.appraisals if al.is_current(a)]
    consensus = {}
    for a in current:
        if a.get("appraisal_status") in al.CONSENSUS:
            consensus[ix.canonical(a["appraises"])] = a

    queue = defaultdict(set)
    unappraised_lines = []
    for sa in ix.assessments:
        for line in sa.get("hasEvidenceLines") or []:
            reached = set()
            for item in line.get("evidence_item_refs") or []:
                reached |= ix.studies_of_item(item)
            for canon in reached:
                if canon not in consensus:
                    queue[canon].add(sa["id"])
            if reached & set(consensus) and not line.get("appraisal_refs"):
                unappraised_lines.append((sa["id"], line.get("id"), sorted(reached & set(consensus))))

    criteria = []
    for s in schemes.values():
        criteria.extend(c for c in al.criteria(s) if c not in criteria)

    independent = defaultdict(list)
    for a in current:
        if a.get("appraisal_status") == "independent":
            independent[ix.canonical(a["appraises"])].append(a)
    agreement = {}
    for crit in criteria:
        pairs = []
        for apps in independent.values():
            if len(apps) >= 2:
                a, b = sorted(apps, key=lambda x: x["id"])[:2]
                ra, rb = ratings(a).get(crit), ratings(b).get(crit)
                if ra and rb:
                    pairs.append((ra, rb))
        if pairs:
            agree = sum(x == y for x, y in pairs) / len(pairs)
            agreement[crit] = (len(pairs), agree, cohen_kappa(pairs))

    departures = []
    for a in current:
        for j in a.get("criterion_judgements") or []:
            if j.get("proposed_rating") and j.get("rating") != j["proposed_rating"]:
                departures.append((a["id"], j["criterion"], j["proposed_rating"], j.get("proposed_by"),
                                   j.get("rating"), j.get("deviation_reason", "")))
        if a.get("suggested_overall") and a.get("overall_rating") != a["suggested_overall"]:
            departures.append((a["id"], "overall", a["suggested_overall"], al.OVERALL_RULE,
                               a.get("overall_rating"), a.get("deviation_reason", "")))

    calibration = []
    by_study = defaultdict(lambda: defaultdict(list))
    for a in current:
        if a.get("calibration"):
            by_study[ix.canonical(a["appraises"])][a.get("level")].append(a)
    for canon, levels in sorted(by_study.items()):
        for l1 in levels.get("criterion_ratings", []):
            for l2 in levels.get("full", []):
                r1, r2 = ratings(l1), ratings(l2)
                for crit in criteria:
                    if crit in r1 and crit in r2:
                        calibration.append((canon, crit, r1[crit], r2[crit]))

    return {"ix": ix, "queue": queue, "consensus": consensus, "criteria": criteria,
            "agreement": agreement, "departures": departures, "calibration": calibration,
            "unappraised_lines": unappraised_lines}


def render(r):
    ix = r["ix"]
    out = ["# Critical appraisal", "",
           f"Generated by `scripts/report_appraisals.py` ({REPORT_VERSION}). "
           "Rules and levels: docs/appraisal.md. Ratings of illustrative examples are placeholders.", ""]

    out += ["## 1. Work queue", "",
            "Studies whose findings enter a synthesis assessment and that have no consensus appraisal.", ""]
    if r["queue"]:
        out += ["| Study | Design | Synthesis assessments |", "|---|---|---|"]
        for canon in sorted(r["queue"]):
            design = (ix.studies.get(canon) or {}).get("study_design", "")
            out.append(f"| {canon} | {design} | {', '.join(sorted(r['queue'][canon]))} |")
    else:
        out.append("Empty: every study in a synthesis has a consensus appraisal.")
    out.append("")

    out += ["## 2. Ratings by study and criterion", "",
            "Current consensus or adjudicated appraisals. A finding's row shows only the criteria it rates differently.", ""]
    if r["consensus"]:
        crits = r["criteria"]
        out += ["| Study | Scheme | Level | " + " | ".join(crits) + " | Overall |",
                "|" + "---|" * (len(crits) + 4)]
        for canon, a in sorted(r["consensus"].items()):
            rr = ratings(a)
            out.append(f"| {canon} | {a.get('scheme')} | {a.get('level')} | "
                       + " | ".join(rr.get(c, "") for c in crits) + f" | {a.get('overall_rating')} |")
            for fo in a.get("finding_overrides") or []:
                fr = ratings(fo)
                out.append(f"| ↳ {', '.join(fo.get('findings') or [])} | | | "
                           + " | ".join(fr.get(c, "") for c in crits)
                           + f" | {fo.get('suggested_overall', '')} (suggested) |")
    else:
        out.append("No consensus appraisals yet.")
    out.append("")

    out += ["## 3. Agreement between independent appraisers", ""]
    if r["agreement"]:
        out += ["| Criterion | Studies | Agreement | Cohen's kappa |", "|---|---|---|---|"]
        for crit in r["criteria"]:
            if crit in r["agreement"]:
                n, agree, kappa = r["agreement"][crit]
                k = "undefined" if kappa is None else f"{kappa:.2f}"
                out.append(f"| {crit} | {n} | {agree:.0%} | {k} |")
        out += ["", "Kappa is undefined when both appraisers used one category throughout."]
    else:
        out.append("No study has two independent appraisals.")
    out.append("")

    out += ["## 4. Departures from proposals", ""]
    if r["departures"]:
        out += ["| Appraisal | Criterion | Proposed | By | Rated | Reason |", "|---|---|---|---|---|---|"]
        for d in r["departures"]:
            out.append("| " + " | ".join(str(x) for x in d) + " |")
    else:
        out.append("None: every rating matches its proposal, where there is one.")
    out.append("")

    out += ["## 5. Level 1 against Level 2 (calibration set)", ""]
    if r["calibration"]:
        same = sum(a == b for _, _, a, b in r["calibration"])
        out += [f"{same} of {len(r['calibration'])} criterion ratings agree.", "",
                "| Study | Criterion | Level 1 | Level 2 |", "|---|---|---|---|"]
        for row in r["calibration"]:
            out.append("| " + " | ".join(row) + " |")
    else:
        out.append("No calibration studies appraised at both levels yet.")
    out.append("")

    out += ["## 6. Synthesis evidence lines with no appraisal", ""]
    if r["unappraised_lines"]:
        out += ["| Assessment | Evidence line | Appraised studies it reaches |", "|---|---|---|"]
        for sa, line, studies in r["unappraised_lines"]:
            out.append(f"| {sa} | {line} | {', '.join(studies)} |")
    else:
        out.append("None.")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--schemes", type=Path, nargs="*", default=[])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    sets = [yaml.safe_load(f.read_text(encoding="utf-8")) or {} for f in args.files]
    r = analyse(sets, al.load_schemes(args.schemes))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(r) + "\n", encoding="utf-8")
    print(f"wrote {args.out}: {len(r['queue'])} study(ies) queued, {len(r['consensus'])} with consensus, "
          f"{len(r['departures'])} departure(s)")


if __name__ == "__main__":
    main()
