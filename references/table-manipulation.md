# Table Manipulation Patterns for Confluence KM

This reference documents practical patterns for working with tables in Confluence pages via the REST API.

## Quick Start: Use `table_editor.py`

The `scripts/table_editor.py` script provides ready-to-use CLI and importable functions:

```bash
# CLI: add a row to table 0
python3 scripts/table_editor.py add-row 12345 --cells "张三,28,工程师"

# CLI: add a column
python3 scripts/table_editor.py add-column 12345 --header "备注" --default ""

# CLI: update a cell (row 2, col 1)
python3 scripts/table_editor.py update-cell 12345 --row 2 --col 1 --value "new"

# CLI: find which table has header "姓名"
python3 scripts/table_editor.py find-table 12345 --header "姓名"
```

Programmatic usage:
```python3
from table_editor import add_row, add_column, update_cell, find_table_by_header
from table_editor import get_page, add_row_to_xhtml, update_page

# One-shot full workflow
result = add_row('12345', ['张三', '28', '工程师'])
print(f"Updated to version {result['version']}")

# Manual read-modify-write
page = get_page('12345')
idx = find_table_by_header(page['xhtml'], '姓名')
new_xhtml = add_row_to_xhtml(page['xhtml'], ['李四', '25'], table_index=idx)
update_page('12345', new_xhtml, page['version'], page['title'], page['type'])
```

## Key Limitation

**Confluence has NO incremental table API.** All table edits require:
1. GET current page with full XHTML body
2. Parse and modify the table structure
3. PUT entire updated body with incremented version

## XHTML Table Structure

```html
<table>
  <thead>
    <tr>
      <th>列 1</th>
      <th>列 2</th>
      <th>列 3</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>数据 1</td>
      <td>数据 2</td>
      <td>数据 3</td>
    </tr>
    <tr>
      <td>数据 4</td>
      <td>数据 5</td>
      <td>数据 6</td>
    </tr>
  </tbody>
</table>
```

## Pattern 1: Add Row to Table

**Use case:** Append new data row to existing table

```python
import re

def add_table_row(xhtml: str, row_cells: list[str]) -> str:
    """Add a row to the end of the first table in XHTML."""
    cells_html = ''.join(f'<td>{cell}</td>' for cell in row_cells)
    new_row = f'<tr>{cells_html}</tr>'
    
    # Simple approach: insert before </table>
    # Warning: This adds to the LAST table in the document
    return xhtml.replace('</table>', new_row + '</table>', 1)

# Example usage
new_row_data = ['王五', '28', '工程师']
updated_xhtml = add_table_row(current_xhtml, new_row_data)
```

**Safer approach with XML parser:**
```python
import xml.etree.ElementTree as ET

def add_table_row_safe(xhtml: str, row_cells: list[str], table_index: int = 0) -> str:
    """Add row to a specific table using XML parsing."""
    # Wrap in root element for parsing (XHTML fragment)
    root = ET.fromstring(f'<root>{xhtml}</root>')
    
    # Find all tables
    tables = root.findall('.//table')
    if table_index >= len(tables):
        raise ValueError(f'Table index {table_index} not found')
    
    table = tables[table_index]
    
    # Create new row
    new_row = ET.Element('tr')
    for cell_data in row_cells:
        td = ET.Element('td')
        td.text = cell_data
        new_row.append(td)
    
    # Find tbody or table directly
    tbody = table.find('tbody')
    if tbody is not None:
        tbody.append(new_row)
    else:
        table.append(new_row)
    
    # Convert back to string
    return ET.tostring(root, encoding='unicode').replace('<root>', '').replace('</root>', '')
```

## Pattern 2: Add Column to Table

**Use case:** Add a new column (e.g., "备注" column) to all rows

```python
def add_table_column(xhtml: str, header: str, default_value: str = '') -> str:
    """Add a column to all rows in the first table."""
    
    def add_to_row(row_match: re.Match) -> str:
        row_html = row_match.group(0)
        # Add new cell before closing tag
        cell_tag = f'<th>{header}</th>' if '<th>' in row_html else f'<td>{default_value}</td>'
        return row_html.replace('</tr>', cell_tag + '</tr>', 1)
    
    # Match all <tr>...</tr> blocks
    return re.sub(r'<tr[^>]*>.*?</tr>', add_to_row, xhtml, flags=re.DOTALL)
```

## Pattern 3: Update Specific Cell

**Use case:** Update value at row 2, column 3

```python
def update_cell(xhtml: str, row_idx: int, col_idx: int, new_value: str) -> str:
    """Update a specific cell (0-indexed)."""
    root = ET.fromstring(f'<root>{xhtml}</root>')
    
    tables = root.findall('.//table')
    table = tables[0]  # First table
    
    # Get all rows (skip thead if needed)
    rows = table.findall('.//tr')
    
    if row_idx >= len(rows):
        raise ValueError(f'Row {row_idx} not found')
    
    cells = rows[row_idx].findall('td') or rows[row_idx].findall('th')
    
    if col_idx >= len(cells):
        raise ValueError(f'Column {col_idx} not found in row {row_idx}')
    
    cells[col_idx].text = new_value
    
    return ET.tostring(root, encoding='unicode').replace('<root>', '').replace('</root>', '')
```

## Pattern 4: Find Table by Header

**Use case:** When page has multiple tables, find the one with specific header

```python
def find_table_by_header(xhtml: str, header_text: str) -> int:
    """Find table index by searching for a header text."""
    root = ET.fromstring(f'<root>{xhtml}</root>')
    tables = root.findall('.//table')
    
    for i, table in enumerate(tables):
        for th in table.findall('.//th'):
            if th.text and header_text in th.text:
                return i
    
    return -1  # Not found
```

## Complete Workflow Example

```python
import yaml, json, subprocess, os

def update_table_in_page(page_id: str, add_row_data: list[str]) -> dict:
    """Complete workflow: read page, add table row, update."""
    
    # Load config
    config_path = os.path.expanduser('~/.km/config.yaml')
    with open(config_path) as f:
        config = yaml.safe_load(f)
    
    base_url = config['base_url']
    token = config['token']
    
    # Step 1: GET current page
    result = subprocess.run([
        'curl', '-s',
        '-H', f'Authorization: Bearer {token}',
        f'{base_url}/rest/api/content/{page_id}?expand=body.storage,version'
    ], capture_output=True, text=True)
    
    current = json.loads(result.stdout)
    cur_ver = current['version']['number']
    xhtml = current['body']['storage']['value']
    
    # Step 2: Modify table
    cells_html = ''.join(f'<td>{cell}</td>' for cell in add_row_data)
    new_row = f'<tr>{cells_html}</tr>'
    updated_xhtml = xhtml.replace('</table>', new_row + '</table>', 1)
    
    # Step 3: PUT update
    payload = {
        'id': page_id,
        'type': current['type'],
        'title': current['title'],
        'version': {'number': cur_ver + 1, 'minorEdit': True},
        'body': {'storage': {'value': updated_xhtml, 'representation': 'storage'}}
    }
    
    result = subprocess.run([
        'curl', '-s', '-X', 'PUT',
        '-H', f'Authorization: Bearer {token}',
        '-H', 'Content-Type: application/json',
        '-d', json.dumps(payload, ensure_ascii=False),
        f'{base_url}/rest/api/content/{page_id}'
    ], capture_output=True, text=True)
    
    return json.loads(result.stdout)
```

## Pitfalls & Warnings

| Issue | Solution |
|-------|----------|
| Multiple tables on page | Use XML parser to target specific table by index or header |
| Nested tables | XML parsing required; regex will fail |
| Table in macro | Table may be inside `<ac:structured-macro>`; extract first |
| Concurrent edits | Version conflict (409) if someone else edited; implement retry |
| Special characters | Escape `&` → `&amp;`, `<` → `&lt;` in cell content |
| Large tables | Consider pagination or split into multiple tables |

## Alternative: Embedded Spreadsheets

For frequently-edited collaborative tables, consider:

1. **飞书多维表格 (Lark Base)** - Embed in KM page
2. **Google Sheets** - Embed via iframe
3. **Excel Online** - Embed via Office 365

**Benefits:**
- True incremental updates
- Real-time collaboration
- Built-in version history
- Better for data-heavy use cases

**Embed example:**
```html
<iframe src="https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/embed" 
        width="100%" height="600"></iframe>
```

## Testing Checklist

Before deploying table update scripts:

- [ ] Test on a personal space page first
- [ ] Verify version increment logic
- [ ] Test with `minorEdit: True` to avoid spam notifications
- [ ] Validate XHTML is well-formed (use XML parser)
- [ ] Handle edge cases: empty table, single row, merged cells
- [ ] Implement retry logic for 409 conflicts
