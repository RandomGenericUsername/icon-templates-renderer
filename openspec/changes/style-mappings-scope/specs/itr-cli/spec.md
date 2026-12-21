# itr-cli delta: style-level mapping scope

## ADDED Requirements

### Requirement: `mapping set` / `mapping unset` accept a `--style` scope
`itr mapping set` and `itr mapping unset` SHALL accept optional `--style STYLE`
to target `GROUP.style_mappings[STYLE][PLACEHOLDER]`. `--style` SHALL be
refused together with `--variant`, for a group with no `styles`, or for an
undeclared style, exiting 1 and leaving the file byte-identical. Style targets
SHALL refuse reserved ink `COLOR_FOREGROUND` / `COLOR_JOIN`.

#### Scenario: set a style pin
- **WHEN** `mapping set ICONS --icon GROUP --style STYLE --placeholder P --token V`
  runs for a declared style
- **THEN** `GROUP.style_mappings[STYLE][P]` becomes `V`, comments survive, and
  group/variant mappings are untouched

#### Scenario: unset cleans empty maps
- **WHEN** the last entry under `style_mappings[STYLE]` is unset
- **THEN** the style map is removed, and when it was the last style the
  `style_mappings` key is removed too

#### Scenario: mutual exclusion and undeclared style
- **WHEN** `--style` and `--variant` are both passed, or the style is not
  declared, or the group declares no `styles`
- **THEN** exit code is 1, stderr names the error, and the file is byte-identical

#### Scenario: reserved ink refused
- **WHEN** `--style` targets `COLOR_FOREGROUND` or `COLOR_JOIN`
- **THEN** exit code is 1 and the file is byte-identical

### Requirement: loader validates `style_mappings` and variant `style`
The config loader SHALL parse group `styles`, group `style_mappings` and
variant `style`. It SHALL refuse `style_mappings` when the group declares no
`styles`, unknown style keys, unknown variant styles, reserved ink tokens, and
invalid token/value forms. Absent keys SHALL contribute no style layer.

#### Scenario: valid style mappings load
- **WHEN** a styled group declares `style_mappings[STYLE]` with valid COLOR and
  OPACITY entries
- **THEN** the loader exposes the style map and each variant's `style`

#### Scenario: invalid style mappings refused
- **WHEN** `style_mappings` names an undeclared style, or a style map contains
  `COLOR_FOREGROUND`, a malformed token name, an out-of-range opacity, or a
  non-role color value
- **THEN** loading/validation fails with a named error

#### Scenario: absent style keys are a no-op
- **WHEN** a group has no `styles`, `style_mappings` or variant `style`
- **THEN** loading succeeds and resolution equals the pre-style-layer result

### Requirement: resolution merge and origin reporting
Mapping resolution SHALL merge in order
`defaults < group color_mappings < style_mappings[variant.style] < variant color_mappings`.
`mapping show` SHALL report origin `style` for entries resolved from the style
layer, alongside `vocabulary`, `group` and `variant`.

#### Scenario: style layer beats group and loses to variant
- **WHEN** defaults, group, style and variant all define the same placeholder
- **THEN** the merged value and origin come from the highest layer present

#### Scenario: show reports style origin
- **WHEN** a placeholder is only overridden by `style_mappings[STYLE]`
- **THEN** `mapping show` reports its origin as `style`
