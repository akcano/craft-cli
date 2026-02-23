# Testing Patterns

**Analysis Date:** 2026-02-23

## Test Framework

**Runner:**
- Pytest 8.4.2
- Config file: `pyproject.toml` under `[tool.pytest.ini_options]`
- Min version: 7.0
- Test paths: `tests` directory
- xfail_strict: true (all expected failures must be properly marked)

**Assertion Library:**
- Built-in pytest assertions: `assert`, `assert x == y`
- pytest markers for special cases: `@pytest.mark.parametrize()`, `@pytest.mark.slow`

**Run Commands:**
```bash
pytest                        # Run all tests
pytest tests/unit/            # Run unit tests only
pytest -v                     # Verbose output showing test names
pytest --cov                  # With coverage report
pytest -k "dispatcher"        # Run tests matching pattern
pytest -m slow               # Run tests marked as slow
```

**Coverage:**
- Config: `[tool.coverage.run]` in pyproject.toml
- Branch coverage enabled: `branch = true`
- Omit: `tests/**` (don't count test code itself)
- Generate report: `pytest --cov=craft_cli --cov-report=html`

## Test File Organization

**Location:**
- Unit tests: `tests/unit/` (co-located pattern - mirrors source structure)
- Integration tests: `tests/integration/`
- Conftest: `tests/conftest.py`, `tests/unit/__init__.py`, `tests/integration/__init__.py`
- Factories: `tests/factory.py` (shared test utilities)

**Naming:**
- Test files: `test_<module_name>.py` (e.g., `test_dispatcher.py` for `dispatcher.py`)
- Test functions: `test_<feature>_<scenario>()` (e.g., `test_dispatcher_pre_parsing()`)
- Test classes: Not used; flat function-based organization

**Structure:**
```
tests/
├── conftest.py                 # Global fixtures, module-wide setup
├── factory.py                  # Test helpers and factories
├── unit/
│   ├── __init__.py
│   ├── test_dispatcher.py      # 739 lines, 40+ test functions
│   ├── test_errors.py          # 106 lines, error class tests
│   ├── test_messages_emitter.py # 1534 lines, comprehensive emitter tests
│   └── ...
└── integration/
    ├── __init__.py
    ├── test_completion.py
    ├── test_logging.py
    └── test_messages_integration.py
```

## Test Structure

**Suite Organization:**

From `test_dispatcher.py`:
```python
# Section comment for logical grouping
# --- Tests for the Dispatcher

@pytest.mark.parametrize("docs_base_url", [None, "www.craft-app.com/docs/3.14159"])
def test_dispatcher_help_init(docs_base_url):
    """Init the help infrastructure properly."""
    groups = [CommandGroup("title", [create_command("somecommand")])]
    dispatcher = Dispatcher(
        "test-appname", groups, summary="test summary", docs_base_url=docs_base_url
    )

    assert dispatcher._help_builder.appname == "test-appname"
    assert dispatcher._help_builder.general_summary == "test summary"
    assert dispatcher._help_builder._docs_base_url == docs_base_url
```

**Patterns:**

1. **Docstring**: Every test function has a one-line docstring explaining what is tested
2. **Setup**: Arrange fixtures and objects at start of test function
3. **Action**: Execute code being tested in middle section
4. **Assertion**: Assert expected outcomes at end
5. **Parametrize**: Use `@pytest.mark.parametrize()` for testing multiple scenarios

From `test_messages_emitter.py`:
```python
@pytest.fixture(autouse=True)
def init_emitter():
    """Disable the automatic init emitter fixture for this entire module."""
    # Fixture with no body disables autouse from global conftest

@pytest.fixture(autouse=True)
def clean_logging_handler():
    """Remove the used handler to properly isolate tests."""
    logger = logging.getLogger("")
    to_remove = [x for x in logger.handlers if isinstance(x, _Handler)]
    for handler in to_remove:
        logger.removeHandler(handler)

@pytest.fixture
def get_initiated_emitter(tmp_path, monkeypatch):
    """Provide an initiated Emitter ready to test.

    It has a patched "printer" and an easy way to test its calls (after it was initiated).

    It's used almost in all tests (except those that test the init call).
    """
    fake_logpath = str(tmp_path / FAKE_LOG_NAME)
    monkeypatch.setattr(messages, "_get_log_filepath", lambda appname: fake_logpath)
    with patch("craft_cli.messages.Printer", autospec=True) as mock_printer:

        def func(mode, *, greeting="default greeting", **kwargs):
            emitter = RecordingEmitter()
            emitter.init(mode, "testappname", greeting, **kwargs)
            emitter.printer_calls = mock_printer.mock_calls
            emitter.printer_calls.clear()
            return emitter

        yield func
```

## Mocking

**Framework:** `unittest.mock` (built-in) and `pytest-mock` (provides `mocker` fixture)

**Patterns:**

1. **Direct patch with context manager:**
```python
from unittest.mock import patch, call

with patch("craft_cli.messages.Printer", autospec=True) as mock_printer:
    emitter = RecordingEmitter()
    emitter.init(mode, "testappname", greeting)

    assert mock_printer.mock_calls == [
        call(fake_logpath),
        call().show(None, "greeting"),
    ]
```

2. **Using pytest-mock fixture:**
```python
@pytest.fixture
def mock_isatty(mocker):
    return mocker.patch("sys.stdin.isatty", return_value=True)

@pytest.fixture
def mock_input(mocker):
    return mocker.patch("builtins.input", return_value="")
```

3. **Using monkeypatch for module attributes:**
```python
def test_something(monkeypatch):
    fake_logpath = str(tmp_path / FAKE_LOG_NAME)
    monkeypatch.setattr(messages, "_get_log_filepath", lambda appname: fake_logpath)
```

4. **Spy/recording decorators on test objects:**
```python
class RecordingEmitter(Emitter):
    """Class to cheat pyright. Otherwise it complains I'm setting printer_class to Emitter."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.printer_calls = []

class RecordingPrinter(Printer):
    """A Printer isolated from outputs. Instead, it records all messages to print."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.written_terminal_lines = []
        self.written_terminal_bars = []
        self.written_captured_lines = []
        self.written_captured_bars = []
        self.logged = []
        self.spinner = RecordingSpinner(self)
        self.spinner.start()

    def _write_line_terminal(self, message, *, spintext=None):
        """Overwrite the real one to avoid it and record the message and maybe the spintext."""
        if spintext is not None:
            self.written_terminal_lines.append((message, spintext))
        else:
            self.written_terminal_lines.append(message)
```

**What to Mock:**
- External I/O: File system, network calls, stdin/stdout
- System functions: `sys.platform`, `os.environ`, time-dependent calls
- Third-party library calls
- Internal dependencies when testing in isolation

**What NOT to Mock:**
- Core business logic (unless testing error handling)
- Pure data structures (test with real objects)
- Standard library helpers (`logging`, `pathlib`)
- The code under test itself

## Fixtures and Factories

**Test Data / Factories:**

From `tests/factory.py`:
```python
def create_command(
    name: str,
    help_msg: str = "",
    *,
    common: bool = False,
    hidden: bool = False,
    overview: str = "",
    class_name: str = "MyCommand",
) -> type["BaseCommand"]:
    """Helper to create commands."""
    attribs = {
        "name": name,
        "help_msg": help_msg,
        "common": common,
        "hidden": hidden,
        "overview": overview,
        "needs_config": False,
        "run": lambda parsed_args: None,
    }
    return type(class_name, (BaseCommand,), attribs)
```

**Location:**
- Test helpers: `tests/factory.py` (shared utilities)
- Parametrization: Inline with `@pytest.mark.parametrize()`
- Fixtures with scope: `conftest.py` for session/module-wide fixtures

**Fixture Scope:**
```python
@pytest.fixture
def recording_printer(tmp_path):
    """Provide a recording printer. (function scope by default)"""
    recording_printer = RecordingPrinter(tmp_path / "test.log")
    yield recording_printer
    if not recording_printer.stopped:
        recording_printer.stop()

@pytest.fixture(params=EmitterMode)
def emitter_mode(request) -> EmitterMode:
    """Parametrized fixture testing all EmitterMode values."""
    return request.param
```

## Coverage

**Requirements:** No explicit requirement; coverage is measured but not enforced

**View Coverage:**
```bash
pytest --cov=craft_cli --cov-report=html  # Generate HTML report
pytest --cov=craft_cli --cov-report=term  # Show in terminal
```

**Excluded from coverage:**
- Test files themselves: `omit = ["tests/**"]`
- Conditional TYPE_CHECKING blocks: `exclude_also = ["if (typing\\.)?TYPE_CHECKING:"]`

## Test Types

**Unit Tests:**
- Location: `tests/unit/`
- Scope: Individual classes and functions in isolation
- Examples: `test_dispatcher.py`, `test_errors.py`, `test_messages_emitter.py`
- Approach: Use mocks for dependencies, test single units with multiple scenarios
- Size: Test files range from 106 to 1793 lines depending on module complexity

**Integration Tests:**
- Location: `tests/integration/`
- Scope: Multiple components working together
- Examples: `test_logging.py`, `test_completion.py`
- Approach: Use real objects where possible, test end-to-end flows
- Fewer tests than units, but broader scope

**E2E Tests:**
- Framework: Not formally used
- Note: Some integration tests serve as quasi-E2E (full command execution)

## Common Patterns

**Async Testing:**
Not applicable - this is a synchronous CLI library without async code.

**Error Testing:**
```python
# From test_dispatcher.py
def test_dispatcher_missing_parsing():
    """Avoids loading the command if args not pre-parsed."""
    cmd = create_command("somecommand")
    groups = [CommandGroup("title", [cmd])]
    dispatcher = Dispatcher("appname", groups)
    with pytest.raises(RuntimeError) as exc_cm:
        dispatcher.load_command("test-config")
    assert (
        str(exc_cm.value)
        == "Need to parse arguments (call 'pre_parse_args') before loading the command."
    )
```

**Parametrized Error Tests:**
```python
# From test_errors.py
@pytest.mark.parametrize(
    ("stderr", "expected"), [(None, None), ("text", "text"), (b"text", "text")]
)
def test_command_error(stderr, expected):
    err = CraftCommandError("message", stderr=stderr)
    assert err.stderr == expected
```

**Assertion Helpers:**
```python
# From test_dispatcher.py
def emitter_methods(
    init: bool,
    stop: bool = True,
    exclude: list[str] | None = None,
) -> list[Callable[..., Any]]:
    """Provide a list of all public methods on an Emitter object."""
    if exclude is None:
        exclude = []
    emitter = Emitter()
    if init:
        emitter.init(EmitterMode.QUIET, "testappname", "default greeting")
        if stop:
            emitter.ended_ok()

    all_methods = [item for item in dir(Emitter) if item[0] != "_"]
    all_methods = [item for item in all_methods if item not in exclude]
    all_methods = [getattr(emitter, item) for item in all_methods]
    return [item for item in all_methods if callable(item)]
```

**Marker Usage:**
```python
# From pyproject.toml
markers = ["slow: slow tests"]

# Usage in test file
@pytest.mark.slow
def test_slow_operation():
    """This test is marked as slow and can be skipped with: pytest -m 'not slow'"""
```

## Test Configuration Details

**pytest.ini_options:**
- `minversion = "7.0"` - Minimum pytest version required
- `testpaths = "tests"` - Where to discover tests
- `xfail_strict = true` - Marked xfail tests that pass will fail the suite
- `addopts = "--ignore=tests/spread"` - Ignore spread tests (integration testing framework)
- `markers = ["slow: slow tests"]` - Custom marker definitions

**Per-test type linting exemptions** (from pyproject.toml):
- Tests exclude docstring checks (D), type annotations (ANN), unused args (ARG)
- Tests allow assertions (S101), os.chmod permissive masks (S103), temp files (S108)
- Tests allow magic values (PLR2004) and many function arguments (PLR0913)
- Tests allow accessing private members (SLF)

---

*Testing analysis: 2026-02-23*
