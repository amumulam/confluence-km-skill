---
name: confluence-km
description: Publish content to Confluence Data Center (KM) pages and blogposts via REST API. Use when the user asks to create, update, search, or delete pages/blogposts on a Confluence/KM instance, or when content needs to be published as a wiki page or blog post. Zero-install — pure curl + python3.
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
base_url: https://your-confluence.example.com
token: ""
default_space_key: ~YOUR_USER_ID
default_type: page
EOF
```

Then user must fill in their token manually. **NEVER commit** this file to git.

---

## Operations (curl templates)

All calls use: `Authorization: Bearer <token>` (NOT Basic auth).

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

## Pitfalls Checklist

| Pitfall | Explanation |
|---------|-------------|
| Version conflict (409) | Update requires `version.number = current + 1`. Always GET current version first. |
| `&amp;` escaping | Confluence XHTML parser rejects bare `&`. Must use `&amp;`. |
| Bare text (400) | Any text not inside `<p>`, `<h*>`, `<li>`, `<td>` etc. causes 400. |
| CDATA `=` prefix | CDATA section starting with `=` causes parse error. Add newline before content. |
| `minorEdit` | Default `false` sends notification emails. Use `True` for AI-generated updates. |
| Token auth | Use Bearer token (PAT), NOT Basic auth. Header: `Authorization: Bearer <token>` |
| Search exact match | `title` parameter is exact match. For fuzzy, use CQL: `cql=title~"keyword"` |
| Blogpost vs page | Blogposts have `type: 'blogpost'` and appear in blog timeline, not page tree. |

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
base_url: https://your-confluence.example.com
token: YOUR_PERSONAL_ACCESS_TOKEN
default_space_key: ~YOUR_USER_ID
default_type: page
```

- **base_url**: Confluence URL (no trailing `/rest/api`)
- **token**: Personal Access Token (Bearer auth)
- **default_space_key**: Default space for create/search
- **default_type**: page or blogpost

## Security

- NEVER commit `~/.km/config.yaml` to git — contains auth token
- Ensure no real API keys/credentials in published content — use xxx placeholders