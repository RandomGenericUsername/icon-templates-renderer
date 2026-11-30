---
id: REQ-004
title: "Surface style selection verb (surface_styles write)"
kind: requirement
status: in-progress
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

`dotfiles-assets` v1.1.1 (being corrected in parallel) is the contract:
`surface_styles` keys are served surfaces (`serves`/`surface`), values are
declared `styles`, **any** declared style is selectable on **any** served
surface, the map is optional, and `bar_mappings.states` is untouched.

## Out of scope

- Editing `serves`, `styles`, `surface`, variant rows or `bar_mappings.states`.
- Enforcing the retired v1.1.0 rule that a surface's selected style must be the
  style whose rows sit on that surface (the v1.1.1 correction removes it).
- Consumer pins (`dotfiles-v3/cli-tools.yaml` — reported, never edited here).
- Moving or deleting `v0.4.0`; an additive verb ships as a new tag.

## Acceptance

- [ ] `itr manifest set-surface-style ICONS --group G --surface S --style X`
  writes/updates `surface_styles[S] = X` as a comment-preserving Ruamel edit.
- [ ] `--unset` removes the entry (the surface falls back to `styles[0]`) and
  removes the map itself when the last entry goes.
- [ ] Validations: group exists; group declares `styles`; `S` is a served
  surface; `X` is a declared style. `--style` is required unless `--unset`, and
  the two cannot be combined.
- [ ] Every refusal leaves the file byte-identical and prints the reason.
- [ ] Tests cover write, update, unset, every refusal, and a structural
  round-trip of the corrected contract; `bar_mappings.states` is unchanged.
- [ ] Existing verbs are unchanged; `make gates` and `make build` are green;
  `v0.5.0` is tagged and merged to `main`.

## What changed

| Path | Lines | Change |
| --- | --- | --- |
| `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py` | 123-260 | `set_surface_style` + declared-style/served-surface helpers |
| `src/icon_templates_renderer/cli/manifest.py` | 30-60, 130-190 | `set-surface-style` verb and options |
| `tests/unit/adapters/test_manifest_row_writer.py` | 389-560 | write/update/unset/refusal/structural suite |
| `tests/integration/test_manifest_cli_integration.py` | 306-500 | CLI threading + byte-identical refusals |
| `README.md` | 18, 45-60 | public surface + `set-surface-style` docs |
| `CHANGELOG.md` | 9-25 | v0.5.0 notes |
| `openspec/changes/surface-style-verb/` | all | proposal/spec/design/tasks |
| `pyproject.toml`, `uv.lock` | 3 / 125 | version `0.5.0` |

## Evidence

Baseline: `main` at `c8303b3`, clean, top tag `v0.4.0`.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-004 surface-style-verb` | exit 0; `worktree=.worktrees/REQ-004/`, `branch=ticket/REQ-004-surface-style-verb` |
| writer + CLI suites | `uv run pytest tests/unit/adapters/test_manifest_row_writer.py tests/integration/test_manifest_cli_integration.py -q` | pending |
| full gates | `make gates` | pending |
| build | `make build` | pending |
| tag | `git tag -n3 v0.5.0` | pending |

## Deviations

1. **Structural round-trip, not the assets validator.** `dotfiles-assets` is at
   tag `v1.1.0` and no `v1.1.1` commit/tag exists in the local checkout, so the
   corrected corpus is not available. The tests assert the new map, key order,
   byte-identical refusals and an unchanged `bar_mappings.states`; the validator
   round-trip is deferred until the corrected corpus lands.

## Closeout

Pending.
