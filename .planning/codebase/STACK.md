# Technology Stack

**Analysis Date:** 2026-02-23

## Languages

**Primary:**
- Python 3.10+ - Core language for CLI framework and all library code
  - Supported versions: 3.10, 3.12, 3.13, 3.14, 3.14+freethreaded (via pyproject.toml classifiers)
  - Type checking: Strict typing via mypy 1.19.1 and pyright enabled on core library

**Secondary:**
- Bash - Build scripts and development automation
- reStructuredText - Documentation (Sphinx-based)
- YAML - Configuration for CI/CD, pre-commit hooks, Read the Docs

## Runtime

**Environment:**
- CPython 3.10 minimum
- Cross-platform: Linux, macOS (macOS X), Windows
- Uses `sys.platform` checks for platform-specific behavior (e.g., Windows-only pywin32)

**Package Manager:**
- uv (astral-sh) - Primary package manager and dependency resolver
  - Version: Latest via snap installation in CI
  - Lockfile: `uv.lock` (present, 329KB)
  - Constraint dependencies managed in pyproject.toml `[tool.uv]` section

**Build Tool:**
- setuptools 80.9.0 - Package building
- setuptools_scm 7.1+ - Version management from git tags
  - Version scheme: post-release based on annotated git tags (X.Y.Z format)
  - Auto-generated: `craft_cli/_version.py`

## Frameworks

**Core:**
- argparse - Standard library command-line argument parsing
  - Used in: `craft_cli/dispatcher.py` for command/argument handling
- logging - Standard library logging framework
  - Custom configuration in: `craft_cli/messages.py`
  - Log rotation: 5 files max per application

**Testing:**
- pytest 8.4.2 - Test runner
  - pytest-cov 7.0.0 - Coverage reporting
  - pytest-mock 3.15.1 - Mocking support
  - pytest-subprocess - Subprocess mocking
  - Config: `[tool.pytest.ini_options]` in pyproject.toml
  - Test paths: `tests/` directory

**Documentation:**
- Sphinx - Documentation generation (latest >7.4.7)
  - sphinx-toolbox 4.1.1 - Additional Sphinx extensions
  - sphinx-lint 1.0.2 - Documentation linting
  - sphinxext-rediraffe 0.3.0 - URL redirects
  - canonical-sphinx 0.5.1 - Canonical branding
  - Output format: dirhtml
  - Config: `docs/conf.py`
  - Build platform: Read the Docs (ubuntu-24.04, Python 3.12)

**Build/Dev Tools:**
- ruff 0.14.9+ - Linting and formatting (via pre-commit)
  - Config: `[tool.ruff]` section in pyproject.toml
  - Strict linting rules enabled (88 char line length, F, E, W, I, N, D, ANN, etc.)
  - Format: double quotes, LF line endings
- mypy 1.19.1 - Static type checker with strict settings
  - Config: `[tool.mypy]` in pyproject.toml
  - Coverage reports enabled
- pyright - Type checking (via snap in CI)
  - Config: `[tool.pyright]` in pyproject.toml
  - Python 3.10, Linux platform target
- codespell 2.4.1 - Spell checker for code
- pre-commit - Git hooks framework
  - Hooks: trailing-whitespace, end-of-file-fixer, check-yaml, check-toml, ruff, ruff-format, prettier

## Key Dependencies

**Critical (Runtime):**
- platformdirs - Cross-platform paths for user data/logs
  - Used in: `craft_cli/messages.py` for log directory management
- jinja2 3.1.5+ - Template engine for shell completion generation
  - Used in: `craft_cli/completion/completion.py`
  - Autoescape enabled for security
- typing-extensions - Backport of typing features for Python <3.10
  - Used throughout for type annotations (TypeVar, TYPE_CHECKING, etc.)

**Platform-Specific:**
- pywin32 - Windows-specific functionality (conditional on sys_platform == 'win32')
  - Used in: Windows console/terminal handling

**Constraint Dependencies (via uv):**
- cffi >=1.15, libnacl >=2.0, pynacl >=1.5 - Cryptography
- urllib3 >=2.0 - HTTP library (optional, not direct dependency)
- pyyaml >=5.0, protobuf >=5.0 - Data serialization
- setuptools >=50 - Package management
- wheel >=0.38 - Distribution format

## Configuration

**Environment:**
- platformdirs-based paths for logs and caches per platform
- No .env file usage detected - configuration is code-based
- Application name parameterized in logging (via `appname` parameter)

**Build:**
- pyproject.toml - Single source of truth for project metadata and dependencies
- uv.lock - Locked dependency versions for reproducible builds
- .readthedocs.yaml - Read the Docs build configuration
  - Ubuntu 24.04 build environment
  - Python 3.12
  - uv via asdf for package management

**Code Quality:**
- .pre-commit-config.yaml - Git hooks for linting/formatting
- Ruff configuration with strict rules and per-file exceptions
- mypy strict mode for `craft_cli` package
- pyright strict checking on core library

## Platform Requirements

**Development:**
- Python 3.10+ (local development)
- uv package manager
- pre-commit hooks
- asdf (for development environment management)
- git (for version management via setuptools_scm)

**Production:**
- Python 3.10+ runtime
- Cross-platform support: Linux (primary), macOS, Windows
- No external service dependencies

**Documentation Build:**
- Ubuntu 24.04 (via Read the Docs)
- Python 3.12
- Sphinx toolchain
- uv for dependency management

---

*Stack analysis: 2026-02-23*
