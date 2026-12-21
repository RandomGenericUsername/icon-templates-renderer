# icon-templates-renderer (`itr`)

SVG icon template renderer for the dotfiles CLI toolchain: reads an icons YAML plus a color
scheme, substitutes color placeholders in SVG templates, and writes the rendered icons. It also
lists, validates and edits the icon/mapping config surfaces.

The package is **pure Python** — no Docker, no container mode, no image-build verb, and no
`oci-runtime` dependency.

## Public surface

```console
itr render ICONS_YAML [--icon NAME] [--unsafe] [--template-dir DIR] \
                       [--color-scheme FILE] [--output-dir DIR] [--config FILE]
itr list ICONS_YAML [--icon NAME] [--config FILE]
itr validate ICONS_YAML [--icon NAME] [--config FILE]
itr mapping show|set|unset|set-default|register ...
itr manifest add-group|add-style|set-surface-style|add-variant|delete-variant ...
itr template analyze|scan|set-placeholder ...
itr template set-placeholder SVG --shape N (--name TOKEN | --value 0..1) \
                                  [--attr fill|stroke|fill-opacity|stroke-opacity|opacity]
itr --version
```

- `--version` prints `<package version> contract <contracts version>`, e.g.
  `0.6.0 contract 0.2.0`. The contract token comes from `cli_invocation_contract.CONTRACT_VERSION`,
  not from `cli-output`.
- Global flags: `--output-format {plain,rich,json}`, `-v/-vv/-vvv`, `-q`.
- Exit codes: `0` success, `1` a domain/config error with the message on stderr.

## Placeholder families

Placeholder names carry their value space. `{{COLOR_*}}` resolves through the color scheme
(or passes a `#hex` literal); `{{OPACITY_*}}` takes a numeric literal in `0..1` and is emitted
verbatim. Any other name keeps the v1 behaviour. In unsafe mode an unresolved or invalid
placeholder is left verbatim. Write verbs (`mapping set`, `mapping set-default`) apply the same
rule before writing. See [`docs/TOKEN-FAMILIES.md`](docs/TOKEN-FAMILIES.md).

## Color mapping edits

```console
itr mapping set   ICONS --icon GROUP --placeholder TOKEN --token VALUE \
                  [--variant VARIANT | --style STYLE] [--unsafe] [--dry-run] [--diff]
itr mapping unset ICONS --icon GROUP --placeholder TOKEN [--variant VARIANT | --style STYLE] \
                  [--dry-run] [--diff]
```

- `set` writes the group pin, a variant override with `--variant`, or a style rule with
  `--style` (`style_mappings[STYLE][TOKEN] = VALUE`). `--style` and `--variant` are mutually
  exclusive; the group must declare `styles` and the style must be one of them.
- `unset` removes the pin. Without a scope it deletes the group entry; with `--variant` it
  deletes only that variant's override; with `--style` it deletes only that style's entry. A
  `color_mappings` or `style_mappings[STYLE]` map emptied by the removal is dropped (and an
  emptied `style_mappings` map goes too).
- Resolution merges `defaults.yaml < group color_mappings < style_mappings[variant.style] <
  variant color_mappings`; `mapping show` reports origin `style` alongside `vocabulary`,
  `group` and `variant`. `COLOR_FOREGROUND` / `COLOR_JOIN` are never pinnable at style scope.
- Unknown group, variant, style or placeholder is a named error and writes nothing.
- `--dry-run` computes the edit without writing; `--diff` prints the unified diff. Both edits are
  comment-preserving Ruamel round-trips, so unrelated lines are untouched.

## Manifest rows (schema_major 2)

`itr manifest` writes the `icons.yaml` rows the Icon Workbench stages. Every verb is a
comment-preserving YAML edit; a refusal leaves the file byte-identical.

```console
itr manifest add-group  ICONS --group NAME --surface {wallpaper,dark-glass,solid} \
                            [--serves SURFACE ...] [--mapping TOKEN=VALUE ...]
itr manifest add-style  ICONS --group NAME --style STYLE
itr manifest set-surface-style ICONS --group NAME --surface SURFACE --style STYLE
itr manifest set-surface-style ICONS --group NAME --surface SURFACE --unset
itr manifest add-variant ICONS --group NAME --variant NAME --template REL --output FILE \
                            [--state STATE] [--style STYLE] [--mapping TOKEN=VALUE ...]
itr manifest delete-variant ICONS --group NAME --variant NAME
```

- `add-group` writes a category row (`surface`, `serves`, `variants: []`); add its variants
  next. `serves` defaults to `[surface]` and must contain it; a duplicate group is refused.
- `add-style` appends to the group's `styles`. An unstyled group becomes
  `[default, STYLE]` and its existing rows are stamped `style: default`, so the result stays
  schema-valid. A group whose `bar_mappings.states` table is keyed differently from the states
  its rows draw is refused (styling it would leave those states unselected).
- `set-surface-style` writes `surface_styles[SURFACE] = STYLE`: the declared style a served
  surface renders. Any declared style is selectable on any served surface (the corrected
  v1.1.1 contract); the group must declare `styles`, `SURFACE` must be one it `serves`, and
  `STYLE` must be declared. `--unset` removes the entry so the surface falls back to
  `styles[0]`; the map itself is removed when its last entry goes. `bar_mappings.states` is
  never touched.
- `add-variant` writes one `state x style` row. `--style` is required and must be declared for a
  styled group, refused for an unstyled one; `(state, style)` and the name are unique. `template`
  stays relative with forward slashes and no `..`; `output` is a bare file name.
- `delete-variant` refuses a variant named by `bar_mappings.states` (the consumer's fixed state
  selector) and leaves the file unchanged on every refusal.
- `--mapping` values are family-typed: `COLOR_*` takes a `#rrggbb` literal or a snake_case role
  (not a `colorN` carrier or a producer alias), `OPACITY_*` a numeric literal in `0..1`. Add
  `--vocabulary vocabulary.json` to require COLOR roles to be declared there.

The existing `manifest` verbs are unchanged by the mapping `--style` scope.

## Template authoring

`itr template set-placeholder` rewrites one shape's paint or opacity attribute. The shape id
is 1-based document order, the same numbering `template analyze` reports.

```console
itr template set-placeholder SVG --shape N --name COLOR_FOREGROUND
itr template set-placeholder SVG --shape N --name COLOR_FOREGROUND --attr stroke
itr template set-placeholder SVG --shape N --name OPACITY_DIM --attr fill-opacity
itr template set-placeholder SVG --shape N --value 0.5 --attr fill-opacity
```

- `COLOR_*` and other non-opacity names keep the old target: the shape's inferred `fill` or
  `stroke`, or an explicit `--attr fill|stroke`. That paint attribute must already exist.
- `OPACITY_*` names and `--value` target one of `fill-opacity`, `stroke-opacity`, `opacity`;
  the default is `fill-opacity`. A missing opacity attribute is added to the shape's opening
  tag, an existing one is replaced.
- A token/value family that does not match the chosen attribute is refused without a write
  (for example `OPACITY_*` on `fill`, or `COLOR_*` on `fill-opacity`).
- `--value` accepts the same `0..1` numeric literal as rendering; `--name` and `--value` are
  mutually exclusive and one is required. Repeating an edit is a no-op byte-for-byte.
- `template analyze` reports the shape's `opacity_attr` / `opacity_placeholder` /
  `opacity_literal` (JSON) alongside its paint fields.

## Settings and path resolution

For each of `templates_dir`, `color_scheme` and `output_dir` the effective root is resolved with
this precedence (highest first):

1. CLI flag (`--template-dir`, `--color-scheme`, `--output-dir`)
2. env `ICON_RENDERER__<SECTION>__<KEY>` (e.g. `ICON_RENDERER__TEMPLATES__DIR`)
3. `settings.toml` field
4. discovery: `templates/` up to 3 levels / `colors.yaml` up to 3 levels; bundled default for
   `output_dir` (`/tmp/icon-templates-renderer`)
5. error naming the missing root and the levers that set it

`settings.toml` is found by `--config`, then `ICON_RENDERER_CONFIG_FILE_PATH`, then `./settings.toml`
up to 2 levels, then `$XDG_CONFIG_HOME/itr/settings.toml`, then the packaged defaults.

## Install

From a checkout (development):

```bash
make sync          # uv sync --frozen
make gates         # test + lint + hermetic + lock-check + docs-check
make build         # sdist + wheel in dist/
```

As a consumer, pin an immutable tag — never a path and never a branch:

```toml
# pyproject.toml
dependencies = ["icon-templates-renderer>=0.5.0"]

[tool.uv.sources]
icon-templates-renderer = { git = "https://github.com/RandomGenericUsername/icon-templates-renderer", tag = "v0.5.0" }
```

```bash
uv tool install "git+https://github.com/RandomGenericUsername/icon-templates-renderer@v0.5.0"
itr --version    # 0.5.0 contract 0.2.0
```

A published tag is never moved or deleted; a fix ships as a new tag.

## What `dotfiles-v3` pins

`dotfiles-v3` addresses this repo as `{name: itr, repo: <this repo>, tag: v0.5.0}` in
`provisioning/cli-tools.yaml`; the `cli_tools` role shallow-clones that tag and installs the tool
from the checkout. Provisioning owns the pin, clone and install invocation; it never edits this
repo (spine AD-10).

## Sibling pins

This repo consumes three sibling repos by immutable tag (spine AD-3):

| Distribution | Tag | Source |
| --- | --- | --- |
| `cli-output` | `v0.1.0` | `https://github.com/RandomGenericUsername/cli-output` |
| `config-assembler-engine` | `v0.1.0` | `https://github.com/RandomGenericUsername/config-assembler-engine` |
| `cli-invocation-contract` | `v0.2.0` | `https://github.com/RandomGenericUsername/contracts` |

## Release

Version in `pyproject.toml` + `CHANGELOG.md` entry → annotated tag `vX.Y.Z` → GitHub Actions
builds the sdist and wheel and attaches them to the GitHub Release. PyPI is not used.

## Repo harness

- `AGENTS.md` (with `CLAUDE.md` symlinked to it) is the operating contract: evidence rule,
  worktree discipline, planning-vs-implementation commits.
- `tickets/` is the work ledger (`INDEX.md`, `LIFECYCLE.md`, `_template/`).
- `openspec/` holds the specs and the change log (`config.yaml`, `specs/`, `changes/`).
- `scripts/worktree-guard.sh create <id> <slug>` makes `.worktrees/<id>/` on
  `ticket/<id>-<slug>`; never work on `main`.
- `.agents/skills/` + `skills-lock.json` and `_bmad/` are hash-pinned copies of the `mu` harness.

## License

MIT — see `LICENSE`.
