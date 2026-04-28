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