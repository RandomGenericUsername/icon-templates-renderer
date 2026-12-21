from __future__ import annotations

from pathlib import Path

import pytest

from icon_templates_renderer.adapters.icon_renderer import IconRenderer
from icon_templates_renderer.domain.enums import MappingOrigin
from icon_templates_renderer.domain.exceptions import (
    IconNotFoundError,
    InvalidManifestFieldError,
    MappingEntryNotFoundError,
)
from icon_templates_renderer.domain.models import (
    ColorScheme,
    IconConfig,
    IconGroup,
    MappingSetRequest,
    MappingShowRequest,
    MappingUnsetRequest,
    RenderRequest,
    ResolvedRoots,
    Variant,
    Vocabulary,
)


class _ConfigLoader:
    def __init__(self, group: IconGroup) -> None:
        self._config = IconConfig(groups=(group,))

    def load(self, yaml_path: Path, roots: ResolvedRoots | None = None) -> IconConfig:
        return self._config

    def load_one(self, yaml_path: Path, icon: str, roots: ResolvedRoots | None = None) -> IconGroup:
        for group in self._config.groups:
            if group.name == icon:
                return group
        raise IconNotFoundError(icon, yaml_path)

    def get_resolved_path(self) -> Path | None:
        return None


class _ColorLoader:
    def load(self, path: Path) -> ColorScheme:
        return ColorScheme.from_dict(
            {
                "primary": "#111111",
                "secondary": "#222222",
                "color10": "#101010",
                "color12": "#121212",
            }
        )

    def supports(self, path: Path) -> bool:
        return True


class _VocabLoader:
    def load(self, path: Path | None) -> Vocabulary:
        return Vocabulary.from_dict({"COLOR_BASE": "color12"})


class _Svg:
    def __init__(self) -> None:
        self.calls: list[dict[str, str]] = []

    def render_variant(
        self, variant: Variant, scheme: ColorScheme, unsafe: bool, color_mappings: dict[str, str]
    ) -> Path:
        self.calls.append(dict(color_mappings))
        variant.output.parent.mkdir(parents=True, exist_ok=True)
        variant.output.write_text("rendered")
        return variant.output

    def render_string(
        self, svg_body: str, scheme: ColorScheme, unsafe: bool, color_mappings: dict[str, str]
    ) -> str:
        return svg_body


def _group(tmp_path: Path) -> IconGroup:
    (tmp_path / "bold.svg").write_text('<svg><path fill="{{COLOR_ACCENT}}"/></svg>')
    (tmp_path / "default.svg").write_text('<svg><path fill="{{COLOR_ACCENT}}"/></svg>')
    return IconGroup(
        name="network",
        template_dir=tmp_path,
        output_dir=tmp_path / "out",
        color_mappings={"COLOR_ACCENT": "color12"},
        styles=("default", "bold"),
        style_mappings={"bold": {"COLOR_ACCENT": "primary", "OPACITY_DIM": "0.5"}},
        variants=(
            Variant(
                name="wifi-bold",
                template=tmp_path / "bold.svg",
                output=tmp_path / "out" / "bold.svg",
                style="bold",
            ),
            Variant(
                name="wifi-default",
                template=tmp_path / "default.svg",
                output=tmp_path / "out" / "default.svg",
                style="default",
            ),
        ),
    )


def _roots(tmp_path: Path) -> ResolvedRoots:
    return ResolvedRoots(
        template_root=tmp_path,
        color_scheme=tmp_path / "colors.yaml",
        output_root=tmp_path / "out",
    )


def _renderer(group: IconGroup) -> tuple[IconRenderer, _Svg]:
    svg = _Svg()
    return (
        IconRenderer(
            _ConfigLoader(group),
            _ColorLoader(),
            _VocabLoader(),
            svg,
        ),
        svg,
    )


class TestStyleMappingsRenderer:
    def test_render_uses_style_layer_per_variant(self, tmp_path: Path) -> None:
        renderer, svg = _renderer(_group(tmp_path))
        renderer.render(RenderRequest(yaml_path=tmp_path / "icons.yaml", roots=_roots(tmp_path)))
        assert svg.calls[0]["COLOR_ACCENT"] == "primary"
        assert svg.calls[0]["OPACITY_DIM"] == "0.5"
        assert svg.calls[0]["COLOR_BASE"] == "color12"
        assert svg.calls[1]["COLOR_ACCENT"] == "color12"
        assert "OPACITY_DIM" not in svg.calls[1]

    def test_mapping_show_reports_style_origin(self, tmp_path: Path) -> None:
        renderer, _ = _renderer(_group(tmp_path))
        result = renderer.mapping_show(
            MappingShowRequest(yaml_path=tmp_path / "icons.yaml", roots=_roots(tmp_path))
        )
        variants = {view.variant: view for view in result.groups[0].variants}
        bold = {entry.placeholder: entry for entry in variants["wifi-bold"].entries}
        default = {entry.placeholder: entry for entry in variants["wifi-default"].entries}
        assert bold["COLOR_ACCENT"].origin is MappingOrigin.STYLE
        assert bold["COLOR_ACCENT"].token == "primary"
        assert bold["OPACITY_DIM"].origin is MappingOrigin.STYLE
        assert default["COLOR_ACCENT"].origin is MappingOrigin.GROUP
        assert default["COLOR_ACCENT"].token == "color12"

    def test_mapping_set_style_returns_style_and_writes(
        self, tmp_path: Path
    ) -> None:
        manifest = tmp_path / "icons.yaml"
        manifest.write_text(
            "network:\n"
            "  styles:\n"
            "    - default\n"
            "    - bold\n"
            "  variants:\n"
            "    - name: wifi-bold\n"
            "      style: bold\n"
            "      template: bold.svg\n"
            "      output: bold.svg\n",
            encoding="utf-8",
        )
        renderer, _ = _renderer(_group(tmp_path))
        result = renderer.mapping_set(
            MappingSetRequest(
                yaml_path=manifest,
                group="network",
                placeholder="COLOR_ACCENT",
                token="primary",
                style="bold",
                roots=_roots(tmp_path),
            )
        )
        assert result.style == "bold"
        assert "style_mappings:" in manifest.read_text(encoding="utf-8")

    def test_mapping_set_style_rejects_reserved_ink(self, tmp_path: Path) -> None:
        manifest = tmp_path / "icons.yaml"
        manifest.write_text(
            "network:\n"
            "  styles:\n"
            "    - default\n"
            "    - bold\n"
            "  variants: []\n",
            encoding="utf-8",
        )
        before = manifest.read_bytes()
        renderer, _ = _renderer(_group(tmp_path))
        with pytest.raises(InvalidManifestFieldError, match="reserved surface-ink"):
            renderer.mapping_set(
                MappingSetRequest(
                    yaml_path=manifest,
                    group="network",
                    placeholder="COLOR_FOREGROUND",
                    token="primary",
                    style="bold",
                    roots=_roots(tmp_path),
                )
            )
        assert manifest.read_bytes() == before

    def test_mapping_unset_style_returns_style_and_removes(
        self, tmp_path: Path
    ) -> None:
        manifest = tmp_path / "icons.yaml"
        manifest.write_text(
            "network:\n"
            "  styles:\n"
            "    - default\n"
            "    - bold\n"
            "  style_mappings:\n"
            "    bold:\n"
            "      COLOR_ACCENT: primary\n"
            "  variants: []\n",
            encoding="utf-8",
        )
        renderer, _ = _renderer(_group(tmp_path))
        result = renderer.mapping_unset(
            MappingUnsetRequest(
                yaml_path=manifest,
                group="network",
                placeholder="COLOR_ACCENT",
                style="bold",
            )
        )
        assert result.style == "bold"
        assert "style_mappings" not in manifest.read_text(encoding="utf-8")

    def test_mapping_unset_style_missing_entry_raises(self, tmp_path: Path) -> None:
        manifest = tmp_path / "icons.yaml"
        manifest.write_text(
            "network:\n"
            "  styles:\n"
            "    - default\n"
            "    - bold\n"
            "  variants: []\n",
            encoding="utf-8",
        )
        renderer, _ = _renderer(_group(tmp_path))
        with pytest.raises(MappingEntryNotFoundError, match="style 'bold'"):
            renderer.mapping_unset(
                MappingUnsetRequest(
                    yaml_path=manifest,
                    group="network",
                    placeholder="COLOR_ACCENT",
                    style="bold",
                )
            )
