# Token families — the itr side

Status: implemented in `v0.3.0` (REQ-002, slice 2 of the `dotfiles-v3` REQ-149
icon-workbench train).

The icon placeholder grammar has two typed families. The family is derived from
the placeholder name; there is no extra manifest field.

| Placeholder | Family | Mapping value | Render result |
| --- | --- | --- | --- |
| `{{COLOR_ACCENT}}` | color | scheme role (`primary`) or `#rrggbb` | the role's hex value |
| `{{OPACITY_BAR_1}}` | opacity | numeric literal `0..1` | the literal, verbatim |
| `{{FG}}` | other | scheme role or `#…` | today's v1 behaviour |

Nothing else changes: v1 manifests use only `COLOR_*` plus scheme keys, so they
render byte-identically.

## Value space

- `COLOR_*`: a value is a **role** resolved through the color scheme, or a
  literal beginning with `#` passed through. This is the pre-v2 rule.
- `OPACITY_*`: a value must be a numeric literal matching
  `^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$` and must satisfy
  `0 <= value <= 1`. The authored spelling is emitted unchanged (`0.50` stays
  `0.50`), so the TypeScript mirror can produce the same bytes.
  A quoted YAML scalar (`'0.5'`) and an unquoted YAML number (`0.5`) are
  equivalent: the config loader normalizes the numeric scalar to its text
  form. An unquoted float cannot preserve trailing zeros (`0.50` is read as
  `0.5`); quote it when the spelling matters.
- Anything else (`OTHER`, and names outside the two regexes such as
  `COLOR_foo`): the pre-v2 rule.

## Unsafe mode (the specified decision)

`icon-architecture.md` §8 left "leave-token vs error" for numeric families as a
spec decision. The decision is **leave-token**:

- safe mode: a missing mapping raises `MissingMappingError`; an invalid
  `OPACITY_*` value raises `InvalidOpacityValueError`.
- unsafe mode (`--unsafe`, or `unsafe: true` for a group): a missing mapping, a
  non-numeric value, or an out-of-range value leaves `{{OPACITY_*}}` in the
  output verbatim.

Unsafe mode therefore never emits a number outside `0..1`. It also never
invents a scheme lookup for the numeric family. Rationale: this matches the two
existing unsafe leave-token branches (missing mapping, missing scheme key) and
keeps the unresolved token visible instead of silently changing the art.

## Write verbs

`itr mapping set` and `itr mapping set-default` apply the same rules **before**
writing, so a default run cannot write a value the future schema_major 2
validator rejects:

```console
itr mapping set icons.yaml --icon volume --placeholder OPACITY_BAR_1 --token 0.5   # writes
itr mapping set icons.yaml --icon volume --placeholder OPACITY_BAR_1 --token 1.5   # exit 1, no write
itr mapping set icons.yaml --icon volume --placeholder COLOR_ACCENT  --token 0.5   # exit 1, no write

itr template set-placeholder arc.svg --shape 1 --name OPACITY_DIM --attr fill-opacity
itr template set-placeholder arc.svg --shape 1 --value 0.5 --attr stroke-opacity
```

`--unsafe` bypasses the guard, exactly as it bypasses the existing
unknown-token rule. That is the escape hatch, not the default path.

The name-only writers keep their rules; `set-placeholder` also validates the
attribute family:

- `itr mapping register` writes `name` / `template` / `output`; it has no
  mapping value to validate.
- `itr template set-placeholder` writes a placeholder **name** (or a numeric
  `--value`) into a shape attribute. `COLOR_*` / non-opacity names target
  `fill`/`stroke` (the inferred paint attribute, or `--attr`); `OPACITY_*` and
  `--value` target `fill-opacity`/`stroke-opacity`/`opacity` (default
  `fill-opacity`). A family/attribute mismatch is refused without a write, and
  a missing opacity attribute is added. See the README's “Template authoring”
  section.

`itr mapping show` does not report a valid `OPACITY_*` literal as a missing
palette token; an invalid value is still reported there.

## Out of scope

This repo only renders and edits. The corpus schema (`icons/schema.json`) and
its validator are the `dotfiles-assets` slice; the TypeScript editor mirror is
the `ags-icme` slice. The shared byte-identity fixture
(`tests/fixtures/icme-substitution.json`) is updated by the ICME slice, not
here, so the two implementations are never pinned to different case sets
mid-train.

Verify: `make gates && make build` → exit 0.
