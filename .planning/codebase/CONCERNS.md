# Codebase Concerns

**Analysis Date:** 2026-02-23

## Tech Debt

**Complex Command Parsing Logic:**
- Issue: The `_get_requested_help()` and `_parse_options()` methods in the Dispatcher contain high cyclomatic complexity (12+ branches each) marked with `noqa: PLR0912`
- Files: `craft_cli/dispatcher.py` (lines 324-406, 426-482)
- Impact: Hard to maintain and test; changes risk introducing subtle bugs in argument parsing and help rendering
- Fix approach: Refactor into smaller focused helper methods, consider extracting validation logic into separate validators

**Type Safety Shortcuts:**
- Issue: Multiple `# type: ignore` comments throughout codebase indicating type-checking bypasses
- Files:
  - `craft_cli/messages.py` (lines 418-420: `_initiated`, `_stopped` attributes)
  - `craft_cli/messages.py` (lines 456-462: attribute initialization to `None` with cast)
  - `craft_cli/errors.py` (line 122: redundant cast marked as needed for pyright)
  - `craft_cli/completion/completion.py` (line 280: `cmd.fill_parser()` type mismatch)
  - `craft_cli/pytest_plugin.py` (line 63: private `_Call` import)
- Impact: Masks potential type errors that could be caught at development time; makes refactoring risky
- Fix approach: Use proper dataclass initialization patterns and improve type annotations; consider using pydantic or attrs for validation

**Unused Arguments and Boolean Parameters:**
- Issue: Multiple functions accept boolean parameters flagged with `# noqa: FBT001/FBT002` indicating non-ideal practice
- Files:
  - `craft_cli/messages.py`: `delta`, `use_timestamp`, `ephemeral_context`, `ephemeral_mode`, `streaming_brief` (lines 321-323, 314-315)
  - `craft_cli/pytest_plugin.py`: Multiple `regex` and `permanent` parameters
- Impact: Reduces code readability and increases parameter tracking complexity
- Fix approach: Consider using enums or options objects instead of boolean flags

**Conditional Behavior in Tests (TESTMODE):**
- Issue: Global `TESTMODE` flag in `craft_cli/messages.py` and `craft_cli/printer.py` modifies behavior during testing
- Files:
  - `craft_cli/messages.py` (lines 62-63, 484-485)
  - `craft_cli/printer.py` (lines 48, 232-235)
- Impact: Production code path differs from tested path; hidden assumptions about test environment; difficult to verify production behavior
- Fix approach: Remove TESTMODE conditional behavior; use dependency injection or fixtures for test-specific behavior instead

## Known Bugs

**Potential Race Condition in Spinner Thread:**
- Symptoms: Lock acquisition/release in `supervise()` method without context manager could leave locks held if exception occurs
- Files: `craft_cli/printer.py` (lines 198-199)
- Trigger: If an exception occurs between `lock.acquire()` and `lock.release()` calls
- Workaround: Currently mitigated by simple operation, but not guaranteed safe
- Fix approach: Use `with self.lock:` context manager pattern consistently

**Double Initialization Handling:**
- Issue: The `Emitter.init()` method calls `_stop()` in TESTMODE instead of raising error
- Files: `craft_cli/messages.py` (lines 483-487)
- Trigger: When running tests, double-init is silently allowed; in production it raises `RuntimeError`
- Impact: Inconsistent behavior between test and production; test coverage doesn't validate production path
- Fix approach: Remove TESTMODE check; raise error consistently or use reset mechanism

**Weakref Finalizer Ordering Issue:**
- Issue: Printer uses `weakref.finalize()` to call `stop()` during garbage collection
- Files: `craft_cli/printer.py` (line 236)
- Impact: Order of finalization is unpredictable; may attempt to write to closed file or thread cleanup during interpreter shutdown
- Fix approach: Explicitly manage lifecycle with context manager or explicit cleanup method

## Threading Issues

**Daemon Thread Cleanup:**
- Problem: The `_Spinner` thread is daemonized (line 146 in printer.py), which means it may not finish cleanly on shutdown
- Files: `craft_cli/printer.py` (lines 145-146, 160-188)
- Impact: Terminal state may not be properly restored (cursor still hidden, unfinished messages); data loss possible if writes pending
- Safe modification: Ensure explicit `stop()` call in all exit paths; consider using explicit lock/event synchronization
- Test coverage: Spinner thread cleanup not fully covered in integration tests

**Pipe Reader Thread Platform Differences:**
- Problem: Windows and POSIX implementations have different semantics for pipe reading and stopping
- Files: `craft_cli/messages.py` (lines 174-304)
- Windows: Uses blocking `os.read()` with special unblock byte; POSIX uses `select.poll()`
- Impact: Different timeout and unblock behavior between platforms; Windows-specific bugs hard to catch on Linux development
- Fix approach: Add explicit platform integration tests; document platform-specific assumptions

**Thread-Unsafe Message Passing:**
- Problem: The `_Spinner.supervise()` method modifies `_under_supervision` and calls `queue.put()` without synchronization
- Files: `craft_cli/printer.py` (lines 189-199)
- Impact: Race condition possible if message equality check fails under concurrent access
- Fix approach: Protect `_under_supervision` access with lock, or use atomic operations

## Security Considerations

**Secrets Masking Incomplete:**
- Risk: `Printer.set_secrets()` only masks in output, but secrets may leak in log files if logged before `set_secrets()` is called
- Files: `craft_cli/printer.py` (lines 228, 426-436)
- Current mitigation: Secrets are set early in typical usage patterns
- Recommendations:
  - Log sanitization at write time (not at display time)
  - Hash-based secret detection instead of string matching
  - Audit log file permissions (currently world-readable by default)

**Windows Pipe Creation Error Handling:**
- Risk: `win32pipe.FdCreatePipe()` call has no error handling for failure cases
- Files: `craft_cli/messages.py` (lines 203-210)
- Current mitigation: Rare in practice, but would cause uncaught exception
- Recommendations: Add try-except with informative error message

**User Input in Error Messages:**
- Risk: User-provided command names in error suggestions without validation
- Files: `craft_cli/dispatcher.py` (lines 408-424)
- Impact: Could display confusing or misleading suggestions from user input
- Recommendations: Validate and sanitize suggestion display

## Performance Bottlenecks

**Spinner Supervisor Lock Contention:**
- Problem: Every message write must acquire spinner lock to wait for spinning state cleanup
- Files: `craft_cli/printer.py` (lines 172, 198-199)
- Cause: Synchronization between main thread and spinner thread for every message
- Improvement path: Use non-blocking queue peek or async/event-based signaling instead of lock acquire/release per message

**Terminal Size Querying on Every Format:**
- Problem: `_get_terminal_width()` called repeatedly without caching between related calls
- Files: `craft_cli/printer.py` (lines 78, 303)
- Cause: `lru_cache` on `_stream_is_terminal()` but not on width (which changes with terminal resize)
- Improvement path: Cache with timeout/invalidation instead of LRU; detect terminal resize signals

**Logging Handler in Hot Path:**
- Problem: Every log message goes through `_Handler` which may format timestamps and filter based on mode
- Files: `craft_cli/messages.py` (lines 347-400)
- Impact: Logging performance scales with verbosity level; TRACE mode may be very slow
- Improvement path: Use lazy evaluation for debug message formatting; batch processing for high-volume logging

## Fragile Areas

**Emitter Singleton Lifecycle:**
- Files: `craft_cli/messages.py` (line 900)
- Why fragile: Global singleton state; double-init protection only works with TESTMODE; state leaks between tests unless explicitly reset
- Safe modification: Always use `emit.init()` and `emit.ended_ok()` in matching pairs; document lifecycle clearly
- Test coverage: Integration tests cover normal flow but not error recovery paths

**Parser Argument Validation:**
- Files: `craft_cli/dispatcher.py` (lines 471-481)
- Why fragile: Validator functions can raise any exception; no standardized error format
- Safe modification: Validate validators are callable and handle exceptions consistently before use
- Test coverage: Custom validator error handling not thoroughly tested

**Platform-Specific Pipe Logic:**
- Files: `craft_cli/messages.py` (lines 203-212, 252-288)
- Why fragile: Two completely different code paths (POSIX vs Windows); POSIX path uses `select` which is Unix-only
- Safe modification: Use abstraction layer instead of platform checks in implementation
- Test coverage: Windows path untested on Linux; POSIX path untested on Windows

## Scaling Limits

**Log File Rotation:**
- Current capacity: 5 log files maximum per application
- Limit: After 5 logs, oldest is deleted; no compression or archival
- Scaling path: Implement gzip compression, timestamp-based rotation, configurable limits, and cleanup policies

**Terminal Output Buffering:**
- Current capacity: Queue-based message buffering; no backpressure mechanism
- Limit: Rapid logging may outpace terminal output and spinner thread; queue could grow unbounded
- Scaling path: Add queue size limits, backpressure handling, or batch processing for high-volume scenarios

**Pipe Reader Chunk Size:**
- Current capacity: 4KB chunks (line 59 in messages.py)
- Limit: Very large subprocess outputs may be fragmented and slow to process
- Scaling path: Tune chunk size based on typical usage; consider adaptive sizing

## Dependencies at Risk

**pywin32 (Windows only):**
- Risk: Windows-specific dependency may lag Python releases; maintenance risk from external project
- Impact: If unmaintained, Windows support becomes untenable
- Migration plan: Consider using standard library `msvcrt` or async alternatives (asyncio with IOCP) if pywin32 becomes unavailable

**typing-extensions:**
- Risk: Used for forward compatibility; may become unnecessary with Python 3.11+
- Impact: Temporary; can be removed once Python 3.10 support is dropped
- Migration plan: Conditional import with version check; eventually remove

**platformdirs:**
- Risk: External dependency for log directory location; functionality could be reimplemented
- Impact: Low risk; well-maintained project with clear purpose
- Current status: Appropriate dependency; no migration needed

## Missing Critical Features

**Structured Logging:**
- Problem: All output is string-based; no structured log format (JSON, etc.) for machine parsing
- Blocks: Integration with log aggregation systems, automated error detection from logs
- Impact: High for enterprise deployments

**Incremental Output Flushing:**
- Problem: No way to selectively preserve or discard messages from output
- Blocks: Advanced filtering, message redirection, runtime output customization
- Impact: Medium; affects streaming output handling

**Configurable Log Filtering:**
- Problem: Log level filtering is based on global mode; no per-module or per-component filtering
- Blocks: Debug-only logging without cluttering output
- Impact: Medium; affects operational debugging

## Test Coverage Gaps

**Windows Pipe Handling:**
- What's not tested: Platform-specific pipe creation and unblocking mechanism
- Files: `craft_cli/messages.py` (lines 203-212, 266-281)
- Risk: Windows-specific bugs may only surface in production
- Priority: High

**Spinner Thread Edge Cases:**
- What's not tested: Lock contention scenarios; message equality during rapid fire; spinner cleanup on exception
- Files: `craft_cli/printer.py` (lines 123-204)
- Risk: Race conditions and deadlocks in high-load scenarios
- Priority: High

**Error Recovery in Emitter:**
- What's not tested: Exception handling during pause context; error in logging handler; cleanup on failed init
- Files: `craft_cli/messages.py` (lines 732-745, 747-755)
- Risk: Incomplete cleanup leading to resource leaks
- Priority: Medium

**Completion and Help Generation:**
- What's not tested: Large command sets; help text with special characters; completion with complex command hierarchies
- Files: `craft_cli/completion/completion.py`, `craft_cli/dispatcher.py`
- Risk: String handling bugs, formatting issues on edge cases
- Priority: Medium

**Concurrent Emitter Access:**
- What's not tested: Multiple threads calling emit methods simultaneously
- Files: `craft_cli/messages.py` (entire Emitter class)
- Risk: The global singleton is not thread-safe for concurrent message emission
- Priority: High (if concurrent usage is supported)

---

*Concerns audit: 2026-02-23*
