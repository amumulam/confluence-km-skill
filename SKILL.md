---
name: confluence-km
description: Publish content to Confluence Data Center (KM) pages and blogposts via REST API. Use when the user asks to create, update, search, or delete pages/blogposts on a Confluence/KM instance, or when content needs to be published as a wiki page or blog post. Zero-install — pure curl + python3.
version: 1.2.0
license: MIT
allowed-tools: Bash(curl:*), Bash(python3:*), Bash(mkdir:*), Read, Write, Edit
---

# Confluence KM Skill (REST API Route)

Zero-install — no CLI required. All operations via direct curl calls to Confluence REST API.

## Prerequisite: Read Config

Every KM operation starts by reading `~/.km/config.yaml` to get base_url, token, and space key:

```python3
import yaml, os
with open(os.path.expanduser('~/.km/config.yaml')) as f:
    c = yaml.safe_load(f)
print(f'BASE_URL={c.get("base_url")}')
print(f'TOKEN={c.get("token")}')
print(f'SPACE={c.get("default_space_key")}')
```

If config file missing, create it:

```bash
mkdir -p ~/.km
cat > ~/.km/config.yaml << 'EOF'
base_url: https://km.vivo.xyz
token: ""
default_space_key: ~11184725
default_type: page
EOF
```

Then user must fill in their token manually. **NEVER commit** this file to git.

---

## Quick Start

**Prerequisites:**
1. Ensure `~/.km/config.yaml` exists with `base_url`, `token`, and `default_space_key`
2. Test connection: `python3 scripts/page_router.py cql-search 'type=page' --limit 1`

**Common tasks:**
```bash
# Search for a page
python3 scripts/page_router.py cql-search 'title~"需求文档" AND space="TEAM"'

# Create page under a parent
python3 scripts/page_router.py create-under <PARENT_ID> --title "新页面" --body '<p>内容</p>'

# Add row to table
python3 scripts/table_editor.py add-row <PAGE_ID> --cells "张三，28，工程师"

# Get page tree
python3 scripts/page_router.py tree <ROOT_ID>
```

**For complex edits:** Use bluecode or similar AI coding assistant in a tmux session:
```bash
tmux new-session -d -s km-edit -c ~/.agents/skills/confluence-km 'bluecode'
tmux send-keys -s km-edit "请帮我更新页面 <PAGE_ID>，添加..." Enter
```

---

## Operations (curl templates + Python scripts)

All calls use: `Authorization: Bearer <TOKEN>` (NOT Basic auth).

### 🐍 Reusable Python Scripts (scripts/)

For common operations, use the pre-built scripts instead of copying curl templates:

| Script | Purpose | CLI Example |
|--------|---------|-------------|
| `page_router.py` | CQL queries, page tree navigation, ancestors, precise routing | `python3 scripts/page_router.py cql-search 'parent=12345'` |
| `table_editor.py` | Table incremental updates (add row/column/cell) | `python3 scripts/table_editor.py add-row 12345 --cells "a,b,c"` |

Both scripts are:
- **Zero-install**: stdlib + curl only
- **Importable**: `from scripts.page_router import cql_search`
- **CLI-ready**: `python3 scripts/page_router.py --help`
- **Tested**: See `scripts/test-plan.md` for comprehensive test coverage

---

## Operations (curl templates)

### 1. Search (exact title match)

```bash
python3 << 'PYEOF'
import yaml, urllib.parse, subprocess, os, json
config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f: c = yaml.safe_load(f)
title = urllib.parse.quote('YOUR_TITLE')
url = f'{c["base_url"]}/rest/api/content?spaceKey={c["default_space_key"]}&title={title}&limit=10'
result = subprocess.run(['curl', '-s', '-H', f'Authorization: Bearer {c["token"]}', url], capture_output=True, text=True)
d = json.loads(result.stdout)
for r in d.get('results', []):
    print(f'{r["id"]:15s}  {r["type"]:9s}  {r["title"]}')
print(f'Total: {d.get("size", 0)}')
PYEOF
```

Note: `title` is exact match, not fuzzy. For fuzzy: `GET /rest/api/content/search?cql=title~"keyword"`

### 2. Create page

```bash
python3 << 'PYEOF'
import yaml, json, subprocess, os
config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f: c = yaml.safe_load(f)
body_value = '<p>Your XHTML content here</p>'
payload = {
    'type': 'page',
    'title': 'YOUR_PAGE_TITLE',
    'space': {'key': c['default_space_key']},
    'body': {'storage': {'value': body_value, 'representation': 'storage'}}
}
result = subprocess.run([
    'curl', '-s', '-X', 'POST',
    '-H', f'Authorization: Bearer {c["token"]}',
    '-H', 'Content-Type: application/json',
    '-d', json.dumps(payload, ensure_ascii=False),
    f'{c["base_url"]}/rest/api/content'
], capture_output=True, text=True)
d = json.loads(result.stdout)
print(f'Created: {d.get("id","?")} — {d.get("title","?")}')
print(f'URL: {d.get("_links",{}).get("base","")}{d.get("_links",{}).get("webui","?")}')
PYEOF
```

### 3. Create blogpost

Same as create page but `type: 'blogpost'`. Blogposts appear in the space's blog timeline sorted by publish date.

```bash
python3 << 'PYEOF'
import yaml, json, subprocess, os
config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f: c = yaml.safe_load(f)
payload = {
    'type': 'blogpost',
    'title': 'YOUR_BLOGPOST_TITLE',
    'space': {'key': c['default_space_key']},
    'body': {'storage': {'value': '<p>Blogpost XHTML content</p>', 'representation': 'storage'}}
}
result = subprocess.run([
    'curl', '-s', '-X', 'POST',
    '-H', f'Authorization: Bearer {c["token"]}',
    '-H', 'Content-Type: application/json',
    '-d', json.dumps(payload, ensure_ascii=False),
    f'{c["base_url"]}/rest/api/content'
], capture_output=True, text=True)
d = json.loads(result.stdout)
print(f'Created: {d.get("id","?")} — {d.get("title","?")}')
print(f'URL: {d.get("_links",{}).get("base","")}{d.get("_links",{}).get("webui","?")}')
PYEOF
```

### 4. Get page/blogpost details

```bash
python3 << 'PYEOF'
import yaml, json, subprocess, os
PAGE_ID = 'YOUR_PAGE_ID'
config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f: c = yaml.safe_load(f)
result = subprocess.run([
    'curl', '-s',
    '-H', f'Authorization: Bearer {c["token"]}',
    f'{c["base_url"]}/rest/api/content/{PAGE_ID}?expand=version,body.storage'
], capture_output=True, text=True)
d = json.loads(result.stdout)
print(f'ID:      {d.get("id","?")}')
print(f'Title:   {d.get("title","?")}')
print(f'Type:    {d.get("type","?")}')
print(f'Space:   {d.get("space",{}).get("key","?")}')
print(f'Version: {d.get("version",{}).get("number","?")}')
print(f'URL:     {d.get("_links",{}).get("base","")}{d.get("_links",{}).get("webui","?")}')
PYEOF
```

Expand options: `version` (version number), `body.storage` (XHTML content), `space` (space info). Combine with comma: `expand=version,body.storage,space`.

### 5. Update page/blogpost

**CRITICAL: Must fetch current version first, then increment by 1. Wrong version = 409 conflict.**

```bash
python3 << 'PYEOF'
import yaml, json, subprocess, os
PAGE_ID = 'YOUR_PAGE_ID'
config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f: c = yaml.safe_load(f)

# Step 1: Get current version and title
result = subprocess.run([
    'curl', '-s',
    '-H', f'Authorization: Bearer {c["token"]}',
    f'{c["base_url"]}/rest/api/content/{PAGE_ID}?expand=version'
], capture_output=True, text=True)
current = json.loads(result.stdout)
cur_ver = current['version']['number']
cur_title = current['title']
cur_type = current['type']
new_ver = cur_ver + 1

# Step 2: Update with new content and incremented version
new_body_value = '<p>Your updated XHTML content</p>'
payload = {
    'id': PAGE_ID,
    'type': cur_type,
    'title': cur_title,
    'version': {'number': new_ver, 'minorEdit': True},
    'body': {'storage': {'value': new_body_value, 'representation': 'storage'}}
}
result = subprocess.run([
    'curl', '-s', '-X', 'PUT',
    '-H', f'Authorization: Bearer {c["token"]}',
    '-H', 'Content-Type: application/json',
    '-d', json.dumps(payload, ensure_ascii=False),
    f'{c["base_url"]}/rest/api/content/{PAGE_ID}'
], capture_output=True, text=True)
d = json.loads(result.stdout)
print(f'Updated: {d.get("id","?")} to version {d.get("version",{}).get("number","?")}')
print(f'URL: {d.get("_links",{}).get("base","")}{d.get("_links",{}).get("webui","?")}')
PYEOF
```

- `minorEdit: True` = suppress notification emails (recommended for AI-generated content)
- `minorEdit: False` = send notification emails to watchers

### 6. Delete page/blogpost

```bash
python3 << 'PYEOF'
import yaml, json, subprocess, os
PAGE_ID = 'YOUR_PAGE_ID'
config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f: c = yaml.safe_load(f)
result = subprocess.run([
    'curl', '-s', '-w', '\nHTTP_STATUS:%{http_code}', '-X', 'DELETE',
    '-H', f'Authorization: Bearer {c["token"]}',
    f'{c["base_url"]}/rest/api/content/{PAGE_ID}'
], capture_output=True, text=True)
http_code = result.stdout.strip().split('\n')[-1].split(':')[1]
print(f'Deleted: {PAGE_ID} — HTTP {http_code}')
PYEOF
```

Success = HTTP 204 No Content. Verify deletion with GET → expect HTTP 404.

---

## XHTML Format (MANDATORY gate)

Confluence requires **XHTML storage format**. Plain text or markdown WILL cause 400 errors. Every body value MUST pass these rules before sending:

### Mandatory Rules

| # | Rule | Wrong | Correct |
|---|------|-------|---------|
| 1 | Wrap text in `<p>` | `Hello world` | `<p>Hello world</p>` |
| 2 | Line breaks use `<br/>` | `\n` in `<p>` | `<p>Line 1<br/>Line 2</p>` or separate `<p>` |
| 3 | Escape `&` | `A & B` | `A &amp; B` |
| 4 | No double-wrapped tags | `<b><b>text</b></b>` | `<b>text</b>` |
| 5 | CDATA can't start with `=` | `<ac:plain-text-body><![CDATA[= val]]></ac:plain-text-body>` | Add newline before `=` inside CDATA |

### Available Tags

| Tag | Use |
|-----|-----|
| `<p>` | Paragraph (required for all text) |
| `<br/>` | Line break within paragraph |
| `<h1>`-`<h6>` | Headings |
| `<b>` / `<strong>` | Bold |
| `<i>` / `<em>` | Italics |
| `<ul>` / `<ol>` / `<li>` | Lists |
| `<a href="">` | Links |
| `<hr/>` | Horizontal rule |
| `<table>` / `<tr>` / `<th>` / `<td>` | Tables |

### Code Macro

```html
<ac:structured-macro ac:name="code">
  <ac:parameter ac:name="language">python</ac:parameter>
  <ac:plain-text-body><![CDATA[print("hello")]]></ac:plain-text-body>
</ac:structured-macro>
```

Languages: python, javascript, bash, java, sql, html, xml, yaml, json, none

### Info / Warning / Tip Macros

```html
<ac:structured-macro ac:name="info">
  <ac:rich-text-body><p>Info message</p></ac:rich-text-body>
</ac:structured-macro>
```

Replace `info` with `warning` or `tip`.

### Quick text→XHTML conversion

```python3
import sys, re
text = sys.stdin.read()
lines = text.split('\n')
html = ''.join(f'<p>{line}</p>' if line.strip() else '' for line in lines)
html = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', html)  # basic bold
print(html)
```

---

## Testing

Comprehensive test plan available at `scripts/test-plan.md` (764 lines):

```bash
# 1. Config check
python3 -c "import yaml,os; c=yaml.safe_load(open(os.path.expanduser('~/.km/config.yaml'))); assert c.get('token')"

# 2. Run unit tests (Python REPL)
python3
>>> from scripts.page_router import cql_search
>>> cql_search('type=page', limit=1)

# 3. Run CLI tests
python3 scripts/page_router.py cql-search "type=page" --limit 1
python3 scripts/table_editor.py get-page <PAGE_ID>

# 4. Manual test checklist
# See scripts/test-plan.md Section 4 for 20+ manual verification steps
```

**Test coverage:**
- **page_router.py**: 14 unit tests + 5 integration tests + 7 manual checks
- **table_editor.py**: 12 unit tests + 8 integration tests + 9 manual checks
- **Edge cases**: 8 boundary condition tests
- **Security**: 4 verification items (no hardcoded tokens, HTTPS only, etc.)

---

## Pitfalls Checklist

| Pitfall | Explanation |
|---------|-------------|
| Version conflict (409) | Update requires `version.number = current + 1`. Always GET current version first. |
| `&amp;` escaping | Confluence XHTML parser rejects bare `&`. Must use `&amp;`. |
| Bare text (400) | Any text not inside `<p>`, `<h*>`, `<li>`, `<td>` etc. causes 400. |
| CDATA `=` prefix | CDATA section starting with `=` causes parse error. Add newline before content. |
| `minorEdit` | Default `false` sends notification emails. Use `True` for AI-generated updates. |
| Token auth | Use Bearer token (PAT), NOT Basic auth. Header: `Authorization: Bearer ***` |
| Search exact match | `title` parameter is exact match. For fuzzy, use CQL: `cql=title~"keyword"` |
| **Table updates NOT incremental** | Confluence has no "add row" API. Must GET full XHTML, parse/modify, PUT replacement. See `references/table-manipulation.md` for patterns. |
| **Multiple tables on page** | Use XML parser to target specific table by index or header. Regex fails on nested tables. See `references/table-manipulation.md`. |
| **Concurrent edits** | Implement retry logic for 409 conflicts when multiple agents/users edit same page. |
| **Blogpost vs page** | Blogposts have `type: 'blogpost'` and appear in blog timeline, not page tree. |
| **Testing fixtures** | Create test pages under dedicated root (e.g., `TEST_SUITE_AUTO_DELETE`), delete root after testing to cascade cleanup. |
| **Test on non-prod first** | Validate script changes on personal/test space before production KM. See `scripts/test-plan.md`. |

---

## Advanced Workflows

### 1. Precise Page Positioning in Page Tree

Use `scripts/page_router.py` for all page tree operations. Zero-install — runs with system python3.

**Import as module:**
```python3
import sys; sys.path.insert(0, 'scripts')
from page_router import cql_search, get_ancestors, get_children
from page_router import create_under, resolve_parent
```

**CLI usage:**
```bash
# Find pages via CQL
python3 scripts/page_router.py cql-search 'parent=12345 AND space="MYSPACE"'

# Get breadcrumb path (ancestors from root)
python3 scripts/page_router.py get-ancestors 12345

# Get child pages with depth
python3 scripts/page_router.py get-children 12345 --depth 2

# Create page at specific position in tree
python3 scripts/page_router.py create-under 12345 \
  --title "新页面" --body '<p>内容</p>'

# Resolve a title chain to a page ID
python3 scripts/page_router.py resolve-path --space "MYSPACE" \
  --titles "Projects" "2026" "Q2 Roadmap"

# View full page tree (ancestors + children)
python3 scripts/page_router.py tree 12345
```

**Direct API approach (ancestors field):**
```python
payload = {
    'type': 'page',
    'title': '新页面标题',
    'space': {'key': 'TEAM_SPACE'},
    'body': {'storage': {'value': '<p>内容</p>', 'representation': 'storage'}},
    'ancestors': [{'id': '父页面 ID'}]
}
```

**API endpoint reference:**
| Operation | Endpoint |
|-----------|----------|
| Ancestors | `GET /rest/api/content/{id}?expand=ancestors` |
| Children | `GET /rest/api/content/{id}/child/page?depth=3` |
| CQL search | `GET /rest/api/content/search?cql=<URL-encoded>` |

### 2. Table Incremental Updates

Use `scripts/table_editor.py` for all table operations. Zero-install — pure stdlib regex + curl.

**Import as module:**
```python3
import sys; sys.path.insert(0, 'scripts')
from table_editor import add_row, add_column, update_cell, find_table_by_header
from table_editor import get_page, add_row_to_xhtml, add_column_to_xhtml
```

**CLI usage:**
```bash
# Get page metadata and XHTML
python3 scripts/table_editor.py get-page 12345

# Add a row (full read-modify-write workflow)
python3 scripts/table_editor.py add-row 12345 --cells "张三,28,工程师"

# Add a column to all rows
python3 scripts/table_editor.py add-column 12345 --header "备注" --default ""

# Update a specific cell
python3 scripts/table_editor.py update-cell 12345 --row 2 --col 1 --value "新值"

# Find table index by header text
python3 scripts/table_editor.py find-table 12345 --header "姓名"
```

**Programmatic workflow:**
```python3
from table_editor import get_page, add_row_to_xhtml, update_page

page = get_page('12345')                      # Fetch page
new_xhtml = add_row_to_xhtml(page['xhtml'],   # Modify XHTML
    ['张三', '28', '工程师'])
update_page('12345', new_xhtml,               # PUT back
    page['version'], page['title'], page['type'])
```

**Table operations overview:**
| Operation | CLI Command | Key Arguments |
|-----------|------------|---------------|
| Add row | `add-row` | `--cells "a,b,c"` `--table-index 0` |
| Add column | `add-column` | `--header "Name"` `--default ""` |
| Update cell | `update-cell` | `--row 0 --col 1 --value "New"` |
| Find table | `find-table` | `--header "关键词"` |

All write operations support `--no-minor` flag to send notification emails.

See `references/cql-query.md` and `references/table-manipulation.md` for detailed patterns and edge cases.

### 3. Space Types and Keys

| Space Type | Key Format | Example |
|------------|------------|---------|
| Personal Space | `~用户 ID` | `~11184725` |
| Team Space | Custom | `AI_TEAM`, `PRODUCT` |
| Project Space | Custom | `PROJECT_X` |

Use `GET /rest/api/space` to list all available spaces and their keys.

---

## Error Reference

| HTTP Status | Cause | Fix |
|-------------|-------|-----|
| 401 | Wrong auth method or expired token | Use Bearer (not Basic), check token in config |
| 400 | Malformed XHTML body | Validate XHTML — check mandatory rules above |
| 409 | Version conflict | GET current version first, increment by 1 |
| 404 | Page ID not found | Verify ID exists via search or get |

---

## Config

`~/.km/config.yaml`:

```yaml
base_url: https://km.vivo.xyz
token: YOUR_PERSONAL_ACCESS_TOKEN
default_space_key: ~11184725
default_type: page
```

- **base_url**: Confluence URL (no trailing `/rest/api`)
- **token**: Personal Access Token (Bearer auth)
- **default_space_key**: Default space for create/search
- **default_type**: page or blogpost

## Output Schema (Standardized)

All operations return JSON with unified envelope for programmatic use:

**Success:**
```json
{
  "schema_version": 1,
  "command": "create|update|search|get|delete",
  "result": { ... }
}
```

**Error:**
```json
{
  "schema_version": 1,
  "command": "...",
  "error": {
    "code": 4,
    "kind": "not_found|auth_error|validation_error|conflict|server_error",
    "message": "Human-readable description"
  }
}
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Config/validation error (missing config, invalid args) |
| 3 | Network/curl error (timeout, server unreachable) |
| 4 | Resource not found (page ID invalid, no search results) |

**Note:** Scripts follow this standard. curl templates return HTTP codes directly.

---

## File Structure & Legacy Cleanup

**Current structure:**
```
confluence-km/
├── SKILL.md                 # Main skill manifest (500+ lines)
├── AGENTS.md                # Project overview
├── scripts/
│   ├── page_router.py       # Page routing (331 lines)
│   ├── table_editor.py      # Table editing (465 lines)
│   ├── test-plan.md         # Test plan (764 lines)
│   └── km.sh                # Legacy CLI
└── references/
    ├── cql-query.md         # CQL reference
    ├── table-manipulation.md # Table patterns
    ├── xhtml-guide.md       # XHTML guide
    ├── api-ref.md           # API reference
    └── config-template.yaml # Config template
```

**⚠️ Legacy nested directory:** `confluence-km/confluence-km/` is an artifact from skill creation. Safe to delete:
```bash
rm -rf ~/.agents/skills/confluence-km/confluence-km/
```

---

## Config

## Reusable Scripts

| Script | Purpose |
|--------|---------|
| `scripts/page_router.py` | Page routing: CQL search, ancestors, children, create-under, resolve-path, tree |
| `scripts/table_editor.py` | Table editing: add-row, add-column, update-cell, find-table, get-page |

Both are importable Python modules AND standalone CLI tools. Zero-install — stdlib only.

---

## Related Reference Files

- **`references/cql-query.md`** — Complete CQL query reference: page tree navigation, ancestors/children queries, URL encoding, field reference.
- **`references/table-manipulation.md`** — Complete patterns for table operations: add row, add column, update cell, find table by header. Includes XML parser examples and pitfalls for nested tables.
- **`references/xhtml-guide.md`** — XHTML storage format requirements, common structures (paragraphs, headings, lists, code blocks, tables).
- **`references/api-ref.md`** — REST API endpoint reference with curl examples.
- **`references/competitive-analysis.md`** — Comparison of Confluence AI agent tools (atlassian-cli, confluence-tools, conflux).
- **`scripts/test-plan.md`** — **NEW**: Comprehensive test plan (764 lines) with 30+ unit tests, 15+ integration tests, 28 manual checklist items, edge cases, and security checks. Use this when validating script changes or testing on a new Confluence instance.

## Security

- NEVER commit `~/.km/config.yaml` to git — contains auth token
- Ensure no real API keys/credentials in published content — use xxx placeholders

## Legacy Files (Reference Only)

- `scripts/km.sh` — Old CLI wrapper, superseded by REST API templates in SKILL.md and new Python scripts
- `confluence-km/` (nested directory) — Historical backup

## Python Scripts (Reusable Tools)

Two standalone Python scripts are available in `scripts/` for common workflows:

### `scripts/page_router.py` — Precise Page Routing

Use for navigating complex page hierarchies and creating pages at specific locations.

**Functions:**
- `cql_search(cql)` — Execute CQL queries
- `get_ancestors(page_id)` — Get ancestor chain
- `get_children(parent_id)` — Get child pages
- `create_under(parent_id, title, body)` — Create page under specific parent

**CLI:**
```bash
python3 scripts/page_router.py cql-search 'parent=12345 AND space="TEAM"'
python3 scripts/page_router.py get-ancestors 12345
python3 scripts/page_router.py get-children 12345 --depth 2
python3 scripts/page_router.py create-under 12345 --title "新页面" --body '<p>内容</p>'
```

### `scripts/table_editor.py` — Table Incremental Updates

Use for adding rows/columns to tables without manual XHTML parsing.

**Functions:**
- `get_page(page_id)` — Get page with version
- `add_row(page_id, cells)` — Add table row
- `add_column(page_id, header, default)` — Add table column
- `update_cell(page_id, row, col, value)` — Update specific cell

**CLI:**
```bash
python3 scripts/table_editor.py get-page 12345
python3 scripts/table_editor.py add-row 12345 --cells "数据 1,数据 2,数据 3"
python3 scripts/table_editor.py add-column 12345 --header "备注"
python3 scripts/table_editor.py update-cell 12345 --row 2 --col 1 --value "新值"
```

Both scripts are zero-install (stdlib + curl only) and work as both importable modules and CLI tools.