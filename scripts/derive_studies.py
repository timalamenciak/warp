#!/usr/bin/env python3
"""Derive study designs and canonical studies (WARP critical appraisal).

    python scripts/derive_studies.py IN.yaml OUT.yaml [--names SET.yaml ...]

Runs after derive_propositions.py and before derive_appraisals.py. With
--names, studies and study links in other sets are seen too, so a link may
join studies recorded in different files. Two rules (docs/appraisal.md):

warp-study-design/1. A study's design (StudyDesignEnum) from three design
facts: has_comparator, has_before_period and randomised. A fact the design
needs that is unclear or missing gives no design; randomised with no
comparator gives `other`. Annotators never choose a design.

warp-study-identity/1. Local studies linked by same_study links are one
study. Links are taken in order of their earliest contribution date, then
id. When a link joins two groups, the canonical study of the group formed
first survives; a study not yet in any group never takes over one that is;
when two lone studies are linked, the link's `study` is canonical. So a
paper joining a study never moves its canonical ID, whichever side of the
link it is recorded on. Each local study gets `canonical_study`; a
canonical study with members gets `merged_studies`, which lists every ID
it absorbed (including the ID of a group it took over).
Links of every other relation are kept for synthesis checks
(check_appraisals.py) and never merge anything.
"""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import appraisal_lib as al  # noqa: E402
import warp_time  # noqa: E402

DERIVED_FIELDS = ("study_design", "canonical_study", "merged_studies", "derived_by")
MAX_DATE = datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone.utc)


def link_order(link):
    parsed = []
    for c in link.get("contributions") or []:
        d = c.get("date")
        if not d:
            continue
        try:
            parsed.append(warp_time.bounds(str(d))[0])
        except warp_time.TimeError:
            pass
    return (min(parsed) if parsed else MAX_DATE, link.get("id", ""))


def canonical_map(studies, links):
    """{study id: canonical study id} under warp-study-identity/1."""
    parent = {sid: sid for sid in studies}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    formed = {}     # root -> position of the first link that made its group
    for pos, link in enumerate(sorted(links, key=link_order)):
        if link.get("relation") != "same_study":
            continue
        a, b = find(link["study"]), find(link["other_study"])
        if a == b:
            continue
        fa, fb = formed.get(a), formed.get(b)
        if fa is None and fb is not None or (fa is not None and fb is not None and fb < fa):
            a, b = b, a
        parent[b] = a
        formed[a] = formed.get(a, pos)
    return {sid: find(sid) for sid in studies}


def derive(data, others=()):
    """Write the derived fields of data's studies in place. Returns a report."""
    studies = al.studies_in(*others, data)
    links = [lk for d in (*others, data) for lk in (d or {}).get("study_links") or []]
    # The same link may appear in data and in its derived copy among others.
    links = list({lk["id"]: lk for lk in links}.values())
    canon = canonical_map(studies, links)
    report = {"studies": 0, "merged": [], "no_design": []}
    for s in data.get("studies") or []:
        for f in DERIVED_FIELDS:
            s.pop(f, None)
        design = al.design(s)
        if design:
            s["study_design"] = design
        else:
            report["no_design"].append(s["id"])
        s["canonical_study"] = canon.get(s["id"], s["id"])
        merged = sorted(m for m, c in canon.items() if c == s["id"] and m != s["id"])
        if merged:
            s["merged_studies"] = merged
            report["merged"].append((s["id"], merged))
        s["derived_by"] = [al.DESIGN_RULE, al.IDENTITY_RULE]
        report["studies"] += 1
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--names", type=Path, nargs="*", default=[],
                        help="other statement sets whose studies and links are seen (pass every derived file)")
    args = parser.parse_args(argv)
    from statement_io import protect_source
    protect_source(args.input, args.output)
    data = yaml.safe_load(args.input.read_text(encoding="utf-8")) or {}
    others = [yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in args.names
              if p.exists() and p.resolve() != args.output.resolve()]
    report = derive(data, others)
    text = args.input.read_text(encoding="utf-8")
    header = text.splitlines()[0] if text.startswith("# GENERATED") else \
        "# GENERATED by scripts/derive_*.py. Do not edit derived records by hand."
    args.output.write_text(header + "\n" + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100),
                           encoding="utf-8")
    if report["studies"]:
        print(f"studies: {report['studies']} under {al.DESIGN_RULE}, {al.IDENTITY_RULE}")
        for canon_id, merged in report["merged"]:
            print(f"  {canon_id} <- {', '.join(merged)}")
        for sid in report["no_design"]:
            print(f"  {sid}: no design (a fact it needs is unclear or missing)")


if __name__ == "__main__":
    main()
