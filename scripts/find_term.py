"""Search local ontology subsets and optionally OLS; absence is not proof of absence."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from rdflib import Graph
from rdflib.namespace import RDFS, OWL


def search_online(query, ontology=None):
    params = {"q": query, "rows": 20, "queryFields": "label,synonym", "type": "class"}
    if ontology:
        params["ontology"] = ontology
    url = "https://www.ebi.ac.uk/ols4/api/search?" + urlencode(params)
    with urlopen(url, timeout=30) as response:
        docs = json.load(response)["response"]["docs"]
    return [{"id": d.get("obo_id") or d["iri"], "iri": d["iri"], "label": d.get("label"),
             "definition": d.get("description") or [], "obsolete": d.get("is_obsolete", False),
             "source": url} for d in docs]


def search_local(query, paths):
    results, errors = [], []
    for path in paths:
        try:
            g = Graph().parse(path)
            for subject, label in g.subject_objects(RDFS.label):
                if query.casefold() in str(label).casefold():
                    results.append({"iri": str(subject), "label": str(label),
                                    "obsolete": str(g.value(subject, OWL.deprecated)).lower() == "true",
                                    "source": str(path)})
        except Exception as error:
            errors.append({"file": str(path), "error": str(error)})
    return results, errors


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query")
    p.add_argument("--local", type=Path, nargs="*", default=[])
    p.add_argument("--online", action="store_true")
    p.add_argument("--ontology")
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    rows, errors = search_local(a.query, a.local)
    if a.online:
        rows.extend(search_online(a.query, a.ontology))
    text = json.dumps({"query": a.query, "local_sources_are_subsets": True,
                       "results": rows, "errors": errors}, indent=2) + "\n"
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text, encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
