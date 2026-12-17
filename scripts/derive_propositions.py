#!/usr/bin/env python3
"""Derive propositions from annotated statements (WARP).

Annotators record statements; this script groups statements that put forward
the same possible fact into a shared proposition, writes the propositions into
the StatementSet, fills each statement's `proposition` slot, and sets the
`targetProposition` of the statement's own evidence lines to match.

It works for every predicate group registered in the schema. A group is any
EcoStatement subclass carrying these annotations (see docs/predicate-groups.md):

    warp_group               short name, part of the identity key
    warp_statements_slot     StatementSet list holding the group's statements
    warp_propositions_slot   StatementSet list holding the group's propositions
    warp_proposition_class   the group's proposition class

and optionally:

    warp_identity_extras     space-separated, ordered slot paths added to the
                             key, e.g. "predicate_qualifiers.guidance" or
                             "place". Dotted paths reach into inlined objects.
                             Missing values write `null` into the key.
    warp_identity_conditions space-separated, ordered optional slot paths added
                             to the key only when present (never writing `null`
                             when absent), e.g. "dose dose_level" on
                             CausalStatement. Values are canonicalized before
                             hashing and stored in canonical form on the
                             proposition.
    warp_identity_rule       the rule name recorded on the group's propositions,
                             overriding the shared RULE_VERSION (e.g.
                             warp-criteria-identity/1)
    warp_derived_by          the script that derives this group's propositions,
                             if not this one (e.g. derive_projects.py); this
                             script then leaves the group alone

Proposition text is rendered from the `rosetta_template` annotation on each
value of the group's predicate enum. Templates may also use an identity extra
by the last segment of its path ({guidance}), and present identity conditions
(such as dose and dose_level) are appended in canonical wording. Subjects and
objects read by their node's name, looked up in this set's `nodes` and then in
the sets given with --names (other derived files: a cost statement names a
canonical strategy whose node is in another file). A value that is not a CURIE
(an enum value such as degraded_area, a cost category) reads with spaces for
underscores. Text is not part of identity: changing it moves no ID.

Identity rule warp-prop-identity/6
----------------------------------
Two statements share a proposition when these match exactly:

    group, subject node, predicate, object node, negated, scope,
    then the group's identity extras, in declaration order,
    then any present identity conditions, in declaration order

A group with no extras and no present conditions has just the six shared fields
in its key. Proposition IDs hash the key alone (the rule version is recorded,
not hashed), so a new rule version that leaves a group's key unchanged leaves
its IDs unchanged (decision D4).

Extras are written into the key as `path=<canonical JSON>`. Structured values
are canonicalized (objects with sorted keys; lists sorted unless the slot is
`list_elements_ordered`), so the same content always hashes the same. A
missing extra is the JSON null, so the statement still groups with others
whose value is also missing, and is counted in the report as "grouped with
missing key fields". The null lives only inside the key string: it is never
written to a slot and never exported (decision D14).

Conditions (`warp_identity_conditions`) enter the key as `path=<canonical JSON>`
only when present; missing conditions are omitted so statements without them
keep the six-field key unchanged. QuantityValue conditions (such as `dose`)
are canonicalized before hashing and before storing on the proposition:
`verbatim` is dropped, numbers become floats (with equal min/max collapsed to
`numeric_value`, and 0 preserved as a real value), text is NFKC-normalized
with collapsed whitespace, open bounds stay open, and `unit`, `unit_text` and
`counted_entity` are preserved without unit conversion or range merging.

Everything else (hedging, predicate qualifiers not in the key, comparator,
context, temporal_extent, evidence) stays on the statement and is aggregated
later, not used for identity. Statements whose scope is missing or "unclear"
are not grouped and are reported, because scope is part of what a proposition
says.

A non-negated key says "affirmed", not "asserted", so it cannot be confused
with the proposition status `asserted`.

Changing this rule regroups statements. Bump RULE_VERSION whenever you do.

Open questions (propositions written by people with status open_question) are
kept with their ids and flagged raised_as_question. If a statement matches one,
it becomes asserted; if those statements later go away, it reverts to
open_question. Re-running on the script's own output gives the same result.

Usage:
    python scripts/derive_propositions.py IN.yaml OUT.yaml [--names SET.yaml ...] [--schema PATH]
"""

import argparse
from text_labels import in_sentence
import copy
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

import yaml
from linkml_runtime.utils.schemaview import SchemaView

RULE_VERSION = "warp-prop-identity/6"
UNGROUPABLE_SCOPES = {None, "", "unclear"}
THIS_SCRIPT = "derive_propositions.py"

DEFAULT_SCHEMA = Path(__file__).resolve().parent.parent / "warp.yaml"

SCOPE_PREFIX = {
    "assertional": "In a particular case, ",
    "contingent": "Sometimes, ",
    "prototypical": "Typically, ",
    "universal": "Always, ",
}


def annotation(element, key):
    anns = element.annotations
    if not anns:
        return None
    try:
        ann = anns[key]
    except (KeyError, TypeError, AttributeError):
        ann = getattr(anns, key, None)
    if ann is None:
        return None
    return ann.get("value") if isinstance(ann, dict) else getattr(ann, "value", ann)


def resolve_path(sv, cls, path):
    """The induced slot at the end of a dotted path, starting from a class."""
    slot = None
    for seg in path.split("."):
        slot = sv.induced_slot(seg, cls)
        cls = slot.range
    return slot


def load_groups(schema_path, all_groups=False):
    """Find registered predicate groups and their rendering templates.

    By default, groups derived by another script (warp_derived_by) are left
    out; pass all_groups=True to list every registered group."""
    sv = SchemaView(str(schema_path))
    groups = []
    for cname in sv.all_classes():
        cls = sv.get_class(cname)
        group = annotation(cls, "warp_group")
        if not group:
            continue
        predicate_enum = sv.induced_slot("predicate", cname).range
        enum = sv.get_enum(predicate_enum)
        if enum is None:
            raise SystemExit(f"{cname}: predicate range {predicate_enum} is not an enum")
        templates = {}
        for value, pv in enum.permissible_values.items():
            template = annotation(pv, "rosetta_template")
            if template:
                templates[value] = template
        extras = (annotation(cls, "warp_identity_extras") or "").split()
        conditions = (annotation(cls, "warp_identity_conditions") or "").split()
        ordered = {}
        ranges = {}
        for kind_label, paths in (("extra", extras), ("condition", conditions)):
            for path in paths:
                try:
                    slot = resolve_path(sv, cname, path)
                except Exception as err:   # noqa: BLE001 - report which path is wrong
                    raise SystemExit(f"{cname}: identity {kind_label} {path!r} is not a slot path ({err})")
                ordered[path] = bool(slot.list_elements_ordered)
                ranges[path] = slot.range
        derived_by = annotation(cls, "warp_derived_by") or THIS_SCRIPT
        if derived_by != THIS_SCRIPT and not all_groups:
            continue
        groups.append({
            "group": group,
            "statement_class": cname,
            "statements_slot": annotation(cls, "warp_statements_slot"),
            "propositions_slot": annotation(cls, "warp_propositions_slot"),
            "proposition_class": annotation(cls, "warp_proposition_class"),
            "templates": templates,
            "extras": extras,
            "conditions": conditions,
            "ordered": ordered,
            "ranges": ranges,
            "rule": annotation(cls, "warp_identity_rule") or RULE_VERSION,
            "derived_by": derived_by,
        })
    return sorted(groups, key=lambda g: g["group"])


# --- identity keys --------------------------------------------------------------

def get_path(record, path):
    """Value at a dotted path through nested dicts, or None."""
    node = record
    for seg in path.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(seg)
    return node


def set_path(record, path, value):
    node = record
    segs = path.split(".")
    for seg in segs[:-1]:
        node = node.setdefault(seg, {})
    node[segs[-1]] = copy.deepcopy(value)


def _to_float(value):
    f = float(value)
    return 0.0 if f == 0 else f


def _norm_text(value):
    if not isinstance(value, str):
        return value
    return " ".join(unicodedata.normalize("NFKC", value).split())


def _norm_counted_entity(entity):
    if not isinstance(entity, dict):
        return _norm_text(entity) if isinstance(entity, str) else entity
    out = {}
    for k, v in entity.items():
        if v is None:
            continue
        if isinstance(v, str):
            v = _norm_text(v)
            if v == "":
                continue
        elif isinstance(v, dict):
            v = _norm_counted_entity(v)
            if not v:
                continue
        out[k] = v
    return out or None


def canonicalize_quantity(value):
    """Canonical form of a CAMO QuantityValue for hashing and proposition storage.

    Drops `verbatim`, converts numeric fields to float (preserving 0 as a real
    value and collapsing equal min/max to `numeric_value`), applies NFKC and
    whitespace collapsing to text, keeps open bounds open, and preserves
    `unit`, `unit_text` and `counted_entity` without converting units or
    merging overlapping ranges.
    """
    if not isinstance(value, dict):
        return value
    out = {}
    num = value.get("numeric_value")
    lo = value.get("minimum_value")
    hi = value.get("maximum_value")

    if num is not None:
        num = _to_float(num)
    if lo is not None:
        lo = _to_float(lo)
    if hi is not None:
        hi = _to_float(hi)

    if lo is not None and hi is not None and lo == hi:
        if num is None:
            num = lo
        lo = None
        hi = None

    if num is not None:
        out["numeric_value"] = num
    if lo is not None:
        out["minimum_value"] = lo
    if hi is not None:
        out["maximum_value"] = hi

    unit = value.get("unit")
    if isinstance(unit, str):
        unit = _norm_text(unit)
        if unit:
            out["unit"] = unit

    unit_text = value.get("unit_text")
    if isinstance(unit_text, str):
        unit_text = _norm_text(unit_text)
        if unit_text:
            out["unit_text"] = unit_text

    counted = value.get("counted_entity")
    if counted is not None:
        norm_ce = _norm_counted_entity(counted)
        if norm_ce not in (None, "", {}):
            out["counted_entity"] = norm_ce

    for k, v in value.items():
        if k in ("numeric_value", "minimum_value", "maximum_value",
                 "unit", "unit_text", "counted_entity", "verbatim"):
            continue
        if v is None:
            continue
        if isinstance(v, str):
            v = _norm_text(v)
            if not v:
                continue
        out[k] = v

    return out or None


def canonicalize_condition(value, slot_range=None):
    """Canonical form of an optional identity condition, or None if absent."""
    if value in (None, "", [], {}):
        return None
    if slot_range == "QuantityValue" and isinstance(value, dict):
        return canonicalize_quantity(value)
    if isinstance(value, str):
        text = _norm_text(value)
        return text or None
    return value


def _normalize(value, ordered):
    if isinstance(value, dict):
        return {k: _normalize(v, False) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        items = [_normalize(v, False) for v in value]
        if ordered:
            return items
        return sorted(items, key=lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False))
    return value


def canonical(value, ordered=False):
    """Deterministic JSON for a key field: sorted object keys, and sorted
    lists unless their order carries meaning. Empty values count as missing."""
    if value in (None, "", [], {}):
        return "null"
    return json.dumps(_normalize(value, ordered), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def identity_key(g, record, negated, scope):
    """(key string, [extras that were missing]) for a statement or proposition."""
    parts = [g["group"], record["subject"], record["predicate"], record["object"],
             "negated" if negated else "affirmed", scope]
    missing = []
    for path in g.get("extras", []):
        value = get_path(record, path)
        text = canonical(value, g.get("ordered", {}).get(path, False))
        if text == "null":
            missing.append(path)
        parts.append(f"{path}={text}")
    ranges = g.get("ranges", {})
    for path in g.get("conditions", []):
        value = canonicalize_condition(get_path(record, path), ranges.get(path))
        text = canonical(value, g.get("ordered", {}).get(path, False))
        if text != "null":
            parts.append(f"{path}={text}")
    return "|".join(parts), missing


def proposition_id(key):
    return "warp:prop/" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


# --- rendering ----------------------------------------------------------------

def names_from(*statement_sets):
    """{node id: name} from the `nodes` of each set; the first set to name an
    id wins."""
    names = {}
    for s in statement_sets:
        for n in (s or {}).get("nodes") or []:
            if isinstance(n, dict) and n.get("id") and n.get("name"):
                names.setdefault(n["id"], n["name"])
    return names


def word(value, names):
    """How a subject or object reads in text: its node's name; a value that is
    not a CURIE (an enum value, a cost category) with spaces for underscores;
    otherwise as written."""
    if value in names:
        return names[value]
    if isinstance(value, str) and ":" not in value:
        return value.replace("_", " ")
    return value


class _Blank(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _fmt_num(value):
    f = _to_float(value)
    return str(int(f)) if f.is_integer() else str(f)


def _format_counted_entity(ce):
    if not isinstance(ce, dict):
        return str(ce)
    parts = []
    if ce.get("entity_term"):
        parts.append(str(ce["entity_term"]))
    stage = ce.get("life_stage_term") or (
        ce["life_stage"].replace("_", " ") if ce.get("life_stage") else None
    )
    if stage:
        parts.append(f"({stage})")
    return " ".join(parts)


def format_quantity(q):
    """Plain-language rendering of a canonical QuantityValue."""
    num = q.get("numeric_value")
    lo = q.get("minimum_value")
    hi = q.get("maximum_value")
    if lo is not None and hi is not None:
        span = f"{_fmt_num(lo)} to {_fmt_num(hi)}"
    elif lo is not None:
        span = f"at least {_fmt_num(lo)}"
    elif hi is not None:
        span = f"at most {_fmt_num(hi)}"
    else:
        span = None
    if num is not None and span is not None:
        amount = f"{_fmt_num(num)} ({span})"
    elif num is not None:
        amount = _fmt_num(num)
    elif span is not None:
        amount = span
    else:
        amount = ""
    parts = [p for p in (amount, q.get("unit"), q.get("unit_text")) if p]
    text = " ".join(parts)
    if q.get("counted_entity"):
        ce = _format_counted_entity(q["counted_entity"])
        if ce:
            text = f"{text} of {ce}" if text else ce
    return text


def format_conditions(conditions, ranges=None):
    """Render present identity conditions as a trailing clause for propositionText."""
    if not conditions:
        return ""
    ranges = ranges or {}
    dose_text = None
    level_text = None
    others = []
    for path, value in conditions.items():
        if value in (None, "", [], {}):
            continue
        rng = ranges.get(path)
        tail = path.split(".")[-1]
        if (rng == "QuantityValue" or (rng is None and tail == "dose")) and isinstance(value, dict):
            dose_text = format_quantity(value)
        elif (rng == "DoseLevelEnum" or (rng is None and tail == "dose_level")) and isinstance(value, str):
            level_text = "unspecified" if value == "not_specified" else value.replace("_", " ")
        else:
            label = tail.replace("_", " ")
            rendered = value.replace("_", " ") if isinstance(value, str) else canonical(value)
            others.append(f"with {label} {rendered}")
    clauses = []
    if dose_text and level_text:
        clauses.append(f"at a dose of {dose_text} ({level_text} driver level)")
    elif dose_text:
        clauses.append(f"at a dose of {dose_text}")
    elif level_text:
        clauses.append(f"at {level_text} driver level")
    clauses.extend(others)
    return " ".join(clauses)


def render(templates, node_names, subject, predicate, obj, negated, scope,
           extras=None, conditions=None, ranges=None):
    template = templates.get(predicate, "{subject} " + predicate.replace("_", " ") + " {object}")
    fields = _Blank(subject=in_sentence(word(subject, node_names)), object=in_sentence(word(obj, node_names)))
    for path, value in (extras or {}).items():
        if isinstance(value, str):
            fields[path.split(".")[-1]] = value.replace("_", " ")
    text = template.format_map(fields)
    cond_text = format_conditions(conditions, ranges)
    if cond_text:
        text = f"{text} {cond_text}"
    if negated:
        text = "it is not the case that " + text
    prefix = SCOPE_PREFIX.get(scope, "")
    text = prefix + in_sentence(text) if prefix else text[0].upper() + text[1:]
    return text + "."


def set_evidence_targets(statement, proposition_id):
    """A statement's own evidence lines argue for the proposition it puts forward."""
    for line in statement.get("hasEvidenceLines") or []:
        if proposition_id is None:
            line.pop("targetProposition", None)
        else:
            line["targetProposition"] = proposition_id


# --- derivation -----------------------------------------------------------------

def derive_group(statement_set, g, node_names):
    """Derive one group's propositions in place. Returns (propositions,
    ungrouped statement ids, statement ids grouped with missing key fields)."""
    rule = g.get("rule", RULE_VERSION)
    # Keep propositions people raised as questions (stable ids, never deleted).
    # Purely derived propositions are rebuilt from scratch, so the identity
    # rule is the only source of truth for them; their hash ids are stable
    # because the key is.
    by_key = {}
    for p in statement_set.get(g["propositions_slot"]) or []:
        if p.get("status") == "open_question":
            p["raised_as_question"] = True
        if not p.get("raised_as_question"):
            if not p.get("identity_rule_version") and not p.get("derived_from_statements"):
                print(f"warning: handwritten proposition {p.get('id', '?')} is not an open question; "
                      "derivation rebuilds asserted propositions from statements and will discard it", file=sys.stderr)
            continue
        key, _ = identity_key(g, p, p.get("negated", False), p["scope"])
        for path in g.get("conditions", []):
            cval = canonicalize_condition(get_path(p, path), g.get("ranges", {}).get(path))
            if cval not in (None, "", [], {}):
                set_path(p, path, cval)
        p["identity_key"] = key
        p["identity_rule_version"] = rule
        p["derived_from_statements"] = []
        p["status"] = "open_question"   # becomes asserted below if any statement matches
        by_key[key] = p

    skipped, incomplete = [], []
    for statement in statement_set.get(g["statements_slot"]) or []:
        scope = statement.get("scope")
        if scope in UNGROUPABLE_SCOPES:
            statement.pop("proposition", None)
            set_evidence_targets(statement, None)
            skipped.append(statement["id"])
            continue
        negated = bool(statement.get("negated", False))
        key, missing = identity_key(g, statement, negated, scope)
        if missing:
            incomplete.append(statement["id"])
        extras = {path: get_path(statement, path) for path in g.get("extras", [])}
        conditions = {}
        for path in g.get("conditions", []):
            cval = canonicalize_condition(get_path(statement, path), g.get("ranges", {}).get(path))
            if cval not in (None, "", [], {}):
                conditions[path] = cval
        rendered = render(g["templates"], node_names, statement["subject"], statement["predicate"],
                          statement["object"], negated, scope, extras, conditions, g.get("ranges"))
        prop = by_key.get(key)
        if prop is None:
            prop = {
                "id": proposition_id(key),
                "type": g["proposition_class"],
                "subject": statement["subject"],
                "predicate": statement["predicate"],
                "object": statement["object"],
                "negated": negated,
                "scope": scope,
            }
            for path, value in extras.items():
                if value not in (None, "", [], {}):
                    set_path(prop, path, value)
            for path, value in conditions.items():
                set_path(prop, path, value)
            prop["propositionText"] = rendered
            prop["derived_from_statements"] = []
            by_key[key] = prop
        if prop.get("raised_as_question") and "description" not in prop:
            # Keep the question as asked; replace the text with the rendered fact.
            prop["description"] = "Raised as an open question: " + prop.get("propositionText", "")
            prop["propositionText"] = rendered
        prop["status"] = "asserted"
        prop["identity_key"] = key
        prop["identity_rule_version"] = rule
        prop.setdefault("derived_from_statements", [])
        if statement["id"] not in prop["derived_from_statements"]:
            prop["derived_from_statements"].append(statement["id"])
        statement["proposition"] = prop["id"]
        set_evidence_targets(statement, prop["id"])

    props = sorted(by_key.values(), key=lambda p: p["id"])
    if props:
        statement_set[g["propositions_slot"]] = props
    else:
        statement_set.pop(g["propositions_slot"], None)
    return props, skipped, incomplete


def derive_all(statement_set, schema_path=DEFAULT_SCHEMA, names=None):
    """Derive every group's propositions in place; return a report per group.
    `names` ({node id: name}) names nodes defined in other sets; the set's
    own nodes win."""
    own_names = names_from(statement_set)
    node_names = {**(names or {}), **own_names}
    report = []
    for g in load_groups(schema_path):
        props, skipped, incomplete = derive_group(statement_set, g, node_names)
        report.append({"group": g["group"], "rule": g["rule"], "propositions": props,
                       "skipped": skipped, "incomplete": incomplete})
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA,
                        help="WARP schema (for the group registry)")
    parser.add_argument("--names", type=Path, nargs="*", default=[],
                        help="other statement sets whose nodes name subjects and objects "
                             "defined outside this one (pass every derived file)")
    args = parser.parse_args(argv)
    from statement_io import protect_source
    protect_source(args.input, args.output)

    statement_set = yaml.safe_load(args.input.read_text(encoding="utf-8"))
    others = [yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in args.names if p.exists()]
    report = derive_all(statement_set, args.schema, names_from(*others))

    args.output.write_text(
        "# GENERATED by scripts/derive_strategies.py, derive_propositions.py and derive_projects.py ("
        + RULE_VERSION + "). Do not edit derived records by hand.\n"
        + yaml.safe_dump(statement_set, sort_keys=False, allow_unicode=True, width=100),
        encoding="utf-8",
    )

    skipped = []
    for r in report:
        print(f"{r['group']}: {len(r['propositions'])} proposition(s) under {r['rule']}")
        for p in r["propositions"]:
            print(f"  {p['id']}  [{p['status']}]  {p.get('propositionText', p['identity_key'])}"
                  f"  <- {', '.join(p.get('derived_from_statements') or []) or 'no statements yet'}")
        if r["incomplete"]:
            print(f"  grouped with missing key fields: {len(r['incomplete'])} "
                  f"({', '.join(r['incomplete'])})")
        skipped += r["skipped"]
    if skipped:
        print(f"Not grouped (scope missing or unclear): {', '.join(skipped)}", file=sys.stderr)


if __name__ == "__main__":
    main()
