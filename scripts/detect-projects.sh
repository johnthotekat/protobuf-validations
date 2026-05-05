#!/bin/bash
# Detect which projects have changed in a PR
# Outputs project names, one per line

set -e

# Get the base branch (default to develop)
BASE_BRANCH="${1:-origin/develop}"

# Get changed files relative to base branch
# Filter for files in projects/ directory
# Extract project names (second path component)
# Deduplicate and sort
git diff --name-only "${BASE_BRANCH}...HEAD" 2>/dev/null | \
  grep "^projects/[^/]*/" 2>/dev/null | \
  sed 's|^projects/\([^/]*\)/.*|\1|' | \
  sort -u
