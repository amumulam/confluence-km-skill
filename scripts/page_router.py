#!/usr/bin/env python3
"""
page_router.py — Confluence KM precise page routing & navigation.
Zero-install: stdlib + curl. Importable module + CLI.

Functions:
  cql_search(cql, limit=25, config=None)       → list[dict]
  get_ancestors(page_id, config=None)           → list[dict]
  get_children(parent_id, depth=1, config=None) → list[dict]
  create_under(parent_id, title, body, space=None, minor=True, config=None) → dict
  resolve_parent(space_key, titles, config=None) → str (page_id)

CLI Examples:
  python3 page_router.py cql-search 'parent=12345 AND space="TEAM"'
  python3 page_router.py get-ancestors 12345
  python3 page_router.py get-children 12345 --depth 2
  python3 page_router.py create-under 12345 --title "新页面" --body '<p>内容</p>'
"""

import json
import os
import re
import subprocess
import sys
import urllib.parse
import argparse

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


def _api_post(path, payload, config=None):
    if config is None:
        config = _load_config()
    result = subprocess.run(
        [
            "curl",
            "-s",
            "-X",
            "POST",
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


def cql_search(cql, limit=25, config=None):
    """Execute CQL query and return results list.

    Args:
        cql: CQL expression, e.g. 'parent=12345 AND space="TEAM"'
        limit: Max results (1-100)
        config: Optional config dict (loads from ~/.km/config.yaml if None)

    Returns:
        list of page dicts with id, title, type, space
    """
    encoded = urllib.parse.quote(cql)
    data = _api_get(f"/content/search?cql={encoded}&limit={limit}", config)
    results = []
    for r in data.get("results", []):
        results.append(
            {
                "id": r["id"],
                "title": r["title"],
                "type": r["type"],
                "space": r.get("space", {}).get("key", ""),
            }
        )
    return results


def get_ancestors(page_id, config=None):
    """Get breadcrumb path from root to this page.

    Args:
        page_id: Content ID of the page
        config: Optional config dict

    Returns:
        list of ancestor dicts {id, title}, ordered from root → parent
    """
    data = _api_get(f"/content/{page_id}?expand=ancestors", config)
    ancestors = []
    for a in data.get("ancestors", []):
        ancestors.append({"id": a["id"], "title": a["title"]})
    return ancestors


def get_children(parent_id, depth=1, config=None):
    """Get child pages of a parent page.

    Args:
        parent_id: Parent page ID
        depth: Tree depth (1 = direct children, 2 = grandchildren, etc.)
        config: Optional config dict

    Returns:
        list of page dicts {id, title, type, space}
    """
    data = _api_get(f"/content/{parent_id}/child/page?depth={depth}&limit=100", config)
    children = []
    for r in data.get("results", []):
        children.append(
            {
                "id": r["id"],
                "title": r["title"],
                "type": r["type"],
                "space": r.get("space", {}).get("key", ""),
            }
        )
    return children


def create_under(parent_id, title, body, space=None, minor=True, config=None):
    """Create a page as a child of parent_id.

    Args:
        parent_id: Parent page ID
        title: New page title
        body: XHTML body content (must be valid XHTML)
        space: Space key (defaults to config['default_space_key'])
        minor: Whether this is a minor edit (suppresses notifications)
        config: Optional config dict

    Returns:
        Created page dict {id, title, version, url}
    """
    if config is None:
        config = _load_config()
    space_key = space or config["default_space_key"]

    payload = {
        "type": "page",
        "title": title,
        "space": {"key": space_key},
        "body": {"storage": {"value": body, "representation": "storage"}},
        "ancestors": [{"id": str(parent_id)}],
    }

    data = _api_post("/content", payload, config)
    return {
        "id": data.get("id"),
        "title": data.get("title"),
        "version": data.get("version", {}).get("number"),
        "url": (
            data.get("_links", {}).get("base", "")
            + data.get("_links", {}).get("webui", "")
        ),
    }


def resolve_parent(space_key, titles, config=None):
    """Resolve a title chain to a parent page ID.

    Walks the page hierarchy from the space root, finding each page
    by exact title match in sequence.

    Args:
        space_key: Space key (e.g. '~11184725' or 'TEAM_SPACE')
        titles: List of page titles forming the path, e.g.
                ['Projects', '2026', 'Q2 Roadmap']
        config: Optional config dict

    Returns:
        Page ID of the last page in the chain

    Raises:
        ValueError: If any page in the chain is not found
    """
    if config is None:
        config = _load_config()

    if not titles:
        raise ValueError("titles list cannot be empty")

    parent_id = None
    for title in titles:
        if parent_id is None:
            cql = f'title="{title}" AND space="{space_key}"'
        else:
            cql = f'parent={parent_id} AND space="{space_key}" AND title="{title}"'

        results = cql_search(cql, limit=1, config=config)
        if not results:
            raise ValueError(
                f'Page "{title}" not found'
                + (f" under parent {parent_id}" if parent_id else " at space root")
            )
        parent_id = results[0]["id"]

    return parent_id


def print_ancestor_tree(ancestors, current_title="(current)"):
    """Pretty-print an ancestor chain as a tree path."""
    for i, a in enumerate(ancestors):
        prefix = "  " * i + ("└─ " if i > 0 else "")
        print(f"{prefix}{a['title']} ({a['id']})")
    prefix = "  " * len(ancestors) + ("└─ " if ancestors else "")
    print(f"{prefix}{current_title}")


def _parse_args():
    parser = argparse.ArgumentParser(description="Confluence KM page routing tools")
    sub = parser.add_subparsers(dest="command", required=True)

    p_cql = sub.add_parser("cql-search", help="Execute CQL query")
    p_cql.add_argument("cql", help="CQL expression")
    p_cql.add_argument("--limit", type=int, default=25)

    p_anc = sub.add_parser("get-ancestors", help="Get page ancestors (breadcrumbs)")
    p_anc.add_argument("page_id", help="Page ID")

    p_ch = sub.add_parser("get-children", help="Get child pages")
    p_ch.add_argument("parent_id", help="Parent page ID")
    p_ch.add_argument("--depth", type=int, default=1)

    p_cr = sub.add_parser("create-under", help="Create page under parent")
    p_cr.add_argument("parent_id", help="Parent page ID")
    p_cr.add_argument("--title", required=True, help="New page title")
    p_cr.add_argument("--body", required=True, help="XHTML body content")
    p_cr.add_argument("--space", help="Space key (default from config)")
    p_cr.add_argument("--no-minor", action="store_true", help="Send notifications")

    p_rp = sub.add_parser("resolve-path", help="Resolve title chain to parent ID")
    p_rp.add_argument("--space", required=True, help="Space key")
    p_rp.add_argument(
        "--titles",
        required=True,
        nargs="+",
        help="Page titles from root to target, e.g. 'Home' 'Products'",
    )

    p_tree = sub.add_parser("tree", help="Print page tree (ancestors + children)")
    p_tree.add_argument("page_id", help="Page ID")

    return parser.parse_args()


def main():
    args = _parse_args()
    config = _load_config()

    if args.command == "cql-search":
        results = cql_search(args.cql, args.limit, config)
        print(json.dumps(results, ensure_ascii=False, indent=2))

    elif args.command == "get-ancestors":
        ancestors = get_ancestors(args.page_id, config)
        print(json.dumps(ancestors, ensure_ascii=False, indent=2))

    elif args.command == "get-children":
        children = get_children(args.parent_id, args.depth, config)
        print(json.dumps(children, ensure_ascii=False, indent=2))

    elif args.command == "create-under":
        result = create_under(
            args.parent_id,
            args.title,
            args.body,
            args.space,
            not args.no_minor,
            config,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif args.command == "resolve-path":
        parent_id = resolve_parent(args.space, args.titles, config)
        print(parent_id)

    elif args.command == "tree":
        data = _api_get(f"/content/{args.page_id}", config)
        current_title = data.get("title", "(unknown)")
        ancestors = get_ancestors(args.page_id, config)
        children = get_children(args.page_id, 1, config)
        print_ancestor_tree(ancestors, current_title)
        for ch in children:
            print(f"  ├─ {ch['title']} ({ch['id']})")


if __name__ == "__main__":
    main()
