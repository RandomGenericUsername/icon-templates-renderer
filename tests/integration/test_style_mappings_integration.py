from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from icon_templates_renderer.cli.main import app


def _scheme(tmp_path: Path) -> None:
    colors = [f"#{index:02x}{index:02x}{index:02x}" for index in range(16)]
    (tmp_path / "colors.yaml").write_text(
        "special:\n"
        '  background: "#1a1a2e"\n'
        '  foreground: "#e0e0e0"\n'
        "colors:\n" + "".join(f'  - "{color}"\n' for color in colors)
    )


def _icons(tmp_path: Path) -> Path:
    path = tmp_path / "icons.yaml"
    path.write_text(
        "# styled manifest\n"
        "network:\n"
        "  styles:\n"
        "    - default\n"
        "    - bold\n"
        "  color_mappings:\n"
        "    COLOR_ACCENT: color12\n"
        "  variants:\n"
        "    - name: wifi-default\n"
        "      template: wifi-default.svg\n"
        "      output: wifi-default.svg\n"
        "      style: default\n"
        "    - name: wifi-bold\n"
        "      template: wifi-bold.svg\n"
        "      output: wifi-bold.svg\n"
        "      style: bold\n"
        "      color_mappings:\n"
        "        COLOR_ACCENT: color3\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture(autouse=True)
def _setup(cli_deps_integration, integration_env, tmp_path: Path) -> tuple[Path, Path]:
    _scheme(tmp_path)
    (tmp_path / "wifi-default.svg").write_text('<svg><path fill="{{COLOR_ACCENT}}"/></svg>')
    (tmp_path / "wifi-bold.svg").write_text('<svg><path fill="{{COLOR_ACCENT}}"/></svg>')
    return _icons(tmp_path), tmp_path


def _run(*args: str):
    return CliRunner().invoke(app, list(args))


class TestStyleMappingsCli:
    def test_set_and_unset_style_scope(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        result = _run(
            "mapping",
            "set",
            str(icons),
            "--icon",
            "network",
            "--style",
            "bold",
            "--placeholder",
            "COLOR_ACCENT",
            "--token",
            "color10",
        )
        assert result.exit_code == 0, result.stderr
        assert "Set network.style_mappings[bold].COLOR_ACCENT = color10." in result.stdout
        assert "style_mappings:\n    bold:\n      COLOR_ACCENT: color10" in icons.read_text()
        assert "# styled manifest" in icons.read_text()
        unset = _run(
            "mapping",
            "unset",
            str(icons),
            "--icon",
            "network",
            "--style",
            "bold",
            "--placeholder",
            "COLOR_ACCENT",
        )
        assert unset.exit_code == 0, unset.stderr
        assert "style_mappings" not in icons.read_text()
        assert "# styled manifest" in icons.read_text()

    def test_unset_drops_only_last_style_and_keeps_siblings(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        text = icons.read_text().replace(
            "  variants:\n",
            "  style_mappings:\n"
            "    default:\n"
            "      OPACITY_DIM: '0.5'\n"
            "    bold:\n"
            "      COLOR_ACCENT: color10\n"
            "  variants:\n",
        )
        icons.write_text(text, encoding="utf-8")
        result = _run(
            "mapping",
            "unset",
            str(icons),
            "--icon",
            "network",
            "--style",
            "bold",
            "--placeholder",
            "COLOR_ACCENT",
        )
        assert result.exit_code == 0, result.stderr
        import yaml

        data = yaml.safe_load(icons.read_text())
        assert data["network"]["style_mappings"] == {"default": {"OPACITY_DIM": "0.5"}}
        result = _run(
            "mapping",
            "unset",
            str(icons),
            "--icon",
            "network",
            "--style",
            "default",
            "--placeholder",
            "OPACITY_DIM",
        )
        assert result.exit_code == 0, result.stderr
        data = yaml.safe_load(icons.read_text())
        assert "style_mappings" not in data["network"]

    def test_mutual_exclusion_rejected_without_write(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        before = icons.read_bytes()
        result = _run(
            "mapping",
            "set",
            str(icons),
            "--icon",
            "network",
            "--variant",
            "wifi-bold",
            "--style",
            "bold",
            "--placeholder",
            "COLOR_ACCENT",
            "--token",
            "color10",
        )
        assert result.exit_code == 1
        assert "--style and --variant are mutually exclusive" in result.stderr
        assert icons.read_bytes() == before

    def test_undeclared_style_rejected_without_write(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        before = icons.read_bytes()
        result = _run(
            "mapping",
            "set",
            str(icons),
            "--icon",
            "network",
            "--style",
            "nope",
            "--placeholder",
            "COLOR_ACCENT",
            "--token",
            "color10",
        )
        assert result.exit_code == 1
        assert "not declared" in result.stderr
        assert icons.read_bytes() == before

    def test_reserved_ink_rejected_at_style_scope(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        before = icons.read_bytes()
        for token in ("COLOR_FOREGROUND", "COLOR_JOIN"):
            result = _run(
                "mapping",
                "set",
                str(icons),
                "--icon",
                "network",
                "--style",
                "bold",
                "--placeholder",
                token,
                "--token",
                "foreground",
            )
            assert result.exit_code == 1
            assert "reserved surface-ink" in result.stderr
            assert icons.read_bytes() == before

    def test_show_reports_style_origin_and_precedence(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        set_result = _run(
            "mapping",
            "set",
            str(icons),
            "--icon",
            "network",
            "--style",
            "default",
            "--placeholder",
            "COLOR_ACCENT",
            "--token",
            "color10",
        )
        assert set_result.exit_code == 0, set_result.stderr
        shown = _run(
            "--output-format",
            "json",
            "mapping",
            "show",
            str(icons),
            "--icon",
            "network",
        )
        assert shown.exit_code == 0, shown.stderr
        variants = {
            variant["variant"]: {
                entry["placeholder"]: entry for entry in variant["mappings"]
            }
            for variant in json.loads(shown.stdout)["groups"][0]["variants"]
        }
        assert variants["wifi-default"]["COLOR_ACCENT"] == {
            "placeholder": "COLOR_ACCENT",
            "token": "color10",
            "origin": "style",
        }
        # Variant still beats the style layer.
        assert variants["wifi-bold"]["COLOR_ACCENT"]["token"] == "color3"
        assert variants["wifi-bold"]["COLOR_ACCENT"]["origin"] == "variant"

    def test_absent_style_mappings_keeps_prior_show_origins(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        shown = _run(
            "--output-format",
            "json",
            "mapping",
            "show",
            str(icons),
            "--icon",
            "network",
        )
        assert shown.exit_code == 0, shown.stderr
        variants = {
            variant["variant"]: {
                entry["placeholder"]: entry for entry in variant["mappings"]
            }
            for variant in json.loads(shown.stdout)["groups"][0]["variants"]
        }
        assert variants["wifi-default"]["COLOR_ACCENT"]["origin"] == "group"
        assert variants["wifi-bold"]["COLOR_ACCENT"]["origin"] == "variant"

    def test_validate_refuses_bad_style_mappings(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        text = icons.read_text().replace(
            "  variants:\n",
            "  style_mappings:\n"
            "    nope:\n"
            "      COLOR_ACCENT: color10\n"
            "  variants:\n",
        )
        icons.write_text(text, encoding="utf-8")
        result = _run("validate", str(icons))
        assert result.exit_code == 1
        assert "not declared" in result.stderr

    def test_validate_accepts_valid_style_mappings(self, tmp_path: Path) -> None:
        icons = tmp_path / "icons.yaml"
        text = icons.read_text().replace(
            "  variants:\n",
            "  style_mappings:\n"
            "    default:\n"
            "      COLOR_ACCENT: primary\n"
            "      OPACITY_DIM: 0.5\n"
            "  variants:\n",
        )
        icons.write_text(text, encoding="utf-8")
        result = _run("validate", str(icons))
        assert result.exit_code == 0, result.stderr
