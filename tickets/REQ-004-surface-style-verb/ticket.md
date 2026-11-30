---
id: REQ-004
title: "Surface style selection verb (surface_styles write)"
kind: requirement
status: done
lane: direct
links:
  openspec: surface-style-verb
  bmad: none
worktree: .worktrees/REQ-004/
branch: ticket/REQ-004-surface-style-verb
---

# Surface style selection verb (`surface_styles` write)

## Requirement

The Icon Workbench can read `surface_styles` (per-group surface -> declared
style) but cannot write the choice: selecting a declared style is preview-only
because `itr` has no verb for it. The owner feature is "in a particular part
(bar vs panel) set either icon drawing of the category" — i.e. write
`surface_styles[surface] = style`.

`dotfiles-assets` v1.1.1 (corrected) is the contract: `surface_styles` keys are
served surfaces (`serves`/`surface`), values are declared `styles`, **any**
declared style is selectable on **any** served surface, the map is optional, and
`bar_mappings.states` is untouched.

## Out of scope

- Editing `serves`, `styles`, `surface`, variant rows or `bar_mappings.states`.
- Enforcing the retired v1.1.0 rule that a surface's selected style must be the
  style whose rows sit on that surface (the v1.1.1 correction removes it).
- Consumer pins (`dotfiles-v3/cli-tools.yaml` — reported, never edited here).
- Moving or deleting `v0.4.0`; an additive verb ships as a new tag.

## Acceptance

- [x] `itr manifest set-surface-style ICONS --group G --surface S --style X`
  writes/updates `surface_styles[S] = X` as a comment-preserving Ruamel edit.
- [x] `--unset` removes the entry (the surface falls back to `styles[0]`) and
  removes the map itself when the last entry goes.
- [x] Validations: group exists; group declares `styles`; `S` is a served
  surface; `X` is a declared style. `--style` is required unless `--unset`, and
  the two cannot be combined.
- [x] Every refusal leaves the file byte-identical and prints the reason.
- [x] Tests cover write, update, unset, every refusal, and a structural
  round-trip of the corrected contract; `bar_mappings.states` is unchanged.
- [x] Existing verbs are unchanged; `make gates` and `make build` are green;
  `v0.5.0` is tagged and merged to `main`.

## What changed

| Path | Lines | Change |
| --- | --- | --- |
| `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py` | 184-301, 445-455 | `set_surface_style` + declared-style/served-surface helpers + ordered insert |
| `src/icon_templates_renderer/cli/manifest.py` | 36-50, 172-210 | `set-surface-style` verb and options |
| `tests/unit/adapters/test_manifest_row_writer.py` | 393-598 | write/update/unset/refusal/structural suite |
| `tests/integration/test_manifest_cli_integration.py` | 309-516 | CLI threading + byte-identical refusals |
| `README.md` | 18, 46-47, 59-63 | public surface + `set-surface-style` docs |
| `CHANGELOG.md` | 9-22 | v0.5.0 notes |
| `openspec/changes/surface-style-verb/` | all | proposal/spec/design/tasks |
| `pyproject.toml`, `uv.lock` | 3 / 125 | version `0.5.0` |

## Evidence

Baseline: `main` at `c8303b3`, clean, top tag `v0.4.0`.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-004 surface-style-verb` | exit 0; `worktree=.worktrees/REQ-004/`, `branch=ticket/REQ-004-surface-style-verb` |
| writer + CLI suites | `uv run pytest tests/unit/adapters/test_manifest_row_writer.py tests/integration/test_manifest_cli_integration.py -q` | exit 0; `93 passed` |
| full gates | `make gates` | exit 0; `491 passed`, `All checks passed!`, hermetic `491 passed`, `uv lock --check` clean, docs-check clean |
| build | `make build` | exit 0; `icon_templates_renderer-0.5.0.tar.gz`, `...-0.5.0-py3-none-any.whl` |
| CI parity | `make ci-gates-parity` | exit 0; `PASS gates=[...] jobs=[...]` |
| version | `uv run itr --version` | `0.5.0 contract 0.2.0` |
| corrected corpus baseline | `python3 scripts/validate-icons.py` on `git archive v1.1.1` | exit 0; `PASS` |
| validator round-trip (flip) | `itr manifest set-surface-style .../icons.yaml --group bluetooth --surface wallpaper --style badge`, then `python3 scripts/validate-icons.py` | exit 0; `PASS`; diff is the single `wallpaper: rune` -> `wallpaper: badge` line, `bar_mappings.states` untouched |
| validator round-trip (unset) | `--surface wallpaper --unset`, `--surface dark-glass --unset`, then `python3 scripts/validate-icons.py` | exit 0; `PASS`; `surface_styles` key removed with its last entry |
| refusal (unserved surface) | `itr manifest set-surface-style ... --group network --surface dark-glass --style default` | exit 1; `is not a served surface of group 'network' (wallpaper)`; `sha256` before == after |
| refusal (undeclared style) | `... --group bluetooth --surface dark-glass --style rounded` | exit 1; `is not a declared style of group 'bluetooth' (rune, badge)`; `sha256` before == after |
| refusal (no styles) | `... --group ui --surface dark-glass --style default` | exit 1; `declares no styles axis`; `sha256` before == after |
| tag | `git tag -n3 v0.5.0` | annotated `v0.5.0` on `474e115`; `v0.4.0` untouched |
| main | `make gates` on `main` after fast-forward | exit 0; `491 passed` |
| push | `git push origin main`, `git push origin v0.5.0` | `main c8303b3..474e115`, tag created |

## Deviations

1. **The validator round-trip is recorded evidence, not a hermetic test.** The
   assets corpus lives in a sibling repo and runs its own gate; the test suite
   uses structural asserts (map contents, key order, unchanged
   `bar_mappings.states`) so `make hermetic` stays independent. The v1.1.1
   corpus round-trip was executed manually against `git archive v1.1.1` (above).
2. **`--unset` is idempotent for an absent entry.** Removing an entry that is
   not there succeeds with the file unchanged (the surface already falls back to
   `styles[0]`); it is a no-op, not a refusal. It still validates group, styles
   axis and served surface, so it cannot repair a group with no `styles`.
3. **`--unset` on an empty `surface_styles` key removes the key.** The corrected
   validator rejects an empty map, so the verb normalizes `surface_styles:` /
   `surface_styles: {}` to an absent optional field.

## Closeout

Commits on `ticket/REQ-004-surface-style-verb`: `4488154` (ticket + OpenSpec),
`fdc50df` (writer + CLI + tests + README), `474e115` (v0.5.0 release).
Annotated tag `v0.5.0` on `474e115`; fast-forward merged to `main` after
`make gates` exit 0 and pushed. Consumer pin the parent session needs:
`dotfiles-v3/dotfiles/provisioning/cli-tools.yaml` itr `tag: v0.4.0` -> `v0.5.0`.
