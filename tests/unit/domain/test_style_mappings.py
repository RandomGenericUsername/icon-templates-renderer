from __future__ import annotations

from pathlib import Path

from icon_templates_renderer.domain.enums import MappingOrigin
from icon_templates_renderer.domain.models import IconGroup, Variant
from icon_templates_renderer.domain.services import MappingResolutionService


def _styled_group() -> IconGroup:
    return IconGroup(
        name="network",
        template_dir=Path("/t"),
        output_dir=Path("/o"),
        color_mappings={"COLOR_ACCENT": "group", "COLOR_GROUP": "group_only"},
        styles=("default", "bold"),
        style_mappings={
            "bold": {"COLOR_ACCENT": "style", "OPACITY_DIM": "0.5"},
            "default": {"COLOR_ACCENT": "default_style"},
        },
        variants=(
            Variant(
                name="wifi-bold",
                template=Path("/t/bold.svg"),
                output=Path("/o/bold.svg"),
                style="bold",
                color_mappings={"COLOR_ACCENT": "variant"},
            ),
            Variant(
                name="wifi-default",
                template=Path("/t/default.svg"),
                output=Path("/o/default.svg"),
                style="default",
            ),
        ),
    )


class TestResolveMappingsStyleLayer:
    def test_precedence_defaults_group_style_variant(self) -> None:
        group = _styled_group()
        vocab = {"COLOR_ACCENT": "vocab", "COLOR_VOCAB": "vocab_only"}
        merged = group.resolve_mappings(group.variants[0], vocab)
        assert merged == {
            "COLOR_ACCENT": "variant",
            "COLOR_GROUP": "group_only",
            "OPACITY_DIM": "0.5",
            "COLOR_VOCAB": "vocab_only",
        }

    def test_style_overrides_group(self) -> None:
        group = _styled_group()
        merged = group.resolve_mappings(group.variants[1], {"COLOR_ACCENT": "vocab"})
        assert merged["COLOR_ACCENT"] == "default_style"
        assert merged["COLOR_GROUP"] == "group_only"
        assert "OPACITY_DIM" not in merged

    def test_variant_style_selects_its_layer(self) -> None:
        group = _styled_group()
        bold = group.resolve_mappings(group.variants[0], {})
        default = group.resolve_mappings(group.variants[1], {})
        assert bold.get("OPACITY_DIM") == "0.5"
        assert "OPACITY_DIM" not in default

    def test_absent_style_fields_preserve_prior_behavior(self) -> None:
        group = IconGroup(
            name="battery",
            color_mappings={"k": "v1"},
        )
        variant = Variant(
            name="battery-0",
            template=Path("/t/a.svg"),
            output=Path("/o/a.svg"),
            color_mappings={"k": "v2"},
        )
        assert group.resolve_mappings(variant, {"k": "v0", "x": "x0"}) == {
            "k": "v2",
            "x": "x0",
        }

    def test_variant_without_style_ignores_style_mappings(self) -> None:
        group = IconGroup(
            name="battery",
            color_mappings={"k": "group"},
            style_mappings={"bold": {"k": "style"}},
        )
        variant = Variant(name="v", template=Path("/t/a.svg"), output=Path("/o/a.svg"))
        assert group.resolve_mappings(variant, {}) == {"k": "group"}


class TestMappingResolutionServiceStyleLayer:
    def test_merge_three_layers(self) -> None:
        service = MappingResolutionService()
        merged = service.merge(
            {"k": "vocab", "v": "vocab"},
            {"k": "group", "g": "group"},
            {"k": "variant"},
            style_mappings={"k": "style", "s": "style"},
        )
        assert merged == {
            "k": "variant",
            "v": "vocab",
            "g": "group",
            "s": "style",
        }

    def test_merge_with_origin_reports_style(self) -> None:
        service = MappingResolutionService()
        entries = service.merge_with_origin(
            {"vocab": "v0"},
            {"group": "g0"},
            {"variant": "var0"},
            style_mappings={"style": "s0", "variant": "overridden"},
        )
        by_placeholder = {entry.placeholder: entry for entry in entries}
        assert by_placeholder["vocab"].origin is MappingOrigin.VOCABULARY
        assert by_placeholder["group"].origin is MappingOrigin.GROUP
        assert by_placeholder["style"].origin is MappingOrigin.STYLE
        assert by_placeholder["style"].token == "s0"
        assert by_placeholder["variant"].origin is MappingOrigin.VARIANT
        assert by_placeholder["variant"].token == "var0"

    def test_merge_with_origin_does_not_mutate_when_styled(self) -> None:
        service = MappingResolutionService()
        entries = service.merge_with_origin(
            None, {"k": "g"}, {}, style_mappings={"k": "s"}
        )
        assert [(e.placeholder, e.token, e.origin) for e in entries] == [
            ("k", "s", MappingOrigin.STYLE)
        ]

    def test_style_origin_absent_when_no_style_layer(self) -> None:
        service = MappingResolutionService()
        entries = service.merge_with_origin({"k": "v0"}, {}, {})
        assert entries[0].origin is MappingOrigin.VOCABULARY
        assert MappingOrigin.STYLE.value == "style"
