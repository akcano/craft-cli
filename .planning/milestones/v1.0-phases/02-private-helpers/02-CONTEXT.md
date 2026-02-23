# Phase 2: Private Helpers - Context

**Gathered:** 2026-02-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Implement the four private helper functions that extract argparse metadata, infer related commands, build Jinja2 template context dicts, and create the Jinja2 environment. These are internal building blocks consumed by Phase 3's public API (gen_docs, gen_docs_tree). No public exports or CLI changes in this phase.

</domain>

<decisions>
## Implementation Decisions

### Flag extraction (_extract_flags)
- Only extract optional flags (--flag style); skip positional arguments entirely
- Flatten mutually exclusive groups into individual flags (no group metadata)
- Skip flags with help=argparse.SUPPRESS (per requirement) and _HelpAction

### Related command inference (_infer_related)
- "Siblings" means commands in the exact same immediate CommandGroup only; do not traverse parent or child groups
- When no visible (non-hidden) siblings exist, return an empty list (do not look up a level)
- Sort inferred related commands alphabetically by name
- Validate explicitly-set related_commands: if a named command does not exist in the provided command_groups, raise ValueError

### Template context contracts (_build_template_context)
- Derive `synopsis` from argparse's `format_usage()` output
- When a command has no long description, set `long` to empty string (template handles with `{% if long %}`)
- Validate that `command_name` and `short` are non-empty; raise ValueError if either is missing

### Error philosophy
- Strict at validation boundaries: raise ValueError for invalid related command references and empty required context keys
- Let Jinja2 StrictUndefined errors propagate raw (no wrapping in custom exceptions)
- Standard Python error propagation — no silent failures

### Claude's Discretion
- Default value formatting when argparse default is None or not set
- Whether to skip flags with default=argparse.SUPPRESS (vs only help=SUPPRESS)
- How to compute `ref` (command reference anchor) — consult gencodo reference
- Where to place examples tuple-to-ExampleInfo conversion (inline in _build_template_context or separate helper)
- How to handle fill_parser() errors in _extract_flags (propagate vs return empty)
- `heading_len` computation logic
- `repeat` filter implementation details

</decisions>

<specifics>
## Specific Ideas

- The audit notes an implicit contract: BaseCommand.examples stores list[tuple[str, str]] while templates use ExampleInfo. Phase 2's _build_template_context() is responsible for this conversion.
- format_usage() output may need cleanup (argparse prepends "usage: " prefix) — strip or normalize as needed.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 02-private-helpers*
*Context gathered: 2026-02-23*
