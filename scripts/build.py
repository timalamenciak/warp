"""Portable Python build: python scripts/build.py [all|derive|gen|check|test|extensions].

Default targets build and verify WARP core (causal + interaction + appraisal).
The `extensions` target builds, validates, and tests the temporarily parked
extension modules (strategies, recommendation, tolerance, cost, implementation,
criteria) using src/warp/schema/extensions/warp_full.yaml into build/extensions/.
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


def extension_inputs():
    text = (ROOT / "Makefile").read_text(encoding="utf-8").replace("\\\n", " ")
    m = re.search(r"^EXT_STATEMENTS\s*:?=\s*(.*)$", text, re.M)
    return shlex.split(m[1]) if m else []


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", choices=["all", "derive", "gen", "check", "test", "extensions"], nargs="?", default="all")
    p.add_argument("--require-robot", action="store_true")
    p.add_argument("--skip-robot", action="store_true")
    args = p.parse_args(argv)
    os.chdir(ROOT)
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}

    def run(command, out=None):
        command = [str(x) for x in command]
        print("+ " + " ".join(command), flush=True)
        if out:
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            with Path(out).open("w", encoding="utf-8") as f:
                subprocess.run(command, stdout=f, check=True, env=env)
        else:
            subprocess.run(command, check=True, env=env)

    def script(name, *arguments):
        run([sys.executable, "scripts/" + name + ".py", *arguments])

    statements, assessments, schemes = inputs()
    derived = [x.replace(".yaml", ".derived.yaml") for x in statements]
    schema = "src/warp/schema/warp.yaml"
    templates = "templates/node_templates.yaml"
    relations = "src/warp/owl/warp-relations.ttl"
    flags = ["--no-use-native-uris", "--xsd-anyuri-as-iri", "--default-permissible-value-type", "owl:NamedIndividual"]
    Path("project/reports").mkdir(parents=True, exist_ok=True)

    if args.target == "test":
        run([sys.executable, "-m", "pytest", "-q", "tests"])
        return

    if args.target == "extensions":
        ext_statements = extension_inputs()
        ext_derived = [x.replace(".yaml", ".derived.yaml") for x in ext_statements]
        transferred = "extensions/examples/cost_statements.transferred.yaml"
        all_ext_derived = derived + ext_derived + [transferred]
        ext_schema = "src/warp/schema/extensions/warp_full.yaml"
        ext_relations = "src/warp/owl/extensions/warp-relations-full.ttl"
        out_dir = Path("build/extensions")
        (out_dir / "reports").mkdir(parents=True, exist_ok=True)
        for source, target in zip(ext_statements, ext_derived):
            script("derive_strategies", source, target, "--schema", ext_schema)
        for name in ("derive_projects", "derive_propositions", "derive_studies", "derive_appraisals"):
            for target in ext_derived:
                extra = ["--schemes", *schemes] if name == "derive_appraisals" else []
                schema_arg = ["--schema", ext_schema] if name in {"derive_projects", "derive_propositions"} else []
                script(name, target, target, "--names", *derived, *ext_derived, *schema_arg, *extra)
        script("transfer_costs", *derived, *ext_derived, "--select", "config/cost_transfer/selection.yaml",
               "--out", transferred, "--schema", ext_schema)
        run(["gen-owl", *flags, ext_schema], out_dir / "warp.owl.raw.ttl")
        script("clean_owl", out_dir / "warp.owl.raw.ttl", out_dir / "warp.owl.ttl",
               "--schema", ext_schema, "--relations", ext_relations)
        (out_dir / "warp.owl.raw.ttl").unlink()
        script("expand_nodes", templates, *derived, *ext_derived,
               "--owl", out_dir / "nodes.ttl", "--sites", out_dir / "sites.ttl")
        script("export_rdf", *all_ext_derived, *assessments, *schemes,
               "--out", out_dir / "statements.ttl", "--schema", ext_schema)
        script("project_owl", *all_ext_derived, *assessments, "--out", out_dir / "axioms.ttl",
               "--report", out_dir / "reports/projection.md", "--projects", out_dir / "projects.ttl",
               "--schema", ext_schema)
        run(["linkml-validate", "-s", ext_schema, "-C", "StatementSet",
             *statements, *ext_statements, *all_ext_derived, *assessments, *schemes])
        script("check_refs", *statements, *ext_statements, *all_ext_derived, *assessments, *schemes, "--schema", ext_schema)
        ext_ttls = [out_dir / f for f in ("nodes.ttl", "axioms.ttl", "sites.ttl", "projects.ttl", "statements.ttl", "warp.owl.ttl")]
        ext_ttls += [Path("project") / f for f in ("scales.ttl", "local_terms.ttl", "local_classes.ttl", "appraisal_schemes.ttl") if (Path("project") / f).exists()]
        script("check_owl", *ext_ttls, ext_relations)
        for name in ("check_tolerance", "check_cost", "check_sites"):
            script(name, *all_ext_derived, "--schema", ext_schema)
        script("check_statements", *all_ext_derived, *assessments, "--schema", ext_schema)
        script("check_values", *statements, *ext_statements, *all_ext_derived, *assessments, "--schema", ext_schema)
        script("render_statements", *all_ext_derived, *assessments, "--check", "--schema", ext_schema)
        if not args.skip_robot:
            script("check_profiles", "--project-dir", out_dir, "--relations", ext_relations,
                   "--out-dir", out_dir / "owl-profiles", *(["--require"] if args.require_robot else []))
        run([sys.executable, "-m", "pytest", "-q", "extensions/tests"])
        return

    if args.target == "all":
        run(["linkml-validate", "-s", "src/warp/schema/warp_templates.yaml", "-C", "NodeTemplateCollection", templates])
        script("gen_dosdp", templates, "patterns")
        for f in sorted(Path("patterns").glob("*.yaml")):
            if f.name != "prefixes.yaml":
                run([sys.executable, "-m", "dosdp", "validate", "-i", f])
        script("build_scheme", "vocab/appraisal/source", "--tool", "ceecat", "--version", "0.3", "--out", schemes[0])
        script("gen_vocab", "vocab/scales.yaml", "--out", "project/scales.ttl", "--local", "vocab/local",
               "--local-out", "project/local_terms.ttl", "--classes-out", "project/local_classes.ttl",
               "--appraisal", *schemes, "--appraisal-out", "project/appraisal_schemes.ttl")
    if args.target in {"all", "derive", "check"}:
        for source, target in zip(statements, derived):
            script("derive_propositions", source, target, "--names", *statements)
        for name in ("derive_studies", "derive_appraisals"):
            for target in derived:
                extra = ["--schemes", *schemes] if name == "derive_appraisals" else []
                script(name, target, target, "--names", *derived, *extra)
    if args.target in {"all", "gen"}:
        run(["gen-json-schema", schema], "project/warp.schema.json")
        run(["gen-owl", *flags, schema], "project/warp.owl.raw.ttl")
        script("clean_owl", "project/warp.owl.raw.ttl", "project/warp.owl.ttl", "--relations", relations)
        Path("project/warp.owl.raw.ttl").unlink()
    if args.target == "all":
        script("expand_nodes", templates, *derived, "--owl", "project/nodes.ttl", "--tsv-dir", "patterns/data")
        script("export_rdf", *derived, *assessments, *schemes, "--out", "project/statements.ttl")
        script("project_owl", *derived, *assessments, "--out", "project/axioms.ttl", "--report", "project/reports/projection.md")
        run(["linkml-validate", "-s", schema, "-C", "StatementSet", *statements, *derived, *assessments, *schemes])
        script("check_refs", *statements, *derived, *assessments, *schemes)
        script("check_owl", *sorted(Path("project").glob("*.ttl")), relations)
        script("build_scheme", "vocab/appraisal/source", "--tool", "ceecat", "--version", "0.3", "--out", schemes[0], "--check")
        script("check_appraisals", *derived, *assessments, "--schemes", *schemes)
    if args.target in {"all", "check"}:
        script("report_terminology", "--check")
        script("check_statements", *derived, *assessments)
        script("check_values", *statements, *derived, *assessments)
        script("render_statements", *derived, *assessments, "--check")
    if args.target == "all":
        if not args.skip_robot:
            script("check_profiles", *(["--require"] if args.require_robot else []))
        script("render_statements", *derived, *assessments, "--out", "project/reports/statements.md")
        script("report_appraisals", *derived, *assessments, "--schemes", *schemes, "--out", "project/reports/appraisals.md")
        script("subset_schema", "config/profiles.yaml", "--out-dir", "project/profiles")
        import yaml
        for profile in yaml.safe_load(Path("config/profiles.yaml").read_text(encoding="utf-8"))["profiles"]:
            script("build_profile", "config/profiles.yaml", profile)
        run([sys.executable, "-m", "pytest", "-q", "tests"])


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
