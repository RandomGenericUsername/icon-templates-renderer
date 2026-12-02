from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from icon_templates_renderer.domain.enums import TokenFamily
from icon_templates_renderer.domain.exceptions import (
    InvalidTemplateOpacityValueError,
    TemplateAttributeFamilyError,
    TemplateNotFoundError,
    TemplatePaintAttributeError,
    TemplatePlaceholderRequestError,
    UnknownTemplateAttributeError,
    UnknownTemplateShapeError,
)
from icon_templates_renderer.domain.models import (
    TemplateAnalysis,
    TemplateScanEntry,
    TemplateSetPlaceholderRequest,
    TemplateShape,
)
from icon_templates_renderer.domain.services import (
    OPACITY_ATTRS,
    PAINT_ATTRS,
    TEMPLATE_ATTRS,
    TemplateAnalysisService,
    attr_value,
    validate_placeholder_name,
)
from icon_templates_renderer.domain.tokens import parse_opacity_literal, token_family


class FileTemplateWriter:
    """Raw string-surgery template writes: analyze + single-shape placeholder assignment.

    Mirrors the GUI extractor for shape numbering and root paint inheritance.
    Writes are byte-preserving outside the edited attribute and atomic (temp
    file + rename) so an interrupted write never truncates a template.
    """

    def __init__(self, service: TemplateAnalysisService | None = None) -> None:
        self._service = service or TemplateAnalysisService()

    def analyze(self, path: Path) -> TemplateAnalysis:
        body = self._read(path)
        shapes = self._service.analyze(body)
        return TemplateAnalysis(path=path, mode=self._service.classify(shapes), shapes=shapes)

    def scan(self, root: Path) -> list[TemplateScanEntry]:
        if not root.is_dir():
            raise TemplateNotFoundError(root)
        entries: list[TemplateScanEntry] = []
        for path in sorted(root.rglob("*.svg")):
            try:
                body = self._read(path)
            except TemplateNotFoundError:
                continue
            shapes = self._service.analyze(body)
            entries.append(TemplateScanEntry(path=path, mode=self._service.classify(shapes)))
        return entries

    def set_placeholder(self, request: TemplateSetPlaceholderRequest) -> TemplateAnalysis:
        if (request.name is None) == (request.value is None):
            raise TemplatePlaceholderRequestError()
        if request.name is not None:
            validate_placeholder_name(request.name)

        body = self._read(request.path)
        pairs = self._service.extract_with_elements(body)
        target = next(
            ((shape, element) for shape, element in pairs if shape.shape_id == request.shape_id),
            None,
        )
        if target is None:
            raise UnknownTemplateShapeError(request.shape_id, request.path)
        shape, element = target

        attr, value = self._resolve_target(request, shape)
        if attr in OPACITY_ATTRS:
            # An opacity attribute is allowed to be absent (the dimmed-arc case):
            # insert it into the opening tag, or replace an existing value.
            new_element = self._set_or_add_attr_value(element, attr, value)
        else:
            if attr_value(element, attr) is None:
                raise TemplatePaintAttributeError(request.shape_id, attr, request.path)
            new_element = self._set_attr_value(element, attr, value)

        new_text = body.replace(element, new_element, 1)
        self._atomic_write(request.path, new_text)
        return self.analyze(request.path)

    @staticmethod
    def _resolve_target(
        request: TemplateSetPlaceholderRequest, shape: TemplateShape
    ) -> tuple[str, str]:
        """Return ``(attribute, svg value)`` after family/attribute validation."""
        opacity_family = request.value is not None or (
            request.name is not None and token_family(request.name) is TokenFamily.OPACITY
        )
        if request.value is not None and parse_opacity_literal(request.value) is None:
            raise InvalidTemplateOpacityValueError(request.value)

        allowed = OPACITY_ATTRS if opacity_family else PAINT_ATTRS
        family_label = "an OPACITY placeholder" if opacity_family else "a non-opacity placeholder"
        if request.attr is None:
            attr = "fill-opacity" if opacity_family else shape.paint_attr
        else:
            attr = request.attr
            if attr not in TEMPLATE_ATTRS:
                raise UnknownTemplateAttributeError(attr, TEMPLATE_ATTRS)
            if attr not in allowed:
                raise TemplateAttributeFamilyError(attr, family_label, allowed)

        value = f"{{{{{request.name}}}}}" if request.name is not None else request.value
        assert value is not None  # narrowed by the exactly-one check in set_placeholder
        return attr, value

    @staticmethod
    def _set_attr_value(element: str, attr: str, value: str) -> str:
        pattern = re.compile(rf'(?<![\w-])({re.escape(attr)}\s*=\s*")([^"]*)(")')

        def repl(match: re.Match[str]) -> str:
            return match.group(1) + value + match.group(3)

        return pattern.sub(repl, element, count=1)

    @classmethod
    def _set_or_add_attr_value(cls, element: str, attr: str, value: str) -> str:
        if attr_value(element, attr) is not None:
            return cls._set_attr_value(element, attr, value)
        end = cls._opening_tag_end(element)
        insert_at = end - 1 if end > 0 and element[end - 1] == "/" else end
        head = element[:insert_at]
        separator = "" if head.endswith((" ", "\t", "\n", "\r")) else " "
        return f'{head}{separator}{attr}="{value}"{element[insert_at:]}'

    @staticmethod
    def _opening_tag_end(element: str) -> int:
        """Index of the ``>`` ending the opening tag, ignoring quoted values."""
        quote: str | None = None
        for index, char in enumerate(element):
            if quote is not None:
                if char == quote:
                    quote = None
            elif char in "\"'":
                quote = char
            elif char == ">":
                return index
        raise ValueError(f"unterminated shape element: {element[:40]!r}")

    @staticmethod
    def _read(path: Path) -> str:
        try:
            # newline="" preserves CRLF/LF exactly so a rewrite is byte-identical
            # outside the edited attribute (universal-newline translation would
            # silently normalize line endings).
            with path.open("r", encoding="utf-8", newline="") as handle:
                return handle.read()
        except OSError:
            raise TemplateNotFoundError(path) from None

    @staticmethod
    def _atomic_write(path: Path, text: str) -> None:
        tmp: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=path.parent,
                delete=False,
                mode="w",
                encoding="utf-8",
                newline="",
            ) as handle:
                tmp = handle.name
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, path)
        except BaseException:
            if tmp is not None:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
            raise
