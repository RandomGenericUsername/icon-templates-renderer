from __future__ import annotations

import pytest

from icon_templates_renderer.domain.enums import TokenFamily
from icon_templates_renderer.domain.tokens import (
    is_hex_literal,
    parse_opacity_literal,
    token_family,
)


class TestTokenFamily:
    @pytest.mark.parametrize(
        ("name", "family"),
        [
            ("COLOR_ACCENT", TokenFamily.COLOR),
            ("COLOR_FOREGROUND", TokenFamily.COLOR),
            ("COLOR_A1", TokenFamily.COLOR),
            ("OPACITY_BAR_1", TokenFamily.OPACITY),
            ("OPACITY_", TokenFamily.OTHER),
            ("COLOR_", TokenFamily.OTHER),
            ("COLOR_accent", TokenFamily.OTHER),
            ("FG", TokenFamily.OTHER),
            ("opacity_bar", TokenFamily.OTHER),
            ("", TokenFamily.OTHER),
        ],
    )
    def test_classifies_by_grammar(self, name: str, family: TokenFamily) -> None:
        assert token_family(name) is family


class TestParseOpacityLiteral:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("0", 0.0),
            ("1", 1.0),
            ("0.5", 0.5),
            (".5", 0.5),
            ("1.0", 1.0),
            ("1.", 1.0),
            ("+0.25", 0.25),
            ("5e-1", 0.5),
            ("1e0", 1.0),
        ],
    )
    def test_accepts_numeric_literals_in_range(self, value: str, expected: float) -> None:
        assert parse_opacity_literal(value) == expected

    @pytest.mark.parametrize(
        "value",
        ["-0.1", "1.5", "2", "nan", "inf", "-inf", "half", "", " ", "0x1", "1_0", "--1"],
    )
    def test_rejects_non_literals_and_out_of_range(self, value: str) -> None:
        assert parse_opacity_literal(value) is None

    @pytest.mark.parametrize("value", [0.5, 1, True, None, ["0.5"]])
    def test_rejects_non_string_scalars(self, value: object) -> None:
        assert parse_opacity_literal(value) is None


class TestIsHexLiteral:
    @pytest.mark.parametrize("value", ["#000000", "#abcdef", "#ABCDEF"])
    def test_accepts_rrggbb(self, value: str) -> None:
        assert is_hex_literal(value) is True

    @pytest.mark.parametrize("value", ["#fff", "#abcdef0", "abcdef", "#gggggg", "", "0.5"])
    def test_rejects_everything_else(self, value: str) -> None:
        assert is_hex_literal(value) is False
