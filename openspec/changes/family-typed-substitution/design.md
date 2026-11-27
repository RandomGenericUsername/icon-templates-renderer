# Design — family-typed substitution

Source contract: `dotfiles-v3`
`openspec/changes/add-icon-workbench/design.md` §3 and §8 item 2;
`inputs/icon-architecture.md` §4.2 (renderer), §8 (unsafe-mode decision), §9
(writing verbs).

## Decisions

### D1. Family is derived from the placeholder name, not a manifest field

The v2 grammar is name-shaped: `^COLOR_[A-Z0-9_]+$` -> role / `#hex`,
`^OPACITY_[A-Z0-9_]+$` -> number. The v1 manifest has no family field, so a
name-derived rule keeps every existing mapping readable without a schema
migration in this repo. A declared `families:` block was rejected: it would let
the name and the declared family disagree, and a validator would then need a
precedence rule for no benefit.

Consequence: any name outside the two regexes (e.g. `FG`, `COLOR_foo`,
`OPACITY_`) keeps today's behaviour (scheme-key lookup / `#` pass-through).
This is what keeps the v1 suite and the shared ICME fixture green.

Evidence: grammar in `design.md` §3; today's name handling in
`domain/services.py:98-125`.
Verify: `uv run pytest tests/unit/domain/test_substitution_agreement.py -q`.

### D2. An `OPACITY_*` value is parsed strictly and emitted verbatim

Accepted shape: optional sign, decimal digits and/or a fractional part, optional
exponent (`^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$`), then a numeric
range check `0 <= value <= 1`. The literal is emitted exactly as written.

- A bare `float()` was rejected: it accepts `nan`, `inf`, `1_0` and other
  spellings that are not numeric literals; `nan` also makes every comparison
  false, so a naive `0 <= v <= 1` check can accidentally pass or fail for the
  wrong reason.
- Canonicalising (`0.50` -> `0.5`) was rejected: it creates a third spelling
  contract for the TypeScript mirror (slice 4) to reproduce byte-for-byte.
  Verbatim emission keeps the fidelity fixture's "same bytes both sides"
  property trivial and preserves the author's value.
- YAML keeps the value as a scalar string, like a role; the future
  `dotfiles-assets` validator reads the same scalar and applies the same range
  check. The config loader also accepts an unquoted YAML number (`0.5`) and
  normalizes it to its text form, so hand-authored art is not forced to quote;
  a quoted literal is the form that preserves spelling (`0.50`).

Evidence: prototype run on the strict grammar and the emitted bytes is in the
test table below.
Verify: `uv run pytest tests/unit/domain/test_tokens.py tests/unit/domain/test_services.py -q`.

### D3. Unsafe mode leaves an unresolved or invalid `OPACITY_*` token verbatim

`--unsafe` (and `unsafe: true` in the manifest) already means "do not fail the
render; leave what cannot be resolved as `{{token}}`": missing mapping
(`services.py:108-111`) and missing scheme key (`services.py:118-122`) both do
this. The numeric family joins that policy:

- missing mapping -> leave `{{OPACITY_*}}`;
- non-numeric or out-of-range value -> leave `{{OPACITY_*}}`.

The alternative (error even under unsafe) was rejected: it would make one
family behave differently under the same flag and would prevent partial renders
of not-yet-authored art, which is the reason unsafe exists. Leaving the token
is also the louder failure: the output still contains `{{OPACITY_*}}` instead of
a number that silently alters the art.

This is the spec decision required by `icon-architecture.md` §8; it is written
into the `itr-substitution` spec and `docs/TOKEN-FAMILIES.md`, and pinned by
tests on both sides (missing and invalid value).

Verify: `uv run pytest tests/unit/domain/test_services.py -q -k unsafe`.

### D4. The write guard reuses the same helpers; unsafe stays an explicit bypass

`mapping set` / `mapping set-default` call one guarded function
(`_validate_mapping_value`) built from the same `token_family` /
`parse_opacity_literal` helpers as the renderer, so a value that renders is a
value that writes. `unsafe=True` bypasses the guard exactly as it bypasses the
existing unknown-token rule (`icon_renderer.py:46-53`; pinned by
`test_unsafe_allows_unknown_token`). That is the documented escape hatch, not a
new hole: the default path can never write a value the future validator rejects.

Verify: `uv run pytest tests/unit/adapters/test_icon_renderer.py -q -k "opacity or unsafe"`.

### D5. `mapping show` treats a valid opacity literal as satisfiable

`mapping_show` collects missing palette tokens. A valid `OPACITY_*` literal is
not a palette token, so it is skipped; an invalid `OPACITY_*` value is still
reported as missing, which surfaces a bad manifest without making the read-only
verb fail. `COLOR_*` and other families keep today's report.

Verify: `uv run pytest tests/unit/adapters/test_icon_renderer.py -q -k mapping_show`.

### D6. Name-only verbs get no value guard, and that is verified, not assumed

- `mapping register` (`cli/mapping.py:156-176`) calls `add_variant`, which writes
  `name` / `template` / `output` only. There is no mapping value to validate.
- `template set-placeholder` (`cli/template.py:61-79`) rewrites one existing
  `fill`/`stroke` attribute to `{{NAME}}`; it writes no value. Its name grammar
  (`[A-Z][A-Z0-9_]*`) already accepts both family names.
- It cannot add a `fill-opacity`/`stroke-opacity` attribute, so opacity art
  authoring is outside this slice (stated as a non-goal, not silently implied).

Tests assert both families are accepted where a name is written and that the
register row contains no `color_mappings`.

Verify: `uv run pytest tests/test_template_cli_integration.py tests/unit/cli/test_commands.py -q`.

## Verification plan

| Decision | Command | Expected |
| --- | --- | --- |
| D1 | `uv run pytest tests/unit/domain/test_substitution_agreement.py -q` | all shared-fixture cases pass unchanged |
| D1/D2 | `uv run pytest tests/unit/domain/test_tokens.py -q` | strict grammar + range cases pass |
| D2 | `uv run pytest tests/integration/test_render_integration.py -q -k "opacity or unquoted"` | `0.5` rendered verbatim; unquoted scalar accepted; invalid fails |
| D3 | `uv run pytest tests/integration/test_unsafe_integration.py -q -k opacity` | unsafe leaves `{{OPACITY_*}}` verbatim |
| D4 | `uv run pytest tests/integration/test_mapping_set_integration.py -q -k opacity` | valid writes, invalid rejected byte-identically |
| D5 | `uv run pytest tests/unit/adapters/test_icon_renderer.py -q -k missing_tokens` | valid literal not reported; invalid reported |
| D6 | `uv run pytest tests/test_template_cli_integration.py tests/unit/cli/test_commands.py -q` | both family names accepted by name-only verbs |
| all | `make gates && make build && make ci-gates-parity` | exit 0 |
