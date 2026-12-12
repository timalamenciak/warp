"""Run ROBOT OWL profile checks from any shell; --require for release gates."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


def robot_command(command):
    path = shutil.which(command) or (command if Path(command).is_file() else None)
    if not path:
        return None
    path = Path(path).resolve()
    if path.suffix.lower() in {".bat", ".cmd"} and path.with_suffix(".jar").exists():
        return ["java", "-jar", str(path.with_suffix(".jar"))]
    if path.suffix.lower() == ".jar":
        return ["java", "-jar", str(path)]
    return [str(path)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--robot", default=os.environ.get("ROBOT", "robot"))
    parser.add_argument("--require", action="store_true")
    parser.add_argument("--out-dir", type=Path, default=Path("build/owl-profiles"))
    parser.add_argument("--project-dir", type=Path, default=Path("project"))
    parser.add_argument("--relations", type=Path, default=Path("src/warp/owl/warp-relations.ttl"))
    args = parser.parse_args(argv)
    cmd = robot_command(args.robot)
    if cmd is None:
        print("ROBOT unavailable: OWL profile checks NOT RUN", file=sys.stderr)
        return 1 if args.require else 0
    args.out_dir.mkdir(parents=True, exist_ok=True)
    logical = [args.project_dir / (name + ".ttl") for name in ("nodes", "axioms", "sites", "projects", "local_classes")]
    for profile, paths in (("EL", [p for p in logical if p.exists()]),
                           ("DL", [args.project_dir / "warp.owl.ttl", args.relations])):
        inputs = [x for p in paths for x in ("--input", str(p))]
        result = subprocess.run(cmd + ["merge", "--catalog", "src/warp/owl/catalog-v001.xml"] + inputs +
                                ["validate-profile", "--profile", profile, "--output", str(args.out_dir / f"profile-{profile.lower()}.txt")])
        if result.returncode:
            return result.returncode
        print(f"OWL {profile}: passed", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
