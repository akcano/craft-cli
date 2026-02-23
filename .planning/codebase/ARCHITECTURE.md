# Architecture

**Analysis Date:** 2026-02-23

## Pattern Overview

**Overall:** Plugin-based command dispatcher framework

**Key Characteristics:**
- Command-driven architecture with a central dispatcher handling command routing
- Separation of concerns: argument parsing, command execution, and message output are distinct
- Plugin pattern: external applications register commands via groups and the dispatcher routes them
- Hierarchical global and command-specific argument handling
- Comprehensive message emission system with verbosity modes and logging

## Layers

**Dispatcher Layer:**
- Purpose: Core command routing and execution orchestration
- Location: `craft_cli/dispatcher.py`
- Contains: `Dispatcher` class, `BaseCommand` abstract base, `CommandGroup` and `GlobalArgument` definitions
- Depends on: Messages (EmitterMode, emit), Help system, Errors
- Used by: Application entry points that need CLI command execution

**Message Emission Layer:**
- Purpose: Handle all user-facing output, logging, and verbosity control
- Location: `craft_cli/messages.py`
- Contains: `Emitter` class, `EmitterMode` enum, `emit` global instance, progress tracking
- Depends on: Printer, Error classes
- Used by: All layers for communicating with users

**Output/Printer Layer:**
- Purpose: Low-level terminal output formatting and control
- Location: `craft_cli/printer.py`
- Contains: `Printer` class with methods for showing messages with progress bars, timestamps, and formatting
- Depends on: Platform-specific terminal utilities
- Used by: Message emission layer

**Argument Parsing & Help Layer:**
- Purpose: Parse command-line arguments and generate help texts
- Location: `craft_cli/dispatcher.py` (parser implementation), `craft_cli/helptexts.py` (help generation)
- Contains: `_CustomArgumentParser`, `HelpBuilder`, help text templates
- Depends on: Standard argparse
- Used by: Dispatcher for pre-parsing and command-specific parsing

**Error Handling Layer:**
- Purpose: Define structured error types with detailed context
- Location: `craft_cli/errors.py`
- Contains: `CraftError`, `CraftCommandError`, `ArgumentParsingError`, `ProvideHelpException`
- Depends on: Nothing
- Used by: All layers for error handling and user communication

**Completion Layer:**
- Purpose: Generate shell completion scripts (bash/zsh)
- Location: `craft_cli/completion/completion.py`
- Contains: Completion generation logic for arbitrary dispatcher instances
- Depends on: Jinja2, dispatcher definitions
- Used by: Applications needing to provide shell completions

**Testing Integration Layer:**
- Purpose: Pytest plugin providing fixtures for testing CLI applications
- Location: `craft_cli/pytest_plugin.py`
- Contains: `RecordingEmitter` fixture for testing, initialization hooks
- Depends on: Pytest, messages module
- Used by: Test suites for CLI applications

## Data Flow

**Command Execution Flow:**

1. Application creates `Dispatcher` with command groups
2. User invokes CLI with arguments: `app command --global-opts args`
3. Dispatcher.pre_parse_args() extracts global options (-v, -q, --help, etc.)
4. Dispatcher routes to matching BaseCommand subclass
5. Dispatcher.load_command() instantiates command and parses its specific args
6. Dispatcher.run() invokes command.run(parsed_args) with user configuration
7. Command executes logic, emitting messages via global `emit` singleton
8. Return code flows back through dispatcher to process exit

**Message Emission Flow:**

1. Code calls emit.message() / emit.progress() / emit.debug() / etc.
2. Emitter.emit object routes to appropriate handler based on EmitterMode
3. Messages are both written to stdout/stderr AND logged to file
4. Printer handles terminal-specific formatting (progress bars, timestamps, ANSI codes)
5. Different verbosity modes suppress certain messages

**Help Generation Flow:**

1. User passes -h/--help or "help" command
2. Dispatcher.pre_parse_args() detects and raises ProvideHelpException
3. Exception handler calls _get_requested_help() to build help text
4. HelpBuilder examines command groups and generates formatted help
5. Text returned to user with appropriate exit code

**Error Handling Flow:**

1. CraftError raised anywhere in command execution
2. Dispatcher or application catches and routes to error handler
3. Error details extracted: message, resolution, docs_url, logpath
4. Emitter displays error with context based on verbosity mode
5. Application exits with error's return code

**State Management:**

- Global state: `emit` singleton maintains current mode, log file path, and buffering
- Local state: Each Dispatcher instance maintains parsed args, loaded command, and command class
- Command state: Each BaseCommand instance holds reference to app_config (passed at construction)
- No shared mutable state between commands; each command is independent

## Key Abstractions

**BaseCommand:**
- Purpose: Represents a single CLI command to be executed
- Examples: Any subclass implementing fill_parser() and run()
- Pattern: Template method pattern - subclasses override fill_parser() for args and run() for logic
- Lifecycle: Instantiated fresh per invocation with app_config

**Dispatcher:**
- Purpose: Routes arguments to correct command and orchestrates execution
- Examples: Single instance per application
- Pattern: Facade pattern - simplifies three-step process (pre_parse, load_command, run)
- Responsibility: Argument routing, help generation, error message formatting

**CommandGroup:**
- Purpose: Logical grouping of related commands for help organization
- Examples: ["Common", [BuildCommand, PackCommand]], ["Experimental", [DebugCommand]]
- Pattern: NamedTuple with name and command list
- Usage: Passed to Dispatcher to organize help output

**GlobalArgument:**
- Purpose: Define application-wide flags and options that apply to all commands
- Examples: -v/--verbose, -q/--quiet, --verbosity
- Pattern: Dataclass with validation in __post_init__
- Validation: Flags cannot have choices/validators; options can

**Emitter:**
- Purpose: Centralized message emission with mode-based filtering
- Examples: emit.message(), emit.debug(), emit.progress_bar()
- Pattern: Singleton with context managers for pausing
- Modes: QUIET, BRIEF, VERBOSE, DEBUG, TRACE with hierarchical message visibility

**HelpBuilder:**
- Purpose: Generate formatted help texts for commands and usage errors
- Examples: Converts command definitions to readable help strings
- Pattern: Builder pattern - accepts format options and generates appropriate text
- Formats: Plain text (default) and Markdown for structured display

## Entry Points

**Application Entry Point:**
- Location: Application code (usually main.py or __main__.py in consuming package)
- Triggers: User invokes application with arguments
- Responsibilities: Create Dispatcher, call pre_parse_args(), load_command(), run(), handle exceptions

**Pytest Plugin Entry Point:**
- Location: Registered via `[project.entry-points.pytest11]` in pyproject.toml
- Triggers: Pytest automatically loads when conftest imports from craft_cli
- Responsibilities: Initialize emitter in test mode, provide RecordingEmitter fixture

**Completion Entry Point:**
- Location: `craft_cli/completion/__main__.py`
- Triggers: Usually invoked by shell setup script (source-able file)
- Responsibilities: Generate completion script for interactive shell

## Error Handling

**Strategy:** Hierarchical exception types with structured error information

**Patterns:**
- `CraftError`: Base class for all expected errors with message, details, resolution, docs_url
- `CraftCommandError`: Extends CraftError with stdout/stderr from executed commands
- `ArgumentParsingError`: Signals bad user input, displayed with usage message
- `ProvideHelpException`: Internal signal to display help (not meant for users)
- Application catches exceptions and routes to emit.error() or similar

## Cross-Cutting Concerns

**Logging:**
- Centralized via Emitter using platformdirs for OS-specific log locations
- Log files created with timestamp in filename, limited to _MAX_LOG_FILES (5) with automatic rotation
- All messages written to stdout/stderr are also recorded in log file

**Validation:**
- Command arguments: Standard argparse validation via fill_parser()
- Global arguments: Custom validation in _parse_options() with choices and validators
- Command instantiation: Mandatory attributes (name, help_msg, overview) checked in BaseCommand.__init__()

**Authentication:**
- Not built into framework - delegated to command implementations
- App config (passed to BaseCommand) can carry auth context

**Internationalization:**
- Not implemented in framework itself
- Help texts and messages are all in English strings

---

*Architecture analysis: 2026-02-23*
