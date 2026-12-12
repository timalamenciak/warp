"""Shared safeguards for authored StatementSets and generated outputs."""
from pathlib import Path


def protect_source(source, destination):
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        header = source.read_text(encoding="utf-8").splitlines()[:1]
        if not header or not header[0].startswith("# GENERATED"):
            raise ValueError("Refusing to overwrite authored YAML; choose a different output path. "
                             "Only explicitly GENERATED files may be rewritten in place.")


def id_records(value, path=""):
    if isinstance(value, dict):
        if isinstance(value.get("id"), str):
            yield value["id"], value, path
        for key, item in value.items():
            yield from id_records(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from id_records(item, f"{path}[{index}]")


def conflicting_ids(named_sets):
    seen, errors = {}, []
    for filename, data in named_sets:
        # Container IDs identify exports, not repeated embedded records.
        for key, value in data.items():
            if not isinstance(value, (dict, list)):
                continue
            if key in {"node_definitions", "strategy_definitions"}:
                for index, record in enumerate(value):
                    identifier = record.get("node")
                    token = (key, identifier)
                    location = f"{filename}:{key}[{index}]"
                    if identifier and token in seen and seen[token][0] != record:
                        errors.append(f"{key} node '{identifier}' has conflicting definitions: {seen[token][1]} and {location}")
                    elif identifier:
                        seen[token] = (record, location)
            for identifier, record, path in id_records(value, key):
                location = f"{filename}:{path}"
                if identifier in seen and seen[identifier][0] != record:
                    errors.append(f"id '{identifier}' is used for two different objects: "
                                  f"{seen[identifier][1]} and {location}")
                else:
                    seen.setdefault(identifier, (record, location))
    return errors
