# itr-template delta: opacity placeholder authoring

## ADDED Requirements

### Requirement: `set-placeholder` can target an opacity attribute
`itr template set-placeholder SVG --shape N --name OPACITY_NAME` SHALL write
`"{{OPACITY_NAME}}"` to one of `fill-opacity`, `stroke-opacity` or `opacity` on
the chosen shape. `--attr` SHALL choose the attribute; the default SHALL be
`fill-opacity`. The opacity attribute SHALL be added to the shape's opening tag
when absent and replaced when present. `--attr fill|stroke` SHALL be refused for
an `OPACITY_*` name and SHALL leave the file byte-identical.

#### Scenario: dimmed fill
- **WHEN** a shape has `fill="#c2c2c5"` and the command uses `--name OPACITY_DIM --attr fill-opacity`
- **THEN** the exit code is 0 and the shape has `fill-opacity="{{OPACITY_DIM}}"`
- **AND** the file is well-formed XML

#### Scenario: default opacity attribute
- **WHEN** the command uses `--name OPACITY_DIM` with no `--attr`
- **THEN** the shape gains `fill-opacity="{{OPACITY_DIM}}"`

#### Scenario: stroke and whole-shape opacity
- **WHEN** `--attr stroke-opacity` or `--attr opacity` is used
- **THEN** that attribute carries the token on the chosen shape only

#### Scenario: misplaced opacity token
- **WHEN** an `OPACITY_*` name is combined with `--attr fill` or `--attr stroke`
- **THEN** the exit code is 1, the message names the attribute family mismatch,
  and the file is byte-identical

### Requirement: `--value` writes a numeric opacity literal
`itr template set-placeholder SVG --shape N --value LITERAL` SHALL write a
numeric literal satisfying `parse_opacity_literal` (`0..1`) to an opacity
attribute (default `fill-opacity`). A non-numeric or out-of-range literal SHALL
be refused without a write. `--value` and `--name` SHALL be mutually exclusive
and exactly one SHALL be required.

#### Scenario: fixed dim
- **WHEN** the command uses `--value 0.5 --attr fill-opacity`
- **THEN** the exit code is 0 and the attribute value is `0.5`

#### Scenario: invalid literal
- **WHEN** the command uses `--value 1.5` or `--value half`
- **THEN** the exit code is 1 and the file is byte-identical

### Requirement: COLOR behaviour is unchanged
Without `--attr`, a `COLOR_*` (or other non-opacity) name SHALL keep rewriting
the shape's inferred `fill`/`stroke` paint attribute, and SHALL still refuse
when that own attribute is missing. `--attr fill|stroke` SHALL select an
explicit paint attribute. An opacity attribute SHALL be refused for a
non-opacity name. Repeating the same edit SHALL be idempotent.

#### Scenario: existing COLOR write
- **WHEN** a bare `fill="#c2c2c5"` shape is targeted with `--name COLOR_FOREGROUND`
- **THEN** the shape becomes `fill="{{COLOR_FOREGROUND}}"` exactly as before

#### Scenario: misplaced color token
- **WHEN** a `COLOR_*` name or numeric `--value` is combined with `--attr fill-opacity`
- **THEN** the exit code is 1 and the file is byte-identical

#### Scenario: idempotent
- **WHEN** the same successful edit is run twice
- **THEN** the second run leaves the file byte-identical to the first

### Requirement: `template analyze` reports opacity authoring
`itr template analyze` SHALL report a shape's opacity attribute and its
placeholder or literal, and SHALL classify a template whose only placeholder is
an opacity token as `templated`.

#### Scenario: opacity-only template
- **WHEN** a shape has `fill-opacity="{{OPACITY_DIM}}"` and no paint placeholder
- **THEN** the JSON shape carries `opacity_attr: "fill-opacity"` and
  `opacity_placeholder: "OPACITY_DIM"`
- **AND** `mode` is `templated`
