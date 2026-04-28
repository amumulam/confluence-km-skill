# confluence-km Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an AI agent skill + Shell CLI (`km`) for publishing content to Confluence Data Center, with YAML config, CRUD commands, and XHTML format guide.

**Architecture:** SKILL.md (agent instructions) + `scripts/km.sh` (CLI) + `~/.km/config.yaml` (config) + `references/` (API docs, XHTML guide). CLI wraps Confluence REST API with Bearer auth, handles version increment, outputs table/JSON.

**Tech Stack:** Bash, curl, jq, grep/sed for YAML parsing (Python3 fallback), Confluence Data Center REST API

---

## File Structure

```
/Users/11184725/projects/confluence-km/
├── SKILL.md                          # Skill manifest for AI agents
├── scripts/
│   └── km.sh                         # CLI tool (all subcommands)
├── references/
│   ├── api-ref.md                    # Confluence REST API reference
│   ├── config-template.yaml          # Default config template
│   └── xhtml-guide.md               # XHTML storage format guide
└── docs/superpowers/
│   ├── specs/                        # Already written
│   └── plans/                        # This file
```

---

### Task 1: Config subsystem — km config init/show/set-key

**Files:**
- Create: `scripts/km.sh` (initial version with config commands only)
- Create: `references/config-template.yaml`

- [ ] **Step 1: Create config template**

Create `references/config-template.yaml`:

```yaml
base_url: https://km.vivo.xyz
token: ""
default_space_key: ~11184725
default_type: page
```

- [ ] **Step 2: Create km.sh with config commands**

Create `scripts/km.sh` with shebang, YAML parser functions, and `config` subcommand:

```bash
#!/usr/bin/env bash
set -euo pipefail

KM_CONFIG_DIR="${HOME}/.km"
KM_CONFIG_FILE="${KM_CONFIG_DIR}/config.yaml"

# --- YAML parser (grep/sed, fallback to python3) ---
km_yaml_get() {
  local key="$1"
  local file="${2:-$KM_CONFIG_FILE}"
  if command -v python3 &>/dev/null; then
    python3 -c "
import yaml, sys
with open('$file') as f: c=yaml.safe_load(f)
print(c.get('$key',''))"
  else
    grep "^${key}:" "$file" | sed "s/^${key}: *//" | tr -d '"' | tr -d "'"
  fi
}

km_yaml_set() {
  local key="$1" value="$2"
  local file="${3:-$KM_CONFIG_FILE}"
  if grep -q "^${key}:" "$file"; then
    sed -i.bak "s|^${key}:.*|${key}: ${value}|" "$file" && rm -f "$file.bak"
  else
    echo "${key}: ${value}" >> "$file"
  fi
}

# --- Config commands ---
km_config_init() {
  if [ -f "$KM_CONFIG_FILE" ]; then
    echo "Config already exists at $KM_CONFIG_FILE"
    return 0
  fi
  mkdir -p "$KM_CONFIG_DIR"
  local template="$(dirname "$0")/../references/config-template.yaml"
  if [ -f "$template" ]; then
    cp "$template" "$KM_CONFIG_FILE"
  else
    cat > "$KM_CONFIG_FILE" << 'EOFCONFIG'
base_url: ""
token: ""
default_space_key: ""
default_type: page
EOFCONFIG
  fi
  echo "Created config at $KM_CONFIG_FILE — edit it to add your base_url and token"
}

km_config_show() {
  if [ ! -f "$KM_CONFIG_FILE" ]; then
    echo "No config found. Run: km config init"
    return 1
  fi
  cat "$KM_CONFIG_FILE"
}

km_config_set() {
  local key="$1" value="$2"
  if [ ! -f "$KM_CONFIG_FILE" ]; then
    km_config_init
  fi
  km_yaml_set "$key" "$value"
  echo "Set $key = $value"
}

# --- Main dispatch ---
case "${1:-help}" in
  config)
    shift
    subcmd="${1:-show}"
    case "$subcmd" in
      init)   km_config_init ;;
      show)   km_config_show ;;
      set)    km_config_set "$2" "$3" ;;
      *)      echo "Usage: km config [init|show|set <key> <value>]" ;;
    esac ;;
  help|--help|-h)
    echo "km — Confluence KM CLI"
    echo "Commands: config, create, update, search, get, delete"
    ;;
  *)
    echo "Unknown command: $1"
    exit 1 ;;
esac
```

- [ ] **Step 3: Make executable and test config**

```bash
chmod +x scripts/km.sh
./scripts/km.sh config init
./scripts/km.sh config show
./scripts/km.sh config set base_url https://km.vivo.xyz
./scripts/km.sh config set token YOUR_PERSONAL_ACCESS_TOKEN
```

Expected: config file created, values set, `show` prints YAML

- [ ] **Step 4: Commit**

```bash
git add scripts/km.sh references/config-template.yaml
git commit -m "feat: km CLI — config init/show/set commands"
```

---

### Task 2: km create — publish page/blogpost

**Files:**
- Modify: `scripts/km.sh` (add `create` subcommand)

- [ ] **Step 1: Add create subcommand to km.sh**

Add these functions before `# --- Main dispatch ---`:

```bash
# --- API helpers ---
km_api_call() {
  local method="$1" path="$2" body="${3:-}"
  local base_url="$(km_yaml_get base_url)"
  local token="$(km_yaml_get token)"
  if [ -z "$base_url" ] || [ -z "$token" ]; then
    echo "Error: base_url or token not set. Run: km config set"
    return 1
  fi
  local url="${base_url}/rest/api${path}"
  local args=(-s -X "$method" -H "Authorization: Bearer $token" -H "Content-Type: application/json")
  if [ -n "$body" ]; then args+=(-d "$body"); fi
  curl "${args[@]}" "$url"
}

# --- Create command ---
km_create() {
  local title="" file="" space="" type=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --title=*)  title="${1#--title=}" ;;
      --file=*)   file="${1#--file=}" ;;
      --space=*)  space="${1#--space=}" ;;
      --type=*)   type="${1#--type=}" ;;
      *) echo "Unknown option: $1"; return 1 ;;
    esac
    shift
  done
  space="${space:-$(km_yaml_get default_space_key)}"
  type="${type:-$(km_yaml_get default_type)}"
  if [ -z "$title" ] || [ -z "$file" ]; then
    echo "Usage: km create --title=\"My Page\" --file=content.html [--space=X] [--type=page|blogpost]"
    return 1
  fi
  local body_value
  if [ -f "$file" ]; then
    body_value="$(cat "$file")"
  else
    body_value="$file"
  fi
  local body_json
  body_json=$(python3 -c "
import json, sys
body = {
  'type': '$type',
  'title': '$title',
  'space': {'key': '$space'},
  'body': {'storage': {'value': sys.stdin.read(), 'representation': 'storage'}}
}
print(json.dumps(body, ensure_ascii=False))
" <<< "$body_value")
  local resp
  resp=$(km_api_call POST "/content" "$body_json")
  if [ -t 1 ]; then
    python3 -c "
import json, sys
d=json.load(sys.stdin)
print(f'Created: {d.get(\"id\",\"?\")} — {d.get(\"title\",\"?\")}')
print(f'URL: ${d.get(\"_links\",{}).get(\"base\",\"\")}${d.get(\"_links\",{}).get(\"webui\",\"?\")}')
" <<< "$resp"
  else
    echo "$resp"
  fi
}
```

Add `create` to the main dispatch:

```bash
  create)
    shift; km_create "$@" ;;
```

- [ ] **Step 2: Test create with a simple page**

```bash
echo '<p>Hello from km CLI</p>' > /tmp/test-page.html
./scripts/km.sh create --title="km CLI test page" --file=/tmp/test-page.html --space=~11184725 --type=page
```

Expected: prints page ID and URL, page visible on KM

- [ ] **Step 3: Test create blogpost**

```bash
echo '<p>Blog test from km CLI</p>' > /tmp/test-blog.html
./scripts/km.sh create --title="km CLI test blog" --file=/tmp/test-blog.html --space=~11184725 --type=blogpost
```

Expected: prints blogpost ID and URL

- [ ] **Step 4: Commit**

```bash
git add scripts/km.sh
git commit -m "feat: km CLI — create page/blogpost command"
```

---

### Task 3: km search and km get

**Files:**
- Modify: `scripts/km.sh` (add `search` and `get` subcommands)

- [ ] **Step 1: Add search and get functions**

```bash
km_search() {
  local title="" space="" limit="10"
  while [ $# -gt 0 ]; do
    case "$1" in
      --title=*)  title="${1#--title=}" ;;
      --space=*)  space="${1#--space=}" ;;
      --limit=*)  limit="${1#--limit=}" ;;
      *) echo "Unknown option: $1"; return 1 ;;
    esac
    shift
  done
  space="${space:-$(km_yaml_get default_space_key)}"
  local encoded_title
  encoded_title=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$title'))")
  local resp
  resp=$(km_api_call GET "/content?spaceKey=${space}&title=${encoded_title}&limit=${limit}")
  if [ -t 1 ]; then
    python3 -c "
import json, sys
d=json.load(sys.stdin)
for r in d.get('results',[]):
  print(f'{r[\"id\"]:15s}  {r[\"type\"]:9s}  {r[\"title\"]}')
print(f'Total: {d.get(\"size\",0)}')
" <<< "$resp"
  else
    echo "$resp"
  fi
}

km_get() {
  local id="$1"
  local resp
  resp=$(km_api_call GET "/content/${id}?expand=version,body.storage")
  if [ -t 1 ]; then
    python3 -c "
import json, sys
d=json.load(sys.stdin)
print(f'ID:      {d.get(\"id\",\"?\")}')
print(f'Title:   {d.get(\"title\",\"?\")}')
print(f'Type:    {d.get(\"type\",\"?\")}')
print(f'Space:   {d.get(\"space\",{}).get(\"key\",\"?\")}')
print(f'Version: {d.get(\"version\",{}).get(\"number\",\"?\")}')
print(f'URL:     {d.get(\"_links\",{}).get(\"base\",\"\")}{d.get(\"_links\",{}).get(\"webui\",\"?\")}')
" <<< "$resp"
  else
    echo "$resp"
  fi
}
```

Add to dispatch:

```bash
  search)
    shift; km_search "$@" ;;
  get)
    shift; km_get "$@" ;;
```

- [ ] **Step 2: Test search**

```bash
./scripts/km.sh search --title="km CLI test" --space=~11184725
```

Expected: lists pages matching title, shows ID, type, title

- [ ] **Step 3: Test get with page ID from step 2**

```bash
./scripts/km.sh get <PAGE_ID_FROM_STEP2>
```

Expected: shows full page metadata

- [ ] **Step 4: Commit**

```bash
git add scripts/km.sh
git commit -m "feat: km CLI — search and get commands"
```

---

### Task 4: km update — update existing page/blogpost with auto version increment

**Files:**
- Modify: `scripts/km.sh` (add `update` subcommand)

- [ ] **Step 1: Add update function**

```bash
km_update() {
  local id="" file="" minor="false"
  while [ $# -gt 0 ]; do
    case "$1" in
      --file=*)   file="${1#--file=}" ;;
      --minor)    minor="true" ;;
      *) id="$1" ;;
    esac
    shift
  done
  if [ -z "$id" ] || [ -z "$file" ]; then
    echo "Usage: km update <pageId> --file=content.html [--minor]"
    return 1
  fi
  # Fetch current version info
  local current
  current=$(km_api_call GET "/content/${id}?expand=version" "-")
  local current_version current_title current_type
  current_version=$(python3 -c "import json,sys; d=json.load(sys.stdin); print(d['version']['number'])" <<< "$current")
  current_title=$(python3 -c "import json,sys; d=json.load(sys.stdin); print(d['title'])" <<< "$current")
  current_type=$(python3 -c "import json,sys; d=json.load(sys.stdin); print(d['type'])" <<< "$current")
  local new_version=$((current_version + 1))
  # Read new body
  local body_value
  if [ -f "$file" ]; then
    body_value="$(cat "$file")"
  else
    body_value="$file"
  fi
  local body_json
  body_json=$(python3 -c "
import json, sys
body = {
  'id': '$id',
  'type': '$current_type',
  'title': '$current_title',
  'version': {'number': $new_version, 'minorEdit': $minor},
  'body': {'storage': {'value': sys.stdin.read(), 'representation': 'storage'}}
}
print(json.dumps(body, ensure_ascii=False))
" <<< "$body_value")
  local resp
  resp=$(km_api_call PUT "/content/${id}" "$body_json")
  if [ -t 1 ]; then
    python3 -c "
import json, sys
d=json.load(sys.stdin)
print(f'Updated: {d.get(\"id\",\"?\")} to version {d.get(\"version\",{}).get(\"number\",\"?\")}')
print(f'URL: ${d.get(\"_links\",{}).get(\"base\",\"\")}${d.get(\"_links\",{}).get(\"webui\",\"?\")}')
" <<< "$resp"
  else
    echo "$resp"
  fi
}
```

Add to dispatch:

```bash
  update)
    shift; km_update "$@" ;;
```

- [ ] **Step 2: Test update — modify the test page created in Task 2**

```bash
echo '<p>Updated content from km CLI</p>' > /tmp/test-update.html
./scripts/km.sh update <PAGE_ID> --file=/tmp/test-update.html
```

Expected: prints updated version number (should be 2), page content changed on KM

- [ ] **Step 3: Test update with --minor flag**

```bash
./scripts/km.sh update <PAGE_ID> --file=/tmp/test-update.html --minor
```

Expected: version 3, minorEdit=true

- [ ] **Step 4: Commit**

```bash
git add scripts/km.sh
git commit -m "feat: km CLI — update command with auto version increment"
```

---

### Task 5: km delete

**Files:**
- Modify: `scripts/km.sh` (add `delete` subcommand)

- [ ] **Step 1: Add delete function**

```bash
km_delete() {
  local id="$1"
  if [ -z "$id" ]; then
    echo "Usage: km delete <pageId>"
    return 1
  fi
  local resp
  resp=$(km_api_call DELETE "/content/${id}")
  if [ -t 1 ]; then
    echo "Deleted: $id"
  else
    echo "$resp"
  fi
}
```

Add to dispatch and update the main case block to include all commands.

- [ ] **Step 2: Test delete — clean up test pages**

```bash
./scripts/km.sh delete <PAGE_ID_FROM_TASK_2>
./scripts/km.sh delete <BLOG_ID_FROM_TASK_2>
```

Expected: "Deleted: <id>" for each

- [ ] **Step 3: Commit**

```bash
git add scripts/km.sh
git commit -m "feat: km CLI — delete command"
```

---

### Task 6: References — api-ref.md and xhtml-guide.md

**Files:**
- Create: `references/api-ref.md`
- Create: `references/xhtml-guide.md`

- [ ] **Step 1: Write api-ref.md**

Confluence Data Center REST API reference covering:
- Auth: Bearer token
- POST /rest/api/content (create)
- PUT /rest/api/content/{id} (update)
- GET /rest/api/content?spaceKey=X&title=Y (search)
- GET /rest/api/content/{id}?expand=version,body.storage (get with details)
- DELETE /rest/api/content/{id} (delete)
- Each with real curl examples, request/response JSON structures

Write the full content based on what we learned from the Confluence API docs and our actual KM usage.

- [ ] **Step 2: Write xhtml-guide.md**

XHTML storage format guide covering:
- Allowed tags: `<p>`, `<br/>`, `<h1>`-`<h6>`, `<b>`, `<i>`, `<ul>`, `<ol>`, `<li>`, `<table>`, `<ac:structured-macro ac:name="code">`
- Code macro syntax: `<ac:structured-macro ac:name="code"><ac:parameter ac:name="language">python</ac:parameter><ac:plain-text-body><![CDATA[code here]]></ac:plain-text-body></ac:structured-macro>`
- Common conversions: `\n` → `<p>`, markdown bold → `<b>`, inline code → code macro
- Pitfalls: CDATA can't start with `=`, double `</strong>` nesting errors, `&amp;` for ampersands
- Example of a full well-formed XHTML page body

- [ ] **Step 3: Commit**

```bash
git add references/
git commit -m "docs: add api-ref.md and xhtml-guide.md references"
```

---

### Task 7: SKILL.md — agent instruction manifest

**Files:**
- Create: `SKILL.md`

- [ ] **Step 1: Write SKILL.md`

```markdown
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

### Update an existing page (auto increments version)
```bash
km update <pageId> --file=updated-content.html
km update <pageId> --file=updated-content.html --minor
```

### Search for pages
```bash
km search --title="Weekly Report" --space=~11184725
km search --title="API" --limit=20
```

### Get page details
```bash
km get <pageId>
```

### Delete a page
```bash
km delete <pageId>
```

## Content Format

Confluence requires **XHTML storage format**. See `references/xhtml-guide.md` for the full spec. Key rules:

- Wrap paragraphs in `<p>` tags, not bare text
- Use `<br/>` for line breaks within paragraphs
- Code blocks use `<ac:structured-macro ac:name="code">` with CDATA sections
- Tables use standard `<table>` HTML
- NEVER mix `=` prefix and `{{ }}` template syntax (see xhtml-guide pitfalls section)

### Quick text→XHTML conversion

For simple content, convert plain text to XHTML:
```python3
import sys
text = sys.stdin.read()
html = ''.join(f'<p>{line}</p>' if line.strip() else '<br/>' for line in text.split('\n'))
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
```

- [ ] **Step 2: Verify skill loads**

Check that SKILL.md frontmatter is valid and description is clear enough for agent triggers.

- [ ] **Step 3: Commit**

```bash
git add SKILL.md
git commit -m "feat: SKILL.md — agent instruction manifest for confluence-km"
```

---

### Task 8: Install skill and end-to-end verification

**Files:**
- None (deploy + verification)

- [ ] **Step 1: Install km CLI to PATH**

```bash
cp scripts/km.sh /usr/local/bin/km
chmod +x /usr/local/bin/km
```

- [ ] **Step 2: Verify config works**

```bash
km config show
```

Expected: shows base_url, token, space_key

- [ ] **Step 3: Verify full create→get→update→delete cycle**

```bash
echo '<p>E2E test: create</p>' > /tmp/e2e.html
km create --title="E2E test km CLI" --file=/tmp/e2e.html --space=~11184725 --type=page
# Capture the page ID from output
km get <PAGE_ID>
echo '<p>E2E test: updated</p>' > /tmp/e2e-update.html
km update <PAGE_ID> --file=/tmp/e2e-update.html
km delete <PAGE_ID>
```

Expected: create returns ID, get shows details, update shows version 2, delete confirms

- [ ] **Step 4: Install skill to agents directory**

```bash
cp -r /Users/11184725/projects/confluence-km /Users/11184725/.agents/skills/confluence-km
```

Verify skill appears in available skills list.

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "chore: final cleanup and verification"
```