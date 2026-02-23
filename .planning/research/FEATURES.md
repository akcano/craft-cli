# Feature Research

**Domain:** CLI documentation generator (Python, template-driven, file-output)
**Researched:** 2026-02-23
**Confidence:** HIGH

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = product feels incomplete.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Per-command file output | Every CLI doc tool writes one file per command — it's the entire point | LOW | `gen_docs_tree()` walks `command_groups`, writes `appname-command.{md,rst}` |
| Index file generation | Users need a table of contents; every competitor (cobra/doc, gencodo, sphinx-click) generates one | LOW | `gen_docs_tree()` also renders the index template with the file list |
| Command name in output | `command_name` is the minimal identity data — heading, title, ref label all depend on it | LOW | Exposed as `command_name` in template context |
| Short description | `help_msg` is always the one-liner — every tool surfaces it | LOW | Exposed as `short`; maps from `BaseCommand.help_msg` |
| Long description / overview | `overview` is the multi-line body — every tool surfaces it | LOW | Exposed as `long`; falls back to `short` if empty (matches gencodo convention) |
| Usage / synopsis line | The canonical `appname command [options]` line — users copy-paste it into shell | LOW | Exposed as `synopsis`; built from `appname`, `command.name`, and argparse parser |
| Flag listing | Every doc tool extracts flags — it's the primary machine-readable content | MEDIUM | Extracted via `command.fill_parser(parser)` on a throwaway argparse parser; exposed as `flags` list of `FlagInfo(name, usage, default_value)` |
| Hidden command filtering | sphinx-click and mkdocs-click both skip hidden by default — users expect this | LOW | gendocs must skip commands where `BaseCommand.hidden == True`; already a first-class attribute |
| Output format agnosticism | The template determines format — users who need reST get reST, Markdown get Markdown; no hardcoded format | LOW | Format is purely a function of which template is supplied; `TemplateInfo` carries index and command templates separately |
| Jinja2 template rendering | Jinja2 is the de-facto Python template engine; users know it from Django, Ansible, etc. | LOW | Already used in `craft_cli/completion/`; safe direct dependency |
| `appname` in template context | Every index and command template needs to reference the application name | LOW | Passed through to all template contexts from `gen_docs_tree()` caller |
| Structured reference ID / anchor | reST and some Markdown flavours need a stable `.. _ref_label:` anchor per command | LOW | Exposed as `ref` = `"ref_" + command_name.replace(" ", "_")` (matches gencodo) |

### Differentiators (Competitive Advantage)

Features that set the product apart. Not required, but valuable.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Structured examples (first-class `ExampleInfo`) | cobra/doc and gencodo parse raw strings heuristically (`$`-prefix, indentation); craft-cli examples are structured from declaration — no parsing ambiguity, no lost data | LOW | `BaseCommand.examples: list[tuple[str, str]]` — `(info, usage)` pairs; exposed as `examples` list of `ExampleInfo(info, usage)` |
| `related_commands` with auto-inference fallback | gencodo requires explicit Cobra Annotations; sphinx-click infers nothing; craft-cli infers from same `CommandGroup` when `related_commands=None` | MEDIUM | `BaseCommand.related_commands: list[str] | None`; `None` triggers same-group inference matching `HelpBuilder` other_command_names logic |
| Built-in Jinja2 utility filters | `indent(n)` and `repeat(char, n)` ship with the module — templates for reST underlines work out of the box without users writing custom filter glue | LOW | `indent` handles multi-line indentation; `repeat` enables `"=" * heading_len` for reST; matches gencodo's `funcMap` |
| `heading_len` context variable | reST underlines must equal the heading length — no other tool provides this pre-computed; users of cobra/doc have to work it out manually | LOW | `heading_len = len(command_name)`; trivial to compute, high value for reST users |
| `file_prepender` callback | Allows injection of front matter or licence headers per file — useful for Sphinx `.. include::` guards, Hugo/Docusaurus front matter | LOW | `file_prepender(filename) -> str`; optional, defaults to no-op; matches gencodo's callback pattern |
| Single-command writer interface (`gen_docs`) | `gen_docs(command, writer, template, appname, command_groups)` enables rendering to any `IO` — stdout, StringIO for tests, network streams — without touching the filesystem | LOW | Follows gencodo's `GenDocs(cmd, w, templateContent)` separation; makes unit testing trivial |
| No hardcoded format enum | cobra/doc has `GenMarkdownTree` / `GenRSTTree` as separate functions; gencodo also separates them; craft-cli has one function controlled entirely by the template — one less concept to learn | LOW | No `format` parameter or enum anywhere in the public API |
| `CommandGroup` awareness | sphinx-click and mkdocs-click don't understand command groups (Click doesn't have them); craft-cli's native `CommandGroup` structure feeds both related-command inference and the index template | MEDIUM | Index template receives grouped file list or flat list depending on template author's choice; `command_groups` always available |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good but create problems.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Built-in HTML or PDF output | "I want a complete doc site, not just source files" | Out of scope — that's Sphinx/MkDocs/Hugo's job; adding a site builder couples gendocs to a rendering stack and doubles the maintenance surface | Use gendocs to emit Markdown/reST, pass output to the user's chosen site builder |
| Example string parser (heuristic) | gencodo ships `ExampleParser` because Cobra examples are raw strings; users might want the same | craft-cli Python callers set `examples` as structured data from the start — adding a heuristic parser creates a second way to do things and a compatibility burden | Use `BaseCommand.examples = [("description", "$ command")]` directly |
| Format auto-detection from file extension | "Infer reST vs Markdown from `index_file_name`'s `.rst` / `.md` extension" | Fragile — what if the template emits Markdown to a `.rst` file? Conflates naming with content | Users supply the template; the template determines format implicitly |
| Watch mode / live reload | "Regenerate docs automatically when command code changes" | Requires a file watcher dependency and event loop, far beyond library scope | The calling build script can invoke `gen_docs_tree()` in a watch loop |
| Global flags in command docs | "Include `--verbose`, `--help`, etc. in each command's flag list" | Global flags are registered on a different parser (the Dispatcher's parser) and are identical for every command — duplicating them in every file creates maintenance burden and misleads users about what is command-specific | Document global flags once in the index template where `appname` context is available |
| Async / streaming file writes | "Non-blocking I/O for large CLIs" | craft-cli is a synchronous library; adding async diverges from the existing pattern and adds complexity for negligible benefit given typical CLI sizes | Synchronous `pathlib.Path.write_text()` is fast enough for any realistic CLI |
| Plugin / hook system for template context | "Let me add custom fields to the template context at runtime" | Premature generalisation; the template approach already handles custom presentation; context mutation creates an invisible extension surface | Supply a richer template that derives presentation from existing context fields |

## Feature Dependencies

```
[gen_docs_tree()]
    └──calls──> [gen_docs()]
                    └──requires──> [FlagInfo extraction via fill_parser()]
                    └──requires──> [ExampleInfo from BaseCommand.examples]
                    └──requires──> [related_commands inference from CommandGroup]
                    └──requires──> [Jinja2 template rendering + utility filters]

[Jinja2 utility filters (indent, repeat)]
    └──bundled-with──> [gen_docs()]

[related_commands inference]
    └──requires──> [command_groups passed to gen_docs_tree()]
    └──overridden-by──> [BaseCommand.related_commands explicit list]

[hidden command filtering]
    └──requires──> [BaseCommand.hidden attribute]  ← already exists

[file_prepender callback]
    └──enhances──> [gen_docs_tree()] (optional, no-op default)

[index template rendering]
    └──requires──> [gen_docs_tree() file list collected during command walk]

[heading_len context variable]
    └──enhances──> [reST template repeat filter usage]
    └──is-derived-from──> [command_name]
```

### Dependency Notes

- **`gen_docs_tree()` requires `gen_docs()`:** The tree walker collects filenames and delegates per-command rendering to `gen_docs()`; neither function is useful without the other at the public API level.
- **`FlagInfo` extraction requires `fill_parser()`:** gendocs instantiates a throwaway `argparse.ArgumentParser` and calls `command.fill_parser(parser)` to introspect flags — the same pattern the `Dispatcher` uses to load commands. No new parser protocol needed.
- **`related_commands` inference requires `command_groups`:** Inference is only possible when the full `CommandGroup` list is available; `gen_docs()` receives it so it can compute the same-group siblings that `HelpBuilder.get_command_help()` uses.
- **`heading_len` enhances reST templates:** It is derived from `len(command_name)` and exists solely to make the `repeat` filter usable without forcing template authors to write `{{ command_name | length }}` (which Jinja2 doesn't support by default).
- **`hidden` filtering is a terminal gate:** Commands with `hidden=True` are skipped before `gen_docs()` is even called — they never appear in the file list or the index.

## MVP Definition

### Launch With (v1)

Minimum viable product — what's needed to validate the concept.

- [ ] `gen_docs(command, writer, template, appname, command_groups)` — renders one command to any writer; the atomic unit
- [ ] `gen_docs_tree(appname, command_groups, output_dir, templates, file_prepender=None)` — writes whole command tree; the primary consumer entry point
- [ ] `TemplateInfo` dataclass with `index_file_name`, `index_template`, `command_template`
- [ ] Template context: `ref`, `command_name`, `short`, `long`, `synopsis`, `examples`, `flags`, `related_commands`, `heading_len`, `appname`
- [ ] `FlagInfo(name, usage, default_value)` — flag data extracted via argparse
- [ ] `ExampleInfo(info, usage)` — structured example pair from `BaseCommand.examples`
- [ ] `BaseCommand.examples: list[tuple[str, str]]` attribute (default `[]`)
- [ ] `BaseCommand.related_commands: list[str] | None` attribute (default `None` = auto-infer)
- [ ] Built-in Jinja2 filters: `indent(n)`, `repeat(char, n)`
- [ ] Hidden command filtering — skip `BaseCommand.hidden == True`
- [ ] Public symbols exported from `craft_cli/__init__.py`
- [ ] Full unit test coverage in `tests/unit/test_gendocs.py`

### Add After Validation (v1.x)

Features to add once core is working.

- [ ] `replaceSpaces` / `replace_spaces` Jinja2 filter — useful for filename generation in templates; trivial to add once the filter mechanism exists
- [ ] Validation of `TemplateInfo` fields with clear error messages — matches gencodo's `Validate()` but in Python; add when users report confusing Jinja2 errors from empty template strings

### Future Consideration (v2+)

Features to defer until product-market fit is established.

- [ ] Multiple `TemplateInfo` sets in a single call — for projects that need both `.md` and `.rst` output simultaneously; defer until a real use case arises
- [ ] `common` command prioritisation in index — surface `BaseCommand.common == True` commands first in the index template context; currently template authors can filter on `common` if needed by adding it to context
- [ ] Man page template support — well-defined format, could be added as an example template; no code changes required, just documentation

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| `gen_docs()` single-command renderer | HIGH | LOW | P1 |
| `gen_docs_tree()` tree walker + file writer | HIGH | LOW | P1 |
| `TemplateInfo` dataclass | HIGH | LOW | P1 |
| Template context (all fields) | HIGH | LOW | P1 |
| `FlagInfo` extraction via argparse | HIGH | MEDIUM | P1 |
| `ExampleInfo` + `BaseCommand.examples` | HIGH | LOW | P1 |
| `BaseCommand.related_commands` + inference | MEDIUM | MEDIUM | P1 |
| Built-in Jinja2 filters (`indent`, `repeat`) | MEDIUM | LOW | P1 |
| Hidden command filtering | HIGH | LOW | P1 |
| `file_prepender` callback | MEDIUM | LOW | P1 |
| `heading_len` context variable | MEDIUM | LOW | P1 |
| `replace_spaces` filter | LOW | LOW | P2 |
| `TemplateInfo` validation with clear errors | MEDIUM | LOW | P2 |
| Multiple output formats in one call | LOW | MEDIUM | P3 |
| `common` prioritisation in index context | LOW | LOW | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when possible
- P3: Nice to have, future consideration

## Competitor Feature Analysis

| Feature | cobra/doc (Go) | gencodo (Go, template-driven) | sphinx-click (Python/Click) | mkdocs-click (Python/Click) | craft-cli gendocs (our approach) |
|---------|---------------|-------------------------------|-----------------------------|-----------------------------|----------------------------------|
| Template-driven output | No (hardcoded Markdown / reST / man) | Yes (Go text/template) | No (hardcoded reST directives) | No (hardcoded Markdown) | Yes (Jinja2) |
| Format agnosticism | No | Yes | No (reST only) | No (Markdown only) | Yes |
| Per-command file output | Yes | Yes | No (inline in doc page) | No (inline in doc page) | Yes |
| Index file | Yes | Yes | No (user manages) | No (user manages) | Yes |
| Structured examples | No (raw string) | Yes (ExampleParser — heuristic) | No (raw string) | No (raw string) | Yes (first-class tuples, no parsing) |
| Flag extraction | Yes | Yes (non-inherited only) | Yes (inherited + own) | Yes | Yes (non-inherited via argparse) |
| Flag defaults in docs | Yes | Yes | Yes | Yes | Yes (`default_value` in `FlagInfo`) |
| Related commands | No | Yes (via Annotations) | No | No | Yes (auto-inferred from CommandGroup) |
| Hidden command filtering | Yes | Yes | Yes (configurable) | Yes (configurable) | Yes (always on; `hidden=True` skipped) |
| `file_prepender` / front matter | Yes (callback) | Yes (callback) | N/A | N/A | Yes (callback) |
| Heading level control | N/A | Via template | N/A | Yes (`depth` param) | Via template |
| Cross-reference anchors | Auto | Via template | Auto (Sphinx domain) | Auto (attr_list) | Via template (`ref` variable) |
| reST underline helpers | N/A | `repeat` + `HeadingLen` | N/A | N/A | `repeat` filter + `heading_len` |
| Sub-group / command group awareness | No | No (flat command tree) | No | No | Yes (CommandGroup-aware) |
| Single-command render API | Yes (`GenDocs`) | Yes (`GenDocs`) | No | No | Yes (`gen_docs()`) |

## Sources

- gencodo reference implementation: `/home/artem.konev@canonical.com/Documents/gencodo/gencodo.go`
- gencodo README: `/home/artem.konev@canonical.com/Documents/gencodo/README.md`
- gencodo example templates: `examples/command.md`, `examples/command.rst`, `examples/cli.rst`
- craft-cli PROJECT.md: `.planning/PROJECT.md`
- craft-cli dispatcher + BaseCommand: `craft_cli/dispatcher.py`
- craft-cli HelpBuilder: `craft_cli/helptexts.py`
- craft-cli Jinja2 completion module: `craft_cli/completion/completion.py`
- [sphinx-click documentation](https://sphinx-click.readthedocs.io/en/latest/usage/)
- [mkdocs-click GitHub](https://github.com/mkdocs/mkdocs-click)
- [cobra/doc Go package](https://pkg.go.dev/github.com/spf13/cobra/doc)

---
*Feature research for: CLI doc generator module (`craft_cli/gendocs.py`)*
*Researched: 2026-02-23*
