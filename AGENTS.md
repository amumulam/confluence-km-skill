# AGENTS.md

## Project

confluence-km — AI agent skill for publishing content to Confluence Data Center (KM). Provides a CLI tool (`km`) and SKILL.md so that agents like opencode, claudecode etc. can create/update/search/delete pages and blogposts on Confluence instances.

## Structure

- `SKILL.md` — skill manifest and usage guide for AI agents
- `scripts/km.sh` — CLI tool (create, update, search, delete, config)
- `references/api-ref.md` — Confluence REST API reference (Data Center)
- `references/config-template.yaml` — default config template
- `docs/superpowers/specs/` — design documents

## Conventions

- Shell scripts only (no Python/JS dependency), runs on macOS and Linux
- YAML config at `~/.km/config.yaml`, simple grep/sed parser with Python fallback
- Confluence Data Center API (not Cloud), auth: Bearer token
- XHTML storage format for body content — agent must convert markdown/text to XHTML
- CLI output format: table (TTY) or JSON (piped), same pattern as n8n-cli

## Confluence API Key Points

- Auth: `Authorization: Bearer <PAT>`, NOT Basic auth
- Create page/blog: `POST /rest/api/content`
- Update page/blog: `PUT /rest/api/content/{id}` (must include version.number + 1)
- Search: `GET /rest/api/content?spaceKey=X&title=Y`
- Body format: XHTML storage format (`<p>`, `<br/>`, `<h1>`-`<h3>`, `<table>`, code macros)
- All config (base_url, token, space_key) is in `~/.km/config.yaml`