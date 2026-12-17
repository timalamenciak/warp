"""Policy-driven WARP output prototypes: EGM, FCM, Bayesian structure and TREK.

These are documented JSON interchange prototypes, not claims of compatibility
with an unspecified consumer. Scientific weights and probabilities are never
inferred from confidence labels. Restricted records are excluded.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys
import yaml
import warp_schema as ws
from derive_propositions import canonicalize_condition, load_groups, identity_key
from statement_io import conflicting_ids, id_records
from check_appraisals import Index

RULE = "warp-output-prototypes/1"
RESTRICTED = {"restricted", "community_restricted"}


def strings(value, skip_keys=frozenset({"id"})):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key not in skip_keys:
                yield from strings(item, skip_keys)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item, skip_keys)


def restricted_closure(sets):
    """Compute the transitive set of restricted record IDs.

    Propagation follows dependency edges: a restricted site taints projects and
    statements at that site; a restricted statement taints evidence lines,
    assessments, and transferred/justified records that depend on it. Sharing
    an EcoProposition with a restricted statement does NOT taint an unrelated
    open statement; a proposition becomes restricted only if its subject/object
    is restricted or all of its derived_from_statements are restricted.
    """
    records = {}
    kinds = {}
    for data in sets:
        for identifier, record, path in id_records(data):
            records[identifier] = record
            top = path.split(".", 1)[0].split("[", 1)[0]
            rtype = str(record.get("type") or "")
            if rtype.endswith("Proposition") or top.endswith("_propositions"):
                kinds[identifier] = "proposition"
            elif rtype.endswith("Statement") or top.endswith("_statements"):
                kinds[identifier] = "statement"
            else:
                kinds[identifier] = "other"
        for site in data.get("site_definitions") or []:
            if isinstance(site, dict) and isinstance(site.get("node"), str):
                records[site["node"]] = site
                kinds[site["node"]] = "site"
    restricted = {i for i, r in records.items() if (r.get("care") or {}).get("access_level") in RESTRICTED}
    while True:
        found = set()
        for i, r in records.items():
            if i in restricted:
                continue
            kind = kinds.get(i, "other")
            if kind == "proposition":
                # A proposition is restricted if its subject/object/project is
                # restricted, or if every statement supporting it is restricted.
                members = r.get("derived_from_statements") or []
                anchors = {r.get("subject"), r.get("object"), r.get("about_project")}
                if (anchors & restricted) or (members and all(m in restricted for m in members)):
                    found.add(i)
                    if isinstance(r.get("about_project"), str):
                        found.add(r["about_project"])
            elif kind == "statement":
                # Ignore back-pointer to shared proposition; check all dependencies.
                if set(strings(r, skip_keys=frozenset({"id", "proposition"}))) & restricted:
                    found.add(i)
            else:
                if set(strings(r)) & restricted:
                    found.add(i)
        found -= restricted
        if not found:
            return restricted
        restricted.update(found)


def check_policy(policy):
    if not isinstance(policy, dict) or not policy.get("id") or not policy.get("version"):
        raise ValueError("policy requires id and version; no implicit scientific defaults")
    if policy.get("assertion_method") not in (None, "manual", "automatic"):
        raise ValueError("assertion_method must be manual or automatic")


def export(sets, kind, policy, schema=ws.DEFAULT_SCHEMA):
    check_policy(policy)
    errors = conflicting_ids([(str(i), d) for i, d in enumerate(sets)])
    if errors:
        raise ValueError("\n".join(errors))
    groups = load_groups(schema, all_groups=True)
    statements = {s["id"]: (g["group"], s) for g in groups for d in sets
                  for s in d.get(g["statements_slot"]) or []}
    restricted = restricted_closure(sets)
    by_group = {g["group"]: g for g in groups}
    excluded = Counter()
    usable = []
    method = policy.get("assertion_method")
    ix = Index(sets, {})
    for sid, (group, s) in sorted(statements.items()):
        if sid in restricted:
            excluded["restricted"] += 1
            continue
        if (s.get("recordMetadata") or {}).get("review_flags"):
            excluded["annotation_requires_review"] += 1
            continue
        lines = [line for line in s.get("hasEvidenceLines") or []
                 if not method or line.get("assertion_method") == method]
        if method and not lines:
            excluded["no_evidence_with_requested_assertion_method"] += 1
            continue
        if any(set(line.get("evidence_item_refs") or []) & restricted for line in lines):
            excluded["restricted_evidence"] += 1
            continue
        usable.append((group, s, lines))
    out = {"format": f"warp-{kind}-prototype/1", "rule": RULE,
           "policy": {k: policy[k] for k in ("id", "version")},
           "excluded_counts": dict(excluded), "records": []}
    type_weights = policy.get("evidence_type_weights")
    if type_weights is not None:
        if not isinstance(type_weights, dict):
            raise ValueError("evidence_type_weights must be an explicit mapping")
        weighted = {}
        for _, _, lines in usable:
            for line in lines:
                evidence_type = line.get("evidence_type")
                if evidence_type not in type_weights:
                    raise ValueError(f"missing evidence-type weight: {evidence_type}")
                weight = type_weights[evidence_type]
                if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or weight < 0:
                    raise ValueError("evidence-type weights must be finite nonnegative numbers")
                weighted[line["id"]] = {"evidence_line": line["id"], "evidence_type": evidence_type, "weight": weight}
        out["weighted_evidence"] = [weighted[key] for key in sorted(weighted)]
        out["weighting_status"] = "policy_weights_only_no_automatic_synthesis"
    if kind == "egm":
        unit = policy.get("counting_unit")
        if unit not in {"statements", "studies", "study_results"}:
            raise ValueError("EGM requires counting_unit: statements, studies or study_results")
        cells = {}
        result_ids = {r["id"] for d in sets for r in d.get("study_results") or []}
        for group, s, lines in usable:
            g = by_group[group]
            key, _ = identity_key(g, s, s.get("negated", False), s.get("scope") or "unclear")
            if s.get("scope") in (None, "unclear"):
                key += "|ungrouped=" + s["id"]
            dose = canonicalize_condition(s.get("dose"), g.get("ranges", {}).get("dose", "QuantityValue"))
            dose_level = canonicalize_condition(s.get("dose_level"), g.get("ranges", {}).get("dose_level"))
            cell = cells.setdefault(key, {
                "group": group, "subject": s.get("subject"), "predicate": s.get("predicate"),
                "object": s.get("object"), "scope": s.get("scope"), "place": s.get("place"),
                "dose": dose, "dose_level": dose_level,
                "negated": s.get("negated", False), "statements": set(), "units": set(),
                "evidence_types": set(), "unresolved_provenance": [],
            })
            refs = {r for line in lines for r in line.get("evidence_item_refs") or []}
            if unit == "statements":
                counted = {s["id"]}
            elif unit == "study_results":
                counted = refs & result_ids
            else:
                counted = set().union(*(ix.studies_of_item(r) for r in refs | set(s.get("reportedIn") or [])))
            if not counted:
                cell["unresolved_provenance"].append(s["id"])
            cell["units"].update(counted)
            cell["statements"].add(s["id"])
            cell["evidence_types"].update(l["evidence_type"] for l in lines if l.get("evidence_type"))
            cell["identity_key"] = key
        for _, cell in sorted(cells.items()):
            cell["count"] = len(cell["units"])
            out["records"].append({k: sorted(v) if isinstance(v, set) else v for k, v in cell.items()})
    elif kind in {"fcm", "bayesian"}:
        allowed = policy.get("causal_predicates")
        if not isinstance(allowed, list) or not allowed:
            raise ValueError("causal_predicates must explicitly select the relationships to export")
        weights = policy.get("statement_weights")
        if kind == "fcm" and not isinstance(weights, dict):
            raise ValueError("FCM requires explicit statement_weights; confidence is not a numeric effect")
        pairs = defaultdict(list)
        for group, s, lines in usable:
            if group != "causal" or s["predicate"] not in allowed or s.get("negated"):
                continue
            if s.get("scope") in (None, "unclear"):
                excluded["scope_requires_review"] += 1
                continue
            record = {"subject": s["subject"], "object": s["object"], "statement": s["id"],
                      "proposition": s.get("proposition"), "scope": s["scope"], "place": s.get("place"),
                      "evidence_lines": [l["id"] for l in lines]}
            if kind == "fcm":
                if s["id"] not in weights:
                    raise ValueError(f"missing FCM weight for {s['id']}")
                weight = weights[s["id"]]
                if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or not -1 <= weight <= 1:
                    raise ValueError(f"FCM weight outside [-1, 1]: {s['id']}")
                record["weight"] = weight
            pairs[(s["subject"], s["object"])].append(record)
        if kind == "fcm" and any(len(v) > 1 for v in pairs.values()):
            # Multiple claims are preserved; combining weights is a scientific
            # choice and must not be hidden by an adjacency-matrix overwrite.
            out["status"] = "parallel_claims_preserved_requires_aggregation_policy"
        out["records"] = [r for key in sorted(pairs) for r in pairs[key]]
        if kind == "bayesian":
            indegree, adjacency = Counter(), defaultdict(set)
            for a, b in pairs:
                adjacency[a].add(b)
                indegree.setdefault(a, 0)
                indegree[b] += 1
            queue = sorted(n for n, degree in indegree.items() if degree == 0)
            seen = []
            while queue:
                n = queue.pop(0)
                seen.append(n)
                for target in sorted(adjacency[n]):
                    indegree[target] -= 1
                    if indegree[target] == 0:
                        queue.append(target)
            if len(seen) != len(indegree):
                raise ValueError("Bayesian structure contains a cycle; select a scientifically justified DAG")
            out["status"] = "structure_only_requires_states_and_conditional_probabilities"
            out["topological_order"] = seen
    elif kind == "trek":
        out["status"] = "reviewable_guidance_interchange_consumer_contract_pending"
        for group, s, lines in usable:
            if group == "recommendation":
                out["records"].append({k: s[k] for k in ("id", "subject", "predicate", "object", "scope", "modality", "predicate_qualifiers", "justified_by", "reportedIn", "original_text", "statementText", "contributions", "care") if k in s})
    elif kind == "tolerance":
        mode = policy.get("tolerance_aggregation")
        if mode not in {"union", "intersection", "envelope"}:
            raise ValueError("tolerance_aggregation must explicitly be union, intersection or envelope")
        buckets = defaultdict(list)
        for group, s, lines in usable:
            q = s.get("predicate_qualifiers") or {}
            r = q.get("range")
            if group != "tolerance" or not r:
                continue
            if s.get("negated") or s.get("scope") in (None, "unclear"):
                excluded["range_requires_review"] += 1
                continue
            qualifiers = {k: v for k, v in q.items() if k != "range"}
            key = json.dumps([s["subject"], s["predicate"], s["object"], s.get("scope"), s.get("place"), r.get("unit"), qualifiers, s.get("context"), s.get("temporal_extent"), s.get("ecosystem_context")], sort_keys=True)
            lo, hi = r.get("min"), r.get("max")
            for bound in (lo, hi):
                if bound is not None and (isinstance(bound, bool) or not isinstance(bound, (int, float)) or not math.isfinite(bound)):
                    raise ValueError("range bounds must be finite numbers when present")
            lo, hi = -math.inf if lo is None else lo, math.inf if hi is None else hi
            if lo > hi:
                raise ValueError("range minimum exceeds maximum")
            buckets[key].append((lo, hi, s["id"]))
        for key, ranges in sorted(buckets.items()):
            ordered = sorted(ranges)
            if mode == "intersection":
                lo, hi = max(r[0] for r in ranges), min(r[1] for r in ranges)
                intervals = [(lo, hi)] if lo <= hi else []
            elif mode == "envelope":
                intervals = [(min(r[0] for r in ranges), max(r[1] for r in ranges))]
            else:
                intervals = []
                for lo, hi, _ in ordered:
                    if intervals and lo <= intervals[-1][1]:
                        intervals[-1] = (intervals[-1][0], max(hi, intervals[-1][1]))
                    else:
                        intervals.append((lo, hi))
            out["records"].append({"key": json.loads(key), "statements": sorted(r[2] for r in ranges),
                                   "intervals": [{"min": lo if math.isfinite(lo) else None, "max": hi if math.isfinite(hi) else None} for lo, hi in intervals]})
    else:
        raise ValueError(f"unknown output: {kind}")
    out["excluded_counts"] = dict(excluded)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument("--format", choices=["egm", "fcm", "bayesian", "trek", "tolerance"], required=True)
    p.add_argument("--policy", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--schema", type=Path, default=ws.DEFAULT_SCHEMA)
    a = p.parse_args(argv)
    try:
        result = export([yaml.safe_load(f.read_text(encoding="utf-8")) or {} for f in a.files], a.format,
                        yaml.safe_load(a.policy.read_text(encoding="utf-8")), a.schema)
    except ValueError as error:
        p.error(str(error))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
