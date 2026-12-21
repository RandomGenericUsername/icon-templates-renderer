from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from icon_templates_renderer.adapters.schemas.icons_config_schema import (
    IconGroupSchema,
    VariantSchema,
)
from icon_templates_renderer.adapters.yaml_icon_config_loader import YamlIconConfigLoader
from icon_templates_renderer.domain.exceptions import InvalidManifestFieldError, InvalidYamlError
from icon_templates_renderer.domain.models import ResolvedRoots


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "icons.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _roots() -> ResolvedRoots:
    return ResolvedRoots(
        template_root=Path("/t"),
        color_scheme=Path("/c.yaml"),
        output_root=Path("/o"),
    )


class TestStyleSchema:
    def test_variant_parses_style(self) -> None:
        v = VariantSchema(
            name="wifi-bold", template="b.svg", output="b.svg", style="bold"
        )
        assert v.style == "bold"
        assert VariantSchema(name="v", template="v.svg", output="v.svg").style is None

    def test_group_parses_styles_and_style_mappings_numeric_values(self) -> None:
        g = IconGroupSchema(
            styles=["default", "bold"],
            style_mappings={"bold": {"OPACITY_DIM": 0.5, "COLOR_ACCENT": "primary"}},
            variants=[],
        )
        assert g.styles == ["default", "bold"]
        assert g.style_mappings == {
            "bold": {"OPACITY_DIM": "0.5", "COLOR_ACCENT": "primary"}
        }

    def test_non_mapping_style_mappings_fails_schema(self) -> None:
        with pytest.raises(ValidationError):
            IconGroupSchema(styles=["default"], style_mappings="bad", variants=[])


class TestStyleLoader:
    def _styled_yaml(self, extra: str = "", variant_style: str = "style: bold") -> str:
        return (
            "network:\n"
            "  styles:\n"
            "    - default\n"
            "    - bold\n"
            "  color_mappings:\n"
            "    COLOR_ACCENT: color12\n"
            f"{extra}"
            "  variants:\n"
            "    - name: wifi-bold\n"
            f"      {variant_style}\n"
            "      template: wifi-bold.svg\n"
            "      output: wifi-bold.svg\n"
        )

    def test_valid_style_mappings_and_variant_style_parsed(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path,
            self._styled_yaml(
                "  style_mappings:\n"
                "    bold:\n"
                "      COLOR_ACCENT: primary\n"
                "      OPACITY_DIM: 0.5\n"
            ),
        )
        group = YamlIconConfigLoader().load(path, _roots()).groups[0]
        assert group.styles == ("default", "bold")
        assert group.style_mappings == {
            "bold": {"COLOR_ACCENT": "primary", "OPACITY_DIM": "0.5"}
        }
        assert group.variants[0].style == "bold"

    def test_absent_style_keys_load_as_no_layer(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path,
            "battery:\n"
            "  color_mappings:\n"
            "    COLOR_ACCENT: color12\n"
            "  variants:\n"
            "    - name: battery-0\n"
            "      template: battery-0.svg\n"
            "      output: battery-0.svg\n",
        )
        group = YamlIconConfigLoader().load(path, _roots()).groups[0]
        assert group.styles == ()
        assert dict(group.style_mappings) == {}
        assert group.variants[0].style is None

    @pytest.mark.parametrize("ink", ["COLOR_FOREGROUND", "COLOR_JOIN"])
    def test_reserved_ink_rejected(self, tmp_path: Path, ink: str) -> None:
        path = _write(
            tmp_path,
            self._styled_yaml(f"  style_mappings:\n    bold:\n      {ink}: on_surface\n"),
        )
        with pytest.raises(InvalidManifestFieldError, match="reserved surface-ink"):
            YamlIconConfigLoader().load(path, _roots())

    def test_unknown_style_key_rejected(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path,
            self._styled_yaml(
                "  style_mappings:\n    nope:\n      COLOR_ACCENT: primary\n"
            ),
        )
        with pytest.raises(InvalidManifestFieldError, match="not declared"):
            YamlIconConfigLoader().load(path, _roots())

    def test_style_mappings_without_styles_axis_rejected(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path,
            "battery:\n"
            "  style_mappings:\n"
            "    default:\n"
            "      COLOR_ACCENT: primary\n"
            "  variants:\n"
            "    - name: battery-0\n"
            "      template: battery-0.svg\n"
            "      output: battery-0.svg\n",
        )
        with pytest.raises(InvalidManifestFieldError, match="no `styles` axis"):
            YamlIconConfigLoader().load(path, _roots())

    def test_unknown_variant_style_rejected(self, tmp_path: Path) -> None:
        path = _write(tmp_path, self._styled_yaml(variant_style="style: nope"))
        with pytest.raises(InvalidManifestFieldError, match="not declared"):
            YamlIconConfigLoader().load(path, _roots())

    def test_variant_style_without_styles_axis_rejected(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path,
            "battery:\n"
            "  variants:\n"
            "    - name: battery-0\n"
            "      style: default\n"
            "      template: battery-0.svg\n"
            "      output: battery-0.svg\n",
        )
        with pytest.raises(InvalidManifestFieldError, match="no `styles` axis"):
            YamlIconConfigLoader().load(path, _roots())

    @pytest.mark.parametrize(
        ("token", "value"),
        [
            ("NOT_A_TOKEN", "primary"),
            ("OPACITY_DIM", "primary"),
            ("OPACITY_DIM", "1.5"),
            ("COLOR_ACCENT", "0.5"),
            ("COLOR_ACCENT", "not a role"),
        ],
    )
    def test_invalid_token_value_forms_rejected(
        self, tmp_path: Path, token: str, value: str
    ) -> None:
        path = _write(
            tmp_path,
            self._styled_yaml(
                f"  style_mappings:\n    bold:\n      {token}: \"{value}\"\n"
            ),
        )
        with pytest.raises(InvalidManifestFieldError):
            YamlIconConfigLoader().load(path, _roots())

    def test_non_mapping_style_entry_wrapped_as_invalid_yaml(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path,
            self._styled_yaml("  style_mappings:\n    bold: primary\n"),
        )
        with pytest.raises(InvalidYamlError, match="violates the icons config schema"):
            YamlIconConfigLoader().load(path, _roots())
