# Changelog

Notable changes to the `icon-templates-renderer` repo. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow the git tags
(`vMAJOR.MINOR.PATCH`, annotated, never moved).

## [0.7.5] - 2026-12-21

### Added

- `mapping set` / `mapping unset` accept `--style STYLE` to author the
  schema_major 3 persistent style layer `group.style_mappings[STYLE][TOKEN]`
  (mutually exclusive with `--variant`; requires a declared style; refuses
  reserved surface ink `COLOR_FOREGROUND` / `COLOR_JOIN`). Unset drops an
  emptied style map and an emptied `style_mappings` map.
- `MappingResolutionService` and `IconGroup.resolve_mappings` merge
  `defaults < group < style_mappings[variant.style] < variant`; `mapping show`
  reports origin `style`.
- Config loader/schema parse `styles`, `style_mappings` and variant `style`, and
  validate style keys, token/value forms and reserved ink. Absent keys preserve
  prior behavior.

## [0.6.1] - 2026-12-05

### Added

- `itr mapping unset ICONS --icon GROUP --placeholder TOKEN [--variant VARIANT]`
  removes a group pin or a single variant override (REQ-006). An emptied
  `color_mappings` map is dropped, an unknown group/variant/placeholder is a
  named error that writes nothing, and `--dry-run` / `--diff` match
  `mapping set`. The edit is a comment-preserving Ruamel round-trip.

## [0.6.0] - 2026-12-02

### Added

- `itr template set-placeholder` can write an `{{OPACITY_*}}` token to
  `fill-opacity`, `stroke-opacity` or `opacity` on a chosen shape (REQ-005).
  `--attr` selects the attribute; the opacity default is `fill-opacity`, and a
  missing attribute is added to the opening tag. `--value 0..1` writes the same
  validated numeric literal the renderer accepts. An OPACITY token on a paint
  attribute (or a COLOR token/numeric value on an opacity attribute) is refused
  without a write.
- `template analyze` reports `opacity_attr` / `opacity_placeholder` /
  `opacity_literal` per shape, and classifies an opacity-only template as
  `templated`.

### Changed

- `set-placeholder` no longer writes an `OPACITY_*` name into `fill`/`stroke`
  (that produced invalid art). The COLOR path and the existing mapping verbs
  are unchanged.

## [0.5.0] - 2026-11-29

Surface style selection for the schema_major 2 icons contract (REQ-004, the
`ags-icme` Icon Workbench follow-up). Existing verbs are unchanged.

### Added

- `itr manifest set-surface-style ICONS --group G --surface S --style X` writes
  `surface_styles[S] = X` as a comment-preserving Ruamel edit. The group must
  declare `styles`, `S` must be a served surface, and `X` must be a declared
  style; under the corrected v1.1.1 contract any declared style is selectable on
  any served surface. `bar_mappings.states` is never touched.
- `--unset` removes the entry so the surface falls back to `styles[0]`, and
  removes the `surface_styles` mapping when its last entry goes.
- Refusals (unknown group, group without `styles`, unserved surface, undeclared
  style, `--style` with `--unset`, missing `--style`) leave the file
  byte-identical and print the reason.

## [0.4.0] - 2026-11-29

Manifest row verbs for the schema_major 2 icons contract (REQ-003, the
`ags-icme` Icon Workbench follow-up). Existing verbs are unchanged.

### Added

- `itr manifest add-group` creates a category row (`surface`, `serves`, an empty
  `variants` list); surfaces are the three schema classes and `serves` defaults
  to `[surface]`.
- `itr manifest add-style` declares a style on a group. An unstyled group gains
  `[default, <new>]` and its existing rows are stamped `style: default`, so the
  result stays valid for the styled-group rule.
- `itr manifest add-variant` writes one `state x style` row (`name`, `state`,
  `style`, `template`, `output`, optional `color_mappings`). Style is required
  and declared for a styled group, refused for an unstyled one; `(state, style)`
  and the variant name are unique; template/output shapes are checked.
- `itr manifest delete-variant` removes an unmapped row and refuses a variant
  named by `bar_mappings.states`, naming the mapped states.
- `--mapping TOKEN=VALUE` on `add-group` / `add-variant` applies the family-typed
  value guard: `COLOR_*` is a role or `#rrggbb`, `OPACITY_*` is a numeric
  literal in `0..1`; `--vocabulary` additionally requires declared roles.
- `domain/manifest.py` carries the surface/style/state/output/role grammars
  mirrored from the `dotfiles-assets` validator.

### Changed

- The new `manifest` sub-app owns row shapes; `mapping` keeps token values and
  `register`. No existing verb changes.

## [0.3.2] - 2026-11-27

Release hygiene for the v0.3.1 follow-up.

### Changed

- The `itr-substitution` spec splits the numeric-family requirement into the
  render rule and the loader's unquoted-scalar rule, so
  `openspec validate family-typed-substitution --strict` is clean. No runtime
  or CLI behaviour change.

## [0.3.1] - 2026-11-27

Follow-up fix for the v0.3.0 family-typed substitution release.

### Fixed

- An unquoted YAML numeric `OPACITY_*` value (`OPACITY_BAR_1: 0.5`) is accepted
  and normalized to its text form by the config loader. Previously the pydantic
  string type rejected the numeric scalar with a traceback. Quoted literals
  still preserve their spelling.

## [0.3.0] - 2026-11-27

Family-typed placeholder substitution and family-aware mapping writes (REQ-002, slice 2 of the
`dotfiles-v3` REQ-149 icon-workbench train).

### Added

- `{{OPACITY_*}}` placeholders resolve to a numeric literal in `0..1`, emitted verbatim after a
  strict-literal + range check; `{{COLOR_*}}` keeps the role / `#hex` rule and every other name
  keeps the v1 rule (`domain/tokens.py`, `PlaceholderSubstitutionService`).
- `mapping set` / `mapping set-default` validate the value by the placeholder family before
  writing: `OPACITY_*` must be `0..1`, `COLOR_*` must be a role or `#rrggbb`. A rejected value
  leaves the file byte-identical. `--unsafe` remains the explicit bypass.
- `mapping show` no longer reports a valid `OPACITY_*` literal as a missing palette token.
- `docs/TOKEN-FAMILIES.md` and the `itr-substitution` spec record the unsafe-mode decision for
  numeric families: an unresolved or invalid token is left verbatim, never emitted out of range.

### Changed

- `template set-placeholder` and `mapping register` are audited as name-only writers; both family
  names are accepted where a name is written, and neither gains a value guard because neither
  writes a mapping value.

### Notes

- No corpus/schema change in this repo: the `dotfiles-assets` schema_major 2 slice and the ICME
  TypeScript mirror remain separate slices. The shared ICME fixture is not modified here.

## [0.2.0] - 2026-10-21

Contract re-pin release. No render/list/validate/mapping/template behaviour changes.

### Changed

- `cli-invocation-contract` (`contracts`) re-pinned `v0.1.0` → `v0.2.0` (annotated tag object
  `442fb9abdc73fa109115ba804911a10af9f4cad1`, peeled commit
  `c6c3ab5d523d06210f8e87535c464d3190d005c0`): `CONTRACT_VERSION = "0.2.0"`, `DATA_VERSION = 2`.
  `uv.lock` records the peeled commit.
- The `clis.itr` invocation record now requires `ICON_RENDERER__TEMPLATES__DIR` and injects it
  from `{templates_dir}`. The **runtime** sets that variable; `itr` already reads it
  (`--template-dir` > `ICON_RENDERER__TEMPLATES__DIR` > `settings.toml` > discovery), so no CLI
  code changed.
- `itr --version` now prints `0.2.0 contract 0.2.0`; `tests/unit/cli/test_version_flag.py`
  compares against `CONTRACT_VERSION` (imported, never re-typed) and asserts the pinned contract
  is `0.2.0` / data shape `2`.
- `README.md` version, consumer-pin and sibling-pin references updated to `v0.2.0`.

## [0.1.0] - 2026-10-20

First release. The package content is the in-tree `src/cli-tools/icon-templates-renderer`
package (version `0.1.0` there) imported with `git subtree split`, history preserved; the
version continues at `0.1.0` (spine AD-9: versions never move backwards).

### Added

- Repo harness copied byte-for-byte from `mu`: `scripts/worktree-guard.sh`, `skills-lock.json`,
  `_bmad/`, `.agents/skills/`, `.opencode/`, `tickets/_template/`, `tickets/_fixtures/`,
  `tickets/LIFECYCLE.md`.
- `Makefile` fresh-clone verbs (`sync`, `test`, `test-all`, `lint`, `format`, `check`, `hermetic`,
  `lock-check`, `docs-check`, `gates`, `gates-ci`, `build`, `install`, `clean`,
  `ci-gates-parity`), `.github/workflows/gates.yml`, `scripts/ci-gates-parity.py`.
- MIT `LICENSE`, `README.md`, `AGENTS.md`, `CLAUDE.md` symlink, ticket `REQ-001-repo-birth`,
  the OpenSpec change `repo-birth`, and the imported capability specs `itr-architecture`,
  `itr-cli`, `itr-config-loading`.

### Changed

- `pyproject.toml`: release metadata (`readme`, `license`, `license-files`, classifiers),
  `hatchling>=1.27`, an sdist `only-include` list so the harness trees stay out of the artifact,
  explicit compatibility ranges for the three sibling dependencies, and a dev group carrying
  `pytest`, `pytest-cov` and `ruff`.
- Sibling dependencies are consumed as immutable git tags (spine AD-3): `cli-output` `v0.1.0`,
  `config-assembler-engine` `v0.1.0`, `cli-invocation-contract` (`contracts`) `v0.1.0`.
  `uv.lock` records the resolved commits.
- `make lint` covers `src/` and `tests/` (the imported in-tree Makefile scope).

### Notes

- `itr` remains pure Python: no container mode, no Dockerfile, no image-build verb, and no
  `oci-runtime` dependency (spine AD-7).
- Suite: 288 tests, green in the ambient and hermetic environments.
