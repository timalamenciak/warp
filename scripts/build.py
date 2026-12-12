"""Portable Python build: python scripts/build.py [all|derive|gen|check|test].

Uses the same inputs and generators as Makefile, without requiring make or a
POSIX shell. Stops on the first failure. --require-robot makes OWL checks mandatory.
"""
import argparse
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def inputs():
    text = (ROOT / "Makefile").read_text(encoding="utf-8").replace("\\\n", " ")
    def variable(name):
        return shlex.split(re.search(r"^" + name + r"\s*:?=\s*(.*)$", text, re.M)[1])
    return variable("STATEMENTS"), variable("ASSESSMENTS"), variable("SCHEMES")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", choices=["all", "derive", "gen", "check", "test"], nargs="?", default="all")
    p.add_argument("--require-robot", action="store_true")
    args = p.parse_args(argv)
    os.chdir(ROOT)
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    def run(command, out=None):
        command = [str(x) for x in command]
        print("+ " + " ".join(command), flush=True)
        if out:
            with Path(out).open("w", encoding="utf-8") as f:
                subprocess.run(command, stdout=f, check=True, env=env)
        else:
            subprocess.run(command, check=True, env=env)
    def script(name, *arguments):
        run([sys.executable, "scripts/" + name + ".py", *arguments])
    statements, assessments, schemes = inputs()
    derived = [x.replace(".yaml", ".derived.yaml") for x in statements]
    all_derived = derived + ["examples/cost_statements.transferred.yaml"]
    schema = "src/warp/schema/warp.yaml"
    templates = "templates/node_templates.yaml"
    relations = "src/warp/owl/warp-relations.ttl"
    flags = ["--no-use-native-uris", "--xsd-anyuri-as-iri", "--default-permissible-value-type", "owl:NamedIndividual"]
    Path("project/reports").mkdir(parents=True, exist_ok=True)
    if args.target == "test":
        run([sys.executable, "-m", "pytest", "-q", "tests"])
        return
    if args.target == "all":
        run(["linkml-validate", "-s", "src/warp/schema/warp_templates.yaml", "-C", "NodeTemplateCollection", templates])
        script("gen_dosdp", templates, "patterns")
        for f in sorted(Path("patterns").glob("*.yaml")):
            if f.name != "prefixes.yaml":
                run([sys.executable, "-m", "dosdp", "validate", "-i", f])
        script("build_scheme", "vocab/appraisal/source", "--tool", "ceecat", "--version", "0.3", "--out", schemes[0])
        script("gen_vocab", "vocab/scales.yaml", "--out", "project/scales.ttl", "--local", "vocab/local", "--local-out", "project/local_terms.ttl", "--classes-out", "project/local_classes.ttl", "--appraisal", *schemes, "--appraisal-out", "project/appraisal_schemes.ttl")
    if args.target in {"all", "derive", "check"}:
        for source, target in zip(statements, derived):
            script("derive_strategies", source, target)
        for name in ("derive_projects", "derive_propositions", "derive_studies", "derive_appraisals"):
            for target in derived:
                extra = ["--schemes", *schemes] if name == "derive_appraisals" else []
                script(name, target, target, "--names", *derived, *extra)
        script("transfer_costs", *derived, "--select", "config/cost_transfer/selection.yaml", "--out", all_derived[-1])
    if args.target in {"all", "gen"}:
        run(["gen-json-schema", schema], "project/warp.schema.json")
        run(["gen-owl", *flags, schema], "project/warp.owl.raw.ttl")
        script("clean_owl", "project/warp.owl.raw.ttl", "project/warp.owl.ttl", "--relations", relations)
        Path("project/warp.owl.raw.ttl").unlink()
    if args.target == "all":
        script("expand_nodes", templates, *derived, "--owl", "project/nodes.ttl", "--sites", "project/sites.ttl", "--tsv-dir", "patterns/data")
        script("export_rdf", *all_derived, *assessments, *schemes, "--out", "project/statements.ttl")
        script("project_owl", *all_derived, *assessments, "--out", "project/axioms.ttl", "--report", "project/reports/projection.md", "--projects", "project/projects.ttl")
        run(["linkml-validate", "-s", schema, "-C", "StatementSet", *statements, *all_derived, *assessments, *schemes])
        script("check_refs", *statements, *all_derived, *assessments, *schemes)
        script("check_owl", *sorted(Path("project").glob("*.ttl")), relations)
        for name in ("check_tolerance", "check_cost", "check_sites"):
            script(name, *all_derived)
        script("build_scheme", "vocab/appraisal/source", "--tool", "ceecat", "--version", "0.3", "--out", schemes[0], "--check")
        script("check_appraisals", *all_derived, *assessments, "--schemes", *schemes)
    if args.target in {"all", "check"}:
        script("report_terminology", "--check")
        script("check_statements", *all_derived, *assessments)
        script("check_values", *statements, *all_derived, *assessments)
        script("render_statements", *all_derived, *assessments, "--check")
    if args.target == "all":
        script("check_profiles", *(["--require"] if args.require_robot else []))
        script("render_statements", *all_derived, *assessments, "--out", "project/reports/statements.md")
        for name in ("guidance", "tolerance", "cost_completeness", "target2", "appraisals"):
            extra = ["--schemes", *schemes] if name == "appraisals" else []
            if name in {"guidance", "cost_completeness"}:
                extra += ["--csv", "project/reports/" + name + ".csv"]
            if name == "target2":
                extra += ["--policy", "config/target2-policy.example.yaml"]
                extra += ["--jurisdiction", "CA-SK", "--year", "2026", "--degraded", "crit:degraded-area/fed-draft-1", "--degraded", "crit:degraded-area/ref-ecosystem-1", "--effective", "crit:effective-restoration/fed-draft-1"]
            script("report_" + name, *all_derived, *assessments, *extra, "--out", "project/reports/" + name + ".md")
        script("subset_schema", "config/profiles.yaml", "--out-dir", "project/profiles")
        import yaml
        for profile in yaml.safe_load(Path("config/profiles.yaml").read_text())["profiles"]:
            script("build_profile", "config/profiles.yaml", profile)
        run([sys.executable, "-m", "pytest", "-q", "tests"])


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
