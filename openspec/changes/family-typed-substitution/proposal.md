# family-typed-substitution

## Why

The REQ-149 icon-workbench train turns the icon placeholder grammar into two
typed families (`dotfiles-v3` `openspec/changes/add-icon-workbench/design.md`
§3; `inputs/icon-architecture.md` §4.2): `COLOR_*` resolves to a declared role
(or `#hex`), `OPACITY_*` to a numeric literal in `0..1`. `itr` currently treats
every mapping value as a palette role behind a single `#`-prefix exception, so
an `{{OPACITY_*}}` token would either fail a scheme lookup or, under `--unsafe`,
be silently copied.

The renderer must accept the new family before the `dotfiles-assets`
schema_major 2 / validator slice lands, and its write verbs must not be able to
write a value the future validator rejects (`icon-architecture.md` §9: "the
family-typed value space must be enforced in the writers too, or `mapping set`
will accept values the validator rejects").

Evidence: today's substitution is `src/icon_templates_renderer/domain/services.py:98-125`
(one `startswith("#")` branch, every other value is a scheme key). Today's
write guard is `src/icon_templates_renderer/adapters/icon_renderer.py:46-53`
(`_validate_token`, same rule).
Verify: `rg -n "class PlaceholderSubstitutionService|def _validate_token" src/icon_templates_renderer`.

## What Changes

- Family detection by placeholder grammar: `^COLOR_[A-Z0-9_]+$`,
  `^OPACITY_[A-Z0-9_]+$`; every other name keeps today's behaviour.
- `{{COLOR_*}}`: unchanged (role via the scheme, or `#` literal pass-through).
- `{{OPACITY_*}}`: mapping value must be a numeric literal in `0..1`; the
  literal is emitted verbatim after the range check.
- Unsafe mode: an unresolved **or** invalid `OPACITY_*` token is left verbatim
  (the existing leave-token policy), never emitted as an out-of-range number.
- `mapping set` / `mapping set-default`: the same family rule is applied before
  the write, so a rejected value leaves the file byte-identical.
- `mapping show`: a valid `OPACITY_*` literal is not reported as a missing
  palette token.
- `mapping register` and `template set-placeholder` are audited (they write a
  variant row / a placeholder name, not a mapping value); no value guard is
  invented for them.
- Tests for both the render path and the write verbs; existing tests unchanged.

## Capabilities

- **New Capabilities:** `itr-substitution` - the typed value space of the
  placeholder grammar at render time and at the YAML write boundary.

- **Modified Capabilities:** none. `itr-cli`, `itr-architecture` and
  `itr-config-loading` keep their surface; v1 (`COLOR_*`-only) manifests render
  byte-identically.

## Non-goals (out of scope)

- The `dotfiles-assets` schema_major 2 + validator (slice 3).
- The ICME TypeScript mirror and the shared
  `tests/fixtures/substitution.json` (slice 4 pins the two implementations
  together; this slice must not pre-empt that fixture).
- Corpus migration, workbench GUI, surface naming, manifest producer.
- Any consumer pin bump in `dotfiles-v3` or another repo.
- Writing opacity attributes in templates: `template set-placeholder` rewrites
  an existing `fill`/`stroke` only; that is a template-editing capability
  outside this slice.

## Impact

- Modified: `src/icon_templates_renderer/domain/{enums,exceptions,services}.py`,
  `src/icon_templates_renderer/adapters/icon_renderer.py`.
- Added: `src/icon_templates_renderer/domain/tokens.py`, `docs/TOKEN-FAMILIES.md`,
  the `itr-substitution` spec delta, tests.
- Release: `pyproject.toml` + `CHANGELOG.md` bump to `0.3.0`, annotated tag
  `v0.3.0`, consumer pin handed to `dotfiles-v3` (not edited here).
