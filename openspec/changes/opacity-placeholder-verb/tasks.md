# Tasks: opacity placeholder authoring

- [x] 1.1 Extend `TemplateSetPlaceholderRequest` (`attr`, optional `name`,
      `value`) and `TemplateShape` (opacity attr/placeholder/literal), plus the
      attribute-family and opacity-value errors. Check: unit model/analysis
      tests construct both request modes.
- [x] 1.2 `TemplateAnalysisService`: read opacity attributes, report them on
      the shape, classify opacity-only templates as templated. Check:
      `uv run pytest tests/unit/domain/test_template_analysis.py -q`.
- [x] 1.3 `FileTemplateWriter.set_placeholder`: resolve/validate the target
      attribute, add-or-replace opacity attributes, replace paint attributes,
      validate numeric values. Check:
      `uv run pytest tests/unit/adapters/test_file_template_writer.py -q`.
- [x] 2.1 CLI `--attr` / `--value` and optional `--name`; success message names
      the attribute. Check: `itr template set-placeholder --help`.
- [x] 2.2 Integration tests for `fill-opacity`, `stroke-opacity`, `opacity`,
      numeric value, both family/attribute refusals, idempotence and XML
      validity. Check: `uv run pytest tests/test_template_cli_integration.py -q`.
- [x] 3.1 README public surface + template section; `docs/TOKEN-FAMILIES.md`
      write-verb note; CHANGELOG v0.6.0 entry. Check: `make docs-check`.
- [x] 3.2 Full gates + build. Check: `make gates` and `make build` exit 0.
- [x] 4.1 Version `0.6.0`, annotated tag `v0.6.0`, fast-forward merge to
      `main`, push. Check: `git tag -n3 v0.6.0`; `make gates` on `main`.
