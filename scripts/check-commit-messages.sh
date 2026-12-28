#!/usr/bin/env bash
# Verify that every commit carries the required identity and message format.
#
#   scripts/check-commit-messages.sh [range]
#
# The range defaults to the whole history. Every commit authored by the
# project author must use the conventional commit format:
#
#   <type>(<scope>): <description>

set -euo pipefail

RANGE="${1:-HEAD}"
EXPECTED_NAME="OumaCavin"
EXPECTED_EMAIL="cavin.otieno012@gmail.com"
PATTERN='^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._/-]+\))?!?: .+'

cd "$(git rev-parse --show-toplevel)"

checked=0
failed=0

while IFS='|' read -r sha name email subject; do
  [ -z "$sha" ] && continue

  # Only the commits made by the project author are subject to the rule.
  if [ "$email" != "$EXPECTED_EMAIL" ]; then
    continue
  fi

  checked=$((checked + 1))

  if [ "$name" != "$EXPECTED_NAME" ]; then
    echo "commit $sha has the wrong author name: $name (expected $EXPECTED_NAME)" >&2
    failed=$((failed + 1))
    continue
  fi

  if ! printf '%s' "$subject" | grep -Eq "$PATTERN"; then
    echo "commit $sha does not follow the commit message format: $subject" >&2
    failed=$((failed + 1))
  fi
done < <(git log --format='%H|%an|%ae|%s' "$RANGE")

if [ "$failed" -gt 0 ]; then
  echo "" >&2
  echo "$failed of $checked commit(s) failed the commit message check." >&2
  exit 1
fi

echo "Commit message check passed. $checked commit(s) by $EXPECTED_NAME follow the required format."
