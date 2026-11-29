# Tasks: manifest row verbs

- [ ] 1.1 Pure rules module (`domain/manifest.py`): surfaces, style/state/
      output/template grammars, token-family value checks, vocabulary loader
      input shape. Check: unit tests import it; `ruff check` clean.
- [ ] 1.2 Exceptions: duplicate entry, invalid field, mapped-variant delete.
      Check: `tests/unit/domain/test_exceptions.py` covers the messages.
- [ ] 2.1 Writer methods `add_group`, `add_style`, `add_variant_row`,
      `delete_variant` on `RuamelMappingWriter`. Check: new writer suite green
      and existing writer suite unchanged.
- [ ] 2.2 CLI `manifest` sub-app wired in `cli/main.py`. Check:
      `itr manifest --help` lists the four verbs; integration suite green.
- [ ] 3.1 README public surface + `itr-cli` docs mention the verbs. Check:
      `make docs-check` exit 0.
- [ ] 3.2 Structural round-trip + refusal tests. Check: `make gates` exit 0.
- [ ] 4.1 Version `0.4.0`, CHANGELOG, annotated tag `v0.4.0`, fast-forward
      merge to `main`. Check: `git tag -l v0.4.0`, `make gates` on `main`.
