# itr-cli delta: manifest row verbs

## ADDED Requirements

### Requirement: `manifest add-group` writes a category row
`itr manifest add-group ICONS_YAML --group NAME --surface SURFACE [--serves SURFACE ...]`
SHALL append a group entry carrying `surface`, `serves` and an empty `variants`
list. `SURFACE` SHALL be one of `wallpaper`, `dark-glass`, `solid`; `serves`
SHALL default to `[surface]`, be unique, and contain `surface`. A duplicate
group SHALL be refused without writing.

#### Scenario: new category
- **WHEN** `itr manifest add-group icons.yaml --group clock --surface dark-glass --serves dark-glass --serves solid`
- **THEN** the exit code is 0 and the file gains `clock: {surface: dark-glass, serves: [dark-glass, solid], variants: []}`

#### Scenario: invalid surface
- **WHEN** `--surface glass` is passed
- **THEN** the exit code is 1 and the file is byte-identical

### Requirement: `manifest add-style` extends a group's style axis
`itr manifest add-style ICONS_YAML --group NAME --style STYLE` SHALL append
`STYLE` to the group's `styles`. When the group declares no `styles`, it SHALL
become `[default, STYLE]` (or `[default]` for `STYLE=default`) and every
existing variant SHALL be stamped `style: default`. A group whose
`bar_mappings.states` table is keyed differently from the states its rows draw
SHALL be refused (styling it would leave those states unselected). A duplicate
style and a name outside the lowercase style grammar SHALL be refused without
writing.

#### Scenario: first non-default style
- **WHEN** an unstyled group with no state table and `--style bold` is passed
- **THEN** `styles: [default, bold]` is written and every existing row carries `style: default`

#### Scenario: mismatched state table
- **WHEN** `bar_mappings.states` is keyed `discharging-0` but the rows default to state `battery-0`
- **THEN** adding the first style exits 1 and the file is byte-identical

#### Scenario: duplicate style
- **WHEN** the group already declares `bold`
- **THEN** the exit code is 1 and the file is byte-identical

### Requirement: `manifest add-variant` writes one state x style row
`itr manifest add-variant ICONS_YAML --group NAME --variant NAME --template REL
--output FILE [--style STYLE] [--state STATE] [--mapping TOKEN=VALUE ...]`
SHALL append a variant row. For a styled group `--style` SHALL be required and
declared; for an unstyled group it SHALL be refused. `(state, style)` SHALL be
unique. `template` SHALL stay relative with forward slashes and no `..`;
`output` SHALL be a bare file name. A duplicate name, an invalid field and an
undeclared style SHALL be refused without writing.

#### Scenario: styled row
- **WHEN** the group declares `styles: [default, bold]` and `--style bold --state wifi-full` is passed
- **THEN** the row carries `name`, `state: wifi-full`, `style: bold`, `template`, `output`

#### Scenario: style on an unstyled group
- **WHEN** the group has no `styles` and `--style bold` is passed
- **THEN** the exit code is 1 and the file is byte-identical

### Requirement: `manifest delete-variant` refuses a mapped variant
`itr manifest delete-variant ICONS_YAML --group NAME --variant NAME` SHALL
remove an unmapped row and SHALL refuse a variant named by
`bar_mappings.states` in the same group, naming the mapped states. A missing
group or variant SHALL be refused without writing.

#### Scenario: mapped variant
- **WHEN** `bar_mappings.states.discharging-0` maps to `battery-0`
- **THEN** deleting `battery-0` exits 1, the message names `discharging-0`, and the file is byte-identical

#### Scenario: unmapped style row
- **WHEN** a style row is named by no `bar_mappings.states` value
- **THEN** the row is removed and unrelated comments survive

### Requirement: row token maps are family-typed
Every `--mapping TOKEN=VALUE` written by a manifest verb SHALL obey schema_major
2: the name SHALL match `COLOR_[A-Z0-9_]+` or `OPACITY_[A-Z0-9_]+`; an
`OPACITY_*` value SHALL be a numeric literal in `[0, 1]`; a `COLOR_*` value
SHALL be `#rrggbb` or a plain role name (and a declared vocabulary role when
`--vocabulary` is passed). An invalid value SHALL be refused without writing.

#### Scenario: opacity out of range
- **WHEN** `--mapping OPACITY_STEP=1.5` is passed
- **THEN** the exit code is 1 and the file is byte-identical

#### Scenario: colour as a number
- **WHEN** `--mapping COLOR_ACCENT=0.5` is passed
- **THEN** the exit code is 1 and the file is byte-identical
