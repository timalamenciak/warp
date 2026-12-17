#!/usr/bin/env python3
"""Check WARP statement sets for what the schema cannot express.

linkml-validate checks shapes and enums. SEPIO leaves some constraints to
"additional tooling"; this is that tooling. Pass every file that refers to
another together, so cross-file references resolve (e.g. an assessment and
the derived statement set it cites).

Errors (exit status 1):
  - Assertion Mode: annotated statements leave direction, strength, score
    and subjectClassification empty. Only SynthesisAssessment fills them.
  - Negation: on causal statements, negated is true exactly when
    causal_language is no_relationship (CAMO convention).
  - Specialized fields: a generic SEPIO field is empty when WARP's named
    specialization is used (EvidenceLine.subtype vs evidence_type,
    Contribution.activityType vs role).
  - Contribution roles are where they belong: author on a statement,
    evidence_assessor on an evidence line, annotator in recordMetadata.
  - CARE: statements authored by an Indigenous knowledge holder or community
    member carry care metadata.
  - References resolve to an id in the files given: proposition,
    targetProposition, evidence_item_refs, contributor, knowledge_holders,
    reportedIn, and statement / proposition subject and object.
  - An id means one thing: objects repeated under the same id (e.g. a
    dataset inlined under two study results) must be identical.

Warnings:
  - An annotated statement or assessment with no author contribution.
  - An annotated statement with no annotator in recordMetadata.

Usage:
    python scripts/check_statements.py FILE.yaml [FILE.yaml ...] [--schema PATH]
"""

import argparse
import sys
from pathlib import Path

import yaml
from statement_io import conflicting_ids

sys.path.insert(0, str(Path(__file__).resolve().parent))
from derive_propositions import DEFAULT_SCHEMA, load_groups  # noqa: E402

ASSESSMENT_ONLY = ("direction", "strength", "score", "subjectClassification")
CARE_REQUIRED_KINDS = {"indigenous_knowledge_holder", "community_member"}
ASSOCIATIONAL_PREDICATES = frozenset({"associated_with", "correlated_with", "precedes"})
CAUSAL_ONLY_LANGUAGES = frozenset({"direct_causal", "uncertain_causal"})
NON_NULL_QUALITATIVE_STRENGTHS = frozenset({"strong", "moderate", "weak"})
ROLE_PLACES = {
    "author": "statement",
    "evidence_assessor": "evidence_line",
    "annotator": "record",
}


def walk_ids(node, out):
    """Collect (id, object) for every object with an `id` in a nested structure."""
    if isinstance(node, dict):
        if isinstance(node.get("id"), str):
            out.append((node["id"], node))
        for v in node.values():
            walk_ids(v, out)
    elif isinstance(node, list):
        for v in node:
            walk_ids(v, out)


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


class Checker:
    def __init__(self, known_ids, agents, values=frozenset(), node_ids=frozenset()):
        self.known = known_ids
        self.agents = agents
        self.node_ids = node_ids
        # Enum values a subject or object may be instead of a record id (a
        # cost statement's object is a cost category or a node).
        self.values = values
        self.verdict_slots = {}
        self.referenced_nodes = set()
        self.errors = []
        self.warnings = []

    def error(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")

    def refs(self, where, field, values):
        for v in as_list(values):
            if v not in self.known:
                self.error(where, f"{field} '{v}' does not resolve to any id")

    def node_refs(self, where, field, values):
        for v in as_list(values):
            if v in self.node_ids:
                self.referenced_nodes.add(v)
            else:
                self.error(where, f"{field} '{v}' must resolve to a CausalNode id in the statement set")

    def contributions(self, where, contribs, place):
        roles = []
        for c in as_list(contribs):
            cid = c.get("id", "?")
            role = c.get("role")
            roles.append(role)
            if c.get("activityType"):
                self.error(cid, "activityType is set; use role (its WARP specialization) only")
            expected = ROLE_PLACES.get(role)
            if expected and expected != place:
                self.error(cid, f"role '{role}' belongs on a {expected.replace('_', ' ')}, "
                                f"not a {place.replace('_', ' ')} ({where})")
            self.refs(cid, "contributor", c.get("contributor"))
        return roles

    def evidence_lines(self, where, lines):
        for line in as_list(lines):
            lid = line.get("id", where)
            if line.get("subtype") and line.get("evidence_type"):
                self.error(lid, "subtype is set; use evidence_type (its WARP specialization) only")
            self.refs(lid, "targetProposition", line.get("targetProposition"))
            self.refs(lid, "evidence_item_refs", line.get("evidence_item_refs"))
            self.contributions(lid, line.get("contributions"), "evidence_line")

    def statement(self, s, annotated):
        sid = s.get("id", "?")
        if annotated:
            for f in ASSESSMENT_ONLY:
                if f in self.verdict_slots.get(s.get("type"), ()):
                    continue   # criteria statements: direction is the verdict (required)
                if s.get(f) not in (None, ""):
                    self.error(sid, f"{f} is set, but annotated statements are in SEPIO "
                                    "Assertion Mode (use a SynthesisAssessment)")
        if "causal_language" in s:
            negated = bool(s.get("negated", False))
            if (s["causal_language"] == "no_relationship") != negated:
                self.error(sid, f"negated is {str(negated).lower()} but causal_language is "
                                f"'{s['causal_language']}' (negated iff no_relationship)")
            pred = s.get("predicate")
            if pred in ASSOCIATIONAL_PREDICATES and s["causal_language"] in CAUSAL_ONLY_LANGUAGES:
                self.error(sid, f"predicate '{pred}' is associational and cannot carry "
                                f"causal_language '{s['causal_language']}'")
            if pred == "causes" and s["causal_language"] == "associational":
                self.error(sid, "predicate 'causes' cannot carry causal_language 'associational'")

        pq = s.get("predicate_qualifiers")
        if isinstance(pq, dict):
            med = pq.get("mediation") or {}
            mod = pq.get("moderation") or {}
            eff = pq.get("effect_strength") or {}
            cdir = pq.get("causal_direction") or {}

            if isinstance(med, dict):
                med_ids = as_list(med.get("mediator_node_ids"))
                self.node_refs(sid, "mediation.mediator_node_ids", med_ids)
                if med_ids and pq.get("proximate_distal") == "proximate":
                    self.error(sid, "mediation.mediator_node_ids is populated but proximate_distal "
                                    "is 'proximate' (use 'distal' or 'both_specified')")

            if isinstance(mod, dict):
                mod_ids = as_list(mod.get("moderator_node_ids"))
                self.node_refs(sid, "moderation.moderator_node_ids", mod_ids)
                if mod.get("status") in ("explicitly_asserted", "implicitly_assumed") and not mod_ids:
                    self.warn(sid, "moderation is asserted/assumed without moderator_node_ids "
                                   "(for treatment levels use dose/dose_level; for time/age use temporal_extent)")

            if isinstance(eff, dict):
                eff_status = eff.get("status")
                has_eff_val = (
                    bool(eff.get("quantitative_value"))
                    or eff.get("quantitative_numeric") is not None
                    or eff.get("p_value") is not None
                    or bool(eff.get("significance"))
                    or eff.get("dose_response") is True
                    or eff.get("qualitative_descriptor") not in (None, "", "not_specified")
                )
                if eff_status == "not_addressed" and has_eff_val:
                    self.error(sid, "effect_strength.status is 'not_addressed' but strength values "
                                    "or dose_response are populated")
                elif eff_status == "explicitly_asserted" and not has_eff_val:
                    self.warn(sid, "effect_strength.status is 'explicitly_asserted' with no "
                                   "quantitative value, p_value, significance, dose_response, or descriptor")
                if s.get("causal_language") == "no_relationship":
                    qdesc = eff.get("qualitative_descriptor")
                    if qdesc in NON_NULL_QUALITATIVE_STRENGTHS:
                        self.error(sid, f"no_relationship statement cannot carry "
                                        f"effect_strength.qualitative_descriptor '{qdesc}'")

            if s.get("causal_language") == "no_relationship":
                csole = pq.get("contributing_sole")
                if csole in ("sole_cause", "contributing_cause"):
                    self.error(sid, f"no_relationship statement cannot carry contributing_sole '{csole}'")

            if s.get("causal_language") == "associational" and isinstance(cdir, dict):
                if cdir.get("evidence_for_direction") == "experimental":
                    self.warn(sid, "causal_language is 'associational' but "
                                   "causal_direction.evidence_for_direction is 'experimental'")

        for comp in as_list(s.get("comparator")):
            if isinstance(comp, dict) and comp.get("comparator_node_id"):
                self.node_refs(sid, "comparator.comparator_node_id", comp.get("comparator_node_id"))

        roles = self.contributions(sid, s.get("contributions"), "statement")
        if "author" not in roles:
            self.warn(sid, "no contribution with role author (who made the statement?)")
        record_roles = self.contributions(
            sid, (s.get("recordMetadata") or {}).get("contributions"), "record")
        if annotated and "annotator" not in record_roles:
            self.warn(sid, "no annotator in recordMetadata.contributions")

        authors = [c.get("contributor") for c in as_list(s.get("contributions"))
                   if c.get("role") == "author"]
        kinds = {(self.agents.get(a) or {}).get("agent_kind") for a in authors}
        if kinds & CARE_REQUIRED_KINDS and not s.get("care"):
            self.error(sid, "authored by an Indigenous knowledge holder or community member "
                            "but has no care metadata")
        self.refs(sid, "knowledge_holders", (s.get("care") or {}).get("knowledge_holders"))

        self.refs(sid, "proposition", s.get("proposition"))
        self.refs(sid, "reportedIn", s.get("reportedIn"))
        for f in ("subject", "object"):
            val = s.get(f)
            if val not in self.values:
                self.refs(sid, f, val)
                if val in self.node_ids:
                    self.referenced_nodes.add(val)
        self.evidence_lines(sid, s.get("hasEvidenceLines"))


def verdict_slots(schema, groups):
    """{statement class: Assertion-Mode slots its schema REQUIRES}. A
    criteria statement's direction is its verdict, so it is required there
    and allowed, unlike in other annotated statements."""
    from linkml_runtime.utils.schemaview import SchemaView
    sv = SchemaView(str(schema))
    return {g["statement_class"]: {f for f in ASSESSMENT_ONLY if sv.induced_slot(f, g["statement_class"]).required}
            for g in groups}


def object_enum_values(schema, groups):
    """Values of enums that a group's subject or object may take, directly
    (CriteriaStatement.object: a CriteriaConceptEnum value) or through an
    any_of range (CostStatement.object: CostCategoryEnum or a node)."""
    from linkml_runtime.utils.schemaview import SchemaView
    sv = SchemaView(str(schema))
    values = set()
    for g in groups:
        for f in ("subject", "object"):
            slot = sv.induced_slot(f, g["statement_class"])
            for rng in [slot.range] + [alt.range for alt in slot.any_of or []]:
                if rng in sv.all_enums():
                    values |= set(sv.get_enum(rng).permissible_values)
    return frozenset(values)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args(argv)

    groups = load_groups(args.schema, all_groups=True)
    sets = [(f, yaml.safe_load(f.read_text(encoding="utf-8")) or {}) for f in args.files]

    known, agents, node_ids, dupes = set(), {}, set(), conflicting_ids(sets)
    for f, data in sets:
        found, seen = [], {}
        walk_ids(data, found)
        for i, obj in found:
            if i in seen and seen[i] != obj:
                dupes.append(f"{f}: id '{i}' is used for two different objects")
            seen.setdefault(i, obj)
        known.update(seen)
        for a in data.get("agents") or []:
            agents[a["id"]] = a
        for n in data.get("nodes") or []:
            if isinstance(n, dict) and isinstance(n.get("id"), str):
                node_ids.add(n["id"])

    checker = Checker(known, agents, object_enum_values(args.schema, groups), node_ids=node_ids)
    checker.verdict_slots = verdict_slots(args.schema, groups)
    checker.errors += dupes
    for _, data in sets:
        # Enforce no non-neutral state_or_change_qualifier on nodes used in any
        # registered statement group, except RecommendationStatement.object
        # (which may name a desired target state/change, e.g. decrease_in_*).
        checked_nodes = set()
        for g in groups:
            for s in data.get(g["statements_slot"]) or []:
                for field in ("subject", "object"):
                    if g["group"] == "recommendation" and field == "object":
                        continue
                    if field in s and isinstance(s[field], str):
                        checked_nodes.add(s[field])
        for node in data.get("nodes") or []:
            if node["id"] in checked_nodes and node.get("state_or_change_qualifier") not in (None, "unspecified"):
                checker.error(node["id"], "state_or_change_qualifier is not allowed on WARP variable nodes; "
                              "resolve the source meaning and encode direction in the predicate")
        for g in groups:
            for s in data.get(g["statements_slot"]) or []:
                checker.statement(s, annotated=True)
            for p in data.get(g["propositions_slot"]) or []:
                for f in ("subject", "object"):
                    val = p.get(f)
                    if val not in checker.values:
                        checker.refs(p.get("id", "?"), f, val)
                        if val in checker.node_ids:
                            checker.referenced_nodes.add(val)
        for sr in data.get("study_results") or []:
            if isinstance(sr, dict) and sr.get("focus") in checker.node_ids:
                checker.referenced_nodes.add(sr["focus"])
        for a in data.get("assessments") or []:
            checker.statement(a, annotated=False)

    for nid in sorted(node_ids - checker.referenced_nodes):
        checker.warn(nid, "isolated node: not referenced by any statement, proposition, or study result")

    for w in checker.warnings:
        print("warning:", w, file=sys.stderr)
    for e in checker.errors:
        print("error:", e, file=sys.stderr)
    print(f"{len(checker.errors)} error(s), {len(checker.warnings)} warning(s) "
          f"in {len(sets)} file(s)")
    return 1 if checker.errors else 0


if __name__ == "__main__":
    sys.exit(main())
