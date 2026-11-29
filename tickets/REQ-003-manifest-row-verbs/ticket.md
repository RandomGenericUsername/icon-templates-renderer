---
id: REQ-003
title: "Manifest row verbs: style, category and guarded delete (schema_major 2)"
kind: requirement
status: done
lane: direct
links:
  openspec: manifest-row-verbs
  bmad: none
worktree: .worktrees/REQ-003/
branch: ticket/REQ-003-manifest-row-verbs
---

# Manifest row verbs: style, category and guarded delete (schema_major 2)

## Requirement

The Icon Workbench (`ags-icme` v0.8.0) can write variant placeholder pins and
imported templates, but its staged `icons.yaml` rows for a created style, a
style-art variant, a new category and a delete hit `UnsupportedRowError` before
any write because `itr` has no manifest row verbs for them. This slice adds the
missing Python-owned YAML verbs (`mapping set` / `register` stay unchanged), per
the composition rule D5: the GUI shells out, Python owns YAML.

`dotfiles-assets` v1.0.0 (`schema_major 2`) is the contract: a group declares
`surface` + `serves` (+ optional `styles`), a variant row is `state x style`,
and `bar_mappings.states` is the fixed state -> variant selector that makes a
mapped variant non-deletable.

## Out of scope

- Editing `bar_mappings.states` (a fixed resolution table, not an editing
  surface), variant `surface` overrides, template file bytes, `ROLE-MIGRATION.md`
  coverage, and any pin in `dotfiles-v3`.
- Moving or deleting `v0.3.2`; a defect ships as a new tag.

## Acceptance

- [x] `itr manifest add-style` appends a style to a group; an unstyled group
  gains `styles: [default, <new>]` and its existing rows are stamped
  `style: default` so the result stays schema-valid.
- [x] `itr manifest add-variant` writes a row (`name`, `state`, `style`,
  `template`, `output`, optional `color_mappings`); style is required for a
  styled group and refused for an unstyled one; `(state, style)` is unique.
- [x] `itr manifest add-group` writes a category row (`surface`, `serves`,
  `variants: []`); invalid surfaces and a `serves` list missing `surface` are
  refused.
- [x] `itr manifest delete-variant` removes an unmapped row and refuses a
  variant named by `bar_mappings.states`; every refusal leaves the file
  byte-identical.
- [x] Written token maps are family-typed: `COLOR_*` is a role or `#rrggbb`
  (declared-role membership when `--vocabulary` is given), `OPACITY_*` is a
  numeric literal in `[0, 1]`; no invalid value can be written.
- [x] Tests cover the happy paths, every refusal, and a structural round-trip;
  `make gates` and `make build` are green; `v0.4.0` is tagged and merged to
  `main`.

## What changed

| Path | Lines | Change |
| --- | --- | --- |
| `src/icon_templates_renderer/domain/manifest.py` | 1-200 | surface/style/state/output/role grammars + family-typed token-map guard |
| `src/icon_templates_renderer/domain/exceptions.py` | 112-145 | duplicate-entry, invalid-field, mapped-variant-delete errors |
| `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py` | 123-320 | `add_group`, `add_style`, `add_variant_row`, `delete_variant` |
| `src/icon_templates_renderer/cli/manifest.py` | 1-216 | the four `manifest` verbs, `--mapping`, `--vocabulary` |
| `src/icon_templates_renderer/cli/main.py` | 10, 107-109 | register the `manifest` sub-app |
| `tests/unit/adapters/test_manifest_row_writer.py` | 1-389 | happy/refusal/round-trip writer suite (49 cases) |
| `tests/integration/test_manifest_cli_integration.py` | 1-306 | CLI threading + byte-identical refusals (12 cases) |
| `tests/unit/domain/test_exceptions.py` | 1-45 | the three new errors |
| `README.md` | 18, 33-61 | public surface + manifest-row section |
| `CHANGELOG.md` | 7-33 | v0.4.0 notes |
| `openspec/changes/manifest-row-verbs/` | all | proposal/spec/design/tasks |
| `pyproject.toml`, `uv.lock` | 3 / 125 | version `0.4.0` |

## Evidence

Baseline: `main` at `415172b`, clean, top tag `v0.3.2`.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-003 manifest-row-verbs` | exit 0; `worktree=.worktrees/REQ-003/`, `branch=ticket/REQ-003-manifest-row-verbs` |
| writer suite | `uv run pytest tests/unit/adapters/test_manifest_row_writer.py -q` | exit 0; `49 passed` |
| CLI suite | `uv run pytest tests/integration/test_manifest_cli_integration.py -q` | exit 0; `12 passed` |
| full gates | `make gates` | exit 0; `459 passed`, `All checks passed!`, hermetic `459 passed`, `uv lock --check` clean, docs-check clean |
| build | `make build` | exit 0; `icon_templates_renderer-0.4.0.tar.gz`, `...-0.4.0-py3-none-any.whl` |
| CI parity | `make ci-gates-parity` | exit 0; `PASS gates=[...] jobs=[...]` |
| version | `uv run itr --version` | `0.4.0 contract 0.2.0` |
| schema round-trip | `python3 scripts/validate-icons.py` on a `dotfiles-assets` v1.0.0 archive copy after `add-style ui bold`, `delete-variant network wifi-full-bold`, `add-group clock`, `add-variant clock clock-12` (+ copied template and one proposal line) | exit 0; `PASS -- ... every COLOR_*/OPACITY_* token is declared and typed ...` |
| mapped delete refusal | `itr manifest add-style ... --group battery --style bold` (same archive copy) | exit 1; names the mismatched state table; `sha256` before == after |
| tag | `git tag -n3 v0.4.0` | annotated `v0.4.0` on `9e341cd`; `v0.3.2` untouched |

## Deviations

1. **A new `manifest` sub-app rather than new `mapping` verbs.** `mapping`
   owns token values; row shapes are the schema_major 2 manifest surface. All
   existing verbs are byte-for-byte unchanged.
2. **`add-group` writes `variants: []`.** A category exists before its first
   art; the workbench stages the category then the variant. The assets
   validator requires a non-empty variant list, so a bare category is an
   intermediate row, not a shippable corpus until `add-variant` runs (the
   round-trip above validates after both rows).
3. **`add-style` refuses a group whose `bar_mappings.states` keys differ from
   the states its rows draw.** Styling such a group makes the validator require
   a state-table entry per state; rewriting the consumer state table is out of
   scope. The refusal names the mismatched states and leaves the file
   unchanged. Groups with no state table (e.g. `ui`) or an already-consistent
   table are unaffected.
4. **`--mapping TOKEN=VALUE` and `--vocabulary` are new options.** Without a
   mapping write these verbs would have no value field to family-check; the
   options keep the family guard real and are confined to the new verbs.

## Closeout

Commits on `ticket/REQ-003-manifest-row-verbs`: `93e0246` (ticket + index),
`d220698` (OpenSpec state-table guard), `1e365cb` (writer + CLI + tests +
README), `9e341cd` (v0.4.0). Annotated tag `v0.4.0` on `9e341cd`;
fast-forward merged to `main` after `make gates` exit 0. Consumer pin the
parent session needs: `dotfiles-v3/dotfiles/provisioning/cli-tools.yaml` itr
`tag: v0.3.2` -> `v0.4.0`.

