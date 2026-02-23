# Codebase Structure

**Analysis Date:** 2026-02-23

## Directory Layout

```
craft-cli-akcano/
├── craft_cli/                    # Main package: CLI framework
│   ├── __init__.py              # Public API exports
│   ├── dispatcher.py            # Command routing, BaseCommand, Dispatcher
│   ├── messages.py              # Message emission, logging, emitter singleton
│   ├── printer.py               # Terminal output formatting, progress bars
│   ├── errors.py                # Error class definitions
│   ├── helptexts.py             # Help text generation and HelpBuilder
│   ├── utils.py                 # Utility functions (humanize_list, etc.)
│   ├── pytest_plugin.py         # Pytest fixtures and test helpers
│   └── completion/              # Shell completion generation
│       ├── __init__.py
│       ├── __main__.py          # Entry point for completion script
│       └── completion.py        # Completion logic with jinja2 templates
├── tests/                       # Test suite
│   ├── conftest.py             # Pytest configuration
│   ├── factory.py              # Test factories for creating commands
│   ├── __init__.py
│   ├── unit/                   # Unit tests
│   │   ├── test_dispatcher.py
│   │   ├── test_messages_emitter.py
│   │   ├── test_messages_helpers.py
│   │   ├── test_messages_stream_cm.py
│   │   ├── test_printer.py
│   │   ├── test_errors.py
│   │   ├── test_completion.py
│   │   ├── test_help.py
│   │   └── __init__.py
│   └── integration/            # Integration tests
│       ├── test_logging.py
│       ├── test_messages_integration.py
│       ├── test_completion.py
│       └── __init__.py
├── docs/                       # Sphinx documentation
│   ├── conf.py
│   ├── autodoc/
│   ├── how-to-guides/
│   └── reuse/
├── examples.py                 # Example CLI implementations
├── pyproject.toml             # Package metadata and dependencies
├── README.md                  # Project overview
├── CONTRIBUTING.md            # Contribution guidelines
├── Makefile                   # Build targets
├── common.mk                  # Common makefile rules
└── uv.lock                    # Dependency lock file
```

## Directory Purposes

**craft_cli/:**
- Purpose: Core CLI framework package
- Contains: All public framework code, message handling, argument parsing
- Key files: `__init__.py` (public API), `dispatcher.py` (routing engine), `messages.py` (output), `errors.py` (exceptions)

**craft_cli/completion/:**
- Purpose: Shell completion script generation
- Contains: Jinja2-based completion template rendering and bash/zsh completion logic
- Key files: `completion.py` (generation), `bash_completion.sh.j2` (template)

**tests/:**
- Purpose: Test suite for the framework
- Contains: Unit and integration tests, test fixtures, test factories
- Key files: `conftest.py` (pytest config), `factory.py` (test helpers)

**tests/unit/:**
- Purpose: Unit tests for individual modules
- Contains: Tests for dispatcher, messages, printer, errors, help, completion
- Pattern: One test file per main module being tested

**tests/integration/:**
- Purpose: Integration tests for end-to-end functionality
- Contains: Tests for complete workflows (logging, completion, message integration)
- Pattern: Tests for cross-module interactions

**docs/:**
- Purpose: Sphinx documentation source
- Contains: API documentation, how-to guides, reusable content
- Key files: `conf.py` (Sphinx config)

## Key File Locations

**Entry Points:**
- `craft_cli/__init__.py`: Public API - what external packages import from craft_cli
- `craft_cli/completion/__main__.py`: Completion script generation entry point
- `examples.py`: Demonstration of framework usage

**Configuration:**
- `pyproject.toml`: Package metadata, dependencies, pytest plugin registration
- `pytest.ini` / `pyproject.toml [tool.pytest.ini_options]`: Test configuration
- `.pre-commit-config.yaml`: Pre-commit hooks

**Core Logic:**
- `craft_cli/dispatcher.py`: Command routing (300+ lines of core logic)
- `craft_cli/messages.py`: Message emission and logging (500+ lines)
- `craft_cli/printer.py`: Terminal output formatting (400+ lines)

**Testing:**
- `tests/factory.py`: Creates test command instances
- `tests/conftest.py`: Global pytest fixtures
- `craft_cli/pytest_plugin.py`: Pytest plugin with RecordingEmitter fixture

**Utilities:**
- `craft_cli/utils.py`: Small utility functions
- `craft_cli/helptexts.py`: Help text generation and HelpBuilder class
- `craft_cli/errors.py`: Error class definitions

## Naming Conventions

**Files:**
- Module files: `lowercase_with_underscores.py`
- Test files: `test_<module_name>.py` (co-located in tests/unit or tests/integration)
- Examples: `test_dispatcher.py`, `test_messages_emitter.py`

**Directories:**
- Package directories: `lowercase_with_underscores/`
- Logical grouping: `unit/`, `integration/`, `completion/`
- Examples: `craft_cli/`, `tests/unit/`, `craft_cli/completion/`

**Classes:**
- All classes: `PascalCase`
- Abstract base: Typically named with prefix like `Base` or suffix like `Interface`
- Examples: `BaseCommand`, `CommandGroup`, `Dispatcher`, `CraftError`

**Functions/Methods:**
- All functions and methods: `snake_case`
- Private/internal: Prefixed with `_`
- Examples: `emit.message()`, `_parse_options()`, `_get_log_filepath()`

**Constants:**
- All constants: `UPPERCASE_WITH_UNDERSCORES`
- Module-level: `_PRIVATE` prefix if internal
- Examples: `TERMINAL_WIDTH`, `_MAX_LOG_FILES`, `EmitterMode` (enum)

## Where to Add New Code

**New Command Type (for consumer applications):**
- Create subclass of `BaseCommand` in your application code
- Override: `name`, `help_msg`, `overview`, optionally `fill_parser()` and `run()`
- Location: In consuming package, not in craft_cli itself
- Example: See `examples.py` for complete example implementations

**New Global Argument:**
- Add `GlobalArgument` instance to list passed to `Dispatcher.__init__()` via `extra_global_args`
- Define short_option, long_option, help_message, and optionally choices/validator
- Location: In application setup code, not in craft_cli core
- Example: In dispatcher initialization: `extra_global_args=[GlobalArgument(...)]`

**New Message Type (expanding emit API):**
- Add method to `Emitter` class in `craft_cli/messages.py`
- Register in emitter.__all__ in `craft_cli/messages.py`
- Export in `craft_cli/__init__.py` if public
- Example: `emit.notice()`, `emit.warning()`, etc.

**New Error Type:**
- Create subclass of `CraftError` in `craft_cli/errors.py`
- Define custom initialization if needed beyond parent
- Export in `craft_cli/__init__.py` if public
- Example: `MyApplicationSpecificError(CraftError)`

**New Formatter/Output Handler:**
- Add to `Printer` class in `craft_cli/printer.py`
- Or create subclass for custom terminal handling
- Integrate with Emitter._show methods
- Location: `craft_cli/printer.py`

**Framework Tests:**
- Unit tests: `tests/unit/test_<module>.py`
- Integration tests: `tests/integration/test_<feature>.py`
- Use `create_command()` factory from `tests/factory.py`
- Use `emitter` fixture from `craft_cli/pytest_plugin.py`

**Documentation:**
- API docs: Auto-generated from docstrings
- How-to guides: `docs/how-to-guides/`
- Reusable content: `docs/reuse/`

## Special Directories

**craft_cli/completion/:**
- Purpose: Shell completion generation (bash/zsh)
- Contains: Jinja2 template for completion script
- Generated: Completion scripts are dynamically generated, not stored
- Committed: Template file `bash_completion.sh.j2` is committed

**.git/:**
- Purpose: Git repository metadata
- Generated: Yes
- Committed: No (it's the repo itself)

**docs/autodoc/:**
- Purpose: Auto-generated API documentation
- Generated: Yes (by Sphinx)
- Committed: No

**.github/:**
- Purpose: GitHub Actions workflows and configuration
- Generated: No
- Committed: Yes

**.planning/codebase/:**
- Purpose: GSD codebase analysis documents
- Generated: Yes (by GSD agents)
- Committed: Yes

## Package Public API

The following items are exported from `craft_cli/__init__.py` and are part of the stable public API:

- `BaseCommand`: Abstract base class for commands
- `CommandGroup`: NamedTuple for organizing commands
- `Dispatcher`: Main dispatcher/router class
- `GlobalArgument`: Definition of global CLI arguments
- `CraftError`: Base exception class
- `CraftCommandError`: Exception for command execution errors
- `ArgumentParsingError`: Exception for argument parsing failures
- `ProvideHelpException`: Internal exception to trigger help display
- `EmitterMode`: Enum for verbosity levels (QUIET, BRIEF, VERBOSE, DEBUG, TRACE)
- `emit`: Global singleton for message emission
- `HIDDEN`: argparse.SUPPRESS - hide arguments from help

Consumers should only import and use these public APIs. Internal modules (prefixed with _ or undocumented) are not guaranteed stable.

---

*Structure analysis: 2026-02-23*
