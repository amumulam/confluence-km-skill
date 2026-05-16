#!/usr/bin/env python3
"""
table_editor.py — Confluence KM table incremental editing.
Zero-install: stdlib + curl. Importable module + CLI.

Operations (each is a full read-modify-write workflow):
  add_row()     — append a row to a table
  add_column()  — add a new column to all rows
  update_cell() — modify a single cell value
  find_table_by_header() — locate table index by header text

XHTML-aware functions (for manual workflows):
  get_page()              → {version, title, type, xhtml}
  add_row_to_xhtml()      → modified xhtml string
  add_column_to_xhtml()   → modified xhtml string
  update_cell_in_xhtml()  → modified xhtml string
  update_page()           → PUT updated page

CLI Examples:
  python3 table_editor.py get-page 12345
  python3 table_editor.py add-row 12345 --cells "数据1,数据2,数据3"
  python3 table_editor.py add-column 12345 --header "备注" --default ""
  python3 table_editor.py update-cell 12345 --row 2 --col 1 --value "新值"
  python3 table_editor.py find-table 12345 --header "姓名"
"""

import json
import os
import re
import subprocess
import sys

import yaml

CONFIG_PATH = os.path.expanduser("~/.km/config.yaml")


def _load_config():
    if not os.path.exists(CONFIG_PATH):
        sys.stderr.write(f"Config not found: {CONFIG_PATH}\n")
        sys.exit(1)
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


def _api_get(path, config=None):
    if config is None:
        config = _load_config()
    result = subprocess.run(
        [
            "curl",
            "-s",
            "-H",
            f"Authorization: Bearer {config['token']}",
            f"{config['base_url']}/rest/api{path}",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        sys.stderr.write(f"curl error: {result.stderr}\n")
        sys.exit(3)
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        sys.stderr.write(f"Invalid JSON response: {result.stdout[:200]}\n")
        sys.exit(3)


def _api_put(path, payload, config=None):
    if config is None:
        config = _load_config()
    result = subprocess.run(
        [
            "curl",
            "-s",
            "-X",
            "PUT",
            "-H",
            f"Authorization: Bearer {config['token']}",
            "-H",
            "Content-Type: application/json",
            "-d",
            json.dumps(payload, ensure_ascii=False),
            f"{config['base_url']}/rest/api{path}",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        sys.stderr.write(f"curl error: {result.stderr}\n")
        sys.exit(3)
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        sys.stderr.write(f"Invalid JSON response: {result.stdout[:200]}\n")
        sys.exit(3)


def _find_tables(xhtml):
    """Return list of re.Match objects for all <table>...</table> blocks."""
    return list(re.finditer(r"<table[^>]*>(.*?)</table>", xhtml, re.DOTALL))


def _find_rows(table_html):
    """Return list of re.Match objects for all <tr>...</tr> blocks."""
    return list(re.finditer(r"<tr[^>]*>(.*?)</tr>", table_html, re.DOTALL))


def get_page(page_id, config=None):
    """Fetch page body, version, title, and type.

    Returns:
        dict with keys: version, title, type, xhtml
    """
    data = _api_get(f"/content/{page_id}?expand=body.storage,version", config)
    return {
        "version": data["version"]["number"],
        "title": data["title"],
        "type": data["type"],
        "xhtml": data["body"]["storage"]["value"],
    }


def update_page(page_id, xhtml, version, title, content_type, minor=True, config=None):
    """PUT updated page content.

    Args:
        page_id: Content ID
        xhtml: New XHTML body
        version: Current version number (will be incremented)
        title: Page title
        content_type: 'page' or 'blogpost'
        minor: Minor edit flag (True = suppress notifications)
        config: Optional config dict

    Returns:
        Updated page dict {id, title, version, url}
    """
    payload = {
        "id": str(page_id),
        "type": content_type,
        "title": title,
        "version": {"number": version + 1, "minorEdit": minor},
        "body": {"storage": {"value": xhtml, "representation": "storage"}},
    }
    data = _api_put(f"/content/{page_id}", payload, config)
    return {
        "id": data.get("id"),
        "title": data.get("title"),
        "version": data.get("version", {}).get("number"),
        "url": (
            data.get("_links", {}).get("base", "")
            + data.get("_links", {}).get("webui", "")
        ),
    }


def add_row_to_xhtml(xhtml, cells, table_index=0):
    """Add a row to the end of a table in XHTML.

    Args:
        xhtml: Full page XHTML body
        cells: List of cell text values, e.g. ['张三', '28', '工程师']
        table_index: Which table on the page (0 = first)

    Returns:
        Modified XHTML string

    Raises:
        ValueError: If table_index is out of range
    """
    tables = _find_tables(xhtml)
    if table_index >= len(tables):
        raise ValueError(
            f"Table index {table_index} not found. Page has {len(tables)} table(s)."
        )

    table_match = tables[table_index]
    table_html = table_match.group(0)

    cells_html = "".join(f"<td>{c}</td>" for c in cells)
    new_row = f"<tr>{cells_html}</tr>"

    if "</tbody>" in table_html:
        new_table = table_html.replace("</tbody>", new_row + "</tbody>", 1)
    else:
        new_table = table_html.replace("</table>", new_row + "</table>", 1)

    return xhtml[: table_match.start()] + new_table + xhtml[table_match.end() :]


def add_column_to_xhtml(xhtml, header, default_value="", table_index=0):
    """Add a column to all rows in a table.

    First row gets <th>{header}</th>, all other rows get <td>{default_value}</td>.

    Args:
        xhtml: Full page XHTML body
        header: Header text for the new column
        default_value: Default cell value for data rows
        table_index: Which table on the page (0 = first)

    Returns:
        Modified XHTML string

    Raises:
        ValueError: If table_index is out of range or table has no rows
    """
    tables = _find_tables(xhtml)
    if table_index >= len(tables):
        raise ValueError(
            f"Table index {table_index} not found. Page has {len(tables)} table(s)."
        )

    table_match = tables[table_index]
    table_html = table_match.group(0)

    rows = _find_rows(table_html)
    if not rows:
        raise ValueError("Table has no rows")

    new_table = table_html
    for i in range(len(rows) - 1, -1, -1):
        row = rows[i]
        is_first = i == 0
        cell = f"<th>{header}</th>" if is_first else f"<td>{default_value}</td>"
        new_row = row.group(0)[: -len("</tr>")] + cell + "</tr>"
        new_table = new_table[: row.start()] + new_row + new_table[row.end() :]

    return xhtml[: table_match.start()] + new_table + xhtml[table_match.end() :]


def update_cell_in_xhtml(xhtml, row_idx, col_idx, new_value, table_index=0):
    """Update a specific cell's text content.

    Row and column indices are 0-based (including header row).

    Args:
        xhtml: Full page XHTML body
        row_idx: Row index (0 = first row)
        col_idx: Column index (0 = first column)
        new_value: New cell text content
        table_index: Which table on the page (0 = first)

    Returns:
        Modified XHTML string

    Raises:
        ValueError: If table_index, row_idx, or col_idx is out of range
    """
    tables = _find_tables(xhtml)
    if table_index >= len(tables):
        raise ValueError(
            f"Table index {table_index} not found. Page has {len(tables)} table(s)."
        )

    table_match = tables[table_index]
    table_html = table_match.group(0)

    rows = _find_rows(table_html)
    if row_idx >= len(rows):
        raise ValueError(f"Row {row_idx} not found. Table has {len(rows)} row(s).")

    row_match = rows[row_idx]
    row_html = row_match.group(0)

    cells = list(re.finditer(r"<(td|th)([^>]*?)>(.*?)</\1>", row_html, re.DOTALL))
    if col_idx >= len(cells):
        raise ValueError(
            f"Column {col_idx} not found in row {row_idx}. "
            f"Row has {len(cells)} cell(s)."
        )

    cell_match = cells[col_idx]
    tag = cell_match.group(1)
    attrs = cell_match.group(2)
    new_cell = f"<{tag}{attrs}>{new_value}</{tag}>"

    new_row = row_html[: cell_match.start()] + new_cell + row_html[cell_match.end() :]
    new_table = (
        table_html[: row_match.start()] + new_row + table_html[row_match.end() :]
    )
    return xhtml[: table_match.start()] + new_table + xhtml[table_match.end() :]


def find_table_by_header(xhtml, header_text):
    """Find table index by searching for matching header text.

    Args:
        xhtml: Full page XHTML body
        header_text: Text to search for inside <th> elements

    Returns:
        Table index (0-based), or -1 if not found
    """
    tables = _find_tables(xhtml)
    for i, table in enumerate(tables):
        th_pattern = f"<th[^>]*>.*?{re.escape(header_text)}.*?</th>"
        if re.search(th_pattern, table.group(0), re.DOTALL):
            return i
    return -1


def add_row(page_id, cells, table_index=0, minor=True, config=None):
    """Full workflow: get page, add row, update.

    Args:
        page_id: Content ID
        cells: List of cell text values
        table_index: Which table (0 = first)
        minor: Minor edit flag
        config: Optional config dict

    Returns:
        Updated page dict {id, title, version, url}
    """
    page = get_page(page_id, config)
    new_xhtml = add_row_to_xhtml(page["xhtml"], cells, table_index)
    return update_page(
        page_id, new_xhtml, page["version"], page["title"], page["type"], minor, config
    )


def add_column(
    page_id, header, default_value="", table_index=0, minor=True, config=None
):
    """Full workflow: get page, add column, update.

    Args:
        page_id: Content ID
        header: New column header text
        default_value: Default cell value for data rows
        table_index: Which table (0 = first)
        minor: Minor edit flag
        config: Optional config dict

    Returns:
        Updated page dict {id, title, version, url}
    """
    page = get_page(page_id, config)
    new_xhtml = add_column_to_xhtml(page["xhtml"], header, default_value, table_index)
    return update_page(
        page_id, new_xhtml, page["version"], page["title"], page["type"], minor, config
    )


def update_cell(
    page_id, row_idx, col_idx, new_value, table_index=0, minor=True, config=None
):
    """Full workflow: get page, update cell, update.

    Args:
        page_id: Content ID
        row_idx: Row index (0-based, including header)
        col_idx: Column index (0-based)
        new_value: New cell text
        table_index: Which table (0 = first)
        minor: Minor edit flag
        config: Optional config dict

    Returns:
        Updated page dict {id, title, version, url}
    """
    page = get_page(page_id, config)
    new_xhtml = update_cell_in_xhtml(
        page["xhtml"], row_idx, col_idx, new_value, table_index
    )
    return update_page(
        page_id, new_xhtml, page["version"], page["title"], page["type"], minor, config
    )


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="Confluence KM table incremental editing"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_get = sub.add_parser("get-page", help="Get page XHTML and metadata")
    p_get.add_argument("page_id", help="Page ID")

    p_ar = sub.add_parser("add-row", help="Add row to table (full workflow)")
    p_ar.add_argument("page_id", help="Page ID")
    p_ar.add_argument(
        "--cells", required=True, help="Comma-separated cell values, e.g. 'a,b,c'"
    )
    p_ar.add_argument("--table-index", type=int, default=0)
    p_ar.add_argument("--no-minor", action="store_true")

    p_ac = sub.add_parser("add-column", help="Add column to table (full workflow)")
    p_ac.add_argument("page_id", help="Page ID")
    p_ac.add_argument("--header", required=True, help="New column header")
    p_ac.add_argument("--default", default="", help="Default value for data rows")
    p_ac.add_argument("--table-index", type=int, default=0)
    p_ac.add_argument("--no-minor", action="store_true")

    p_uc = sub.add_parser("update-cell", help="Update a cell (full workflow)")
    p_uc.add_argument("page_id", help="Page ID")
    p_uc.add_argument("--row", type=int, required=True, help="Row index (0-based)")
    p_uc.add_argument("--col", type=int, required=True, help="Column index (0-based)")
    p_uc.add_argument("--value", required=True, help="New cell value")
    p_uc.add_argument("--table-index", type=int, default=0)
    p_uc.add_argument("--no-minor", action="store_true")

    p_ft = sub.add_parser("find-table", help="Find table index by header text")
    p_ft.add_argument("page_id", help="Page ID")
    p_ft.add_argument("--header", required=True, help="Header text to search for")

    return parser.parse_args()


def main():
    args = _parse_args()
    config = _load_config()

    if args.command == "get-page":
        page = get_page(args.page_id, config)
        print(json.dumps(page, ensure_ascii=False, indent=2))

    elif args.command == "add-row":
        cells = [c.strip() for c in args.cells.split(",")]
        result = add_row(
            args.page_id, cells, args.table_index, not args.no_minor, config
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif args.command == "add-column":
        result = add_column(
            args.page_id,
            args.header,
            args.default,
            args.table_index,
            not args.no_minor,
            config,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif args.command == "update-cell":
        result = update_cell(
            args.page_id,
            args.row,
            args.col,
            args.value,
            args.table_index,
            not args.no_minor,
            config,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif args.command == "find-table":
        page = get_page(args.page_id, config)
        idx = find_table_by_header(page["xhtml"], args.header)
        if idx == -1:
            print(f'Table with header "{args.header}" not found', file=sys.stderr)
            sys.exit(4)
        print(idx)


if __name__ == "__main__":
    main()
