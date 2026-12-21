from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from icon_templates_renderer.adapters.ruamel_mapping_writer import RuamelMappingWriter
from icon_templates_renderer.domain.exceptions import (
    InvalidManifestFieldError,
    InvalidYamlError,
    MappingEntryNotFoundError,
)
from icon_templates_renderer.ports.mapping_writer import MappingWriterPort

HEADER = "# manifest — comments are load-bearing\n"


def _manifest(styles: bool = True) -> str:
    styles_block = (
        "  styles:\n"
        "    - default\n"
        "    - bold\n"
        if styles
        else ""
    )
    return (
        HEADER
        + "network:\n"
        + styles_block
        + "  # group pins\n"
        + "  color_mappings:\n"
        + '    COLOR_ACCENT: "color12"\n'
        + "  variants:\n"
        + "    - name: wifi-bold\n"
        + "      style: bold\n"
        + "      template: wifi-bold.svg\n"
        + "      output: wifi-bold.svg\n"
        + "      color_mappings:\n"
        + "        COLOR_ACCENT: color3\n"
    )


@pytest.fixture
def manifest_path(tmp_path: Path) -> Path:
    path = tmp_path / "icons.yaml"
    path.write_text(_manifest(), encoding="utf-8")
    return path


class TestStyleMappingWriter:
    def test_writer_satisfies_extended_port(self) -> None:
        assert isinstance(RuamelMappingWriter(), MappingWriterPort)

    def test_set_style_creates_block_without_touching_group_or_variant(
        self, manifest_path: Path
    ) -> None:
        new_text = RuamelMappingWriter().set_mapping(
            manifest_path, "network", None, "COLOR_ACCENT", "color10", style="bold"
        )
        assert new_text.startswith(HEADER)
        assert "# group pins" in new_text
        data = yaml.safe_load(new_text)
        assert data["network"]["style_mappings"] == {"bold": {"COLOR_ACCENT": "color10"}}
        assert data["network"]["color_mappings"] == {"COLOR_ACCENT": "color12"}
        bold = next(v for v in data["network"]["variants"] if v["name"] == "wifi-bold")
        assert bold["color_mappings"] == {"COLOR_ACCENT": "color3"}
        assert new_text.index("  color_mappings:") < new_text.index("  style_mappings:")
        assert new_text.index("  style_mappings:") < new_text.index("  variants:")

    def test_set_style_adds_style_keeping_existing_styles(self, tmp_path: Path) -> None:
        path = tmp_path / "icons.yaml"
        path.write_text(
            _manifest().replace(
                "  variants:\n",
                "  style_mappings:\n"
                "    default:\n"
                "      OPACITY_DIM: '0.5'\n"
                "  variants:\n",
            ),
            encoding="utf-8",
        )
        new_text = RuamelMappingWriter().set_mapping(
            path, "network", None, "COLOR_ACCENT", "color10", style="bold"
        )
        data = yaml.safe_load(new_text)["network"]
        assert data["style_mappings"] == {
            "default": {"OPACITY_DIM": "0.5"},
            "bold": {"COLOR_ACCENT": "color10"},
        }

    def test_set_style_rejects_undeclared_style(self, manifest_path: Path) -> None:
        before = manifest_path.read_bytes()
        with pytest.raises(InvalidManifestFieldError, match="not declared"):
            RuamelMappingWriter().set_mapping(
                manifest_path, "network", None, "COLOR_ACCENT", "color10", style="nope"
            )
        assert manifest_path.read_bytes() == before

    def test_set_style_rejects_group_without_styles(self, tmp_path: Path) -> None:
        path = tmp_path / "icons.yaml"
        path.write_text(_manifest(styles=False), encoding="utf-8")
        before = path.read_bytes()
        with pytest.raises(InvalidManifestFieldError, match="no `styles` axis"):
            RuamelMappingWriter().set_mapping(
                path, "network", None, "COLOR_ACCENT", "color10", style="default"
            )
        assert path.read_bytes() == before

    @pytest.mark.parametrize("placeholder", ["COLOR_FOREGROUND", "COLOR_JOIN"])
    def test_set_style_rejects_reserved_ink(
        self, manifest_path: Path, placeholder: str
    ) -> None:
        before = manifest_path.read_bytes()
        with pytest.raises(InvalidManifestFieldError, match="reserved surface-ink"):
            RuamelMappingWriter().set_mapping(
                manifest_path,
                "network",
                None,
                placeholder,
                "foreground",
                style="bold",
            )
        assert manifest_path.read_bytes() == before

    def test_style_and_variant_mutually_exclusive(self, manifest_path: Path) -> None:
        before = manifest_path.read_bytes()
        with pytest.raises(InvalidManifestFieldError, match="cannot be combined"):
            RuamelMappingWriter().set_mapping(
                manifest_path,
                "network",
                "wifi-bold",
                "COLOR_ACCENT",
                "color10",
                style="bold",
            )
        assert manifest_path.read_bytes() == before

    def test_invalid_style_mappings_container_rejected(self, tmp_path: Path) -> None:
        path = tmp_path / "icons.yaml"
        path.write_text(
            _manifest().replace("  variants:\n", "  style_mappings: junk\n  variants:\n"),
            encoding="utf-8",
        )
        before = path.read_bytes()
        with pytest.raises(InvalidYamlError, match="style_mappings"):
            RuamelMappingWriter().set_mapping(
                path, "network", None, "COLOR_ACCENT", "color10", style="bold"
            )
        assert path.read_bytes() == before

    def test_unset_style_keeps_other_entries_and_drops_empty_style(
        self, manifest_path: Path
    ) -> None:
        writer = RuamelMappingWriter()
        first = writer.set_mapping(
            manifest_path, "network", None, "COLOR_ACCENT", "color10", style="bold"
        )
        manifest_path.write_text(first, encoding="utf-8")
        second = writer.set_mapping(
            manifest_path, "network", None, "OPACITY_DIM", "0.5", style="bold"
        )
        manifest_path.write_text(second, encoding="utf-8")
        third = writer.unset_mapping(
            manifest_path, "network", None, "COLOR_ACCENT", style="bold"
        )
        assert yaml.safe_load(third)["network"]["style_mappings"] == {
            "bold": {"OPACITY_DIM": "0.5"}
        }
        manifest_path.write_text(third, encoding="utf-8")
        last = writer.unset_mapping(
            manifest_path, "network", None, "OPACITY_DIM", style="bold"
        )
        data = yaml.safe_load(last)["network"]
        assert "style_mappings" not in data
        assert "# group pins" in last

    def test_unset_style_unknown_style_or_placeholder_rejected(
        self, manifest_path: Path
    ) -> None:
        writer = RuamelMappingWriter()
        text = writer.set_mapping(
            manifest_path, "network", None, "COLOR_ACCENT", "color10", style="bold"
        )
        manifest_path.write_text(text, encoding="utf-8")
        before = manifest_path.read_bytes()
        with pytest.raises(MappingEntryNotFoundError, match="style 'bold'"):
            writer.unset_mapping(manifest_path, "network", None, "COLOR_MISSING", style="bold")
        assert manifest_path.read_bytes() == before
        with pytest.raises(InvalidManifestFieldError, match="not declared"):
            writer.unset_mapping(manifest_path, "network", None, "COLOR_ACCENT", style="nope")
        assert manifest_path.read_bytes() == before

    def test_set_then_unset_style_round_trips_semantically(self, manifest_path: Path) -> None:
        original = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        writer = RuamelMappingWriter()
        set_text = writer.set_mapping(
            manifest_path, "network", None, "COLOR_ACCENT", "color10", style="bold"
        )
        manifest_path.write_text(set_text, encoding="utf-8")
        unset_text = writer.unset_mapping(
            manifest_path, "network", None, "COLOR_ACCENT", style="bold"
        )
        assert yaml.safe_load(unset_text) == original
