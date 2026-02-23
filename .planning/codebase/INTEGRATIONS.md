# External Integrations

**Analysis Date:** 2026-02-23

## APIs & External Services

**Issue Tracking & Project Management:**
- Jira - Project tracking and issue management
  - Sync config: `.github/.jira_sync_config.yaml`
  - Purpose: Syncing GitHub issues to Jira
  - Not directly integrated in code (external CI/CD integration only)

**GitHub Integration:**
- GitHub - Source code hosting and CI/CD platform
  - Base URL: https://github.com/canonical/craft-cli
  - Used via GitHub Actions for automated testing and releases
  - No SDK integration in code

**Code Quality & Dependency Management:**
- Renovate - Dependency update automation
  - Config: `.github/renovate.json5`
  - Purpose: Automated dependency updates via pull requests
  - CI integration only, no runtime dependency

## Data Storage

**Databases:**
- Not applicable - This is a CLI framework library with no database integration
- No ORM or database client detected

**File Storage:**
- Local filesystem only
  - Log files stored via `platformdirs.user_log_dir(appname)`
  - Location: Platform-specific user log directory (Linux: `~/.local/share/`, macOS: `~/Library/Logs/`, Windows: `%APPDATA%`)
  - Log rotation: 5 maximum log files per application
  - Implementation: `craft_cli/messages.py`

**Caching:**
- None detected - No distributed caching or cache backend

## Authentication & Identity

**Auth Provider:**
- None - This is a CLI framework, not an authenticated service
- Custom auth is the responsibility of applications using this library
- PyPI publishing uses GitHub's Trusted Publishers mechanism
  - Config: `.github/workflows/release-publish.yaml`
  - Token type: OIDC token (id-token: write permission)

## Monitoring & Observability

**Error Tracking:**
- Not detected - No error tracking service integration

**Logs:**
- Approach: Custom logging to local files
  - Framework: Python logging module
  - Implementation: `craft_cli/messages.py` and `craft_cli/printer.py`
  - Features:
    - Multiple EmitterMode levels: QUIET, BRIEF, VERBOSE, DEBUG, TRACE
    - Rotating logs with timestamp and microseconds
    - Optional log file output
    - Threading-safe (uses queue and threading)

**Tracing:**
- Not applicable

## CI/CD & Deployment

**Hosting:**
- GitHub - Source repository
  - Organization: canonical
  - Repository: craft-cli

**CI Pipeline:**
- GitHub Actions - Automated testing and releases
  - Lint workflow: Uses canonical/starflow reusable workflow for Python linting
  - Test workflow: Uses canonical/starflow reusable workflow for Python testing
    - Fast tests: Ubuntu 22.04, 24.04, 24.04-arm, macOS latest
    - Python versions: 3.10, 3.12, 3.13, 3.14, 3.14+freethreaded
    - Slow tests: Ubuntu 24.04, 24.04-arm with Python 3.10, 3.12, 3.14, 3.14+freethreaded
  - Release workflow: Manual deployment to PyPI
    - Trigger: Git tags matching `[0-9]+.[0-9]+.[0-9]+`
    - Builds: Source distribution and wheel
    - Publishing: PyPI via Trusted Publishers

**Release Management:**
- PyPI - Python package repository
  - Package: craft-cli
  - Method: GitHub Actions trusted publishing
  - Artifacts: Source distribution (tar.gz) and wheel (whl)
  - Tools: build, twine for validation

**Documentation Hosting:**
- Read the Docs - Hosted documentation
  - URL: https://craft-cli.readthedocs.io
  - Build environment: Ubuntu 24.04, Python 3.12
  - Trigger: Automatic on push to main branch
  - Config: `.readthedocs.yaml`
  - Sphinx output format: dirhtml

## Environment Configuration

**Required env vars:**
- None required for library functionality
- Application-specific configuration should be handled by apps using the library

**Secrets location:**
- .env files not used or committed
- GitHub Actions secrets for PyPI publishing (via OIDC Trusted Publishers)
- No hardcoded credentials detected in code

**Configuration Files:**
- No .env files in use
- All configuration via code and pyproject.toml

## Webhooks & Callbacks

**Incoming:**
- None detected - This is a library, not a service that receives webhooks

**Outgoing:**
- None detected - No outbound webhook calls in library code

## Third-Party Services

**Code Analysis & Quality:**
- Starflow - Canonical's reusable GitHub Actions workflows
  - Used for: lint-python.yaml (linting) and test-python.yaml (testing)
  - Source: canonical/starflow repository

**Artifact Management:**
- GitHub Actions artifacts - Build output staging
  - Used in release workflow to pass pypi-packages between jobs

## Pre-commit & Development Hooks

**Pre-commit Framework:**
- pre-commit.com - Git hooks framework
  - Config: `.pre-commit-config.yaml`
  - Hooks:
    - Trailing whitespace fixer
    - End-of-file fixer
    - YAML validator
    - TOML validator
    - Ruff linter with auto-fix
    - Ruff formatter
    - Prettier (for non-Python files)

---

*Integration audit: 2026-02-23*
