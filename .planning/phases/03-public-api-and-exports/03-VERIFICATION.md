---
phase: 03-public-api-and-exports
verified: 2026-02-23T00:00:00Z
status: passed
score: 14/14 must-haves verified
re_verification: false
---

# Phase 03: Public API and Exports Verification Report

**Phase Goal:** A caller can generate reference documentation for an entire command tree by calling gen_docs_tree() with their templates, and all public symbols are importable from craft_cli
**Verified:** 2026-02-23
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| #  | Truth | Status | Evidence |
|----|-------|--------|----------|
| 1  | gen_docs() renders a command's name, short description, and flags into a StringIO writer using a Jinja2 template string | VERIFIED | `test_gen_docs_renders_command_name`, `test_gen_docs_renders_flags`, `test_gen_docs_renders_short_description` all pass; `gen_docs()` exists at line 223 of `craft_cli/gendocs.py` calling `_make_jinja_env()` + `_build_template_context()` + `writer.write(compiled.render(context))` |
| 2  | gen_docs() returns None (write-only side effect) | VERIFIED | `test_gen_docs_returns_none` passes; function has no return statement (implicit `None`) |
| 3  | gen_docs() does not flush the writer | VERIFIED | `test_gen_docs_does_not_flush_writer` passes with tracking subclass; no `writer.flush()` call in implementation |
| 4  | gen_docs() compiles the template on each call (not pre-compiled) | VERIFIED | `env.from_string(template)` called inside function body on each invocation, no module-level cache |
| 5  | gen_docs_tree() writes one file per non-hidden command into output_dir | VERIFIED | `test_gen_docs_tree_creates_command_files` passes; implementation iterates `group.commands`, skips `cmd.hidden`, writes `(output_dir / filename).write_text(...)` |
| 6  | gen_docs_tree() writes an index file using the index template | VERIFIED | `test_gen_docs_tree_creates_index_file` and `test_gen_docs_tree_index_receives_files_context` pass; index written unconditionally after command loop |
| 7  | gen_docs_tree() creates output_dir if it does not exist | VERIFIED | `test_gen_docs_tree_creates_output_dir` passes; `output_dir.mkdir(parents=True, exist_ok=True)` at line 261 |
| 8  | gen_docs_tree() returns list[str] of command filenames only (no index) | VERIFIED | `test_gen_docs_tree_returns_command_filenames_only` passes; `generated` list built during command loop, index filename never appended |
| 9  | Hidden commands are absent from output files and returned filename list | VERIFIED | `test_gen_docs_tree_excludes_hidden_commands` passes; `if cmd.hidden: continue` guard in loop |
| 10 | file_prepender return value is prepended to both command files and index file | VERIFIED | `test_gen_docs_tree_file_prepender_on_command_files` and `test_gen_docs_tree_file_prepender_on_index_file` pass; both command path and index path check `if file_prepender is not None` |
| 11 | Per-command filenames use hyphenated form with configurable file_extension (default .md) | VERIFIED | `test_gen_docs_tree_hyphenated_filenames` and `test_gen_docs_tree_custom_file_extension` pass; `cmd.name.replace(" ", "-") + file_extension` at line 274 |
| 12 | FlagInfo, ExampleInfo, TemplateInfo, gen_docs, gen_docs_tree are all importable from craft_cli with no ImportError | VERIFIED | `test_public_symbols_importable` passes; live import `from craft_cli import ExampleInfo, FlagInfo, TemplateInfo, gen_docs, gen_docs_tree` succeeds |
| 13 | gendocs.py __all__ includes gen_docs and gen_docs_tree | VERIFIED | `__all__ = ["ExampleInfo", "FlagInfo", "TemplateInfo", "gen_docs", "gen_docs_tree"]` at line 32 |
| 14 | craft_cli/__init__.py __all__ includes all 5 new symbols in correct ASCII sort order | VERIFIED | `__all__` in `craft_cli/__init__.py` contains all 5 symbols; order verified: `ExampleInfo` after `EmitterMode`, `FlagInfo` before `GlobalArgument`, `TemplateInfo` before `emit`, `gen_docs`/`gen_docs_tree` after `emit` |

**Score:** 14/14 truths verified

---

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `craft_cli/gendocs.py` | gen_docs() public function (plan 03-01) | VERIFIED | Exists, 295 lines, contains `def gen_docs(`, substantive implementation composing `_make_jinja_env()` + `_build_template_context()` + writer.write |
| `tests/unit/test_gendocs.py` | gen_docs test coverage (plan 03-01) | VERIFIED | 65 tests, all pass; 6 gen_docs tests at lines 689–754 |
| `craft_cli/gendocs.py` | gen_docs_tree() public function (plan 03-02) | VERIFIED | Contains `def gen_docs_tree(` at line 243; 52-line substantive implementation |
| `tests/unit/test_gendocs.py` | gen_docs_tree test coverage (plan 03-02) | VERIFIED | 10 gen_docs_tree tests at lines 780–935, all pass |
| `craft_cli/__init__.py` | Public API exports (plan 03-03) | VERIFIED | Contains `from .gendocs import ExampleInfo, FlagInfo, TemplateInfo, gen_docs, gen_docs_tree` at line 41; `__all__` updated with all 5 symbols |
| `craft_cli/gendocs.py` | Updated __all__ with public functions (plan 03-03) | VERIFIED | `__all__` includes `gen_docs` and `gen_docs_tree` |
| `tests/unit/test_gendocs.py` | Importability test (plan 03-03) | VERIFIED | `test_public_symbols_importable` at line 943 passes |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `craft_cli/gendocs.py::gen_docs` | `craft_cli/gendocs.py::_make_jinja_env` | `env = _make_jinja_env()` | WIRED | Line 237: `env = _make_jinja_env()` |
| `craft_cli/gendocs.py::gen_docs` | `craft_cli/gendocs.py::_build_template_context` | `context = _build_template_context(...)` | WIRED | Line 239: `context = _build_template_context(command_class, appname, command_groups)` |
| `craft_cli/gendocs.py::gen_docs_tree` | `craft_cli/gendocs.py::_make_jinja_env` | `env = _make_jinja_env()` | WIRED | Line 263: `env = _make_jinja_env()` |
| `craft_cli/gendocs.py::gen_docs_tree` | `craft_cli/gendocs.py::_build_template_context` | `context = _build_template_context(...)` | WIRED | Line 275: `context = _build_template_context(cmd, appname, command_groups)` |
| `craft_cli/gendocs.py::gen_docs_tree` | `pathlib.Path.mkdir` | `output_dir.mkdir(parents=True, exist_ok=True)` | WIRED | Line 261: `output_dir.mkdir(parents=True, exist_ok=True)` |
| `craft_cli/__init__.py` | `craft_cli/gendocs.py` | `from .gendocs import ExampleInfo, FlagInfo, TemplateInfo, gen_docs, gen_docs_tree` | WIRED | Line 41 of `__init__.py`; all 5 symbols re-exported in `__all__` |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| API-01 | 03-01 | `gen_docs(command, writer, template, appname, command_groups)` renders single command to IO writer | SATISFIED | `gen_docs()` implemented at line 223; 6 passing tests confirm rendering of name, flags, short description, None return, no-flush |
| API-02 | 03-02 | `gen_docs_tree(...)` iterates all non-hidden commands, writes files to output_dir, generates index; file_prepender optional | SATISFIED | `gen_docs_tree()` implemented at line 243; 10 passing tests confirm full behavior. Note: REQUIREMENTS.md says "calls gen_docs() for each" but implementation correctly compiles templates once before the loop (design decision in CONTEXT.md). The observable contract — one file per command, index file, file_prepender applied — is fully met. |
| API-03 | 03-02 | Hidden commands excluded from gen_docs_tree() output | SATISFIED | `if cmd.hidden: continue` guard at line 273; `test_gen_docs_tree_excludes_hidden_commands` passes |
| API-04 | 03-02 | output_dir created if it doesn't exist | SATISFIED | `output_dir.mkdir(parents=True, exist_ok=True)` at line 261. REQUIREMENTS.md wording says `os.makedirs` but `pathlib.Path.mkdir` is semantically equivalent and required by ruff PTH rules. Observable behavior — directory creation — is verified by `test_gen_docs_tree_creates_output_dir`. |
| API-05 | 03-02 | gen_docs_tree() returns list[str] of generated filenames | SATISFIED | Returns `generated` list (command filenames only); `test_gen_docs_tree_returns_command_filenames_only` passes |
| EXP-01 | 03-03 | FlagInfo, ExampleInfo, TemplateInfo, gen_docs, gen_docs_tree added to craft_cli/__init__.py __all__ | SATISFIED | All 5 in `__all__`; import statement at line 41; `test_public_symbols_importable` passes |
| TEST-01 | 03-01, 03-02, 03-03 | Unit tests covering all public + private API | SATISFIED | 65 tests in `tests/unit/test_gendocs.py` covering all dataclasses, all private helpers, gen_docs, gen_docs_tree, importability; 726 total unit tests pass |

**Orphaned requirements check:** No requirements mapped to Phase 3 in REQUIREMENTS.md traceability table that are absent from plan frontmatter. All 7 required IDs (API-01, API-02, API-03, API-04, API-05, EXP-01, TEST-01) are present and satisfied.

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| None | — | No TODOs, placeholders, empty implementations, or stub returns found | — | — |

Scanned `craft_cli/gendocs.py`, `craft_cli/__init__.py`, and `tests/unit/test_gendocs.py` for: TODO/FIXME/HACK/PLACEHOLDER comments, `return null`/`return {}`/`return []` stubs, console.log-only implementations. None found.

---

### Human Verification Required

None. All observable behaviors are verifiable programmatically:

- Template rendering verified by test assertions on writer output
- File I/O verified by tmp_path fixture reads
- Import behavior verified by live import execution
- Directory creation verified by `tmp_path / "nested" / "docs"` existence assertion
- Return value shape verified by equality assertion

---

### Gaps Summary

No gaps. All 14 must-have truths are verified, all 7 requirement IDs are satisfied, all key links are wired, no anti-patterns found, full test suite (726 tests) passes clean.

One minor discrepancy noted between REQUIREMENTS.md wording (API-04 says `os.makedirs`) and implementation (`pathlib.Path.mkdir`) — this is intentional per ruff PTH rules documented in the plan, and the observable behavior is identical. Not a gap.

---

_Verified: 2026-02-23_
_Verifier: Claude (gsd-verifier)_
