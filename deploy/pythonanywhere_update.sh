#!/usr/bin/env bash
# Push a code update to an already-deployed AJORA on PythonAnywhere.
#
# Run from a PythonAnywhere Bash console, from inside the cloned repo:
#   bash deploy/pythonanywhere_update.sh
#
# Does not reload the app for you - PythonAnywhere only exposes Reload as a
# Web tab click, there is no CLI equivalent.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
PROJECT_DIR="$(pwd)"
VENV_NAME="ajora"
VENV_DIR="$HOME/.virtualenvs/$VENV_NAME"

echo "== AJORA update =="
echo

echo "1. Pulling latest code..."
git pull
echo

echo "2. Installing any new/updated dependencies..."
# shellcheck disable=SC1090
source "$VENV_DIR/bin/activate"
pip install -q -r "$PROJECT_DIR/requirements.txt"
deactivate
echo

echo "3. Backing up the database (flask backup), right before reload..."
# Run this last of the scripted steps, immediately before the manual
# Reload below, so the backup reflects the database exactly as it stood at
# deploy time - if app/schema.sql changed and a manual init-db/migration is
# needed, do that only after this backup, never before it.
source "$VENV_DIR/bin/activate"
flask --app wsgi backup
deactivate
echo

echo "== Update done. Now go to the Web tab and click Reload. =="
