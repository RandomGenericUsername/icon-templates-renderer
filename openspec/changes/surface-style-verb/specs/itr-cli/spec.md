# itr-cli delta: surface style selection

## ADDED Requirements

### Requirement: `manifest set-surface-style` writes a surface's style choice
`itr manifest set-surface-style ICONS_YAML --group NAME --surface SURFACE --style STYLE`
SHALL write `surface_styles[SURFACE] = STYLE` as a comment-preserving YAML edit.
The group SHALL declare `styles`; `SURFACE` SHALL be one it serves; `STYLE`
SHALL be declared. Any declared style SHALL be selectable on any served
surface. The verb SHALL NOT modify `bar_mappings.states`, other entries,
`styles`, `serves` or variant rows. A refusal SHALL leave the file
byte-identical.

#### Scenario: first selection
- **WHEN** a group serves `wallpaper` and `dark-glass` and declares `styles: [rune, badge]`, and the command uses `--surface dark-glass --style badge`
- **THEN** the exit code is 0 and the group gains `surface_styles: {dark-glass: badge}` before its `color_mappings`/`variants`

#### Scenario: any declared style on any served surface
- **WHEN** the `rune` rows sit on `wallpaper` but the command uses `--surface solid --style rune`
- **THEN** the exit code is 0 and `surface_styles[solid]` is `rune` (v1.1.1 removes the row-placement rule)

#### Scenario: update
- **WHEN** `surface_styles[wallpaper]` is `rune` and the command uses `--style badge`
- **THEN** the entry becomes `badge` and every other entry is unchanged

#### Scenario: unserved surface
- **WHEN** the group serves `wallpaper` only and the command uses `--surface dark-glass`
- **THEN** the exit code is 1, the message says the surface is not served, and the file is byte-identical

#### Scenario: undeclared style
- **WHEN** the group declares `[default, bold]` and the command uses `--style rounded`
- **THEN** the exit code is 1, the message says the style is not declared, and the file is byte-identical

#### Scenario: group without a styles axis
- **WHEN** the group has no `styles` and the command selects a style
- **THEN** the exit code is 1 and the file is byte-identical

### Requirement: `--unset` clears a surface's choice
`itr manifest set-surface-style ICONS_YAML --group NAME --surface SURFACE --unset`
SHALL remove `surface_styles[SURFACE]`, so that surface falls back to the first
declared style (`styles[0]`). When the removed entry was the last one, the
`surface_styles` mapping SHALL be removed too (the map is optional and must not
be left empty). An absent entry SHALL be an idempotent success. `--unset` SHALL
NOT be combined with `--style`; either alone SHALL be required.

#### Scenario: remove one of several entries
- **WHEN** the map carries `wallpaper` and `dark-glass` and `--surface wallpaper --unset` is passed
- **THEN** the exit code is 0 and the map keeps only `dark-glass`

#### Scenario: remove last entry
- **WHEN** the map carries one entry and it is unset
- **THEN** the `surface_styles` key is removed from the group

#### Scenario: conflicting flags
- **WHEN** both `--style bold` and `--unset` are passed
- **THEN** the exit code is 1 and the file is byte-identical
