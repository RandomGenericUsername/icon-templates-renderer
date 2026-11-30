from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from icon_templates_renderer.cli.main import app


def _manifest() -> str:
    return (
        "# icons manifest — hand-maintained\n"
        "battery:\n"
        "  surface: wallpaper\n"
        "  serves:\n"
        "    - wallpaper\n"
        "    - dark-glass\n"
        "  variants:\n"
        "    - name: battery-0\n"
        "      template: status-bar/battery/battery-0/default/icon.svg\n"
        "      output: battery-0.svg\n"
        "  bar_mappings:\n"
        "    states:\n"
        "      discharging-0: battery-0\n"
        "network:\n"
        "  surface: wallpaper\n"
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


def _invoke(args: list[str]) -> object:
    return CliRunner().invoke(app, args)


class TestManifestCli:
    def test_manifest_help_lists_the_row_verbs(self) -> None:
        result = _invoke(["manifest", "--help"])
        assert result.exit_code == 0
        for verb in ("add-group", "add-style", "add-variant", "delete-variant"):
            assert verb in result.stdout

    def test_add_group_writes_category_row(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        result = _invoke(
            [
                "manifest",
                "add-group",
                str(icons),
                "--group",
                "clock",
                "--surface",
                "dark-glass",
                "--serves",
                "dark-glass",
                "--serves",
                "solid",
                "--mapping",
                "COLOR_FOREGROUND=on_surface",
                "--mapping",
                "OPACITY_STEP=0.5",
            ]
        )
        assert result.exit_code == 0, result.stderr
        text = icons.read_text(encoding="utf-8")
        assert "# icons manifest — hand-maintained" in text
        assert "Added group 'clock'" in result.stdout
        assert "clock:\n  surface: dark-glass\n  serves:\n    - dark-glass\n    - solid\n" in text
        assert "    OPACITY_STEP: 0.5" in text or "    OPACITY_STEP: '0.5'" in text

    def test_add_style_backfills_unstyled_group(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        result = _invoke(["manifest", "add-style", str(icons), "--group", "ui", "--style", "bold"])
        assert result.exit_code == 0, result.stderr
        text = icons.read_text(encoding="utf-8")
        assert "  styles:\n    - default\n    - bold\n" in text
        assert "      style: default" in text
        assert "Added style 'bold' to group 'ui'" in result.stdout

    def test_add_style_refuses_mismatched_state_table(
        self, cli_deps_integration, tmp_path: Path
    ) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            ["manifest", "add-style", str(icons), "--group", "battery", "--style", "bold"]
        )
        assert result.exit_code == 1
        assert "bar_mappings.states" in result.stderr
        assert icons.read_bytes() == before

    def test_add_variant_writes_styled_row(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        result = _invoke(
            [
                "manifest",
                "add-variant",
                str(icons),
                "--group",
                "network",
                "--variant",
                "wifi-low-bold",
                "--state",
                "wifi-low",
                "--style",
                "bold",
                "--template",
                "status-bar/network/wifi-low/bold/icon.svg",
                "--output",
                "wifi-low-bold.svg",
            ]
        )
        assert result.exit_code == 0, result.stderr
        text = icons.read_text(encoding="utf-8")
        assert "    - name: wifi-low-bold\n      state: wifi-low\n      style: bold\n" in text
        assert "Added variant 'wifi-low-bold'" in result.stdout

    def test_invalid_mapping_refused_without_write(
        self, cli_deps_integration, tmp_path: Path
    ) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "add-variant",
                str(icons),
                "--group",
                "battery",
                "--variant",
                "battery-50",
                "--template",
                "status-bar/battery/battery-50/default/icon.svg",
                "--output",
                "battery-50.svg",
                "--mapping",
                "OPACITY_STEP=1.5",
            ]
        )
        assert result.exit_code == 1
        assert "must be a numeric literal in [0, 1]" in result.stderr
        assert icons.read_bytes() == before

    def test_malformed_mapping_pair_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "add-group",
                str(icons),
                "--group",
                "clock",
                "--surface",
                "solid",
                "--mapping",
                "COLOR_FOREGROUND",
            ]
        )
        assert result.exit_code == 1
        assert "expected TOKEN=VALUE" in result.stderr
        assert icons.read_bytes() == before

    def test_styled_group_requires_style(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "add-variant",
                str(icons),
                "--group",
                "network",
                "--variant",
                "wifi-low",
                "--template",
                "status-bar/network/wifi-low/icon.svg",
                "--output",
                "wifi-low.svg",
            ]
        )
        assert result.exit_code == 1
        assert "is required" in result.stderr
        assert icons.read_bytes() == before

    def test_vocabulary_rejects_undeclared_role(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        vocabulary = tmp_path / "vocabulary.json"
        vocabulary.write_text(
            json.dumps(
                {"roles": ["on_surface", "on_backdrop"], "phase_a_legacy_baseline": {"entries": []}}
            ),
            encoding="utf-8",
        )
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "add-group",
                str(icons),
                "--group",
                "clock",
                "--surface",
                "dark-glass",
                "--mapping",
                "COLOR_FOREGROUND=on_surfce",
                "--vocabulary",
                str(vocabulary),
            ]
        )
        assert result.exit_code == 1
        assert "declared in the vocabulary" in result.stderr
        assert icons.read_bytes() == before

    def test_vocabulary_accepts_declared_role(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        vocabulary = tmp_path / "vocabulary.json"
        vocabulary.write_text(
            json.dumps({"roles": ["on_surface"], "phase_a_legacy_baseline": {"entries": []}}),
            encoding="utf-8",
        )
        result = _invoke(
            [
                "manifest",
                "add-group",
                str(icons),
                "--group",
                "clock",
                "--surface",
                "dark-glass",
                "--mapping",
                "COLOR_FOREGROUND=on_surface",
                "--vocabulary",
                str(vocabulary),
            ]
        )
        assert result.exit_code == 0, result.stderr
        assert "COLOR_FOREGROUND: on_surface" in icons.read_text(encoding="utf-8")

    def test_delete_mapped_variant_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "delete-variant",
                str(icons),
                "--group",
                "battery",
                "--variant",
                "battery-0",
            ]
        )
        assert result.exit_code == 1
        assert "discharging-0" in result.stderr
        assert "retarget bar_mappings.states" in result.stderr
        assert icons.read_bytes() == before

    def test_delete_unmapped_variant(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        result = _invoke(
            [
                "manifest",
                "delete-variant",
                str(icons),
                "--group",
                "network",
                "--variant",
                "wifi-full-bold",
            ]
        )
        assert result.exit_code == 0, result.stderr
        text = icons.read_text(encoding="utf-8")
        assert "wifi-full-bold" not in text
        assert "wifi-full-default" in text
        assert "Deleted variant 'wifi-full-bold'" in result.stdout


class TestSetSurfaceStyleCli:
    def test_help_lists_the_verb(self) -> None:
        result = _invoke(["manifest", "--help"])
        assert result.exit_code == 0
        assert "set-surface-style" in result.stdout
        assert "Select which declared style" in result.stdout

    def test_set_writes_surface_style(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "network",
                "--surface",
                "wallpaper",
                "--style",
                "bold",
            ]
        )
        assert result.exit_code == 0, result.stderr
        text = icons.read_text(encoding="utf-8")
        assert "  surface_styles:\n    wallpaper: bold\n" in text
        assert "# icons manifest — hand-maintained" in text
        assert "Set surface_styles['wallpaper'] = 'bold'" in result.stdout

    def test_update_replaces_the_entry(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        for style in ("bold", "default"):
            result = _invoke(
                [
                    "manifest",
                    "set-surface-style",
                    str(icons),
                    "--group",
                    "network",
                    "--surface",
                    "wallpaper",
                    "--style",
                    style,
                ]
            )
            assert result.exit_code == 0, result.stderr
        assert "    wallpaper: default\n" in icons.read_text(encoding="utf-8")

    def test_unset_removes_the_map(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        set_result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "network",
                "--surface",
                "wallpaper",
                "--style",
                "bold",
            ]
        )
        assert set_result.exit_code == 0, set_result.stderr
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "network",
                "--surface",
                "wallpaper",
                "--unset",
            ]
        )
        assert result.exit_code == 0, result.stderr
        text = icons.read_text(encoding="utf-8")
        assert "surface_styles" not in text
        assert "# icons manifest — hand-maintained" in text
        assert "Removed surface_styles['wallpaper']" in result.stdout

    def test_unknown_group_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "nope",
                "--surface",
                "wallpaper",
                "--style",
                "default",
            ]
        )
        assert result.exit_code == 1
        assert "not found" in result.stderr
        assert icons.read_bytes() == before

    def test_unserved_surface_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "network",
                "--surface",
                "dark-glass",
                "--style",
                "default",
            ]
        )
        assert result.exit_code == 1
        assert "not a served surface" in result.stderr
        assert icons.read_bytes() == before

    def test_undeclared_style_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "network",
                "--surface",
                "wallpaper",
                "--style",
                "rounded",
            ]
        )
        assert result.exit_code == 1
        assert "not a declared style" in result.stderr
        assert icons.read_bytes() == before

    def test_group_without_styles_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "ui",
                "--surface",
                "dark-glass",
                "--style",
                "default",
            ]
        )
        assert result.exit_code == 1
        assert "declares no styles axis" in result.stderr
        assert icons.read_bytes() == before

    def test_missing_style_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "network",
                "--surface",
                "wallpaper",
            ]
        )
        assert result.exit_code == 1
        assert "is required unless --unset" in result.stderr
        assert icons.read_bytes() == before

    def test_style_with_unset_refused(self, cli_deps_integration, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest(), encoding="utf-8")
        before = icons.read_bytes()
        result = _invoke(
            [
                "manifest",
                "set-surface-style",
                str(icons),
                "--group",
                "network",
                "--surface",
                "wallpaper",
                "--style",
                "bold",
                "--unset",
            ]
        )
        assert result.exit_code == 1
        assert "cannot be combined with --unset" in result.stderr
        assert icons.read_bytes() == before
