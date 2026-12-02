#!/usr/bin/env bash
# One-time (but safe-to-rerun) setup for AJORA on PythonAnywhere.
#
# Run this from a PythonAnywhere Bash console, from inside the cloned repo:
#   bash deploy/pythonanywhere_setup.sh
#
# Rerunning it after a later `git pull` is harmless: it never touches an
# existing .env and never wipes an existing database.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
PROJECT_DIR="$(pwd)"
VENV_NAME="ajora"
VENV_DIR="$HOME/.virtualenvs/$VENV_NAME"

echo "== AJORA PythonAnywhere setup =="
echo "Project dir: $PROJECT_DIR"
echo

# --- 1. Virtualenv -----------------------------------------------------------
if [ -d "$VENV_DIR" ]; then
  echo "Virtualenv '$VENV_NAME' already exists, skipping creation."
else
  echo "Creating virtualenv '$VENV_NAME' (python3.12)..."
  mkvirtualenv --python=python3.12 "$VENV_NAME"
fi

# shellcheck disable=SC1090
source "$VENV_DIR/bin/activate"
echo "Installing requirements.txt..."
pip install -q -r "$PROJECT_DIR/requirements.txt"
deactivate
echo

# --- 2. .env -------------------------------------------------------------------
ENV_FILE="$PROJECT_DIR/.env"
if [ -f "$ENV_FILE" ]; then
  echo ".env already exists, leaving it untouched."
else
  echo "Creating .env from .env.example..."
  cp "$PROJECT_DIR/.env.example" "$ENV_FILE"
  NEW_SECRET_KEY="$(python3 -c "import secrets; print(secrets.token_hex(32))")"
  # This script IS the one place meant to write a generated SECRET_KEY to
  # disk - it is creating the production .env itself. Still never echoed to
  # the terminal or written anywhere else.
  python3 - "$ENV_FILE" "$NEW_SECRET_KEY" <<'PY'
import sys

path, secret_key = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as f:
    lines = f.readlines()
with open(path, "w", encoding="utf-8") as f:
    for line in lines:
        if line.startswith("SECRET_KEY="):
            f.write(f"SECRET_KEY={secret_key}\n")
        elif line.startswith("FLASK_ENV="):
            f.write("FLASK_ENV=production\n")
        elif line.startswith("DEBUG="):
            f.write("DEBUG=0\n")
        elif line.startswith("TRUSTED_PROXY_COUNT="):
            f.write("TRUSTED_PROXY_COUNT=1\n")
        elif line.startswith("RATELIMIT_STORAGE_URI="):
            f.write("RATELIMIT_STORAGE_URI=memory://\n")
        else:
            f.write(line)
PY
  echo ".env created with a fresh SECRET_KEY (not shown here) and production settings."
  # DEMO_PASSWORD is left blank on purpose: it is only needed for `seed
  # --demo`, and a real production account should never carry a demo
  # password unless the owner deliberately sets one.
  echo "DEMO_PASSWORD is left blank - fill it in yourself only if you plan to run 'seed --demo'."
fi
echo

# --- 3. Directories -------------------------------------------------------------
mkdir -p "$PROJECT_DIR/instance" "$PROJECT_DIR/logs"

# --- 4. Database -----------------------------------------------------------------
DB_PATH_RAW="$(grep -E '^DATABASE_PATH=' "$ENV_FILE" | head -1 | cut -d= -f2-)" || true
DB_PATH_RAW="${DB_PATH_RAW:-instance/ajora.db}"
case "$DB_PATH_RAW" in
  /*) DB_PATH="$DB_PATH_RAW" ;;
  *) DB_PATH="$PROJECT_DIR/$DB_PATH_RAW" ;;
esac

if [ -f "$DB_PATH" ]; then
  echo "Database already exists at $DB_PATH, leaving it untouched (init-db would drop it)."
else
  echo "No database at $DB_PATH yet - running init-db..."
  source "$VENV_DIR/bin/activate"
  flask --app wsgi init-db
  deactivate
fi
echo

echo "== Setup done. Remaining manual steps: =="
echo
echo "1. (Optional, demo only) fill DEMO_PASSWORD in $ENV_FILE, then:"
echo "     workon $VENV_NAME && cd $PROJECT_DIR && flask --app wsgi seed --demo"
echo
echo "2. Create the real admin account (interactive - asks for email/password,"
echo "   password is not echoed; admins are never created any other way):"
echo "     workon $VENV_NAME && cd $PROJECT_DIR && flask --app wsgi create-admin"
echo
echo "3. In the PythonAnywhere Web tab, set the WSGI configuration file to:"
echo "   -----------------------------------------------------------------"
cat <<WSGI
import os
import sys

project_home = "$PROJECT_DIR"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from dotenv import load_dotenv

load_dotenv(os.path.join(project_home, ".env"))

from wsgi import app as application
WSGI
echo "   -----------------------------------------------------------------"
echo
echo "4. Web tab -> Virtualenv: $VENV_DIR"
echo "5. Web tab -> Static files mapping: /static/  ->  $PROJECT_DIR/app/static/"
echo "6. Web tab -> turn Force HTTPS on."
echo "7. Web tab -> click Reload."
echo "8. Visit https://<your-site>.pythonanywhere.com/health - expect {\"status\": \"ok\"}."
