"""Documentation consistency checks: links, counts, no leaked local paths or stale TODOs."""

import re
from pathlib import Path

import yaml

from conftest import ROOT, SCHEMA

HTML_DIR = ROOT / "docs" / "html"
HTML_FILES = sorted(HTML_DIR.glob("*.html"))


def test_html_internal_links_resolve():
    href_re = re.compile(r'href="([^"#][^"]*)"')
    for page in HTML_FILES:
        text = page.read_text(encoding="utf-8")
        for href in href_re.findall(text):
            if href.startswith(("http://", "https://", "mailto:")):
                continue
            target = (page.parent / href.split("#", 1)[0]).resolve()
            assert target.exists(), f"{page.name}: broken link {href!r} -> {target}"


def test_schema_map_is_linked_from_all_html_guides():
    for page in HTML_FILES:
        text = page.read_text(encoding="utf-8")
        assert "schema-map.html" in text, f"{page.name} does not link to schema-map.html"


def test_no_leaked_local_paths_or_internal_sprint_text():
    checked = [
        ROOT / "README.md",
        ROOT / "docs" / "terminology.md",
        ROOT / "docs" / "execution-guide.md",
        ROOT / "docs" / "appraisal.md",
    ] + HTML_FILES
    forbidden = (
        "C:\\ODK\\",
        "under this task without the user's required certainty",
        "Decisions implemented during the December 2026 TODO execution",
        "Indigenous knowledge: TODO.",
    )
    for path in checked:
        text = path.read_text(encoding="utf-8")
        for needle in forbidden:
            assert needle not in text, f"{path.relative_to(ROOT)} still contains {needle!r}"


def test_readme_profile_class_counts_match_generated_profiles():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    core = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
    n_core = len(core["classes"])
    causal = yaml.safe_load((ROOT / "project" / "profiles" / "warp_causal.yaml").read_text(encoding="utf-8"))
    assert f"({len(causal['classes'])} of {n_core} classes)" in readme


def test_no_ecoweaver_data_submission_instructions():
    assert not (ROOT / ".github" / "ISSUE_TEMPLATE" / "evidence-suggestion.yml").exists()
    checked = [ROOT / "README.md"] + HTML_FILES
    forbidden = (
        "evidence-suggestion.yml",
        "Proposed intake workflow",
        "would like it in EcoWeaver",
        "you'd like it in EcoWeaver",
        "want it in EcoWeaver",
        "can't enter EcoWeaver",
        "EcoWeaver's schema",
        "EcoWeaver's own statement",
    )
    for path in checked:
        text = path.read_text(encoding="utf-8")
        for needle in forbidden:
            assert needle not in text, f"{path.relative_to(ROOT)} still contains {needle!r}"


def test_decisions_separate_core_from_proposed_extensions():
    decisions = (ROOT / "docs" / "decisions.md").read_text(encoding="utf-8")
    core_pos = decisions.find("## Core WARP")
    ext_pos = decisions.find("## Proposed / parked predicate extensions")
    assert 0 <= core_pos < ext_pos
    for code in ("| D5 |", "| D10 |", "| D14 |", "| D15 |", "| D17 |", "| D18 |", "| D19 |"):
        pos = decisions.find(code)
        assert core_pos < pos < ext_pos, f"{code} should be in Core WARP section"
    for code in ("| D1 |", "| D2 |", "| D3 |", "| D4 |", "| D6 |", "| D7 |", "| D20 |", "| D21 |", "| D22 |"):
        pos = decisions.find(code)
        assert pos > ext_pos, f"{code} should be in Proposed / parked extensions section"


def test_nodes_html_covers_all_dosdp_templates():
    nodes_html = (HTML_DIR / "nodes.html").read_text(encoding="utf-8")
    templates = yaml.safe_load((ROOT / "templates" / "node_templates.yaml").read_text(encoding="utf-8"))["templates"]
    for t in templates:
        if t.get("kind", "class_expression") == "class_expression":
            assert f'id="t-{t["id"]}"' in nodes_html, f"nodes.html missing DOSDP template {t['id']}"
