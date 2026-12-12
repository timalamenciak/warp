"""Shared fixtures for the parked WARP extension test suite.

Runs against the full composed schema (src/warp/schema/extensions/warp_full.yaml)
and parked extension examples under extensions/examples/.
"""

import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
SCHEMA = ROOT / "src" / "warp" / "schema" / "extensions" / "warp_full.yaml"
RELATIONS = ROOT / "src" / "warp" / "owl" / "extensions" / "warp-relations-full.ttl"
EXAMPLES = ROOT / "extensions" / "examples"
EXT_BUILD = ROOT / "build" / "extensions"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load_yaml(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


@pytest.fixture(scope="session")
def schemaview():
    from linkml_runtime.utils.schemaview import SchemaView
    return SchemaView(str(SCHEMA))


@pytest.fixture(scope="session")
def validator(schemaview):
    from linkml.validator import Validator
    from linkml.validator.plugins import JsonschemaValidationPlugin
    return Validator(schemaview.schema, validation_plugins=[JsonschemaValidationPlugin(closed=True)])
