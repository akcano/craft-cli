# Phase 1: Data Structures - Context

**Gathered:** 2026-02-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Define FlagInfo, ExampleInfo, TemplateInfo dataclasses and extend BaseCommand with examples and related_commands attributes. These are the value objects that carry all structured data for downstream phases. No helpers, no public API, no exports to __init__.py.

</domain>

<decisions>
## Implementation Decisions

### Dataclass behavior
- All three dataclasses (FlagInfo, ExampleInfo, TemplateInfo) are frozen (immutable after creation)
- Use `__slots__` for memory efficiency and attribute restriction
- `eq=True` for equality comparison and hashability; no ordering (`order=False`)
- Default `__repr__` — standard dataclass repr showing all fields

### Validation depth
- Only TemplateInfo validates via `__post_init__`; FlagInfo and ExampleInfo do not validate
- TemplateInfo raises `ValueError` naming the specific empty field (e.g., "TemplateInfo.index_file_name must not be empty")
- Whitespace is stripped before emptiness check — whitespace-only strings are treated as empty

### Module organization
- Single file: `craft_cli/gendocs.py` (follows existing flat package convention)
- Phase 1 creates gendocs.py with dataclasses only — no stubs for helpers or public API
- Define `__all__` in gendocs.py listing public symbols
- Do NOT update `craft_cli/__init__.py` exports — that's Phase 3 (EXP-01)

### BaseCommand extension
- Add `examples` and `related_commands` as class-level annotated attributes matching existing pattern (name: str, hidden: bool = False, etc.)
- `examples: list[tuple[str, str]] = []` — callers declare as tuples, Phase 2 helpers convert to ExampleInfo internally
- `related_commands: list[str] | None = None`
- Direct `[]` default for examples (class-level shared list, safe since never mutated in-place)
- No validation of new attributes in `__init__` — they're optional enrichment with safe defaults

### Claude's Discretion
- Exact docstring wording for new attributes and dataclasses
- Import organization within gendocs.py
- Whether to add type aliases for readability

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

*Phase: 01-data-structures*
*Context gathered: 2026-02-23*
