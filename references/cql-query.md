# CQL Query Reference for Confluence KM

Confluence Query Language (CQL) enables precise location of pages in complex page hierarchies.

## Basic Syntax

```
GET /rest/api/content/search?cql=<URL-encoded-CQL-expression>
```

## Common Patterns

### 1. Find Children of a Parent Page

```cql
parent=12345 AND space="TEAM_SPACE"
```

Returns all direct child pages of page ID 12345 within the specified space.

### 2. Fuzzy Title Search

```cql
title~"需求分析" AND space="TEAM_SPACE"
```

Fuzzy match (contains) vs exact match (`title="需求分析"`).

### 3. Search by Creator

```cql
creator="11184725" AND created >= "2026-01-01"
```

Find pages created by specific user ID after a date.

### 4. Search by Label

```cql
label="important" AND space="TEAM_SPACE"
```

### 5. Real-world Query Examples

```cql
-- Find all pages under a specific ancestor (any depth)
ancestor=12345 AND space="TEAM_SPACE" AND type=page

-- Find recently modified pages in a space
space="TEAM_SPACE" AND lastModified >= now("-7d") ORDER BY lastModified DESC

-- Find pages with specific label in a particular branch
ancestor=12345 AND label="approved"

-- Find pages with exact title under a parent
parent=12345 AND title="设计文档"

-- Search across all spaces for a topic
title~"微服务" AND type=page
```

## Page Tree Navigation (via `page_router.py`)

The `scripts/page_router.py` script provides convenient wrappers for all tree operations:

```bash
# Execute CQL queries
python3 scripts/page_router.py cql-search 'parent=12345 AND space="MYSPACE"'

# Get breadcrumb path: root → parent → page
python3 scripts/page_router.py get-ancestors 12345

# Get child pages (direct)
python3 scripts/page_router.py get-children 12345

# Get grandchildren (depth=2)
python3 scripts/page_router.py get-children 12345 --depth 3

# Plot full tree view
python3 scripts/page_router.py tree 12345
```

### Programmatic Usage

```python3
from page_router import cql_search, get_ancestors, get_children

# Find all child pages
kids = get_children("12345", depth=2)
for kid in kids:
    print(f'{kid["id"]} - {kid["title"]}')

# Get complete breadcrumb
crumbs = get_ancestors("67890")
# → [{id: "1", title: "Home"}, {id: "100", title: "Projects"}, {id: "12345", title: "Q1"}]
```

### Resolving Page Paths (Title Chain)

```python3
from page_router import resolve_parent

# Find a page deep in the tree by title chain
pid = resolve_parent("MYSPACE", ["Projects", "2026", "Q2", "Roadmap"])
# → returns the page ID of "Roadmap" under that exact path
```

## Creating Pages at Specific Locations

### CLI Approach

```bash
# Create directly under a parent
python3 scripts/page_router.py create-under 12345 \
  --title "新页面" --body '<p>内容</p>'

# Create at a deep position (first resolve the path, then use the ID)
PID=$(python3 scripts/page_router.py resolve-path --space "MYSPACE" \
  --titles "Projects" "2026")
python3 scripts/page_router.py create-under "$PID" \
  --title "新需求" --body '<h1>需求分析</h1><p>...</p>'
```

### Direct API Approach

Use the `ancestors` field when creating a page:

```python3
payload = {
    'type': 'page',
    'title': '新页面',
    'space': {'key': 'TEAM_SPACE'},
    'body': {'storage': {'value': '<p>内容</p>', 'representation': 'storage'}},
    'ancestors': [
        {'id': '根页面 ID'},      # Level 1
        {'id': '二级页面 ID'},    # Level 2
        {'id': '三级页面 ID'}     # Level 3 (direct parent)
    ]
}
```

The page will be created at: `根页面 → 二级页面 → 三级页面 → 新页面`

### API Endpoint Reference

| Operation | Endpoint | Notes |
|-----------|----------|-------|
| Get ancestors | `GET /content/{id}?expand=ancestors` | Breadcrumb path |
| Get children | `GET /content/{id}/child/page` | Direct children only |
| Children with depth | `GET /content/{id}/child/page?depth=3` | Recursive |
| CQL search | `GET /content/search?cql=<URL-encoded>` | Powerful filtering |

## CQL Field Reference

| Field | Example | Description |
|-------|---------|-------------|
| `space` | `space="TEAM_SPACE"` | Space key (use `~userId` for personal spaces) |
| `type` | `type=page` or `type=blogpost` | Content type |
| `title` | `title~"keyword"` | Fuzzy title match (use `=` for exact) |
| `creator` | `creator="11184725"` | User ID who created the page |
| `contributor` | `contributor="11184725"` | User ID who edited the page |
| `created` | `created >= "2026-01-01"` | Creation date |
| `lastModified` | `lastModified <= "2026-12-31"` | Last modified date |
| `parent` | `parent=12345` | Direct parent page ID |
| `ancestor` | `ancestor=12345` | Any ancestor page ID |
| `label` | `label="important"` | Label name |
| `content` | `content~"keyword"` | Full-text search in body |

## Operators

| Operator | Meaning | Example |
|----------|---------|---------|
| `=` | Exact match | `space="TEAM"` |
| `!=` | Not equal | `type!=blogpost` |
| `~` | Contains (fuzzy) | `title~"需求"` |
| `!~` | Does not contain | `title!~"废弃"` |
| `<`, `>`, `<=`, `>=` | Comparison | `created >= "2026-01-01"` |
| `AND` | Logical AND | `parent=123 AND type=page` |
| `OR` | Logical OR | `label="urgent" OR label="important"` |
| `NOT` | Negation | `NOT label="archived"` |
| `ORDER BY` | Sort results | `ORDER BY lastModified DESC` |

## URL Encoding

CQL queries must be URL-encoded:

```python3
import urllib.parse
cql = 'parent=12345 AND space="TEAM_SPACE"'
encoded = urllib.parse.quote(cql)
# Result: parent%3D12345%20AND%20space%3D%22TEAM_SPACE%22
```

## Pitfalls

| Issue | Solution |
|-------|----------|
| **Space key format** | Personal spaces: `~userId` (e.g., `~11184725`), Team spaces: custom key |
| **Special characters** | URL-encode the entire CQL expression |
| **Quotes in CQL** | Use single quotes inside double-quoted strings, or escape with backslash |
| **Large result sets** | Use `&start=0&limit=25` for pagination (max limit=100) |
| **No results** | Verify space key and page IDs exist; check permissions |
| **Ancestor vs parent** | `parent=` finds direct children only, `ancestor=` finds all descendants |

## Complete Example: Find and Update Page in Hierarchy

```python3
import yaml, json, subprocess, os, urllib.parse

config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f: c = yaml.safe_load(f)

# Step 1: Find parent page by title
parent_title = urllib.parse.quote('需求文档')
url = f'{c["base_url"]}/rest/api/content?spaceKey=TEAM_SPACE&title={parent_title}'
result = subprocess.run(['curl', '-s', '-H', f'Authorization: Bearer {c["token"]}', url], capture_output=True, text=True)
parent = json.loads(result.stdout)['results'][0]
parent_id = parent['id']

# Step 2: Find child page to update
cql = urllib.parse.quote(f'parent={parent_id} AND title~"功能需求"')
url = f'{c["base_url"]}/rest/api/content/search?cql={cql}'
result = subprocess.run(['curl', '-s', '-H', f'Authorization: Bearer {c["token"]}', url], capture_output=True, text=True)
child = json.loads(result.stdout)['results'][0]
child_id = child['id']

# Step 3: Update the child page
print(f'Updating page {child_id} under parent {parent_id}')
# ... (update logic)
```
