#!/usr/bin/env bash
set -euo pipefail

KM_CONFIG_DIR="${HOME}/.km"
KM_CONFIG_FILE="${KM_CONFIG_DIR}/config.yaml"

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

km_config_init() {
  if [ -f "$KM_CONFIG_FILE" ]; then
    echo "Config already exists at $KM_CONFIG_FILE"
    return 0
  fi
  mkdir -p "$KM_CONFIG_DIR"
  local template="$(cd "$(dirname "$0")" && pwd)/../references/config-template.yaml"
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
print(f'URL: {d.get(\"_links\",{}).get(\"base\",\"\")}{d.get(\"_links\",{}).get(\"webui\",\"?\")}')
" <<< "$resp"
  else
    echo "$resp"
  fi
}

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
  local current
  current=$(km_api_call GET "/content/${id}?expand=version")
  local current_version current_title current_type
  current_version=$(python3 -c "import json,sys; d=json.load(sys.stdin); print(d['version']['number'])" <<< "$current")
  current_title=$(python3 -c "import json,sys; d=json.load(sys.stdin); print(d['title'])" <<< "$current")
  current_type=$(python3 -c "import json,sys; d=json.load(sys.stdin); print(d['type'])" <<< "$current")
  local new_version=$((current_version + 1))
  local body_value
  if [ -f "$file" ]; then
    body_value="$(cat "$file")"
  else
    body_value="$file"
  fi
  local body_json
  body_json=$(python3 -c "
import json, sys
minor_edit = False if '$minor' == 'false' else True
body = {
  'id': '$id',
  'type': '$current_type',
  'title': '$current_title',
  'version': {'number': $new_version, 'minorEdit': minor_edit},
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
print(f'URL: {d.get(\"_links\",{}).get(\"base\",\"\")}{d.get(\"_links\",{}).get(\"webui\",\"?\")}')
" <<< "$resp"
  else
    echo "$resp"
  fi
}

km_delete() {
  local id="$1"
  if [ -z "$id" ]; then
    echo "Usage: km delete <pageId>"
    return 1
  fi
  km_api_call DELETE "/content/${id}"
  echo "Deleted: $id"
}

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
  create)
    shift; km_create "$@" ;;
  search)
    shift; km_search "$@" ;;
  get)
    shift; km_get "$@" ;;
  update)
    shift; km_update "$@" ;;
  delete)
    shift; km_delete "$1" ;;
  help|--help|-h)
    echo "km — Confluence KM CLI"
    echo "Commands: config, create, update, search, get, delete"
    ;;
  *)
    echo "Unknown command: $1"
    exit 1 ;;
esac