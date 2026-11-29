from __future__ import annotations

import json
from pathlib import Path

import pytest

from icon_templates_renderer.domain.exceptions import (
    ColorSchemeKeyNotFoundError,
    InvalidOpacityValueError,
    MissingMappingError,
)
from icon_templates_renderer.domain.models import ColorScheme
from icon_templates_renderer.domain.services import PlaceholderSubstitutionService

_ERRORS = {
    "MissingMappingError": MissingMappingError,
    "ColorSchemeKeyNotFoundError": ColorSchemeKeyNotFoundError,
    "InvalidOpacityValueError": InvalidOpacityValueError,
}


def _fixtures() -> list[dict]:
    """The shared ICME substitution agreement fixture, vendored here.

    The canonical copy lives with the editor in the ags-apps unit
    (`icme/tests/fixtures/substitution.json`). The editor source moved out of
    this repo (slice 7), so the fixture is vendored under this test tree instead
    of being read from `src/gui-tools/icon-color-mapping-editor/`; the two copies
    must stay byte-identical, which is what keeps the Python renderer and the
    TypeScript editor agreeing on placeholder substitution.

    The optional `message` key pins the safe-mode error text and the optional
    `unsafe_expected` key pins the `--unsafe` output; both are asserted when
    present, so a family-typed case only agrees on its bytes and its error text
    too (icme v0.7.0, 16 cases).
    """
    path = (
        Path(__file__).resolve().parents[2]
        / "fixtures"
        / "icme-substitution.json"
    )
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


class TestSubstitutionAgreement:
    @pytest.mark.parametrize("case", _fixtures(), ids=lambda case: case["name"])
    def test_python_service_matches_shared_fixture(self, case: dict) -> None:
        service = PlaceholderSubstitutionService()
        scheme = ColorScheme.from_dict(case["scheme"])
        if case.get("unresolved"):
            with pytest.raises(_ERRORS[case["python_error"]]) as excinfo:
                service.substitute(case["svg"], scheme, False, case["mappings"])
            if "message" in case:
                assert str(excinfo.value) == case["message"]
        else:
            assert (
                service.substitute(case["svg"], scheme, False, case["mappings"])
                == case["expected"]
            )

    @pytest.mark.parametrize(
        "case", [c for c in _fixtures() if "unsafe_expected" in c], ids=lambda c: c["name"]
    )
    def test_python_unsafe_mode_matches_shared_fixture(self, case: dict) -> None:
        service = PlaceholderSubstitutionService()
        scheme = ColorScheme.from_dict(case["scheme"])
        assert (
            service.substitute(case["svg"], scheme, True, case["mappings"])
            == case["unsafe_expected"]
        )
