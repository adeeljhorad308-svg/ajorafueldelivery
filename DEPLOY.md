# AJORA – deploy to PythonAnywhere

This is a reference for a real deploy. Nothing here has been run against a live
PythonAnywhere account as part of this pass — follow it step by step and adjust
the username/paths to match the account.

## 1. Clone and set up the virtualenv

In a PythonAnywhere Bash console:

```
git clone https://github.com/adeeljhorad308-svg/ajorafueldelivery.git ajora
cd ajora
mkvirtualenv --python=python3.12 ajora-venv
pip install -r requirements.txt
```

`requirements.txt` only (not `requirements-dev.txt`) — pytest, locust, playwright etc.
are development-only and never belong on the server.

## 2. Production `.env`

Create `~/ajora/.env` (never commit it). Keys, values left blank for you to fill in:

```
SECRET_KEY=
FLASK_ENV=production
DEBUG=0
DATABASE_PATH=
RATELIMIT_STORAGE_URI=memory://
LOG_DIR=
SESSION_IDLE_MINUTES=30
SESSION_ABSOLUTE_HOURS=12
DEMO_PASSWORD=
TRUSTED_PROXY_COUNT=1
```

Notes on the values:

- `SECRET_KEY` — generate with `python -c "import secrets; print(secrets.token_hex(32))"`.
  The app refuses to start in production without it (`app/config.py`).
- `FLASK_ENV=production`, `DEBUG=0` — the app also refuses to start in production
  if `DEBUG` is on.
- `DATABASE_PATH` — an absolute path under the project, e.g. `/home/<user>/ajora/instance/ajora.db`.
- `RATELIMIT_STORAGE_URI=memory://` — correct for PythonAnywhere, which runs the
  app as a single worker process (no need for Redis).
- `TRUSTED_PROXY_COUNT=1` — PythonAnywhere terminates HTTPS and proxies to the
  app over one hop, so this must be `1` for `X-Forwarded-For`/`X-Forwarded-Proto`
  to be trusted (and for client IPs used by rate limiting to be correct). Leaving
  it `0` behind a real proxy breaks rate limiting; setting it on a account that
  isn't actually behind a trusted proxy lets clients spoof their IP — only set
  it to `1` here because PythonAnywhere's proxy is the trusted hop.
- `DEMO_PASSWORD` — only needed if you run `seed --demo`; leave blank otherwise.

## 3. Database

```
workon ajora-venv
cd ~/ajora
flask --app wsgi init-db
```

Demo data (optional, for showing the project — never on a real production
account with real users):

```
flask --app wsgi seed --demo
```

`seed` without `--demo` refuses to run when `FLASK_ENV=production` (`app/cli.py`).

Create the real admin account:

```
flask --app wsgi create-admin
```

(Prompts for email and password in the terminal; password is not echoed. Admins
are never created any other way.)

## 4. WSGI file

In the PythonAnywhere Web tab, open the WSGI configuration file for the app
(something like `/var/www/<username>_pythonanywhere_com_wsgi.py`) and replace
its contents with:

```python
import os
import sys

project_home = "/home/<username>/ajora"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from dotenv import load_dotenv

load_dotenv(os.path.join(project_home, ".env"))

from wsgi import app as application
```

## 5. Virtualenv and static files mapping

In the Web tab:

- **Virtualenv**: path to the virtualenv created in step 1
  (e.g. `/home/<username>/.virtualenvs/ajora-venv`).
- **Static files**: add a mapping
  - URL: `/static/`
  - Directory: `/home/<username>/ajora/app/static/`

## 6. Force HTTPS and reload

- In the Web tab, turn **Force HTTPS** on.
- Click **Reload** for the web app.
- Visit `https://<username>.pythonanywhere.com/health` — should return
  `{"status": "ok"}`.

## 7. How to update

```
cd ~/ajora
git pull
```

Then click **Reload** in the Web tab (or `touch` the WSGI file). If
`app/schema.sql` changed, run the appropriate migration/`init-db` manually —
`init-db` drops existing data, so never run it against a live database without
a fresh backup first (step 8).

## 8. How to back up

```
workon ajora-venv
cd ~/ajora
flask --app wsgi backup
```

Writes a dated copy to `instance/backups/`, keeping the 7 most recent. Download
it from the PythonAnywhere Files tab (or `scp`/the PythonAnywhere API) to keep a
copy off the server.

### NFR-09 — daily backup

NFR-09 calls for a daily backup. Free PythonAnywhere accounts have no scheduled
tasks, so there is no way to run `flask --app wsgi backup` automatically on
that tier. Two options:

1. Upgrade to a paid PythonAnywhere plan and add a daily **Scheduled task**
   running `cd ~/ajora && workon ajora-venv && flask --app wsgi backup`.
2. Stay on the free tier and run the backup command by hand once a day, then
   download the file — acceptable for the FYP demo period, but not a real
   production guarantee.

## 9. Uptime monitoring

Add `https://<username>.pythonanywhere.com/health` to
[UptimeRobot](https://uptimerobot.com) as an HTTP(s) monitor. It returns
`{"status": "ok"}` with 200 when the app and database are reachable, and 503
otherwise.
