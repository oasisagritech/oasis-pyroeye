"""The kiln hazards stay in the README and the field protocol (missing until the audit of 28 December 2026).

DOCS_ROOT points the check at another copy, to see that it fails on an old one.
"""
import os
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("DOCS_ROOT") or Path(__file__).resolve().parents[1])


@pytest.mark.parametrize("name", ["README.md", "protocols/field_protocol.md"])
def test_kiln_hazards_are_stated(name):
    text = (ROOT / name).read_text(encoding="utf-8").casefold()
    assert [said for said in ("safety first", "carbon monoxide", "outdoors only") if said not in text] == []
