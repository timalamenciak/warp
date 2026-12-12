"""Explain candidate study links for human review; never create same_study links."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import yaml
from statement_io import conflicting_ids
from warp_time import period_overlaps


def doi(value):
    value = value.strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if value.startswith(prefix):
            value = value[len(prefix):]
    return value


def candidates(sets):
    conflicts = conflicting_ids([(str(i), data) for i, data in enumerate(sets)])
    if conflicts:
        raise ValueError("\n".join(conflicts))
    studies = {s["id"]: s for data in sets for s in data.get("studies") or []}
    decided = {frozenset((link["study"], link["other_study"])) for data in sets
               for link in data.get("study_links") or []}
    result = []
    for a, b in combinations(sorted(studies.values(), key=lambda s: s["id"]), 2):
        if frozenset((a["id"], b["id"])) in decided:
            continue
        strong, weak = [], []
        shared = {doi(v) for v in a.get("dataset_dois") or []} & {doi(v) for v in b.get("dataset_dois") or []}
        if shared:
            strong.append({"signal": "shared_dataset_doi", "values": sorted(shared)})
        if a["id"] in (b.get("data_reuse_of") or []) or b["id"] in (a.get("data_reuse_of") or []):
            strong.append({"signal": "source_stated_data_reuse"})
        if a.get("place") and a.get("place") == b.get("place"):
            pa, pb = a.get("study_period"), b.get("study_period")
            if pa and pb and pa.get("start") and pb.get("start") and period_overlaps(pa, pb):
                strong.append({"signal": "same_place_overlapping_period", "place": a["place"]})
            else:
                weak.append({"signal": "same_place_without_known_overlap", "place": a["place"]})
        docs = set(a.get("reportedIn") or []) & set(b.get("reportedIn") or [])
        if docs:
            weak.append({"signal": "shared_document", "values": sorted(docs)})
        if strong or weak:
            result.append({"subject": a["id"], "object": b["id"], "priority": "strong" if strong else "weak",
                           "signals": strong + weak, "action": "human_review_required"})
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    result = candidates([yaml.safe_load(f.read_text(encoding="utf-8")) or {} for f in a.files])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"rule": "warp-study-candidates/1", "candidates": result}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
