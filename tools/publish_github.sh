#!/usr/bin/env bash
# Safe first publish/update helper for the configured CoinRunner3D repository.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXPECTED_HTTPS="https://github.com/73aregy/CoinRunner3D.git"
EXPECTED_SSH="git@github.com:73aregy/CoinRunner3D.git"
cd "$ROOT"

for required in game.project main/main.collection main/game_controller.script \
  main/touch_guard.lua docs/QUALITY_LIFECYCLE.md AGENTS.md .github/workflows/validate.yml; do
  if [[ ! -f "$required" ]]; then
    echo "ERROR: $required is missing. Run this script from the extracted CoinRunner3D release candidate."
    exit 1
  fi
done

VERSION="$(sed -n '/^\[project\]/,/^\[/{s/^version = //p;}' game.project | head -n 1)"
if [[ -z "$VERSION" ]]; then
  echo "ERROR: unable to read [project] version from game.project."
  exit 1
fi

for command in git gh python3; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "ERROR: $command is required. Install it in Termux first."
    exit 1
  fi
done

if ! gh auth status >/dev/null 2>&1; then
  echo "ERROR: GitHub CLI is not authenticated. Complete the existing gh login first."
  exit 1
fi
# Run the cheap, deterministic project gate before staging or creating a commit.
python3 tools/validate_project.py

if command -v lua5.4 >/dev/null 2>&1; then
  lua5.4 tests/run_tests.lua
elif command -v lua >/dev/null 2>&1 && [[ "$(lua -e 'io.write(_VERSION)' 2>/dev/null || true)" == "Lua 5.4" ]]; then
  lua tests/run_tests.lua
else
  echo "WARNING: Lua 5.4 is not installed locally; GitHub Actions will run the Lua suite after push."
fi

if [[ ! -d .git ]]; then
  git init -b main
fi

# The archive may not include .git. Configure the noreply identity only after
# initialization and explicitly in this repository, never in global config.
if [[ -z "$(git config user.name || true)" || -z "$(git config user.email || true)" ]]; then
  GITHUB_LOGIN="$(gh api user --jq .login)"
  GITHUB_ID="$(gh api user --jq .id)"
  if [[ -z "$GITHUB_LOGIN" || -z "$GITHUB_ID" ]]; then
    echo "ERROR: unable to derive a commit identity from the authenticated GitHub account."
    exit 1
  fi
  git config --local user.name "$GITHUB_LOGIN"
  git config --local user.email "${GITHUB_ID}+${GITHUB_LOGIN}@users.noreply.github.com"
  echo "Configured this repository's commit identity from the authenticated GitHub account."
fi

if git remote get-url origin >/dev/null 2>&1; then
  ORIGIN="$(git remote get-url origin)"
  case "$ORIGIN" in
    "$EXPECTED_HTTPS"|"$EXPECTED_SSH") ;;
    *)
      echo "ERROR: origin points to a different repository: $ORIGIN"
      echo "Expected: $EXPECTED_HTTPS"
      exit 1
      ;;
  esac
else
  git remote add origin "$EXPECTED_HTTPS"
fi

git branch -M main

# Never force-push or overwrite unrelated remote history.
REMOTE_MAIN="$(git ls-remote --heads origin refs/heads/main || true)"
if [[ -n "$REMOTE_MAIN" ]]; then
  if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
    echo "ERROR: GitHub main already has history. Clone/fetch it and reconcile before publishing."
    exit 1
  fi
  git fetch origin main
  if ! git merge-base --is-ancestor origin/main HEAD; then
    echo "ERROR: remote main is not an ancestor of this checkout. No force-push was attempted."
    exit 1
  fi
fi

git add -A
git diff --cached --check
if ! git diff --cached --quiet; then
  git commit -m "release: CoinRunner3D ${VERSION}"
else
  echo "No staged changes; checking whether the branch needs pushing."
fi

git push --set-upstream origin main
printf '\nPublished CoinRunner3D %s to %s (branch main).\n' "$VERSION" "$EXPECTED_HTTPS"
printf 'Next: open GitHub Actions and require Validate + Build Android APK to pass.\n'
