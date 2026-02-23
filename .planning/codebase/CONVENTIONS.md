# Coding Conventions

**Analysis Date:** 2026-02-23

## Naming Patterns

**Files:**
- Modules use lowercase with underscores: `dispatcher.py`, `messages.py`, `printer.py`
- Test files use `test_*.py` pattern: `test_dispatcher.py`, `test_errors.py`
- Private modules use leading underscore: `_version.py`

**Functions:**
- Use snake_case: `humanize_list()`, `_get_log_filepath()`, `_get_traceback_lines()`
- Private functions use leading underscore: `_parse_options()`, `_get_global_options()`
- Factory/helper functions use descriptive names: `create_command()`, `get_initiated_emitter()`

**Variables:**
- Use snake_case for all variables: `commands_groups`, `global_arguments`, `parsed_args`
- Loop variables follow convention: `_cmd_class`, `_stored_class`, `i`, `x`
- Private instance variables use leading underscore: `_command_class`, `_loaded_command`, `_help_builder`
- Constants use UPPER_CASE: `_MAX_LOG_FILES`, `_PIPE_READER_CHUNK_SIZE`, `TESTMODE`, `ANSI_CLEAR_LINE_TO_END`

**Types:**
- Use modern type hints with `|` union syntax: `dict[str, Any]`, `str | None`, `int | None`
- Use `from __future__ import annotations` at top of modules for forward references
- Use proper generic types from `typing` module: `Literal`, `NamedTuple`, `Any`, `TypeVar`
- Type annotations on all public function parameters and returns (strict mypy enforcement)

**Classes:**
- Use PascalCase: `BaseCommand`, `CommandGroup`, `GlobalArgument`, `CraftError`, `Dispatcher`
- Private classes use leading underscore: `_CustomArgumentParser`, `_MessageInfo`, `_Spinner`
- Dataclasses use `@dataclasses.dataclass` decorator: See `GlobalArgument`, `_MessageInfo`
- NamedTuple for immutable records: `CommandGroup`

## Code Style

**Formatting:**
- Line length: 88 characters (enforced by Ruff)
- Indentation: 4 spaces (verified by .editorconfig)
- String quotes: Double quotes preferred (enforced by Ruff formatter)
- Line ending: LF (POSIX style, configured in .editorconfig)
- Trailing whitespace: Not allowed
- Final newline required in all files

**Linting:**
- Tool: Ruff (configured in pyproject.toml)
- Run formatter with: `ruff format`
- Run linter with: `ruff check --fix`
- Strict rules enabled across codebase with comprehensive rule set (183+ rules selected)
- Security checks enabled: Bandit rules (S101, S102, etc.), no hardcoded passwords, no shell=true
- Per-file exceptions documented: Tests exclude D (docstrings), ANN (type annotations), ARG (unused args), S101 (asserts)

**Type Checking:**
- Tool: mypy v1.19.1 and Pyright (snap-based)
- Strict mypy configuration enabled for `craft_cli` module
- mypy overrides: Tests allow non-strict mode (less stringent for test code)
- Extra checks enabled: `warn_return_any`, `disallow_subclassing_any`, `disallow_untyped_decorators`, `disallow_any_generics`

## Import Organization

**Order:**
1. `from __future__ import annotations` (when needed)
2. Standard library imports (stdlib)
3. Third-party imports (external packages)
4. Local imports (internal craft_cli imports)

**Example from dispatcher.py:**
```python
from __future__ import annotations

import argparse
import dataclasses
import difflib
from collections.abc import Callable, Sequence
from typing import Any, Literal, NamedTuple, NoReturn

from craft_cli import EmitterMode, emit
from craft_cli.errors import ArgumentParsingError, ProvideHelpException
from craft_cli.helptexts import HelpBuilder, OutputFormat
from craft_cli.utils import humanize_list
```

**isort Configuration:**
- Multi-line output: 3 (vertical hanging indent)
- Include trailing comma: true
- Line length: 88
- Enforce newline before comments: true

**Path Aliases:**
- No path aliases configured; use absolute imports from package root
- Relative imports not used in this codebase

## Error Handling

**Patterns:**
- Raise specific exception types: `TypeError`, `ValueError`, `RuntimeError`, `KeyError`
- Use exception chaining with `raise ... from None` when suppressing context
- Use exception chaining with `raise ... from <exception>` when preserving context
- Custom exceptions inherit from `Exception` or specific base classes

**Examples from codebase:**
```python
# From dispatcher.py - specific, chained exceptions
raise ArgumentParsingError(full_msg)
raise self._build_usage_exc(msg) from None  # Suppress context
raise RuntimeError("Need to parse arguments...")

# From errors.py - custom exception with attributes
class CraftError(Exception):
    """Signal a program error with a lot of information to report."""
    message: str
    details: str | None
    resolution: str | None
```

## Logging

**Framework:** No external logging library used; instead uses Python's built-in `logging` module

**Patterns:**
- Emit messages via craft_cli's `emit` module: `emit.trace()`, `emit.progress()`, `emit.error()`
- Log levels correspond to EmitterMode: QUIET, BRIEF, VERBOSE, DEBUG, TRACE
- Custom handler `_Handler` attaches to root logger

**Example from dispatcher.py:**
```python
emit.trace(f"Command parsed sysargs: {self._parsed_command_args}")
emit.progress("Running appname without a command...", permanent=True)
```

## Comments

**When to Comment:**
- Explain WHY, not WHAT; code should be self-documenting
- Document complex logic or non-obvious decisions
- Mark workarounds or temporary solutions
- Include issue references for context

**JSDoc/Docstrings:**
- Module-level docstring: One-line summary of module purpose
- Class docstring: Comprehensive description of class behavior and usage
- Public method docstring: Parameter descriptions with `:param` tags, return with `:return:`
- Private methods: Lighter docstrings, focus on what not why
- One-line docstrings use triple quotes on same line: `"""Brief summary."""`
- Multi-line docstrings: Opening triple quotes on own line, closing on own line

**Example from dispatcher.py:**
```python
class BaseCommand:
    """Base class to build application commands.

    Subclass this to create a new command; the subclass must define the ``name``,
    ``help_msg``, and ``overview`` attributes. Additionally, it may override the
    ``common`` and ``hidden`` attributes to change from their default values.

    The subclass may also override some methods for the proper command behaviour (see each
    method's docstring).

    Finally, the subclass must be declared in the corresponding section of command groups
    indicated to the Dispatcher.
    """

    def fill_parser(self, parser: _CustomArgumentParser) -> None:
        """Specify command's specific parameters.

        Each command parameters are independent of other commands, but note there are some
        global ones (see `main.Dispatcher._build_argument_parser`).

        If this method is not overridden, the command will not have any parameters.

        :param parser: The object to fill with this command's parameters.
        """
```

## Function Design

**Size:**
- Functions should be reasonably scoped; complex multi-method dispatchers like `_parse_options()` (56 lines) are acceptable for core logic
- Avoid deeply nested logic; extract helper functions when nesting exceeds 2-3 levels

**Parameters:**
- Use type hints on all parameters
- Keyword-only arguments for options: `def __init__(..., *, summary: str = "")`
- Use `|` for union types: `app_config: dict[str, Any] | None`
- Max 8 positional arguments (enforced by Ruff's pylint rule)

**Return Values:**
- Annotate all returns with type hint
- Use `int | None` for command return codes (allows 0, non-zero, or None)
- Use `NoReturn` for functions that always raise or exit: `def error(self, message: str) -> NoReturn:`

**Example from dispatcher.py:**
```python
def pre_parse_args(
    self,
    sysargs: list[str],
    app_config: Any = None,  # noqa: ANN401
) -> dict[str, Any]:
    """Pre-parse sys args.

    Several steps:
    - extract the global options and detects the possible command and its args
    - validate global options and apply them
    - validate that command is correct (NOT loading and parsing its arguments)

    If provided, ``app_config`` is passed to the command to be validated.
    """
```

## Module Design

**Exports:**
- Use `__all__` to define public API: `__all__ = ["CraftError"]`
- Import order in `__all__` matches import order in module
- Private exports (starting with `_`) not listed in `__all__`

**Barrel Files:**
- `craft_cli/__init__.py` re-exports public API from submodules
- Breaks cyclic dependencies with comment: `from .messages import EmitterMode, emit  # isort:skip`

**Example from craft_cli/__init__.py:**
```python
from .messages import EmitterMode, emit  # isort:skip
from .dispatcher import BaseCommand, CommandGroup, Dispatcher, GlobalArgument
from .errors import (
    ArgumentParsingError,
    CraftError,
    CraftCommandError,
    ProvideHelpException,
)
from .helptexts import HIDDEN

__all__ = [
    "ArgumentParsingError",
    "BaseCommand",
    "CommandGroup",
    "CraftCommandError",
    "CraftError",
    "Dispatcher",
    "EmitterMode",
    "GlobalArgument",
    "HIDDEN",
    "ProvideHelpException",
    "emit",
]
```

## Docstring Rules Configuration

**Ignored decorators** (don't require docstrings):
- `typing.overload`
- `overrides.override`, `overrides.overrides`
- `typing.override`, `typing_extensions.override`

This allows child classes to inherit docstrings from parent classes without duplication.

---

*Convention analysis: 2026-02-23*
