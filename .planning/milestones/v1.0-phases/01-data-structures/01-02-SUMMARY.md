---
phase: 01-data-structures
plan: 02
subsystem: api
tags: [dispatcher, base-command, examples, related-commands, documentation]

# Dependency graph
requires: []
provides:
  - BaseCommand.examples class-level attribute (list[tuple[str, str]], default [])
  - BaseCommand.related_commands class-level attribute (list[str] | None, default None)
  - Three tests confirming default and override behavior
affects: [phase-2-documentation-generation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Class-level annotated attributes with defaults for optional documentation metadata
    - Type annotations using list[X] | None pattern for optional collections

key-files:
  created: []
  modified:
    - craft_cli/dispatcher.py
    - tests/unit/test_dispatcher.py
    - tests/factory.py

key-decisions:
  - "No validation added in __init__ for examples/related_commands — consumers validate at doc-gen time"
  - "related_commands=None signals infer-from-group; [] means explicitly empty, distinct from default"

patterns-established:
  - "BaseCommand metadata attributes: class-level annotated with docstrings, no __init__ validation"

requirements-completed: [DATA-04, DATA-05]

# Metrics
duration: 1min
completed: 2026-02-23
---

# Phase 1 Plan 02: BaseCommand examples and related_commands Attributes Summary

**BaseCommand extended with examples list[tuple[str,str]] and related_commands list[str]|None class-level attributes, with tests confirming defaults and overrides**

## Performance

- **Duration:** 1 min
- **Started:** 2026-02-23T14:59:01Z
- **Completed:** 2026-02-23T15:00:24Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- Added `examples: list[tuple[str, str]] = []` class-level attribute to BaseCommand
- Added `related_commands: list[str] | None = None` class-level attribute to BaseCommand
- Updated BaseCommand docstring to mention the new attributes
- Added three tests: default values, override with non-empty values, explicit empty related_commands
- Updated `create_command` factory to optionally accept `examples` and `related_commands`

## Task Commits

Each task was committed atomically:

1. **Task 1: Add examples and related_commands to BaseCommand** - `bb9e619` (feat)
2. **Task 2: Add tests for BaseCommand examples and related_commands** - `dccabe8` (feat)

**Plan metadata:** (pending docs commit)

## Files Created/Modified

- `craft_cli/dispatcher.py` - Added examples and related_commands class-level attributes, updated docstring
- `tests/unit/test_dispatcher.py` - Added three new tests under "Tests for BaseCommand examples and related_commands"
- `tests/factory.py` - Updated create_command to accept optional examples and related_commands kwargs

## Decisions Made

- No validation in `__init__` for the new attributes — Phase 2 doc-gen consumers will validate at use time
- `related_commands=None` semantically means "infer from group"; `[]` means "explicitly empty, no related commands" — kept distinct

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- BaseCommand now carries structured examples and related_commands metadata
- Phase 2 doc-gen can consume BaseCommand.examples and BaseCommand.related_commands directly
- Blocker remains: app_config argument threading for gen_docs() needs decision before Phase 2

## Self-Check: PASSED

- craft_cli/dispatcher.py: FOUND
- tests/unit/test_dispatcher.py: FOUND
- tests/factory.py: FOUND
- .planning/phases/01-data-structures/01-02-SUMMARY.md: FOUND
- commit bb9e619: FOUND
- commit dccabe8: FOUND

---
*Phase: 01-data-structures*
*Completed: 2026-02-23*
