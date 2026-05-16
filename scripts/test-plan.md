# Test Plan: page_router.py & table_editor.py

Version 1.0.0 | Last updated: 2026-05-16

---

## 1. Test Environment Setup

### 1.1 Prerequisites

- Python 3.8+
- Valid `~/.km/config.yaml` with `base_url`, `token`, `default_space_key`
- Write access to the configured Confluence space
- Ensure `scripts/` is the working directory or `PYTHONPATH` includes it

### 1.2 Config Check

```bash
python3 -c "
import yaml, os
with open(os.path.expanduser('~/.km/config.yaml')) as f:
    c = yaml.safe_load(f)
assert c.get('base_url'), 'base_url missing'
assert c.get('token'), 'token missing'
assert c.get('default_space_key'), 'default_space_key missing'
print('Config OK')
"
```

Expected output: `Config OK`

### 1.3 Test Fixture Setup

Create test pages in a dedicated test area to avoid polluting production content:

```bash
# Create a test root page
python3 scripts/page_router.py create-under "" \
  --title "TEST_SUITE_AUTO_DELETE" \
  --body '<p>Test fixture root — safe to delete</p>'
# Save the returned page ID as TEST_ROOT_ID

# Create child pages for tree navigation tests
python3 scripts/page_router.py create-under <TEST_ROOT_ID> \
  --title "Child_A" --body '<p>Child page A</p>'
# Save as CHILD_A_ID

python3 scripts/page_router.py create-under <CHILD_A_ID> \
  --title "Grandchild_A1" --body '<p>Grandchild page A1</p>'

# Create a page with tables for table editor tests
python3 scripts/page_router.py create-under <TEST_ROOT_ID> \
  --title "Table_Test" \
  --body '<table><thead><tr><th>姓名</th><th>年龄</th><th>职位</th></tr></thead><tbody><tr><td>张三</td><td>28</td><td>工程师</td></tr><tr><td>李四</td><td>32</td><td>设计师</td></tr></tbody></table>'
# Save as TABLE_PAGE_ID
```

**Post-test cleanup:**
```bash
curl -s -X DELETE \
  -H "Authorization: Bearer $(python3 -c "import yaml,os; print(yaml.safe_load(open(os.path.expanduser('~/.km/config.yaml')))['token'])")" \
  "$(python3 -c "import yaml,os; print(yaml.safe_load(open(os.path.expanduser('~/.km/config.yaml')))['base_url'])")/rest/api/content/<TEST_ROOT_ID>"
```

### 1.4 Environment Variables

For convenience during testing:

```bash
export TEST_ROOT_ID="<copied-from-create-output>"
export CHILD_A_ID="<copied-from-create-output>"
export TABLE_PAGE_ID="<copied-from-create-output>"
export SPACE="$(python3 -c "import yaml,os; print(yaml.safe_load(open(os.path.expanduser('~/.km/config.yaml')))['default_space_key'])")"
```

---

## 2. Unit Tests (Function Level)

### 2.1 page_router.py

#### 2.1.1 `cql_search()`

| Test ID | Input | Expected |
|---------|-------|----------|
| PR-UT-01 | `cql_search(f'parent=is null AND space="{SPACE}"')` | Returns list of dicts with `id`, `title`, `type`, `space` |
| PR-UT-02 | `cql_search('type=blogpost', limit=5)` | Returns ≤5 results |
| PR-UT-03 | `cql_search('parent=nonexistent999999', limit=1)` | Returns empty list `[]` |
| PR-UT-04 | `cql_search(f'title="Child_A" AND space="{SPACE}"')` | Returns ≥1 result, one with `title == "Child_A"` |

```python3
# Run in python3 REPL
import sys; sys.path.insert(0, 'scripts')
from page_router import cql_search
results = cql_search(f'parent={TEST_ROOT_ID} AND space="{SPACE}"')
assert isinstance(results, list)
assert all(k in r for r in results for k in ('id','title','type','space'))
# PR-UT-03: empty query
empty = cql_search('parent=nonexistent999999', limit=1)
assert empty == []
print('page_router cql_search: ALL PASS')
```

#### 2.1.2 `get_ancestors()`

| Test ID | Input | Expected |
|---------|-------|----------|
| PR-UT-05 | `get_ancestors(GRANDCHILD_ID)` | Returns ≥2 ancestors (root page + Child_A at minimum) |
| PR-UT-06 | `get_ancestors(TEST_ROOT_ID)` | Returns list of ancestors (may be empty for root-level pages or include space home) |

```python3
from page_router import get_ancestors
ancs = get_ancestors(GRANDCHILD_ID)
assert isinstance(ancs, list)
assert len(ancs) >= 2, f"Expected ≥2 ancestors, got {len(ancs)}"
assert all(k in a for a in ancs for k in ('id','title'))
print('page_router get_ancestors: ALL PASS')
```

#### 2.1.3 `get_children()`

| Test ID | Input | Expected |
|---------|-------|----------|
| PR-UT-07 | `get_children(TEST_ROOT_ID, depth=1)` | Returns ≥2 results (Child_A + Table_Test) |
| PR-UT-08 | `get_children(TEST_ROOT_ID, depth=2)` | Returns ≥3 results (includes grandchildren) |
| PR-UT-09 | `get_children(CHILD_A_ID)` | Contains Grandchild_A1 |

```python3
from page_router import get_children
kids = get_children(TEST_ROOT_ID)
assert len(kids) >= 2
assert all(k in r for r in kids for k in ('id','title','type','space'))
kids_deep = get_children(TEST_ROOT_ID, depth=2)
assert len(kids_deep) >= len(kids)  # depth=2 should find ≥ depth=1
print('page_router get_children: ALL PASS')
```

#### 2.1.4 `create_under()`

| Test ID | Input | Expected |
|---------|-------|----------|
| PR-UT-10 | `create_under(TEST_ROOT_ID, 'UnitTest_Page', '<p>test</p>')` | Returns dict with `id`, `title`, `version`, `url` |
| PR-UT-11 | Verify parent relationship via `get_children()` | Created page appears in children list |

```python3
from page_router import create_under, get_children
result = create_under(TEST_ROOT_ID, 'PR_UT_11_Page', '<p>unit test</p>')
assert result['title'] == 'PR_UT_11_Page'
assert result['version'] == 1
assert result['id'] is not None
assert result['url'].startswith('http')
# Verify in children
kids = get_children(TEST_ROOT_ID)
child_ids = [k['id'] for k in kids]
assert result['id'] in child_ids
print('page_router create_under: ALL PASS')
```

#### 2.1.5 `resolve_parent()`

| Test ID | Input | Expected |
|---------|-------|----------|
| PR-UT-12 | `resolve_parent(SPACE, ['TEST_SUITE_AUTO_DELETE'])` | Returns TEST_ROOT_ID |
| PR-UT-13 | `resolve_parent(SPACE, ['TEST_SUITE_AUTO_DELETE', 'Child_A'])` | Returns CHILD_A_ID |
| PR-UT-14 | `resolve_parent(SPACE, ['NonexistentPage'])` | Raises ValueError |

```python3
from page_router import resolve_parent
pid = resolve_parent(SPACE, ['TEST_SUITE_AUTO_DELETE'])
assert pid == TEST_ROOT_ID, f"Expected {TEST_ROOT_ID}, got {pid}"
pid2 = resolve_parent(SPACE, ['TEST_SUITE_AUTO_DELETE', 'Child_A'])
assert pid2 == CHILD_A_ID
# Negative case
try:
    resolve_parent(SPACE, ['NonexistentPageXYZ'])
    assert False, "Should have raised ValueError"
except ValueError:
    pass
print('page_router resolve_parent: ALL PASS')
```

### 2.2 table_editor.py

#### 2.2.1 `get_page()`

| Test ID | Input | Expected |
|---------|-------|----------|
| TE-UT-01 | `get_page(TABLE_PAGE_ID)` | Returns dict with `version`, `title`, `type`, `xhtml` |
| TE-UT-02 | `get_page(TABLE_PAGE_ID)['xhtml']` | Contains `<table>`, `<th>姓名</th>` |

```python3
import sys; sys.path.insert(0, 'scripts')
from table_editor import get_page
page = get_page(TABLE_PAGE_ID)
assert set(page.keys()) == {'version', 'title', 'type', 'xhtml'}
assert '<table>' in page['xhtml']
assert '姓名' in page['xhtml']
assert page['version'] >= 1
print('table_editor get_page: ALL PASS')
```

#### 2.2.2 `find_table_by_header()`

| Test ID | Input | Expected |
|---------|-------|----------|
| TE-UT-03 | `find_table_by_header(xhtml, '姓名')` | Returns 0 (first table) |
| TE-UT-04 | `find_table_by_header(xhtml, '不存在的列')` | Returns -1 |

```python3
from table_editor import get_page, find_table_by_header
page = get_page(TABLE_PAGE_ID)
idx = find_table_by_header(page['xhtml'], '姓名')
assert idx == 0
idx2 = find_table_by_header(page['xhtml'], 'NonexistentHeader')
assert idx2 == -1
print('table_editor find_table_by_header: ALL PASS')
```

#### 2.2.3 `add_row_to_xhtml()`

| Test ID | Input | Expected |
|---------|-------|----------|
| TE-UT-05 | `add_row_to_xhtml(xhtml, ['王五','35','PM'])` | Contains `<td>王五</td>` AND version unchanged in result |
| TE-UT-06 | Verify row count increased | `<tr>` count increased by 1 |

```python3
from table_editor import get_page, add_row_to_xhtml
page = get_page(TABLE_PAGE_ID)
original_tr_count = page['xhtml'].count('<tr>')
modified = add_row_to_xhtml(page['xhtml'], ['王五', '35', 'PM'])
new_tr_count = modified.count('<tr>')
assert new_tr_count == original_tr_count + 1
assert '王五' in modified
print('table_editor add_row_to_xhtml: ALL PASS')
```

#### 2.2.4 `add_column_to_xhtml()`

| Test ID | Input | Expected |
|---------|-------|----------|
| TE-UT-07 | `add_column_to_xhtml(xhtml, '备注', '')` | Contains `<th>备注</th>` |
| TE-UT-08 | Row 2 now has 4 cells | Each `<tr>` gets one new `<td>`/`<th>` |

```python3
from table_editor import get_page, add_column_to_xhtml
page = get_page(TABLE_PAGE_ID)
original = page['xhtml']
modified = add_column_to_xhtml(original, '备注', '无')
assert '<th>备注</th>' in modified
# Each row should get one new cell (td or th)
import re
orig_rows = re.findall(r'<tr[^>]*>(.*?)</tr>', original, re.DOTALL)
mod_rows = re.findall(r'<tr[^>]*>(.*?)</tr>', modified, re.DOTALL)
assert len(orig_rows) == len(mod_rows)
# First row gets th, rest get td
assert '<td>无</td>' in modified
print('table_editor add_column_to_xhtml: ALL PASS')
```

#### 2.2.5 `update_cell_in_xhtml()`

| Test ID | Input | Expected |
|---------|-------|----------|
| TE-UT-09 | `update_cell_in_xhtml(xhtml, 1, 0, '张三(UPDATED)')` | Contains `<td>张三(UPDATED)</td>` |
| TE-UT-10 | Out-of-range row | Raises ValueError |
| TE-UT-11 | Out-of-range col | Raises ValueError |

```python3
from table_editor import get_page, update_cell_in_xhtml
page = get_page(TABLE_PAGE_ID)
modified = update_cell_in_xhtml(page['xhtml'], 1, 0, '张三(UPDATED)')
assert '张三(UPDATED)' in modified
assert '李四' in modified  # other cells unchanged
# Out-of-range
try:
    update_cell_in_xhtml(page['xhtml'], 999, 0, 'x')
    assert False
except ValueError:
    pass
try:
    update_cell_in_xhtml(page['xhtml'], 0, 999, 'x')
    assert False
except ValueError:
    pass
print('table_editor update_cell_in_xhtml: ALL PASS')
```

#### 2.2.6 `update_page()`

| Test ID | Input | Expected |
|---------|-------|----------|
| TE-UT-12 | Update page with modified xhtml | Returns dict with version incremented by 1 |
| TE-UT-13 | Invalid xhtml (bare text) | May return 400 error |

```python3
from table_editor import get_page, update_page
page = get_page(TABLE_PAGE_ID)
old_ver = page['version']
# Add a harmless paragraph
new_xhtml = page['xhtml'] + '<p>Appended by test</p>'
result = update_page(TABLE_PAGE_ID, new_xhtml, old_ver, page['title'], page['type'])
assert result['version'] == old_ver + 1
print('table_editor update_page: ALL PASS')
```

---

## 3. Integration Tests (CLI Commands)

### 3.1 page_router.py CLI

#### PR-IT-01: Verify help output

```bash
python3 scripts/page_router.py --help
```

**Pass criteria:** Exit code 0, shows subcommands: `cql-search`, `get-ancestors`, `get-children`, `create-under`, `resolve-path`, `tree`

#### PR-IT-02: cql-search returns valid JSON

```bash
python3 scripts/page_router.py cql-search "type=page" --limit 2 | python3 -m json.tool
```

**Pass criteria:** Exit code 0, valid JSON array with `id`, `title`, `type`, `space` fields

#### PR-IT-03: get-ancestors

```bash
python3 scripts/page_router.py get-ancestors "$TEST_ROOT_ID"
```

**Pass criteria:** Exit code 0, valid JSON array, each element has `id` and `title`

#### PR-IT-04: get-children

```bash
python3 scripts/page_router.py get-children "$TEST_ROOT_ID" --depth 2
```

**Pass criteria:** Exit code 0, returns ≥2 results including Child_A and Table_Test

#### PR-IT-05: create-under + verify

```bash
RESULT=$(python3 scripts/page_router.py create-under "$TEST_ROOT_ID" \
  --title "IT_Test_Page" --body '<p>integration test</p>')
echo "$RESULT"
NEW_ID=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
# Verify parent relationship via CQL
python3 scripts/page_router.py cql-search "parent=$TEST_ROOT_ID AND title=\"IT_Test_Page\""
```

**Pass criteria:** Create returns id/version/url; CQL search finds the new page; version=1

#### PR-IT-06: resolve-path end-to-end

```bash
# Should resolve the full chain
PID=$(python3 scripts/page_router.py resolve-path --space "$SPACE" \
  --titles "TEST_SUITE_AUTO_DELETE" "Child_A")
echo "Resolved: $PID"
# Verify it matches
[[ "$PID" == "$CHILD_A_ID" ]] && echo "PASS" || echo "FAIL: expected $CHILD_A_ID, got $PID"
```

**Pass criteria:** Outputs CHILD_A_ID, exit code 0

#### PR-IT-07: tree command

```bash
python3 scripts/page_router.py tree "$TEST_ROOT_ID"
```

**Pass criteria:** Exit code 0, shows tree structure with `├─` or `└─` prefixes

#### PR-IT-08: Missing config → graceful error

```bash
# Temporarily move config
mv ~/.km/config.yaml ~/.km/config.yaml.bak
python3 scripts/page_router.py get-ancestors 12345; echo "Exit: $?"
mv ~/.km/config.yaml.bak ~/.km/config.yaml
```

**Pass criteria:** Exit code 1, stderr contains "Config not found"

### 3.2 table_editor.py CLI

#### TE-IT-01: Verify help output

```bash
python3 scripts/table_editor.py --help
```

**Pass criteria:** Exit code 0, shows subcommands: `get-page`, `add-row`, `add-column`, `update-cell`, `find-table`

#### TE-IT-02: get-page returns valid JSON

```bash
python3 scripts/table_editor.py get-page "$TABLE_PAGE_ID" | python3 -m json.tool
```

**Pass criteria:** Exit code 0, valid JSON with `version`, `title`, `type`, `xhtml` fields

#### TE-IT-03: add-row full workflow

```bash
RESULT=$(python3 scripts/table_editor.py add-row "$TABLE_PAGE_ID" \
  --cells "赵六,40,架构师")
echo "$RESULT" | python3 -m json.tool
# Verify the new data is present
python3 scripts/table_editor.py get-page "$TABLE_PAGE_ID" | python3 -c "
import json, sys
d = json.load(sys.stdin)
assert '赵六' in d['xhtml'], 'New row data not found'
assert '架构师' in d['xhtml'], 'New row data not found'
print('PASS: row data verified in page')
"
```

**Pass criteria:** Version incremented; new cell values visible in page XHTML

#### TE-IT-04: add-column full workflow

```bash
RESULT=$(python3 scripts/table_editor.py add-column "$TABLE_PAGE_ID" \
  --header "工龄" --default "5年")
echo "$RESULT" | python3 -m json.tool
# Verify column was added
python3 scripts/table_editor.py get-page "$TABLE_PAGE_ID" | python3 -c "
import json, sys
d = json.load(sys.stdin)
assert '<th>工龄</th>' in d['xhtml'], 'Column header not found'
import re
locs = re.findall(r'<td>5年</td>', d['xhtml'])
print(f'PASS: found {len(locs)} cells with default value')
"
```

**Pass criteria:** Version incremented; `<th>工龄</th>` and `<td>5年</td>` present in all data rows

#### TE-IT-05: update-cell full workflow

```bash
# Update cell at row 2, col 0 (0-indexed)
RESULT=$(python3 scripts/table_editor.py update-cell "$TABLE_PAGE_ID" \
  --row 2 --col 0 --value "赵六(修改)")
echo "$RESULT" | python3 -m json.tool
# Verify
python3 scripts/table_editor.py get-page "$TABLE_PAGE_ID" | python3 -c "
import json, sys
d = json.load(sys.stdin)
assert '赵六(修改)' in d['xhtml'], 'Updated cell value not found'
print('PASS: cell update verified')
"
```

**Pass criteria:** Version incremented; new cell value present; other cells unchanged

#### TE-IT-06: find-table by header

```bash
python3 scripts/table_editor.py find-table "$TABLE_PAGE_ID" --header "姓名"
```

**Pass criteria:** Exit code 0, outputs `0`

```bash
python3 scripts/table_editor.py find-table "$TABLE_PAGE_ID" --header "不存在列"
```

**Pass criteria:** Exit code 4, stderr contains "not found"

#### TE-IT-07: add-row with multiple tables on same page

First, create a page with two tables:

```bash
# Create a multi-table page
MT_PAGE=$(python3 scripts/page_router.py create-under "$TEST_ROOT_ID" \
  --title "Multi_Table" \
  --body '<p>表格1：</p><table><tr><th>A</th></tr><tr><td>1</td></tr></table><p>表格2：</p><table><tr><th>X</th></tr><tr><td>9</td></tr></table>')
MT_ID=$(echo "$MT_PAGE" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")

# Add row to table 1 (index 0)
python3 scripts/table_editor.py add-row "$MT_ID" --cells "2" --table-index 0
# Add row to table 2 (index 1)
python3 scripts/table_editor.py add-row "$MT_ID" --cells "8" --table-index 1

# Verify each table got its row
python3 scripts/table_editor.py get-page "$MT_ID" | python3 -c "
import json, sys, re
d = json.load(sys.stdin)
tables = re.findall(r'<table[^>]*>(.*?)</table>', d['xhtml'], re.DOTALL)
assert '>2<' in tables[0], 'Table 0 not updated'
assert '>8<' in tables[1], 'Table 1 not updated'
print(f'PASS: both tables updated independently')
"
```

**Pass criteria:** Each table only gets its own new row; no cross-contamination

#### TE-IT-08: version conflict detection (manual)

```bash
# Get current version
CUR=$(python3 scripts/table_editor.py get-page "$TABLE_PAGE_ID" | python3 -c "import json,sys; print(json.load(sys.stdin)['version'])")
# Attempt update with wrong version via direct curl
python3 << 'PYEOF'
import yaml, json, subprocess, os
with open(os.path.expanduser('~/.km/config.yaml')) as f: c = yaml.safe_load(f)
payload = {
    'id': 'TABLE_PAGE_ID',
    'type': 'page',
    'title': 'Table_Test',
    'version': {'number': 999, 'minorEdit': True},
    'body': {'storage': {'value': '<p>conflict test</p>', 'representation': 'storage'}}
}
result = subprocess.run([
    'curl', '-s', '-w', '\n%{http_code}', '-X', 'PUT',
    '-H', f'Authorization: Bearer {c["token"]}',
    '-H', 'Content-Type: application/json',
    '-d', json.dumps(payload, ensure_ascii=False),
    f'{c["base_url"]}/rest/api/content/TABLE_PAGE_ID'
], capture_output=True, text=True)
print(f'HTTP: {result.stdout.strip().split(chr(10))[-1]}')
PYEOF
```

**Pass criteria:** HTTP 409 returned

---

## 4. Manual Test Checklist

Use this checklist for human verification after code changes. Mark each item ✓ or ✗.

### 4.1 Page Router — Manual Verification

- [ ] **PR-M-01** Navigate to the Confluence space in browser, confirm `TEST_SUITE_AUTO_DELETE` exists in page tree
- [ ] **PR-M-02** Verify `Child_A` is listed as a child of `TEST_SUITE_AUTO_DELETE`
- [ ] **PR-M-03** Open `Grandchild_A1` in browser, confirm breadcrumb shows: `space home → TEST_SUITE_AUTO_DELETE → Child_A → Grandchild_A1`
- [ ] **PR-M-04** Create a page via `create-under` that inserts at a deep position, verify in browser
- [ ] **PR-M-05** Run `cql-search` with a known page title, cross-check result count matches browser search
- [ ] **PR-M-06** Run `tree` command, mentally verify tree structure matches browser view
- [ ] **PR-M-07** Delete test pages via browser, confirm `get_ancestors` returns nothing afterward

### 4.2 Table Editor — Manual Verification

- [ ] **TE-M-01** Open `Table_Test` page in browser, note page version number
- [ ] **TE-M-02** Run `add-row`, refresh browser — verify new row appears at end of table
- [ ] **TE-M-03** Check version incremented by exactly 1 (not more, not less)
- [ ] **TE-M-04** Check no notification email was sent (because `minorEdit: True` by default)
- [ ] **TE-M-05** Run `add-column` with `--header "状态"`, refresh — verify new column appears with header
- [ ] **TE-M-06** Run `update-cell` on a specific position, refresh — verify only that cell changed
- [ ] **TE-M-07** Run `add-row` with `--no-minor`, check that notification IS sent (if testing email notifications)
- [ ] **TE-M-08** Delete all test rows from browser UI, verify `get-page` shows table structure is intact
- [ ] **TE-M-09** Open version history in browser, confirm AI edits are marked as "minor edit"

### 4.3 Edge Cases — Manual Verification

- [ ] **EC-01** Create a completely empty page (no content), attempt `find-table` → should return -1
- [ ] **EC-02** Page with a table containing only `<thead>`, no `<tbody>`, run `add-row` → should still work
- [ ] **EC-03** Page with merged cells (`rowspan`/`colspan`), run `add-column` → verify cells are appended correctly
- [ ] **EC-04** Page with nested tables (table inside `<td>`), run `find-table` → verify only outer tables are counted
- [ ] **EC-05** Chinese characters in cell values, run `update-cell` with emoji/特殊字符 → verify stored correctly
- [ ] **EC-06** Concurrent edit: modify same page from browser while script is running → check for 409 handling
- [ ] **EC-07** Very long cell value (>1000 chars), run `update-cell` → verify full value is stored
- [ ] **EC-08** Empty cell values (`--cells ",,"`)，run `add-row` → verify empty `<td></td>` is generated

### 4.4 Security Verification

- [ ] **SEC-01** Confirm `~/.km/config.yaml` is NOT in git tracking (`git status -- ~/.km/config.yaml`)
- [ ] **SEC-02** Grep scripts for hardcoded tokens: `rg 'token\s*=' scripts/` → no real tokens
- [ ] **SEC-03** Verify curl uses HTTPS: `rg base_url scripts/` → all URLs should be `https://`

---

## 5. Expected Outputs and Validation Standards

### 5.1 Standard JSON Output Schema

All CLI commands should output valid JSON that passes `python3 -m json.tool`:

```json
// cql-search → array of objects
[{"id": "...", "title": "...", "type": "page", "space": "..."}]

// get-ancestors → array of objects
[{"id": "...", "title": "..."}, {"id": "...", "title": "..."}]

// get-children → array of objects (same format as cql-search)

// create-under → single object
{"id": "...", "title": "...", "version": 1, "url": "https://..."}

// add-row / add-column / update-cell → single object
{"id": "...", "title": "...", "version": N, "url": "https://..."}

// resolve-path → plain text ID (single line)
"12345678"

// get-page → single object
{"version": N, "title": "...", "type": "page", "xhtml": "..."}

// find-table → plain integer
0
```

### 5.2 Exit Code Standards

| Exit Code | Meaning | When Expected |
|-----------|---------|---------------|
| 0 | Success | Normal operation |
| 1 | Config/validation error | Missing config, invalid args |
| 3 | Network/curl error | Server unreachable, timeout |
| 4 | Resource not found | `find-table` with no match, page not found |

### 5.3 Performance Baselines

| Operation | Max Acceptable Time |
|-----------|-------------------|
| `get-page` | < 2 seconds |
| `add-row` (full workflow) | < 5 seconds |
| `add-column` (full workflow) | < 5 seconds |
| `cql-search` | < 3 seconds |
| `get-ancestors` | < 2 seconds |
| `resolve-path` (3-level chain) | < 8 seconds |

### 5.4 Validation Script

Run this comprehensive validation script after all test fixtures are in place:

```bash
#!/usr/bin/env bash
# validate.sh — runs integration tests and reports results
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PASS=0
FAIL=0

assert_eq() {
    local desc="$1" expected="$2" actual="$3"
    if [[ "$expected" == "$actual" ]]; then
        echo "✓ $desc"
        ((PASS++))
    else
        echo "✗ $desc — expected: '$expected', got: '$actual'"
        ((FAIL++))
    fi
}

assert_contains() {
    local desc="$1" haystack="$2" needle="$3"
    if echo "$haystack" | grep -q "$needle"; then
        echo "✓ $desc"
        ((PASS++))
    else
        echo "✗ $desc — needle '$needle' not found"
        ((FAIL++))
    fi
}

echo "=== page_router.py ==="

# cql-search
OUT=$(python3 "$SCRIPT_DIR/page_router.py" cql-search "type=page" --limit 1)
assert_eq "cql-search valid JSON" 0 "$(echo "$OUT" | python3 -m json.tool >/dev/null && echo 0 || echo 1)"

# get-ancestors
OUT=$(python3 "$SCRIPT_DIR/page_router.py" get-ancestors "$TEST_ROOT_ID")
assert_eq "get-ancestors valid JSON" 0 "$(echo "$OUT" | python3 -m json.tool >/dev/null && echo 0 || echo 1)"

# get-children
OUT=$(python3 "$SCRIPT_DIR/page_router.py" get-children "$TEST_ROOT_ID")
assert_contains "get-children has results" "$OUT" '"id"'

# tree
OUT=$(python3 "$SCRIPT_DIR/page_router.py" tree "$TEST_ROOT_ID" 2>&1)
assert_eq "tree exit code 0" 0 "$?"

echo ""
echo "=== table_editor.py ==="

# get-page
OUT=$(python3 "$SCRIPT_DIR/table_editor.py" get-page "$TABLE_PAGE_ID")
assert_contains "get-page has xhtml" "$OUT" '"xhtml"'

# add-row
OUT=$(python3 "$SCRIPT_DIR/table_editor.py" add-row "$TABLE_PAGE_ID" --cells "Test,999,QA" 2>&1)
assert_contains "add-row returns version" "$OUT" '"version"'

# find-table
OUT=$(python3 "$SCRIPT_DIR/table_editor.py" find-table "$TABLE_PAGE_ID" --header "姓名" 2>&1)
assert_eq "find-table '姓名'" "0" "$OUT"

# Negative: find-table nonexistent
set +e
OUT=$(python3 "$SCRIPT_DIR/table_editor.py" find-table "$TABLE_PAGE_ID" --header "NoSuch" 2>&1)
EXIT=$?
set -e
assert_eq "find-table nonexistent exit code" 4 "$EXIT"

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="
[[ $FAIL -eq 0 ]] && echo "ALL TESTS PASS" || echo "SOME TESTS FAILED"
```

Run with:
```bash
source <(python3 -c "
import yaml, os
with open(os.path.expanduser('~/.km/config.yaml')) as f: c = yaml.safe_load(f)
print(f'export SPACE={c[\"default_space_key\"]}')
")
export TEST_ROOT_ID="<your-test-root-id>"
export TABLE_PAGE_ID="<your-table-page-id>"
bash scripts/test-plan/validate.sh
```

---

## 6. Test Data Cleanup

After all tests complete:

```bash
python3 << 'PYEOF'
import yaml, json, subprocess, os

config_path = os.path.expanduser('~/.km/config.yaml')
with open(config_path) as f:
    c = yaml.safe_load(f)

# Find all pages under TEST_ROOT_ID
import urllib.parse
cql = urllib.parse.quote(f'ancestor=<TEST_ROOT_ID>')
result = subprocess.run([
    'curl', '-s',
    '-H', f'Authorization: Bearer {c["token"]}',
    f'{c["base_url"]}/rest/api/content/search?cql={cql}&limit=100'
], capture_output=True, text=True)
pages = json.loads(result.stdout).get('results', [])

# Delete all child pages first
for page in pages:
    subprocess.run([
        'curl', '-s', '-X', 'DELETE',
        '-H', f'Authorization: Bearer {c["token"]}',
        f'{c["base_url"]}/rest/api/content/{page["id"]}'
    ], capture_output=True)

# Delete root page
subprocess.run([
    'curl', '-s', '-X', 'DELETE',
    '-H', f'Authorization: Bearer {c["token"]}',
    f'{c["base_url"]}/rest/api/content/<TEST_ROOT_ID>'
], capture_output=True)

print('Cleanup complete')
PYEOF
```