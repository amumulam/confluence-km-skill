# Confluence KM Scripts Reference

## Overview

The `confluence-km` skill includes two reusable Python scripts that encapsulate common workflows:

- **`page_router.py`** — Precise page routing and navigation
- **`table_editor.py`** — Table incremental editing

Both scripts are:
- Zero-install (stdlib + curl only)
- Importable as Python modules
- Executable as CLI tools
- Config-driven (`~/.km/config.yaml`)

---

## page_router.py

**Location:** `scripts/page_router.py` (10K, 331 lines)

### Functions

| Function | Description |
|----------|-------------|
| `cql_search(cql, limit=25)` | Execute CQL query, return list of page dicts |
| `get_ancestors(page_id)` | Get ancestor chain (breadcrumbs) |
| `get_children(parent_id, depth=1)` | Get child pages with optional depth |
| `create_under(parent_id, title, body)` | Create page under specific parent |
| `resolve_parent(space_key, titles)` | Resolve title chain to parent ID |

### CLI Commands

```bash
# CQL search
python3 scripts/page_router.py cql-search 'parent=12345 AND space="TEAM"'

# Get ancestors
python3 scripts/page_router.py get-ancestors 12345

# Get children (with depth)
python3 scripts/page_router.py get-children 12345 --depth 2

# Create under parent
python3 scripts/page_router.py create-under 12345 --title "New Page" --body '<p>Content</p>'

# Resolve path to ID
python3 scripts/page_router.py resolve-path "Team Space" "Parent" "Child"

# Print tree
python3 scripts/page_router.py tree 12345
```

### Use Cases

1. **Precise page placement**: Use `create_under()` with `ancestors` field to place pages at specific locations in the page tree
2. **Page tree navigation**: Use `get_children()` with `depth` parameter to explore hierarchy
3. **Finding pages by path**: Use `resolve_parent()` to convert a title chain to a parent ID
4. **Advanced queries**: Use `cql-search` with CQL expressions for complex filtering

---

## table_editor.py

**Location:** `scripts/table_editor.py` (14K, 465 lines)

### Functions

| Function | Description |
|----------|-------------|
| `get_page(page_id)` | Get page metadata + XHTML content |
| `find_table_by_header(xhtml, header_text)` | Find table index by header text |
| `add_row_to_xhtml(xhtml, cells)` | Add row to table (returns modified XHTML) |
| `add_column_to_xhtml(xhtml, header, default)` | Add column to all rows |
| `update_cell_in_xhtml(xhtml, row, col, value)` | Update specific cell |
| `update_page(page_id, xhtml, version, title, type)` | PUT update with version increment |

### CLI Commands

```bash
# Get page content
python3 scripts/table_editor.py get-page 12345

# Add row
python3 scripts/table_editor.py add-row 12345 --cells "Data1,Data2,Data3"

# Add column
python3 scripts/table_editor.py add-column 12345 --header "Status" --default "Pending"

# Update cell
python3 scripts/table_editor.py update-cell 12345 --row 2 --col 1 --value "Updated"

# Find table by header
python3 scripts/table_editor.py find-table 12345 --header "Name"
```

### Use Cases

1. **Incremental table updates**: Add rows/columns without manual XHTML editing
2. **Multi-table pages**: Use `find-table` to locate specific table by header
3. **Version management**: Automatic version increment with `minorEdit: True` by default
4. **Batch updates**: Import as module and loop over multiple cells/rows

---

## Testing

**Test Plan:** `scripts/test-plan.md` (25K, 764 lines)

Comprehensive test coverage including:
- 30+ unit test cases (function level)
- 15+ integration test cases (CLI commands)
- 28 manual verification checklist items
- Edge cases and security checks
- Performance baselines and exit code standards

### Quick Test

```bash
# Config check
python3 -c "import yaml,os; c=yaml.safe_load(open(os.path.expanduser('~/.km/config.yaml'))); assert c.get('token')"

# Test page_router
python3 scripts/page_router.py cql-search "type=page" --limit 1

# Test table_editor
python3 scripts/table_editor.py get-page <PAGE_ID>
```

### Cleanup

After testing, delete test pages:

```bash
# Delete test root (cascades to children)
curl -X DELETE -H "Authorization: Bearer <TOKEN>" \
  "https://km.vivo.xyz/rest/api/content/<TEST_ROOT_ID>"
```

---

## Architecture Notes

### Why Scripts + SKILL.md Templates?

| Approach | When to Use |
|----------|-------------|
| **SKILL.md templates** | One-off operations, learning, customization |
| **Scripts** | Repeated workflows, CLI convenience, importable modules |

### Zero-Dependency Design

Both scripts use only:
- Python 3 stdlib (`json`, `os`, `subprocess`, `yaml`, `xml.etree.ElementTree`)
- System `curl` binary
- Config from `~/.km/config.yaml`

No `pip install` required.

### Error Handling

| Exit Code | Meaning |
|-----------|---------|
| 0 | Success |
| 1 | Config/validation error |
| 3 | Network/curl error |
| 4 | Resource not found |

---

## Related References

- `references/cql-query.md` — CQL syntax and examples
- `references/table-manipulation.md` — Table editing patterns and pitfalls
- `references/xhtml-guide.md` — XHTML format requirements
