# confluence-km Skill Design

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an AI agent skill + CLI tool that enables agents to publish content (pages, blogposts) to Confluence Data Center instances, with configurable auth, space, and content type.

**Architecture:** SKILL.md (agent instruction) + `scripts/km.sh` (Shell CLI) + YAML config (`~/.km/config.yaml`) + reference docs. CLI wraps Confluence REST API, handles Bearer auth, XHTML body conversion, and version management. Agent calls `km create`, `km update`, `km search`, `km delete` via Bash tool.

**Tech Stack:** Bash, curl, jq, YAML (grep/sed parser with Python3 fallback), Confluence Data Center REST API

---

## Skill Interface (what the agent sees)

### SKILL.md description

```
Publish content to Confluence Data Center (KM) pages and blogposts. Use when the user asks to create, update, search, or delete pages/blogposts on a Confluence/KM instance. Requires km CLI tool and config file (~/.km/config.yaml) with base_url, token, and default_space_key.
```

### allowed-tools

```
Bash(km:*), Bash(curl:*), Read, Write, Edit
```

### CLI Commands

```
km config                    # Show current config
km config set-key <key> <value>  # Update a config value
km create [--type=page|blogpost] [--space=X] --title="T" --file=content.html
km update [--type=page|blogpost] <id> --file=content.html [--minor]
km search [--space=X] --title="T"
km get <id>
km delete <id>
```

---

## Components

### 1. Config file: `~/.km/config.yaml`

```yaml
base_url: https://km.vivo.xyz
token: <personal-access-token>
default_space_key: ~11184725
default_type: page  # page or blogpost
```

- `km config` reads and prints the file
- `km config set-key base_url https://other-km.example.com` updates in-place
- First run: `km config init` creates template and prompts for values

### 2. CLI: `scripts/km.sh`

Single bash script with subcommands. Key behaviors:

- **Auth**: reads `token` from config, sends `Authorization: Bearer $token`
- **XHTML conversion**: `--file` accepts raw HTML/XHTML. No auto markdown→XHTML conversion (agent should do that). But `--markdown` flag optionally pipes through a simple converter (using python3 regex: `\n` → `<p>`, `**bold**` → `<b>bold</b>`, etc.)
- **Update version**: `km update` auto-fetches current version number, increments by 1
- **Output**: table if TTY, JSON if piped (same as n8n-cli pattern)

### 3. SKILL.md

Full skill documentation covering:
- Setup: install script, config init
- Quick start: common workflows (create page, create blog, update page)
- API reference: links to references/api-ref.md
- XHTML format guide: what tags Confluence accepts, code macro syntax
- Error handling: common errors (401 auth, 400 XHTML parse, 409 version conflict)
- Sensitivity: NEVER commit token to git, use config file only

### 4. References

- `references/api-ref.md`: Confluence Data Center REST API for content CRUD, with real request/response examples
- `references/config-template.yaml`: default template for `~/.km/config.yaml`
- `references/xhtml-guide.md`: XHTML storage format reference (accepted tags, code macro `<ac:structured-macro ac:name="code">`, tables, etc.)

---

## Design Decisions

1. **YAML config over JSON**: User preference, more human-readable for manual editing
2. **Shell CLI over Python**: Zero dependency, consistent with n8n-cli pattern, universally available
3. **No auto HTML conversion by default**: Agent is responsible for formatting content as XHTML. Optional `--markdown` flag provides basic conversion for simple content
4. **Bearer auth only**: Documented clearly, with "坑7" lesson about Basic vs Bearer
5. **Auto version increment**: `km update` fetches current version and adds 1, so agent doesn't need to manage this manually
6. **Space key configurable**: `--space` overrides default from config, enabling multi-space use