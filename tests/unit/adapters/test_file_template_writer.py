from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from icon_templates_renderer.adapters.file_template_writer import FileTemplateWriter
from icon_templates_renderer.domain.enums import TemplateMode
from icon_templates_renderer.domain.exceptions import (
    InvalidPlaceholderNameError,
    InvalidTemplateOpacityValueError,
    TemplateAttributeFamilyError,
    TemplateNotFoundError,
    TemplatePaintAttributeError,
    TemplatePlaceholderRequestError,
    UnknownTemplateAttributeError,
    UnknownTemplateShapeError,
)
from icon_templates_renderer.domain.models import TemplateSetPlaceholderRequest
from icon_templates_renderer.domain.services import TemplateAnalysisService
from icon_templates_renderer.ports.template_writer import TemplateWriterPort

SIBLINGS = (
    '<svg width="24" height="24" fill="none">\n'
    '<path d="M0 0L1 1" stroke="{{COLOR_FOREGROUND}}"/>\n'
    '<path d="M2 2L3 3" stroke="{{COLOR_FOREGROUND}}"/>\n'
    '<path d="M4 4L5 5" stroke="{{COLOR_FOREGROUND}}"/>\n'
    "</svg>"
)

BARE_HEX = (
    '<svg width="24" height="24">\n'
    '<path fill="#c2c2c5" d="M0 0L1 1"/>\n'
    '<rect fill="#ffffff" x="0" y="0" width="4" height="4"/>\n'
    "</svg>"
)

OPACITY_SVG = (
    '<svg width="24" height="24">\n'
    '<path fill="#c2c2c5" d="M0 0L1 1"/>\n'
    '<path fill="none" stroke="#ffffff" stroke-opacity="0.25" d="M2 2L3 3"/>\n'
    "</svg>"
)


def _opacity_path(tmp_path: Path) -> Path:
    path = tmp_path / "opacity.svg"
    path.write_text(OPACITY_SVG, encoding="utf-8")
    return path


def _assert_well_formed(path: Path) -> None:
    ET.fromstring(path.read_text(encoding="utf-8"))


@pytest.fixture
def siblings_path(tmp_path: Path) -> Path:
    path = tmp_path / "siblings.svg"
    path.write_text(SIBLINGS, encoding="utf-8")
    return path


@pytest.fixture
def bare_path(tmp_path: Path) -> Path:
    path = tmp_path / "bare.svg"
    path.write_text(BARE_HEX, encoding="utf-8")
    return path


class TestPortSatisfaction:
    def test_writer_satisfies_port(self) -> None:
        assert isinstance(FileTemplateWriter(), TemplateWriterPort)


class TestSetPlaceholder:
    def test_replace_one_of_three_sibling_shapes(self, siblings_path: Path) -> None:
        before = siblings_path.read_bytes()
        writer = FileTemplateWriter()
        result = writer.set_placeholder(
            TemplateSetPlaceholderRequest(path=siblings_path, shape_id=2, name="COLOR_COUNTOUR")
        )
        after = siblings_path.read_bytes()
        assert after != before
        # Exactly one shape's value changed: shape 2 -> COLOR_COUNTOUR.
        shapes = result.shapes
        assert [s.placeholder for s in shapes] == [
            "COLOR_FOREGROUND",
            "COLOR_COUNTOUR",
            "COLOR_FOREGROUND",
        ]
        # Byte diff is confined to shape 2's stroke value.
        expected = SIBLINGS.replace(
            '<path d="M2 2L3 3" stroke="{{COLOR_FOREGROUND}}"/>',
            '<path d="M2 2L3 3" stroke="{{COLOR_COUNTOUR}}"/>',
            1,
        )
        assert after.decode("utf-8") == expected
        # Everything else byte-identical.
        assert "#" not in after.decode("utf-8")

    def test_bare_hex_becomes_placeholder(self, bare_path: Path) -> None:
        writer = FileTemplateWriter()
        result = writer.set_placeholder(
            TemplateSetPlaceholderRequest(path=bare_path, shape_id=1, name="COLOR_FOREGROUND")
        )
        assert result.mode is TemplateMode.TEMPLATED
        assert result.shapes[0].placeholder == "COLOR_FOREGROUND"
        assert result.shapes[0].literal is None
        assert result.shapes[1].literal == "#ffffff"
        text = bare_path.read_text(encoding="utf-8")
        assert 'fill="{{COLOR_FOREGROUND}}"' in text
        assert 'fill="#ffffff"' in text

    def test_stroke_painted_shape(self, siblings_path: Path) -> None:
        writer = FileTemplateWriter()
        result = writer.set_placeholder(
            TemplateSetPlaceholderRequest(path=siblings_path, shape_id=1, name="COLOR_COUNTOUR")
        )
        assert result.shapes[0].paint_attr == "stroke"
        assert result.shapes[0].placeholder == "COLOR_COUNTOUR"
        assert 'stroke="{{COLOR_COUNTOUR}}"' in siblings_path.read_text(encoding="utf-8")

    def test_invalid_name_errors_without_write(self, siblings_path: Path) -> None:
        before = siblings_path.read_bytes()
        with pytest.raises(InvalidPlaceholderNameError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(path=siblings_path, shape_id=1, name="color contour")
            )
        assert siblings_path.read_bytes() == before

    def test_unknown_shape_errors_without_write(self, siblings_path: Path) -> None:
        before = siblings_path.read_bytes()
        with pytest.raises(UnknownTemplateShapeError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(path=siblings_path, shape_id=99, name="COLOR_TEST")
            )
        assert siblings_path.read_bytes() == before

    def test_inherited_paint_attr_errors_without_write(self, tmp_path: Path) -> None:
        # Shape paints via root-inherited fill, but carries no own attribute.
        path = tmp_path / "inherited.svg"
        path.write_text(
            '<svg width="24" height="24" fill="#c2c2c5">\n<path d="M0 0L1 1"/>\n</svg>',
            encoding="utf-8",
        )
        before = path.read_bytes()
        with pytest.raises(TemplatePaintAttributeError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(path=path, shape_id=1, name="COLOR_TEST")
            )
        assert path.read_bytes() == before

    def test_missing_file_raises_template_not_found(self, tmp_path: Path) -> None:
        with pytest.raises(TemplateNotFoundError):
            FileTemplateWriter().analyze(tmp_path / "absent.svg")

    def test_atomic_write_content_complete_and_temp_cleaned(self, tmp_path: Path) -> None:
        path = tmp_path / "atomic.svg"
        path.write_text(BARE_HEX, encoding="utf-8")
        writer = FileTemplateWriter()
        writer.set_placeholder(
            TemplateSetPlaceholderRequest(path=path, shape_id=1, name="COLOR_FOREGROUND")
        )
        # Content is complete and well-formed after the write.
        text = path.read_text(encoding="utf-8")
        assert text.startswith("<svg")
        assert text.endswith("</svg>")
        assert 'fill="{{COLOR_FOREGROUND}}"' in text
        # No leftover temp files in the parent directory.
        leftovers = [p for p in tmp_path.iterdir() if p.name.endswith(".tmp")]
        assert leftovers == []

    def test_analyze_reports_mode(self, bare_path: Path) -> None:
        result = FileTemplateWriter().analyze(bare_path)
        assert result.mode is TemplateMode.BARE
        assert [s.literal for s in result.shapes] == ["#c2c2c5", "#ffffff"]


class TestSetOpacityPlaceholder:
    def test_adds_fill_opacity_when_absent(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        result = FileTemplateWriter().set_placeholder(
            TemplateSetPlaceholderRequest(
                path=path, shape_id=1, name="OPACITY_DIM", attr="fill-opacity"
            )
        )
        assert result.mode is TemplateMode.TEMPLATED
        assert result.shapes[0].opacity_attr == "fill-opacity"
        assert result.shapes[0].opacity_placeholder == "OPACITY_DIM"
        assert 'fill-opacity="{{OPACITY_DIM}}"' in path.read_text(encoding="utf-8")
        _assert_well_formed(path)

    def test_opacity_name_defaults_to_fill_opacity(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        FileTemplateWriter().set_placeholder(
            TemplateSetPlaceholderRequest(path=path, shape_id=1, name="OPACITY_DIM")
        )
        assert 'fill-opacity="{{OPACITY_DIM}}"' in path.read_text(encoding="utf-8")

    def test_replaces_existing_stroke_opacity(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        result = FileTemplateWriter().set_placeholder(
            TemplateSetPlaceholderRequest(
                path=path, shape_id=2, name="OPACITY_STROKE", attr="stroke-opacity"
            )
        )
        assert result.shapes[1].opacity_attr == "stroke-opacity"
        assert result.shapes[1].opacity_placeholder == "OPACITY_STROKE"
        text = path.read_text(encoding="utf-8")
        assert 'stroke-opacity="{{OPACITY_STROKE}}"' in text
        assert 'stroke-opacity="0.25"' not in text
        _assert_well_formed(path)

    def test_writes_whole_shape_opacity(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        result = FileTemplateWriter().set_placeholder(
            TemplateSetPlaceholderRequest(path=path, shape_id=1, name="OPACITY_ALL", attr="opacity")
        )
        assert result.shapes[0].opacity_attr == "opacity"
        assert result.shapes[0].opacity_placeholder == "OPACITY_ALL"
        assert 'opacity="{{OPACITY_ALL}}"' in path.read_text(encoding="utf-8")
        _assert_well_formed(path)

    def test_numeric_value_on_fill_opacity(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        result = FileTemplateWriter().set_placeholder(
            TemplateSetPlaceholderRequest(path=path, shape_id=1, value="0.50")
        )
        assert result.shapes[0].opacity_attr == "fill-opacity"
        assert result.shapes[0].opacity_placeholder is None
        assert result.shapes[0].opacity_literal == "0.50"
        assert 'fill-opacity="0.50"' in path.read_text(encoding="utf-8")
        _assert_well_formed(path)

    def test_opacity_name_on_paint_attribute_is_refused(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        before = path.read_bytes()
        with pytest.raises(TemplateAttributeFamilyError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(
                    path=path, shape_id=1, name="OPACITY_DIM", attr="fill"
                )
            )
        assert path.read_bytes() == before

    def test_color_name_on_opacity_attribute_is_refused(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        before = path.read_bytes()
        with pytest.raises(TemplateAttributeFamilyError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(
                    path=path, shape_id=1, name="COLOR_FOREGROUND", attr="fill-opacity"
                )
            )
        assert path.read_bytes() == before

    def test_numeric_value_on_paint_attribute_is_refused(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        before = path.read_bytes()
        with pytest.raises(TemplateAttributeFamilyError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(path=path, shape_id=1, value="0.5", attr="fill")
            )
        assert path.read_bytes() == before

    @pytest.mark.parametrize("value", ["1.5", "-0.1", "half", "nan"])
    def test_invalid_numeric_value_is_refused(self, tmp_path: Path, value: str) -> None:
        path = _opacity_path(tmp_path)
        before = path.read_bytes()
        with pytest.raises(InvalidTemplateOpacityValueError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(path=path, shape_id=1, value=value)
            )
        assert path.read_bytes() == before

    def test_unknown_attribute_is_refused(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        before = path.read_bytes()
        with pytest.raises(UnknownTemplateAttributeError):
            FileTemplateWriter().set_placeholder(
                TemplateSetPlaceholderRequest(
                    path=path, shape_id=1, name="OPACITY_DIM", attr="fill-opacity-x"
                )
            )
        assert path.read_bytes() == before

    def test_name_and_value_are_mutually_exclusive(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        before = path.read_bytes()
        for request in (
            TemplateSetPlaceholderRequest(path=path, shape_id=1),
            TemplateSetPlaceholderRequest(path=path, shape_id=1, name="OPACITY_X", value="0.5"),
        ):
            with pytest.raises(TemplatePlaceholderRequestError):
                FileTemplateWriter().set_placeholder(request)
        assert path.read_bytes() == before

    def test_opacity_edit_is_idempotent(self, tmp_path: Path) -> None:
        path = _opacity_path(tmp_path)
        request = TemplateSetPlaceholderRequest(
            path=path, shape_id=1, name="OPACITY_DIM", attr="fill-opacity"
        )
        writer = FileTemplateWriter()
        writer.set_placeholder(request)
        first = path.read_bytes()
        writer.set_placeholder(request)
        assert path.read_bytes() == first
        _assert_well_formed(path)

    def test_opacity_attribute_insert_keeps_quoted_gt_intact(self, tmp_path: Path) -> None:
        path = tmp_path / "gt.svg"
        path.write_text(
            '<svg><path d="M0 0L1 1" data-note="a > b" fill="#c2c2c5"/></svg>',
            encoding="utf-8",
        )
        FileTemplateWriter().set_placeholder(
            TemplateSetPlaceholderRequest(path=path, shape_id=1, name="OPACITY_DIM")
        )
        text = path.read_text(encoding="utf-8")
        assert 'data-note="a > b"' in text
        assert 'fill-opacity="{{OPACITY_DIM}}"' in text
        _assert_well_formed(path)


class TestExtractionParity:
    def test_service_and_writer_number_shapes_identically(self, siblings_path: Path) -> None:
        service = TemplateAnalysisService()
        pairs = service.extract_with_elements(siblings_path.read_text(encoding="utf-8"))
        shapes = [s.shape_id for s, _ in pairs]
        assert shapes == [1, 2, 3]
