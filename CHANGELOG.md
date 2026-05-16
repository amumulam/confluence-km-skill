# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-05-16

### Added
- `scripts/page_router.py` — precise page routing tool with 6 CLI commands (cql-search, get-ancestors, get-children, create-under, resolve-path, tree) and importable Python module
- `scripts/table_editor.py` — table incremental editing tool with 5 CLI commands (get-page, add-row, add-column, update-cell, find-table) and importable Python module
- `references/cql-query.md` — complete CQL query reference with operators table, real-world examples, and page_router.py usage patterns
- `references/table-manipulation.md` — table manipulation patterns with table_editor.py quick-start guide
- `scripts/test-plan.md` — comprehensive test plan with 6 chapters covering setup, unit tests, integration tests, manual checklist, validation standards, and cleanup
- `scripts/test-report.md` — test execution report (53/53 passed, 100%)
- `CHANGELOG.md` — this file

### Changed
- `SKILL.md` — Advanced Workflows section rewritten with CLI examples and reusable script references; added Reusable Scripts table
- `references/cql-query.md` — added operators reference, real-world query examples, `resolve_parent()` usage, and API endpoint reference table
- `references/table-manipulation.md` — added Quick Start section referencing `table_editor.py`

### Fixed
- `resolve_parent()` first-level resolution now uses `title="..." AND space="..."` instead of overly strict `parent is null`
- `tree` CLI command now fetches page title for accurate display at all depth levels

## [1.1.0] - 2026-05-16

### Added
- SKILL.md — complete agent instruction manifest with REST API templates
- `references/api-ref.md` — Confluence REST API endpoint reference
- `references/xhtml-guide.md` — XHTML storage format requirements
- `references/competitive-analysis.md` — comparison of GitHub Confluence AI tools
- `references/cql-query.md` — CQL query patterns and page tree navigation
- `references/table-manipulation.md` — table operation patterns (add row/column, update cell)
- `references/config-template.yaml` — default config template for `~/.km/config.yaml`
- `scripts/km.sh` — bash CLI wrapper (legacy, superseded by SKILL.md templates)
- `AGENTS.md` — project conventions and Confluence API key points

## [1.0.0] - 2026-05-15

### Added
- Initial release: confluence-km skill for Confluence Data Center (KM) REST API
- Zero-install architecture: pure curl + python3
- CRUD operations: create, read, update, delete pages and blogposts
- XHTML storage format validation rules
- Config via `~/.km/config.yaml` with Bearer token auth