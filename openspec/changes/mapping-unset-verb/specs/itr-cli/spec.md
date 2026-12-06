# itr-cli delta: mapping unset

## ADDED Requirements

### Requirement: `mapping unset` removes a color-mapping pin
`itr mapping unset ICONS_YAML --icon GROUP --placeholder TOKEN` SHALL remove
`TOKEN` from `GROUP.color_mappings`. With `--variant VARIANT`, it SHALL remove
`TOKEN` only from that variant's `color_mappings`; the group map and sibling
variants SHALL be unchanged. The edit SHALL be a comment-preserving YAML
round-trip. When a removed entry was the last in a `color_mappings` mapping,
that mapping SHALL be removed rather than left empty.

#### Scenario: remove a group pin
- **WHEN** `battery.color_mappings` carries `COLOR_ACCENT` and `COLOR_FOREGROUND`
  and the command unsets `COLOR_ACCENT` for `battery`
- **THEN** the exit code is 0, `COLOR_ACCENT` is gone, `COLOR_FOREGROUND` and
  the rest of the file are unchanged, and comments survive

#### Scenario: remove a variant pin only
- **WHEN** two variants both override `COLOR_ACCENT` and the command unsets it
  for one variant
- **THEN** the exit code is 0, only that variant's override is gone, and the
  group entry and the other variant's override still exist

#### Scenario: emptied variant map is dropped
- **WHEN** a variant's only `color_mappings` entry is removed
- **THEN** the variant has no `color_mappings` key

#### Scenario: round-trip
- **WHEN** `mapping set` writes a pin and `mapping unset` removes the same pin
- **THEN** the resulting YAML is semantically identical to the original and the
  comments/order/quoting are preserved

#### Scenario: unknown target
- **WHEN** the group, the variant or the placeholder entry does not exist
- **THEN** the exit code is 1, the message names the missing target, and the
  file is byte-identical

#### Scenario: dry run and diff
- **WHEN** `--dry-run --diff` is passed
- **THEN** the exit code is 0, the file is byte-identical, and the unified diff
  shows the removed line

#### Scenario: version unchanged
- **WHEN** the release is cut
- **THEN** `itr --version` prints `0.6.1 contract 0.2.0`
