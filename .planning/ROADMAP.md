# Roadmap: craft-cli gendocs

## Overview

Three phases following the dependency graph: data structures first (no deps), then private helpers
that read from those structures, then public functions and exports that compose the helpers. Each
phase is independently testable. The reference implementation (gencodo) validates the design; all
open questions were resolved during research. No infrastructure dependencies, no external API
integrations — this is a pure library module added to an existing codebase.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Data Structures** - Define FlagInfo, ExampleInfo, TemplateInfo dataclasses and extend BaseCommand with examples and related_commands attributes (completed 2026-02-23)
- [ ] **Phase 2: Private Helpers** - Implement argparse flag extraction, related-command inference, template context builder, and Jinja2 environment factory
- [x] **Phase 3: Public API and Exports** - Implement gen_docs() and gen_docs_tree(), update __init__.py exports, and deliver full test coverage (completed 2026-02-23)

## Phase Details

### Phase 1: Data Structures
**Goal**: The value objects that carry all structured data exist and are importable
**Depends on**: Nothing (first phase)
**Requirements**: DATA-01, DATA-02, DATA-03, DATA-04, DATA-05
**Success Criteria** (what must be TRUE):
  1. FlagInfo(name, usage, default_value) can be constructed and its fields read back
  2. ExampleInfo(info, usage) can be constructed and its fields read back
  3. TemplateInfo(index_file_name, index_template, command_template) validates that all fields are non-empty, raising ValueError if any are blank
  4. A BaseCommand subclass can declare examples = [("desc", "cmd")] and related_commands = ["other"] as class-level attributes without breaking existing BaseCommand validation
  5. A BaseCommand subclass that declares neither examples nor related_commands still has examples defaulting to [] and related_commands defaulting to None
**Plans:** 2/2 plans complete
Plans:
- [ ] 01-01-PLAN.md — TDD: FlagInfo, ExampleInfo, TemplateInfo dataclasses in gendocs.py
- [ ] 01-02-PLAN.md — Extend BaseCommand with examples and related_commands attributes

### Phase 2: Private Helpers
**Goal**: The internal machinery for extracting argparse metadata, inferring related commands, and building the Jinja2 template context is correct and tested in isolation
**Depends on**: Phase 1
**Requirements**: HELP-01, HELP-02, HELP-03, HELP-04
**Success Criteria** (what must be TRUE):
  1. _extract_flags() returns a list of FlagInfo for a command's declared flags and does not include --help or suppressed flags
  2. _infer_related() returns a command's explicit related_commands list when set, and otherwise returns the names of visible (non-hidden) sibling commands in the same CommandGroup excluding the command itself
  3. _build_template_context() returns a dict with all required keys: ref, command_name, short, long, synopsis, examples, flags, related_commands, heading_len, appname
  4. The Jinja2 Environment produced by _make_jinja_env() uses StrictUndefined (missing variables raise errors), autoescape=False, and has indent and repeat filters registered where indent indents every line including the first
**Plans:** 2 plans
Plans:
- [ ] 02-01-PLAN.md — TDD: _extract_flags and _make_jinja_env (independent helpers)
- [ ] 02-02-PLAN.md — TDD: _infer_related and _build_template_context (dependent helpers)

### Phase 3: Public API and Exports
**Goal**: A caller can generate reference documentation for an entire command tree by calling gen_docs_tree() with their templates, and all public symbols are importable from craft_cli
**Depends on**: Phase 2
**Requirements**: API-01, API-02, API-03, API-04, API-05, EXP-01, TEST-01
**Success Criteria** (what must be TRUE):
  1. gen_docs() renders a single command to a provided IO writer using a Jinja2 template string, producing output that contains the command name, short description, and any flags
  2. gen_docs_tree() writes one file per non-hidden command plus one index file into output_dir, creating the directory if it does not exist, and returns the list of generated filenames
  3. Commands with hidden = True are absent from gen_docs_tree() output files and absent from the returned filename list
  4. When file_prepender is provided to gen_docs_tree(), its return value is prepended to each written file's content
  5. FlagInfo, ExampleInfo, TemplateInfo, gen_docs, and gen_docs_tree are all importable directly from craft_cli with no ImportError
  6. tests/unit/test_gendocs.py covers dataclass construction and validation, _extract_flags(), _infer_related(), _build_template_context(), gen_docs() rendering in markdown and reST templates, gen_docs_tree() file output, hidden command exclusion, and file_prepender callback
**Plans:** 3/3 plans complete
Plans:
- [ ] 03-01-PLAN.md — TDD: gen_docs() single command rendering
- [ ] 03-02-PLAN.md — TDD: gen_docs_tree() full documentation tree
- [ ] 03-03-PLAN.md — Export public symbols from craft_cli

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Data Structures | 2/2 | Complete   | 2026-02-23 |
| 2. Private Helpers | 0/2 | Not started | - |
| 3. Public API and Exports | 3/3 | Complete   | 2026-02-23 |
