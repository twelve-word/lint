#!/usr/bin/env bash
# Prove that the shared rules still catch what they are for. Each fixture that breaks the rules
# must get every expected finding, and each fixture that follows them must get none. Run it with
# `make check`. It needs uv, and the packages of fixtures/ts (pnpm -C fixtures/ts install).
set -uo pipefail

repo_dir="$(cd "$(dirname "$0")" && pwd)"
ts_dir="$repo_dir/fixtures/ts"
ruff_version=$(<"$repo_dir/ruff-version")
failures=0

EXPECTED_RUFF_CODES=(B006 BLE001 S110 TRY002 ASYNC251 DTZ005 PGH004 E722 FIX002)
EXPECTED_ESLINT_RULES=(
  @typescript-eslint/no-explicit-any
  eqeqeq
  no-empty
  @typescript-eslint/ban-ts-comment
  no-restricted-globals
  no-warning-comments
)
EXPECTED_PYTHON_WARNINGS=(TW001 TW003 TW004)
EXPECTED_ESLINT_WARNINGS=(max-lines-per-function twelveword/banned-name no-console)

# max-lines and TW002 need a file over 300 lines. check_rules.sh writes one of each and removes
# them when it exits, so no fixture has to be that long.
long_ts="$ts_dir/src/components/long_file.generated.ts"
long_py_dir=$(mktemp -d)
trap 'rm -f "$long_ts"; rm -rf "$long_py_dir"' EXIT
for i in $(seq 1 301); do echo "export const value$i = $i;"; done >"$long_ts"
for i in $(seq 1 301); do echo "value_$i = $i"; done >"$long_py_dir/long_file.py"

ruff_codes() {
  uvx --quiet "ruff@$ruff_version" check --config "$repo_dir/ruff.toml" --no-cache \
    --output-format concise --quiet "$1" | sed -nE 's/^[^:]+:[0-9]+:[0-9]+: ([A-Z]+[0-9]+) .*/\1/p' | sort -u
}

python_warning_codes() {
  python3 -I "$repo_dir/python_warnings.py" "$1" | sed -nE 's/^[^:]+:[0-9]+:[0-9]+: (TW[0-9]+) .*/\1/p' | sort -u
}

eslint_rules() {
  (cd "$ts_dir" && ESLINT_PROJECT_CONFIG="$ts_dir/eslint.config.mjs" \
    node_modules/.bin/eslint -c "$repo_dir/eslint.config.mjs" --no-ignore --format json "$1") |
    python3 -c 'import json, sys; print("\n".join(sorted({m["ruleId"] or "parse-error" for f in json.load(sys.stdin) for m in f["messages"]})))'
}

expect_all() {
  local fixture=$1 found=$2
  shift 2
  for wanted in "$@"; do
    if ! grep -qxF -- "$wanted" <<<"$found"; then
      echo "FAIL: $fixture: the shared rules no longer report $wanted." >&2
      failures=$((failures + 1))
    fi
  done
}

expect_none() {
  local fixture=$1 found=$2
  if [[ -n $found ]]; then
    echo "FAIL: $fixture must pass the shared rules, but got: $(tr '\n' ' ' <<<"$found")" >&2
    failures=$((failures + 1))
  fi
}

expect_all fixtures/python/breaks_every_rule.py \
  "$(ruff_codes "$repo_dir/fixtures/python/breaks_every_rule.py")" "${EXPECTED_RUFF_CODES[@]}"
expect_none fixtures/python/follows_every_rule.py \
  "$(ruff_codes "$repo_dir/fixtures/python/follows_every_rule.py")"
expect_all fixtures/ts/src/components/breaks_every_rule.ts \
  "$(eslint_rules src/components/breaks_every_rule.ts)" "${EXPECTED_ESLINT_RULES[@]}"
expect_none fixtures/ts/src/components/follows_every_rule.ts \
  "$(eslint_rules src/components/follows_every_rule.ts)"
expect_none fixtures/ts/src/api/items.ts "$(eslint_rules src/api/items.ts)"

expect_all fixtures/python/breaks_every_warning.py \
  "$(python_warning_codes "$repo_dir/fixtures/python/breaks_every_warning.py")" "${EXPECTED_PYTHON_WARNINGS[@]}"
expect_all "a generated Python file over 300 lines" "$(python_warning_codes "$long_py_dir/long_file.py")" TW002
expect_none fixtures/python/follows_every_rule.py \
  "$(python_warning_codes "$repo_dir/fixtures/python/follows_every_rule.py")"
expect_all fixtures/ts/src/components/breaks_every_warning.ts \
  "$(eslint_rules src/components/breaks_every_warning.ts)" "${EXPECTED_ESLINT_WARNINGS[@]}"
expect_all "a generated TypeScript file over 300 lines" \
  "$(eslint_rules src/components/long_file.generated.ts)" max-lines

if ((failures > 0)); then
  echo "$failures check(s) failed." >&2
  exit 1
fi
echo "Every shared rule and warning catches its fixture, and the clean fixtures pass."
