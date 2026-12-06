from __future__ import annotations

import json

import yaml
from typer.testing import CliRunner

from icon_templates_renderer.cli.main import app


def _manifest() -> str:
    return (
        "# icons manifest — comments are load-bearing\n"
        "battery:\n"
        "  # group mappings\n"
        "  color_mappings:\n"
        '    COLOR_ACCENT: "color12"\n'
        "    COLOR_FOREGROUND: foreground\n"
        "  variants:\n"
        "    - name: battery-0\n"
        "      template: battery-0.svg\n"
        "      output: battery-0.svg\n"
        "    - name: battery-50\n"
        "      template: battery-50.svg\n"
        "      output: battery-50.svg\n"
        "      color_mappings:\n"
        "        COLOR_ACCENT: color3\n"
        "        COLOR_FOREGROUND: color7\n"
    )


def _write_scheme(tmp_path) -> None:
    colors = [
        "#1a1a2e",
        "#e94560",
        "#0f3460",
        "#3f6ea8",
        "#16213e",
        "#533483",
        "#0f3460",
        "#e0e0e0",
        "#4b525d",
        "#b8bfc9",
        "#95d698",
        "#e6c882",
        "#6ea8fe",
    ]
    (tmp_path / "colors.yaml").write_text(
        "special:\n"
        '  background: "#1a1a2e"\n'
        '  foreground: "#e0e0e0"\n'
        "colors:\n" + "".join(f'  - "{color}"\n' for color in colors)
    )


class TestMappingUnsetIntegration:
    def test_group_unset_removes_only_that_key(
        self, cli_deps_integration, integration_env, tmp_path
    ):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--placeholder",
                "COLOR_ACCENT",
            ],
        )
        assert result.exit_code == 0, result.stderr
        data = yaml.safe_load(icons.read_text())
        assert data["battery"]["color_mappings"] == {"COLOR_FOREGROUND": "foreground"}
        variant = next(v for v in data["battery"]["variants"] if v["name"] == "battery-50")
        assert variant["color_mappings"] == {
            "COLOR_ACCENT": "color3",
            "COLOR_FOREGROUND": "color7",
        }
        text = icons.read_text()
        assert "# icons manifest" in text
        assert "# group mappings" in text

    def test_variant_unset_removes_only_that_override(
        self, cli_deps_integration, integration_env, tmp_path
    ):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--variant",
                "battery-50",
                "--placeholder",
                "COLOR_ACCENT",
            ],
        )
        assert result.exit_code == 0, result.stderr
        data = yaml.safe_load(icons.read_text())
        assert data["battery"]["color_mappings"] == {
            "COLOR_ACCENT": "color12",
            "COLOR_FOREGROUND": "foreground",
        }
        variant_50 = next(v for v in data["battery"]["variants"] if v["name"] == "battery-50")
        assert variant_50["color_mappings"] == {"COLOR_FOREGROUND": "color7"}
        variant_0 = next(v for v in data["battery"]["variants"] if v["name"] == "battery-0")
        assert "color_mappings" not in variant_0

    def test_emptied_variant_map_is_removed(self, cli_deps_integration, integration_env, tmp_path):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(
            "battery:\n"
            "  color_mappings:\n"
            "    COLOR_ACCENT: color12\n"
            "  variants:\n"
            "    - name: battery-0\n"
            "      template: battery-0.svg\n"
            "      output: battery-0.svg\n"
            "      color_mappings:\n"
            "        COLOR_ACCENT: color3\n"
        )
        result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--variant",
                "battery-0",
                "--placeholder",
                "COLOR_ACCENT",
            ],
        )
        assert result.exit_code == 0, result.stderr
        data = yaml.safe_load(icons.read_text())
        variant = data["battery"]["variants"][0]
        assert "color_mappings" not in variant
        assert data["battery"]["color_mappings"] == {"COLOR_ACCENT": "color12"}

    def test_unknown_placeholder_is_a_named_error_without_write(
        self, cli_deps_integration, integration_env, tmp_path
    ):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        before = icons.read_bytes()
        result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--placeholder",
                "COLOR_MISSING",
            ],
        )
        assert result.exit_code == 1
        assert "Mapping entry 'COLOR_MISSING' not found in group 'battery'" in result.stderr
        assert icons.read_bytes() == before

    def test_unknown_group_is_a_named_error_without_write(
        self, cli_deps_integration, integration_env, tmp_path
    ):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        before = icons.read_bytes()
        result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "nope",
                "--placeholder",
                "COLOR_ACCENT",
            ],
        )
        assert result.exit_code == 1
        assert "Icon 'nope' not found" in result.stderr
        assert icons.read_bytes() == before

    def test_unknown_variant_is_a_named_error_without_write(
        self, cli_deps_integration, integration_env, tmp_path
    ):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        before = icons.read_bytes()
        result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--variant",
                "nope",
                "--placeholder",
                "COLOR_ACCENT",
            ],
        )
        assert result.exit_code == 1
        assert "Variant 'nope' not found in icon 'battery'" in result.stderr
        assert icons.read_bytes() == before

    def test_set_then_unset_round_trips(self, cli_deps_integration, integration_env, tmp_path):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        original = yaml.safe_load(icons.read_text())
        set_result = CliRunner().invoke(
            app,
            [
                "mapping",
                "set",
                str(icons),
                "--icon",
                "battery",
                "--placeholder",
                "COLOR_NEW",
                "--token",
                "color10",
            ],
        )
        assert set_result.exit_code == 0, set_result.stderr
        assert (
            yaml.safe_load(icons.read_text())["battery"]["color_mappings"]["COLOR_NEW"] == "color10"
        )
        unset_result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--placeholder",
                "COLOR_NEW",
            ],
        )
        assert unset_result.exit_code == 0, unset_result.stderr
        assert yaml.safe_load(icons.read_text()) == original

    def test_dry_run_diff_leaves_file_identical(
        self, cli_deps_integration, integration_env, tmp_path
    ):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        before = icons.read_bytes()
        result = CliRunner().invoke(
            app,
            [
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--placeholder",
                "COLOR_ACCENT",
                "--dry-run",
                "--diff",
            ],
        )
        assert result.exit_code == 0, result.stderr
        assert icons.read_bytes() == before
        assert '-    COLOR_ACCENT: "color12"' in result.stdout

    def test_json_result_shape(self, cli_deps_integration, integration_env, tmp_path):
        _write_scheme(tmp_path)
        icons = tmp_path / "icons.yaml"
        icons.write_text(_manifest())
        result = CliRunner().invoke(
            app,
            [
                "--output-format",
                "json",
                "mapping",
                "unset",
                str(icons),
                "--icon",
                "battery",
                "--variant",
                "battery-50",
                "--placeholder",
                "COLOR_ACCENT",
            ],
        )
        assert result.exit_code == 0, result.stderr
        payload = json.loads(result.stdout)
        assert payload["group"] == "battery"
        assert payload["variant"] == "battery-50"
        assert payload["placeholder"] == "COLOR_ACCENT"
        assert payload["dry_run"] is False
        assert payload["diff"] == ""
