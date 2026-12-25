import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

SHARED = Path(__file__).resolve().parents[2] / "shared"
fixtures = json.loads((SHARED / "fixtures/v1.json").read_text())
schema = json.loads((SHARED / "schemas/v1.json").read_text())
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)


@pytest.mark.parametrize("message", fixtures["valid"])
def test_valid(message):
    validator.validate(message)


@pytest.mark.parametrize("message", fixtures["invalid"])
def test_invalid(message):
    assert not validator.is_valid(message)
