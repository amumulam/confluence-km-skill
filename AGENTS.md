# AGENTS.md

## Project

confluence-km — AI agent skill for publishing content to Confluence Data Center (KM). Pure REST API route (zero-install), no CLI dependency. SKILL.md provides curl+python3 templates for all KM operations.

## Structure

- `SKILL.md` — skill manifest and complete usage guide (config, XHTML gate, API templates, pitfalls, reusable scripts)
- `CHANGELOG.md` — version history following Keep a Changelog / SemVer
- `scripts/page_router.py` — precise page routing: CQL search, ancestors, children, create-under, resolve-path, tree
- `scripts/table_editor.py` — table incremental editing: add-row, add-column, update-cell, find-table
- `scripts/test-plan.md` — test plan with setup, unit tests, integration tests, manual checklist
- `scripts/test-report.md` — latest test execution results
- `references/config-template.yaml` — default config template for ~/.km/config.yaml

Legacy files (kept for reference, no longer used by skill):
- `scripts/km.sh` — old CLI, superseded by REST API templates in SKILL.md
- `references/xhtml-guide.md` — merged into SKILL.md XHTML Format section
- `references/api-ref.md` — merged into SKILL.md Operations section
- `docs/superpowers/` — design/planning docs from skill creation
- `confluence-km/` (nested directory) — historical backup

## Conventions

- Pure curl + python3 (system tools, no extra installation)
- Config: `~/.km/config.yaml`, read via `python3 + yaml + os.path.expanduser('~')`
- Confluence Data Center API (not Cloud), auth: Bearer token (NOT Basic)
- XHTML storage format for body content — mandatory gate in SKILL.md
- `os.path.expanduser('~')` for config path (NOT `${HOME}` which doesn't expand in heredoc)
- All API templates use `python3 << 'PYEOF'` heredoc + `subprocess.run(['curl', ...])`
- Reusable scripts in `scripts/` are importable modules AND standalone CLI tools (zero-install, stdlib only)

## Versioning

- Follow [Semantic Versioning 2.0.0](https://semver.org/)
- MAJOR: incompatible API changes
- MINOR: backward-compatible new functionality
- PATCH: backward-compatible bug fixes
- Version number in `SKILL.md` frontmatter (`version:` field) and `CHANGELOG.md`

## Confluence API Key Points

- Auth: `Authorization: Bearer <PAT>`, NOT Basic auth
- Create: `POST /rest/api/content` (type: page or blogpost)
- Update: `PUT /rest/api/content/{id}` (must GET current version first, increment by 1)
- Search: `GET /rest/api/content?spaceKey=X&title=Y` (exact match)
- CQL: `GET /rest/api/content/search?cql=<URL-encoded>` (fuzzy, parent, ancestor, label)
- Get: `GET /rest/api/content/{id}?expand=version,body.storage`
- Delete: `DELETE /rest/api/content/{id}` (204 on success)
- Body format: XHTML storage format
- Page tree: `GET /rest/api/content/{id}/child/page?depth=N`, `expand=ancestors`