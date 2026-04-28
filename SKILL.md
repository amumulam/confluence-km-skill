---
name: confluence-km
description: Publish content to Confluence Data Center (KM) pages and blogposts. Use when the user asks to create, update, search, or delete pages/blogposts on a Confluence/KM instance, or when content needs to be published as a wiki page or blog post. Requires km CLI tool and config file.
allowed-tools: Bash(km:*), Bash(chmod:*), Bash(mkdir:*), Bash(cp:*), Read, Write, Edit
---

# Confluence KM Skill

Publish content to Confluence Data Center (KM) pages and blogposts using the `km` CLI tool.

## Setup

1. Install the CLI:
```bash
mkdir -p ~/.km
cp scripts/km.sh /usr/local/bin/km  # or any PATH location
chmod +x /usr/local/bin/km
```

2. Initialize config:
```bash
km config init
km config set base_url https://km.vivo.xyz
km config set token YOUR_PERSONAL_ACCESS_TOKEN
km config set default_space_key ~11184725
```

## Commands

### Create a page or blogpost
```bash
km create --title="My Page" --file=content.html --space=~11184725 --type=page
km create --title="Weekly Report" --file=report.html --space=~11184725 --type=blogpost
```

`--file` accepts a file path or inline XHTML string. If a file path is given, reads the file; otherwise uses the string directly as body content.

### Update an existing page (auto increments version)
```bash
km update <pageId> --file=updated-content.html
km update <pageId> --file=updated-content.html --minor
```

`km update` automatically fetches the current version number and increments by 1. Use `--minor` to suppress notification emails.

### Search for pages
```bash
km search --title="Weekly Report" --space=~11184725
km search --title="API" --limit=20
```

Note: `--title` uses exact match, not fuzzy search.

### Get page details
```bash
km get <pageId>
```

Returns ID, title, type, space, version number, and URL.

### Delete a page
```bash
km delete <pageId>
```

### Config management
```bash
km config init            # Create ~/.km/config.yaml from template
km config show            # Print current config
km config set <key> <val> # Update a config value
```

## Content Format

Confluence requires **XHTML storage format**. See `references/xhtml-guide.md` for the full spec. Key rules:

- Wrap paragraphs in `<p>` tags, not bare text
- Use `<br/>` for line breaks within paragraphs
- Code blocks use `<ac:structured-macro ac:name="code">` with CDATA sections
- Tables use standard `<table>` HTML
- Escape ampersands as `&amp;`

### Quick text→XHTML conversion

For simple content, convert plain text to XHTML:
```python3
import sys
text = sys.stdin.read()
html = ''.join(f'<p>{line}</p>' if line.strip() else '' for line in text.split('\n'))
print(html)
```

Pipe it: `echo "Hello\nWorld" | python3 -c "..." > content.html`

## Config

Config stored at `~/.km/config.yaml`:

```yaml
base_url: https://km.vivo.xyz
token: YOUR_PAT
default_space_key: ~11184725
default_type: page
```

- **base_url**: Confluence instance URL (no trailing /rest/api)
- **token**: Personal Access Token (Bearer auth, NOT Basic auth)
- **default_space_key**: Space key for create/search when --space is omitted
- **default_type**: page or blogpost

## Security

- NEVER commit `~/.km/config.yaml` to git — it contains the auth token
- Use `km config set token` to update tokens, don't echo them in shell history
- When publishing content, ensure no real API keys/credentials in the body — use xxx placeholders

## References

- `references/api-ref.md` — Full Confluence REST API reference
- `references/xhtml-guide.md` — XHTML storage format guide with pitfalls
- `references/config-template.yaml` — Default config template