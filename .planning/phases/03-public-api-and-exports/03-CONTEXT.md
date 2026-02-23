# Phase 3: Public API and Exports - Context

**Gathered:** 2026-02-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Two public functions (`gen_docs`, `gen_docs_tree`) that callers use to generate reference documentation for command trees using Jinja2 templates, plus exporting all public symbols (`FlagInfo`, `ExampleInfo`, `TemplateInfo`, `gen_docs`, `gen_docs_tree`) from `craft_cli`. Requirements: API-01 through API-05, EXP-01, TEST-01.

</domain>

<decisions>
## Implementation Decisions

### Output file naming
- Per-command filenames use hyphenated form: `command-name`
- Spaces in command names replaced with hyphens: `remote add` -> `remote-add`
- File extension controlled by a `file_extension` parameter on `gen_docs_tree()`, not hardcoded
- Default value for `file_extension`: `.md`

### Index template context
- Index template receives `files` (list of dicts) and `appname` (str)
- Each entry in `files` is a dict with: `filename`, `command_name`, `short`, `group_name`
- Return value of `gen_docs_tree()` remains `list[str]` of plain filenames per spec
- The rich dicts are only available inside the index template context

### Error behavior
- Let Jinja2 exceptions (UndefinedError, TemplateSyntaxError) propagate naturally
- No upfront template validation — errors surface per-command as they occur
- No input validation on appname/command_groups — trust the caller
- On partial failure (e.g., 3 of 10 files written), leave partial output in place — don't clean up

### gen_docs() contract
- Returns `None` — write-only side effect to the provided IO writer
- Accepts template as a string (not pre-compiled Template object)
- Does not flush the writer — caller controls flushing
- gen_docs_tree() compiles template once internally and reuses across commands; gen_docs() public API still takes a string and compiles per call

### Claude's Discretion
- Internal helper structure (e.g., whether gen_docs_tree uses a private _render helper or calls gen_docs directly)
- Encoding handling details
- Exact parameter ordering in function signatures (follow existing craft-cli conventions)

</decisions>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-public-api-and-exports*
*Context gathered: 2026-02-23*
