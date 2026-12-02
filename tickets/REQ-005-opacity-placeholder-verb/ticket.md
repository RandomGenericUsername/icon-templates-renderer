---
id: REQ-005
title: "Opacity placeholder authoring on template shapes"
kind: requirement
status: done
lane: direct
links:
  openspec: opacity-placeholder-verb
  bmad: none
worktree: .worktrees/REQ-005/
branch: ticket/REQ-005-opacity-placeholder-verb
---

# Opacity placeholder authoring on template shapes

## Requirement

The Icon Workbench can add a `COLOR_*` placeholder to a shape, but the consumer
manifest program needs to add an opacity placeholder (a dimmed arc) and `itr`
has no way to write `{{OPACITY_*}}` into an SVG opacity attribute. Extend
`itr template set-placeholder` (and the `FileTemplateWriter.set_placeholder`
port) so it can target `fill-opacity`, `stroke-opacity` or `opacity` for a
chosen shape. `COLOR_*` behaviour (default `fill`/`stroke` paint attribute)
must stay unchanged.

## Out of scope

- Rendering semantics: `{{OPACITY_*}}` already resolves to a numeric literal in
  `0..1`; this ticket only authors the attribute in a template.
- Editing the icons YAML / `color_mappings` (the bench uses `mapping set`).
- Consumer pins (`dotfiles-v3/dotfiles/provisioning/cli-tools.yaml` — reported,
  never edited here).

## Acceptance

- [x] `itr template set-placeholder SVG --shape N --name OPACITY_X
      [--attr fill-opacity|stroke-opacity|opacity]` writes
      `ATTR="{{OPACITY_X}}"` on the chosen shape; the default attribute is
      `fill-opacity`.
- [x] `--value 0..1` writes a validated numeric literal to the chosen opacity
      attribute (default `fill-opacity`); an out-of-range or non-numeric value
      is refused without a write.
- [x] `--attr` selects the target for a `COLOR_*` token too (`fill`/`stroke`),
      and the no-`--attr` path keeps the existing inferred paint behaviour.
- [x] An `OPACITY_*` token on `fill`/`stroke` is refused, a `COLOR_*` token (or
      a numeric value) on `fill-opacity`/`stroke-opacity`/`opacity` is refused,
      and every refusal leaves the file byte-identical.
- [x] Re-running the same edit is idempotent, the file stays well-formed XML,
      and `template analyze` reports the opacity attribute/placeholder so the
      edit is visible.
- [x] Existing mapping verbs and COLOR template writes are unchanged; new
      library + CLI tests cover fill/stroke/opacity, both refusals, numeric
      values, idempotence and XML validity.
- [x] `make gates` and `make build` are green; `v0.6.0` is tagged and merged to
      `main`.

## What changed

| Path | Change |
| --- | --- |
| `src/icon_templates_renderer/domain/models.py` | request gains `attr`/`value`; shape gains opacity fields |
| `src/icon_templates_renderer/domain/services.py` | opacity attribute extraction + classification |
| `src/icon_templates_renderer/domain/exceptions.py` | attribute-family / opacity-value refusals |
| `src/icon_templates_renderer/adapters/file_template_writer.py` | attr selection, add-or-replace, numeric value |
| `src/icon_templates_renderer/cli/template.py` | `--attr` / `--value`; optional `--name` |
| `src/icon_templates_renderer/adapters/output/projectors.py` | opacity fields in analyze output |
| `tests/unit/adapters/test_file_template_writer.py`, `tests/unit/domain/test_template_analysis.py`, `tests/test_template_cli_integration.py` | coverage |
| `README.md`, `docs/TOKEN-FAMILIES.md`, `CHANGELOG.md` | docs |

## Evidence

Baseline: `main` at `0aed772` (top tag `v0.5.0`), clean.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-005 opacity-placeholder-verb` | exit 0; `worktree=.worktrees/REQ-005/`, `branch=ticket/REQ-005-opacity-placeholder-verb` |
| baseline suite | prior release gate (`v0.5.0`) | `491 passed` (REQ-004 closeout) |
| targeted suite | `uv run pytest tests/unit/adapters/test_file_template_writer.py tests/unit/domain/test_template_analysis.py tests/test_template_cli_integration.py -q` | exit 0; `55 passed` |
| full gates | `make gates` | exit 0; `516 passed`, lint clean, hermetic `516 passed`, lock-check clean, docs-check clean |
| build | `make build` | exit 0; `icon_templates_renderer-0.6.0.tar.gz`, `...-0.6.0-py3-none-any.whl` |
| version | `uv run itr --version` | `0.6.0 contract 0.2.0` |
| CI parity | `make ci-gates-parity` | exit 0; `PASS gates=[...] jobs=[...]` |
| live CLI edit | `set-placeholder --name OPACITY_DIM`, `--name OPACITY_STROKE --attr stroke-opacity`, `--value 0.5 --attr opacity` | exit 0; `fill-opacity="{{OPACITY_DIM}}"`, `stroke-opacity="{{OPACITY_STROKE}}"`, `opacity="0.5"` |
| refusal | `--name OPACITY_BAD --attr fill` | exit 1; `Attribute 'fill' cannot carry an OPACITY placeholder; use one of: opacity, fill-opacity, stroke-opacity.` |
| XML validity | `python3 -c 'xml.etree.ElementTree.parse(...)'` | `xml: well-formed` |
| tag | `git rev-parse v0.6.0^{commit}` | `741785aacddf1d76e86dbbb7b291caf15bb7684f` |

## Deviations

1. **`OPACITY_*` no longer writes to a paint attribute.** The pre-v0.6.0
   `set-placeholder` accepted any `[A-Z][A-Z0-9_]*` name and wrote it into
   `fill`/`stroke` (asserted by the old
   `test_opacity_family_name_accepted`). That produced invalid art
   (`fill="{{OPACITY_BAR_1}}"`); the verb now routes OPACITY names to an
   opacity attribute and refuses a paint target. This is the requested
   behaviour, not a COLOR regression.
2. **No contract-string bump.** `--version` remains
   `<package> contract 0.2.0`; the `cli-invocation-contract` pin is unchanged,
   so the engine's `contract 0.2.0` check is unaffected.

## Closeout

Commits on `ticket/REQ-005-opacity-placeholder-verb`: `973b60c` (ticket +
OpenSpec), `db2f18d` (writer + CLI + tests + docs), `741785a` (v0.6.0 release).
Annotated tag `v0.6.0` on `741785a`; consumer pin the parent session needs:
`dotfiles-v3/dotfiles/provisioning/cli-tools.yaml` itr `tag: v0.5.0` -> `v0.6.0`.
The invocation contract stays `0.2.0` (`0.6.0 contract 0.2.0`), so the engine's
`contract 0.2.0` mirror check needs no change.
