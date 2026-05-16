# confluence-km

AI agent skill for publishing content to Confluence Data Center (KM) via REST API.

**Zero-install** — pure `curl` + `python3`, no CLI dependencies.

[![Version](https://img.shields.io/badge/version-1.2.0-blue)](CHANGELOG.md)
[![Tests](https://img.shields.io/badge/tests-53%2F53-brightgreen)](scripts/test-report.md)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

## Quick Start

```bash
# 1. Create config
mkdir -p ~/.km
cat > ~/.km/config.yaml << 'EOF'
base_url: https://km.vivo.xyz
token: YOUR_PERSONAL_ACCESS_TOKEN
default_space_key: ~your_user_id
default_type: page
EOF

# 2. Create a page
python3 scripts/page_router.py create-under "" \
  --title "My Page" --body '<p>Hello KM!</p>'
```

## Features

| Feature | How |
|---------|-----|
| **Create/Update/Delete** pages & blogposts | REST API templates in SKILL.md |
| **CQL search** | `scripts/page_router.py cql-search` |
| **Page tree navigation** | ancestors, children, tree view |
| **Create at specific position** | `--ancestors` or `scripts/page_router.py create-under` |
| **Table editing** | `scripts/table_editor.py` (add row, add column, update cell) |
| **Multi-table support** | `--table-index` to target specific table |

## Scripts

```bash
# Page routing
python3 scripts/page_router.py cql-search 'parent=12345 AND space="MYSPACE"'
python3 scripts/page_router.py get-ancestors 12345
python3 scripts/page_router.py get-children 12345 --depth 2
python3 scripts/page_router.py tree 12345

# Table editing
python3 scripts/table_editor.py get-page 12345
python3 scripts/table_editor.py add-row 12345 --cells "name,age,role"
python3 scripts/table_editor.py add-column 12345 --header "Status" --default ""
python3 scripts/table_editor.py update-cell 12345 --row 2 --col 0 --value "new"

# Both are also importable Python modules
from page_router import cql_search, create_under
from table_editor import add_row, find_table_by_header
```

## Documentation

- **[SKILL.md](SKILL.md)** — full skill manifest with all API templates and pitfalls
- **[CHANGELOG.md](CHANGELOG.md)** — version history
- **[references/cql-query.md](references/cql-query.md)** — CQL query reference
- **[references/table-manipulation.md](references/table-manipulation.md)** — table editing patterns
- **[scripts/test-plan.md](scripts/test-plan.md)** — test plan
- **[scripts/test-report.md](scripts/test-report.md)** — latest test results (53/53 ✓)

## Requirements

- Python 3.8+
- curl (system tool)
- PyYAML (system library, pre-installed on macOS)
- Confluence Data Center instance with a Personal Access Token

## Config

`~/.km/config.yaml`:

```yaml
base_url: https://km.vivo.xyz
token: YOUR_PERSONAL_ACCESS_TOKEN
default_space_key: ~your_user_id
default_type: page
```

**Security:** Never commit this file to git. It's excluded via `.gitignore`.

## Architecture

```
confluence-km/
├── SKILL.md              # Skill manifest & usage guide
├── AGENTS.md             # Project conventions for AI agents
├── CHANGELOG.md          # Version history
├── README.md             # This file
├── .gitignore
├── scripts/
│   ├── page_router.py    # Page routing: CQL, ancestors, tree
│   ├── table_editor.py   # Table editing: add row/col, update cell
│   ├── test-plan.md      # Test plan
│   └── test-report.md    # Test results
└── references/
    ├── api-ref.md
    ├── cql-query.md
    ├── table-manipulation.md
    ├── xhtml-guide.md
    ├── config-template.yaml
    └── competitive-analysis.md
```

## License

MIT