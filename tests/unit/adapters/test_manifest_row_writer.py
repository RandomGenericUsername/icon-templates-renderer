from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from icon_templates_renderer.adapters.ruamel_mapping_writer import RuamelMappingWriter
from icon_templates_renderer.domain.exceptions import (
    DuplicateManifestEntryError,
    IconNotFoundError,
    InvalidManifestFieldError,
    InvalidYamlError,
    MappedVariantDeleteError,
    VariantNotFoundError,
)

HEADER = "# icons manifest — comments matter\n"


def _manifest() -> str:
    return HEADER + (
        "battery:\n"
        "  surface: wallpaper\n"
        "  # one drawing, two surfaces\n"
        "  serves:\n"
        "    - wallpaper\n"
        "    - dark-glass\n"
        "  color_mappings:\n"
        "    COLOR_FOREGROUND: on_backdrop\n"
        "  variants:\n"
        "    - name: battery-0\n"
        "      template: status-bar/battery/battery-0/default/icon.svg\n"
        "      output: battery-0.svg\n"
        "    - name: battery-100\n"
        "      template: status-bar/battery/battery-100/default/icon.svg\n"
        "      output: battery-100.svg\n"
        "  bar_mappings:\n"
        "    widget: battery\n"
        "    states:\n"
        "      discharging-0: battery-0\n"
        "      discharging-100: battery-100\n"
        "network:\n"
        "  surface: wallpaper\n"
        "  # style axis\n"
        "  styles:\n"
        "    - default\n"
        "    - bold\n"
        "  variants:\n"
        "    - name: wifi-full-default\n"
        "      state: wifi-full\n"
        "      style: default\n"
        "      template: status-bar/network/wifi-full/default/icon.svg\n"
        "      output: wifi-full-default.svg\n"
        "    - name: wifi-full-bold\n"
        "      state: wifi-full\n"
        "      style: bold\n"
        "      template: status-bar/network/wifi-full/bold/icon.svg\n"
        "      output: wifi-full-bold.svg\n"
        "ui:\n"
        "  surface: dark-glass\n"
        "  variants:\n"
        "    - name: check\n"
        "      template: ui/check/icon.svg\n"
        "      output: check.svg\n"
    )


@pytest.fixture
def manifest_path(tmp_path: Path) -> Path:
    path = tmp_path / "icons.yaml"
    path.write_text(_manifest(), encoding="utf-8")
    return path


def _load(text: str) -> dict:
    return yaml.safe_load(text)


class TestAddGroup:
    def test_group_row_with_surfaces_and_mappings(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_group(
            manifest_path,
            "clock",
            "dark-glass",
            ["dark-glass", "solid"],
            {"COLOR_FOREGROUND": "on_surface", "OPACITY_STEP": "0.5"},
        )
        assert new_text.startswith(HEADER)
        assert "# one drawing, two surfaces" in new_text
        group = _load(new_text)["clock"]
        assert group == {
            "surface": "dark-glass",
            "serves": ["dark-glass", "solid"],
            "color_mappings": {"COLOR_FOREGROUND": "on_surface", "OPACITY_STEP": "0.5"},
            "variants": [],
        }
        assert manifest_path.read_text(encoding="utf-8") == _manifest()

    def test_serves_defaults_to_surface(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_group(manifest_path, "clock", "wallpaper")
        assert _load(new_text)["clock"]["serves"] == ["wallpaper"]

    def test_duplicate_group_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(DuplicateManifestEntryError, match="Group 'battery'"):
            RuamelMappingWriter().add_group(manifest_path, "battery", "wallpaper")

    @pytest.mark.parametrize("surface", ["glass", "", "WALLPAPER"])
    def test_invalid_surface_rejected(self, manifest_path: Path, surface: str) -> None:
        with pytest.raises(InvalidManifestFieldError, match="surface"):
            RuamelMappingWriter().add_group(manifest_path, "clock", surface)

    def test_serves_must_contain_surface(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="must contain"):
            RuamelMappingWriter().add_group(manifest_path, "clock", "wallpaper", ["dark-glass"])

    def test_serves_must_be_unique(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="twice"):
            RuamelMappingWriter().add_group(
                manifest_path, "clock", "wallpaper", ["wallpaper", "wallpaper"]
            )

    @pytest.mark.parametrize(
        ("mapping", "message"),
        [
            ({"OPACITY_STEP": "1.5"}, r"\[0, 1\]"),
            ({"OPACITY_STEP": "full"}, r"\[0, 1\]"),
            ({"COLOR_ACCENT": "0.5"}, "snake_case role"),
            ({"COLOR_ACCENT": "color12"}, "colorN"),
            ({"COLOR_ACCENT": "accent-muted"}, "snake_case role"),
            ({"accent": "primary"}, "token name"),
        ],
    )
    def test_invalid_token_values_rejected(
        self, manifest_path: Path, mapping: dict[str, str], message: str
    ) -> None:
        with pytest.raises(InvalidManifestFieldError, match=message):
            RuamelMappingWriter().add_group(manifest_path, "clock", "dark-glass", None, mapping)

    def test_declared_role_required_with_vocabulary(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="declared in the vocabulary"):
            RuamelMappingWriter().add_group(
                manifest_path,
                "clock",
                "dark-glass",
                None,
                {"COLOR_FOREGROUND": "on_surfce"},
                roles={"on_surface", "on_backdrop"},
            )

    def test_declared_role_and_hex_literal_accepted_with_vocabulary(
        self, manifest_path: Path
    ) -> None:
        new_text = RuamelMappingWriter().add_group(
            manifest_path,
            "clock",
            "dark-glass",
            None,
            {"COLOR_FOREGROUND": "on_surface", "COLOR_BRAND": "#aAbBcC"},
            roles={"on_surface"},
        )
        assert _load(new_text)["clock"]["color_mappings"] == {
            "COLOR_FOREGROUND": "on_surface",
            "COLOR_BRAND": "#aAbBcC",
        }


class TestAddStyle:
    def test_unstyled_group_gains_default_and_new_style(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_style(manifest_path, "ui", "bold")
        data = _load(new_text)
        assert data["ui"]["styles"] == ["default", "bold"]
        assert [row["style"] for row in data["ui"]["variants"]] == ["default"]
        ui_block = new_text.split("ui:\n", 1)[1]
        assert ui_block.index("  styles:") < ui_block.index("  variants:")
        assert "# one drawing, two surfaces" in new_text

    def test_unstyled_group_with_mismatched_state_table_refused(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="bar_mappings.states"):
            RuamelMappingWriter().add_style(manifest_path, "battery", "bold")
        assert manifest_path.read_text(encoding="utf-8") == _manifest()

    def test_styled_group_appends_style(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_style(manifest_path, "network", "rounded")
        assert _load(new_text)["network"]["styles"] == ["default", "bold", "rounded"]
        assert "# style axis" in new_text

    def test_duplicate_style_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(DuplicateManifestEntryError, match="Style 'bold'"):
            RuamelMappingWriter().add_style(manifest_path, "network", "bold")

    @pytest.mark.parametrize("style", ["Bold", "1bold", "bo ld", ""])
    def test_invalid_style_rejected(self, manifest_path: Path, style: str) -> None:
        with pytest.raises(InvalidManifestFieldError, match="style"):
            RuamelMappingWriter().add_style(manifest_path, "network", style)

    def test_missing_group_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(IconNotFoundError):
            RuamelMappingWriter().add_style(manifest_path, "nope", "bold")
        assert manifest_path.read_text(encoding="utf-8") == _manifest()


class TestAddVariantRow:
    def test_styled_row(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_variant_row(
            manifest_path,
            "network",
            "wifi-low-bold",
            "status-bar/network/wifi-low/bold/icon.svg",
            "wifi-low-bold.svg",
            style="bold",
            state="wifi-low",
        )
        assert _load(new_text)["network"]["variants"][-1] == {
            "name": "wifi-low-bold",
            "state": "wifi-low",
            "style": "bold",
            "template": "status-bar/network/wifi-low/bold/icon.svg",
            "output": "wifi-low-bold.svg",
        }

    def test_unstyled_row_omits_state_and_style(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_variant_row(
            manifest_path,
            "battery",
            "battery-50",
            "status-bar/battery/battery-50/default/icon.svg",
            "battery-50.svg",
        )
        row = _load(new_text)["battery"]["variants"][-1]
        assert row == {
            "name": "battery-50",
            "template": "status-bar/battery/battery-50/default/icon.svg",
            "output": "battery-50.svg",
        }

    def test_unstyled_row_writes_explicit_state(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_variant_row(
            manifest_path,
            "battery",
            "mid",
            "status-bar/battery/mid/default/icon.svg",
            "mid.svg",
            state="battery-50",
        )
        row = _load(new_text)["battery"]["variants"][-1]
        assert row["state"] == "battery-50"
        assert "style" not in row

    def test_styled_group_requires_style(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="is required"):
            RuamelMappingWriter().add_variant_row(
                manifest_path,
                "network",
                "wifi-full-rounded",
                "status-bar/network/wifi-full/rounded/icon.svg",
                "wifi-full-rounded.svg",
                state="wifi-full",
            )

    def test_undeclared_style_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="not declared"):
            RuamelMappingWriter().add_variant_row(
                manifest_path,
                "network",
                "wifi-full-rounded",
                "status-bar/network/wifi-full/rounded/icon.svg",
                "wifi-full-rounded.svg",
                style="rounded",
                state="wifi-full",
            )

    def test_style_on_unstyled_group_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="no styles axis"):
            RuamelMappingWriter().add_variant_row(
                manifest_path,
                "battery",
                "battery-50",
                "status-bar/battery/battery-50/default/icon.svg",
                "battery-50.svg",
                style="default",
            )

    def test_duplicate_variant_name_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(DuplicateManifestEntryError, match="Variant 'battery-0'"):
            RuamelMappingWriter().add_variant_row(
                manifest_path,
                "battery",
                "battery-0",
                "status-bar/battery/other/default/icon.svg",
                "other.svg",
            )

    def test_duplicate_state_style_cell_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(DuplicateManifestEntryError, match="Variant cell"):
            RuamelMappingWriter().add_variant_row(
                manifest_path,
                "network",
                "wifi-full-bold-copy",
                "status-bar/network/wifi-full/bold/icon.svg",
                "wifi-full-bold-copy.svg",
                style="bold",
                state="wifi-full",
            )

    @pytest.mark.parametrize(
        ("template", "output", "state", "message"),
        [
            ("/abs/icon.svg", "a.svg", None, "relative"),
            ("a\\b.svg", "a.svg", None, "relative"),
            ("../icon.svg", "a.svg", None, "path segments"),
            ("a//icon.svg", "a.svg", None, "path segments"),
            ("{{COLOR}}/icon.svg", "a.svg", None, "placeholder"),
            ("a/icon.svg", "dir/a.svg", None, "bare file name"),
            ("a/icon.svg", "..", None, "bare file name"),
            ("a/icon.svg", "{{NAME}}.svg", None, "bare file name"),
            ("a/icon.svg", "a.svg", "Wifi-Full", "lowercase state"),
        ],
    )
    def test_invalid_row_fields_rejected(
        self,
        manifest_path: Path,
        template: str,
        output: str,
        state: str | None,
        message: str,
    ) -> None:
        with pytest.raises(InvalidManifestFieldError, match=message):
            RuamelMappingWriter().add_variant_row(
                manifest_path,
                "battery",
                "battery-50",
                template,
                output,
                state=state,
            )

    def test_invalid_row_token_values_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match=r"\[0, 1\]"):
            RuamelMappingWriter().add_variant_row(
                manifest_path,
                "battery",
                "battery-50",
                "status-bar/battery/battery-50/default/icon.svg",
                "battery-50.svg",
                mappings={"OPACITY_ARC": "2"},
            )

    def test_row_token_map_written(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().add_variant_row(
            manifest_path,
            "battery",
            "battery-50",
            "status-bar/battery/battery-50/default/icon.svg",
            "battery-50.svg",
            mappings={"COLOR_ACCENT": "primary", "OPACITY_ARC_1": "0.5"},
        )
        row = _load(new_text)["battery"]["variants"][-1]
        assert row["color_mappings"] == {
            "COLOR_ACCENT": "primary",
            "OPACITY_ARC_1": "0.5",
        }

    def test_missing_group_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(IconNotFoundError):
            RuamelMappingWriter().add_variant_row(manifest_path, "nope", "v", "a.svg", "a.svg")


class TestDeleteVariant:
    def test_unmapped_row_deleted_with_comments_intact(self, manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().delete_variant(manifest_path, "network", "wifi-full-bold")
        names = [row["name"] for row in _load(new_text)["network"]["variants"]]
        assert names == ["wifi-full-default"]
        assert "# style axis" in new_text
        assert "# one drawing, two surfaces" in new_text

    def test_mapped_variant_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(MappedVariantDeleteError) as excinfo:
            RuamelMappingWriter().delete_variant(manifest_path, "battery", "battery-0")
        assert excinfo.value.states == ("discharging-0",)
        assert "discharging-0" in str(excinfo.value)
        assert manifest_path.read_text(encoding="utf-8") == _manifest()

    def test_missing_variant_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(VariantNotFoundError):
            RuamelMappingWriter().delete_variant(manifest_path, "battery", "nope")

    def test_missing_group_rejected(self, manifest_path: Path) -> None:
        with pytest.raises(IconNotFoundError):
            RuamelMappingWriter().delete_variant(manifest_path, "nope", "x")


def _surface_manifest(surface_styles: str = "") -> str:
    map_block = f"  surface_styles:\n{surface_styles}" if surface_styles else ""
    return HEADER + (
        "bluetooth:\n"
        "  surface: wallpaper\n"
        "  serves:\n"
        "    - wallpaper\n"
        "    - dark-glass\n"
        "    - solid\n"
        "  styles:\n"
        "    - rune\n"
        "    - badge\n"
        f"{map_block}"
        "  color_mappings:\n"
        "    COLOR_FOREGROUND: on_backdrop\n"
        "  variants:\n"
        "    - name: bluetooth-on\n"
        "      state: bluetooth-on\n"
        "      style: rune\n"
        "      template: status-bar/bluetooth/on/default/icon.svg\n"
        "      output: bluetooth-on.svg\n"
        "  bar_mappings:\n"
        "    states:\n"
        "      on: bluetooth-on\n"
        "network:\n"
        "  surface: wallpaper\n"
        "  serves:\n"
        "    - wallpaper\n"
        "  styles:\n"
        "    - default\n"
        "    - bold\n"
        "  variants: []\n"
        "ui:\n"
        "  surface: dark-glass\n"
        "  variants: []\n"
    )


@pytest.fixture
def surface_manifest_path(tmp_path: Path) -> Path:
    path = tmp_path / "icons.yaml"
    path.write_text(_surface_manifest(), encoding="utf-8")
    return path


@pytest.fixture
def mapped_manifest_path(tmp_path: Path) -> Path:
    path = tmp_path / "icons.yaml"
    path.write_text(
        _surface_manifest(
            "    wallpaper: rune\n"
            "    dark-glass: badge\n"
        ),
        encoding="utf-8",
    )
    return path


class TestSetSurfaceStyle:
    def test_writes_map_before_color_mappings(self, surface_manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().set_surface_style(
            surface_manifest_path, "bluetooth", "dark-glass", "badge"
        )
        assert _load(new_text)["bluetooth"]["surface_styles"] == {"dark-glass": "badge"}
        block = new_text.split("bluetooth:\n", 1)[1]
        assert block.index("  surface_styles:") < block.index("  color_mappings:")
        assert block.index("  color_mappings:") < block.index("  variants:")
        assert "# icons manifest" in new_text
        assert surface_manifest_path.read_text(encoding="utf-8") == _surface_manifest()

    def test_any_declared_style_is_selectable_on_any_served_surface(
        self, surface_manifest_path: Path
    ) -> None:
        # Corrected contract: the `rune` rows sit on wallpaper, but `solid` may
        # still select it -- surface -> style is not tied to row placement.
        new_text = RuamelMappingWriter().set_surface_style(
            surface_manifest_path, "bluetooth", "solid", "rune"
        )
        assert _load(new_text)["bluetooth"]["surface_styles"] == {"solid": "rune"}

    def test_updates_existing_entry(self, mapped_manifest_path: Path) -> None:
        before = _load(mapped_manifest_path.read_text(encoding="utf-8"))
        new_text = RuamelMappingWriter().set_surface_style(
            mapped_manifest_path, "bluetooth", "dark-glass", "rune"
        )
        after = _load(new_text)
        assert after["bluetooth"]["surface_styles"] == {
            "wallpaper": "rune",
            "dark-glass": "rune",
        }
        assert after["bluetooth"]["bar_mappings"] == before["bluetooth"]["bar_mappings"]

    def test_unset_entry_keeps_remaining_map(self, mapped_manifest_path: Path) -> None:
        new_text = RuamelMappingWriter().set_surface_style(
            mapped_manifest_path, "bluetooth", "wallpaper", unset=True
        )
        assert _load(new_text)["bluetooth"]["surface_styles"] == {"dark-glass": "badge"}

    def test_unset_last_entry_removes_the_map(self, tmp_path: Path) -> None:
        path = tmp_path / "icons.yaml"
        path.write_text(_surface_manifest("    wallpaper: rune\n"), encoding="utf-8")
        new_text = RuamelMappingWriter().set_surface_style(
            path, "bluetooth", "wallpaper", unset=True
        )
        assert "surface_styles" not in _load(new_text)["bluetooth"]
        assert "surface_styles" not in new_text

    def test_unset_absent_entry_is_byte_identical(self, surface_manifest_path: Path) -> None:
        before = surface_manifest_path.read_text(encoding="utf-8")
        new_text = RuamelMappingWriter().set_surface_style(
            surface_manifest_path, "bluetooth", "dark-glass", unset=True
        )
        assert new_text == before

    def test_null_map_is_replaced_not_duplicated(self, tmp_path: Path) -> None:
        path = tmp_path / "icons.yaml"
        path.write_text(
            _surface_manifest().replace(
                "  color_mappings:\n", "  surface_styles:\n  color_mappings:\n"
            ),
            encoding="utf-8",
        )
        new_text = RuamelMappingWriter().set_surface_style(
            path, "bluetooth", "wallpaper", "rune"
        )
        assert new_text.count("surface_styles:") == 1
        assert _load(new_text)["bluetooth"]["surface_styles"] == {"wallpaper": "rune"}

    def test_unset_removes_an_empty_map(self, tmp_path: Path) -> None:
        path = tmp_path / "icons.yaml"
        path.write_text(
            _surface_manifest().replace(
                "  color_mappings:\n", "  surface_styles: {}\n  color_mappings:\n"
            ),
            encoding="utf-8",
        )
        new_text = RuamelMappingWriter().set_surface_style(
            path, "bluetooth", "wallpaper", unset=True
        )
        assert "surface_styles" not in _load(new_text)["bluetooth"]

    def test_missing_group_rejected(self, surface_manifest_path: Path) -> None:
        before = surface_manifest_path.read_text(encoding="utf-8")
        with pytest.raises(IconNotFoundError):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "nope", "wallpaper", "rune"
            )
        assert surface_manifest_path.read_text(encoding="utf-8") == before

    def test_group_without_styles_rejected(self, surface_manifest_path: Path) -> None:
        before = surface_manifest_path.read_text(encoding="utf-8")
        with pytest.raises(InvalidManifestFieldError, match="declares no styles axis"):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "ui", "dark-glass", "default"
            )
        assert surface_manifest_path.read_text(encoding="utf-8") == before

    def test_unserved_surface_rejected(self, surface_manifest_path: Path) -> None:
        before = surface_manifest_path.read_text(encoding="utf-8")
        with pytest.raises(InvalidManifestFieldError, match="not a served surface"):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "network", "dark-glass", "default"
            )
        assert surface_manifest_path.read_text(encoding="utf-8") == before

    def test_undeclared_style_rejected(self, surface_manifest_path: Path) -> None:
        before = surface_manifest_path.read_text(encoding="utf-8")
        with pytest.raises(InvalidManifestFieldError, match="not a declared style"):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "network", "wallpaper", "rounded"
            )
        assert surface_manifest_path.read_text(encoding="utf-8") == before

    @pytest.mark.parametrize("style", ["Bold", "1bold", "bo ld", ""])
    def test_invalid_style_name_rejected(self, surface_manifest_path: Path, style: str) -> None:
        with pytest.raises(InvalidManifestFieldError, match="style"):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "network", "wallpaper", style
            )

    @pytest.mark.parametrize("surface", ["glass", "", "WALLPAPER"])
    def test_invalid_surface_name_rejected(
        self, surface_manifest_path: Path, surface: str
    ) -> None:
        with pytest.raises(InvalidManifestFieldError, match="surface"):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "bluetooth", surface, "rune"
            )

    def test_missing_style_rejected(self, surface_manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="is required unless --unset"):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "bluetooth", "wallpaper"
            )

    def test_non_mapping_surface_styles_rejected(self, tmp_path: Path) -> None:
        path = tmp_path / "icons.yaml"
        path.write_text(_surface_manifest("    - wallpaper\n"), encoding="utf-8")
        with pytest.raises(InvalidYamlError, match="must be a mapping"):
            RuamelMappingWriter().set_surface_style(path, "bluetooth", "wallpaper", "rune")

    def test_unset_group_without_styles_rejected(self, surface_manifest_path: Path) -> None:
        with pytest.raises(InvalidManifestFieldError, match="declares no styles axis"):
            RuamelMappingWriter().set_surface_style(
                surface_manifest_path, "ui", "dark-glass", unset=True
            )


class TestSetCategoryStyle:
    def _path(self, tmp_path: Path) -> Path:
        path = tmp_path / "icons.yaml"
        path.write_text(_surface_manifest(), encoding="utf-8")
        return path

    def test_writes_the_category_map(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        new_text = RuamelMappingWriter().set_category_style(path, "bluetooth", "panel", "badge")
        assert _load(new_text)["bluetooth"]["category_styles"] == {"panel": "badge"}
        assert path.read_text(encoding="utf-8") == _surface_manifest()

    def test_updates_and_keeps_other_categories(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        first = RuamelMappingWriter().set_category_style(path, "bluetooth", "bar", "rune")
        path.write_text(first, encoding="utf-8")
        second = RuamelMappingWriter().set_category_style(path, "bluetooth", "panel", "badge")
        assert _load(second)["bluetooth"]["category_styles"] == {
            "bar": "rune",
            "panel": "badge",
        }

    def test_unset_last_entry_removes_the_map(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        written = RuamelMappingWriter().set_category_style(path, "bluetooth", "panel", "badge")
        path.write_text(written, encoding="utf-8")
        new_text = RuamelMappingWriter().set_category_style(
            path, "bluetooth", "panel", unset=True
        )
        assert "category_styles" not in _load(new_text)["bluetooth"]

    def test_rejects_an_unknown_category(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        with pytest.raises(InvalidManifestFieldError):
            RuamelMappingWriter().set_category_style(path, "bluetooth", "desktop", "rune")

    def test_rejects_an_undeclared_style(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        with pytest.raises(InvalidManifestFieldError):
            RuamelMappingWriter().set_category_style(path, "bluetooth", "panel", "nope")


class TestSetSubstitution:
    def _path(self, tmp_path: Path) -> Path:
        path = tmp_path / "icons.yaml"
        path.write_text(_surface_manifest(), encoding="utf-8")
        return path

    def test_writes_a_substitution(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        new_text = RuamelMappingWriter().set_substitution(
            path, "bluetooth", "bluetooth-off/badge", "not_drawn"
        )
        assert _load(new_text)["bluetooth"]["substitutions"] == {
            "bluetooth-off/badge": "not_drawn"
        }

    def test_accepts_a_declared_style_target(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        new_text = RuamelMappingWriter().set_substitution(
            path, "bluetooth", "bluetooth-off/badge", "rune"
        )
        assert _load(new_text)["bluetooth"]["substitutions"] == {
            "bluetooth-off/badge": "rune"
        }

    def test_unset_removes_the_entry_and_map(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        written = RuamelMappingWriter().set_substitution(
            path, "bluetooth", "bluetooth-off/badge", "not_drawn"
        )
        path.write_text(written, encoding="utf-8")
        new_text = RuamelMappingWriter().set_substitution(
            path, "bluetooth", "bluetooth-off/badge", unset=True
        )
        assert "substitutions" not in _load(new_text)["bluetooth"]

    def test_rejects_a_bad_cell(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        with pytest.raises(InvalidManifestFieldError):
            RuamelMappingWriter().set_substitution(path, "bluetooth", "off", "rune")

    def test_rejects_an_undeclared_target(self, tmp_path: Path) -> None:
        path = self._path(tmp_path)
        with pytest.raises(InvalidManifestFieldError):
            RuamelMappingWriter().set_substitution(
                path, "bluetooth", "bluetooth-off/badge", "nope"
            )
