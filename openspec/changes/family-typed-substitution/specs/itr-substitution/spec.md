# itr-substitution (delta)

Source: `dotfiles-v3` `openspec/changes/add-icon-workbench/design.md` §3/§8
item 2 and `inputs/icon-architecture.md` §4.2, §8, §9.

## ADDED Requirements

### Requirement: token family is derived from the placeholder grammar

The renderer and the write verbs SHALL classify a placeholder as `COLOR` when
it matches `^COLOR_[A-Z0-9_]+$`, as `OPACITY` when it matches
`^OPACITY_[A-Z0-9_]+$`, and as `OTHER` otherwise. `OTHER` SHALL keep the
pre-v2 behaviour: a mapping value is a color-scheme key, or a literal beginning
with `#`.

Source: `design.md` §3 token grammar.

#### Scenario: both family grammars are recognised
- **WHEN** placeholders `COLOR_ACCENT` and `OPACITY_BAR_1` are classified
- **THEN** they are `COLOR` and `OPACITY` respectively

#### Scenario: names outside the grammar keep v1 behaviour
- **WHEN** `{{FG}}` is mapped to `foreground` and the scheme defines
  `foreground`
- **THEN** it resolves through the scheme exactly as before

### Requirement: `COLOR_*` resolution is unchanged

A `COLOR_*` mapping value that begins with `#` SHALL pass through verbatim; any
other value SHALL resolve as a key of the color scheme. A missing scheme key
SHALL raise `ColorSchemeKeyNotFoundError` unless unsafe mode is on.

Source: existing behaviour, `domain/services.py:113-123`; v1 compatibility
required by the proposal.

#### Scenario: role and hex still resolve
- **WHEN** `{{COLOR_ACCENT}}` maps to `color12` and the scheme binds
  `color12: "#6ea8fe"`
- **THEN** the output contains `#6ea8fe`
- **AND** a value of `#ff0066` passes through untouched

### Requirement: `OPACITY_*` resolves to a validated numeric literal

An `OPACITY_*` mapping value SHALL match the numeric-literal grammar
`^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$` and satisfy
`0 <= value <= 1`. A valid value SHALL be emitted verbatim (the authored
spelling), never looked up in the color scheme. An invalid value SHALL raise
`InvalidOpacityValueError` unless unsafe mode is on.

Source: `design.md` §3 ("numeric literal 0..1"); `icon-architecture.md` §4.1
value-space rule.

#### Scenario: boundaries and a fractional value
- **WHEN** `{{OPACITY_BAR_1}}` maps to `0`, `1`, or `0.5`
- **THEN** the output contains the same literal

#### Scenario: out-of-range and non-numeric values are rejected
- **WHEN** an `OPACITY_*` value is `-0.1`, `1.5`, `nan`, `inf`, or `half`
- **THEN** the safe render raises `InvalidOpacityValueError`
- **AND** no partial SVG is written

### Requirement: the config loader accepts an unquoted numeric scalar

The YAML config loader SHALL accept an unquoted numeric scalar (`0.5`) as an
`OPACITY_*` mapping value and normalize it to its text form before
substitution. A quoted literal SHALL keep its spelling.

Source: hand-authored manifests; `adapters/schemas/icons_config_schema.py`.

#### Scenario: an unquoted numeric scalar is accepted
- **WHEN** the mapping file has `OPACITY_BAR_1: 0.5` (no quotes)
- **THEN** the output contains `0.5`

### Requirement: unsafe mode leaves unresolved numeric tokens verbatim

In unsafe mode, a missing mapping, a non-numeric `OPACITY_*` value, or an
out-of-range `OPACITY_*` value SHALL leave the original `{{OPACITY_*}}` token in
the output. Unsafe mode SHALL NOT emit a number outside `0..1` and SHALL NOT
invent a scheme lookup for the numeric family. This is the specified decision
for the open question in `icon-architecture.md` §8.

Source: `icon-architecture.md` §8; existing leave-token policy
`domain/services.py:108-122`.

#### Scenario: unsafe leaves a bad numeric token visible
- **WHEN** `--unsafe` renders `{{OPACITY_BAR_1}}` mapped to `1.5`
- **THEN** the output still contains `{{OPACITY_BAR_1}}`

#### Scenario: unsafe still resolves a good numeric token
- **WHEN** `--unsafe` renders `{{OPACITY_BAR_1}}` mapped to `0.5`
- **THEN** the output contains `0.5`

### Requirement: mapping write verbs enforce the same value space

`mapping set` and `mapping set-default` SHALL validate the value by the
placeholder family before writing: `COLOR` (and `OTHER`) values must be a
`#rrggbb` literal or a color-scheme key; `OPACITY` values must satisfy the
numeric-literal grammar and `0..1`. A rejected value SHALL leave the target
file byte-identical. `unsafe` SHALL bypass the guard, as it already bypasses
the unknown-token rule.

Source: `icon-architecture.md` §9 writing-verbs finding; `design.md` §8 item 2.

#### Scenario: an opacity value writes
- **WHEN** `itr mapping set icons.yaml --icon battery --placeholder
  OPACITY_BAR_1 --token 0.5` runs against a scheme-backed roots set
- **THEN** the file gains `OPACITY_BAR_1` with a value that parses to `0.5`

#### Scenario: an invalid opacity value does not write
- **WHEN** the same command uses `--token 1.5`
- **THEN** the exit code is 1 and the file bytes are unchanged

#### Scenario: a color value still cannot be a number
- **WHEN** `mapping set ... --placeholder COLOR_ACCENT --token 0.5` runs
- **THEN** the exit code is 1 and the file bytes are unchanged

### Requirement: name-only write verbs are not given a value guard

`mapping register` writes `name`/`template`/`output` and `template
set-placeholder` writes a placeholder name into an existing paint attribute;
neither writes a mapping value. Both SHALL accept `COLOR_*` and `OPACITY_*`
names under the existing name grammar, and neither SHALL acquire a new value
parameter in this capability.

Source: `cli/mapping.py:156-176`, `cli/template.py:61-79`,
`adapters/file_template_writer.py:56-72`.

#### Scenario: set-placeholder accepts an opacity name
- **WHEN** `itr template set-placeholder icon.svg --shape 1 --name OPACITY_BAR_1`
  runs on a shape with a `fill`
- **THEN** the shape's fill becomes `{{OPACITY_BAR_1}}`

#### Scenario: register writes no mapping value
- **WHEN** `itr mapping register icons.yaml --group g --variant v --template
  v.svg --output v.svg` runs
- **THEN** the new variant row contains no `color_mappings` key

### Requirement: `mapping show` understands the numeric family

A valid `OPACITY_*` literal SHALL NOT be reported in `missing_tokens`; an
invalid `OPACITY_*` value SHALL be reported there. `COLOR`/`OTHER` reporting is
unchanged.

Source: `adapters/icon_renderer.py:159-161` (today's "non-`#` means palette key"
assumption).

#### Scenario: valid opacity literals are not missing tokens
- **WHEN** `mapping show` reads an `OPACITY_*` mapping with value `0.5`
- **THEN** `missing_tokens` is empty

## MODIFIED Requirements

None.

## REMOVED Requirements

None.
