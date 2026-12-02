# AJORA – deploy to PythonAnywhere

This is a reference for a real deploy. Nothing here has been run against a live
PythonAnywhere account as part of this pass — follow it step by step and adjust
the username/paths to match the account. Most of the repeatable steps are now
scripted in `deploy/` — this doc explains what each script does and lists the
steps that still have to be done by hand in the PythonAnywhere web UI.

## 1. Cloning a private repo

If `adeeljhorad308-svg/ajorafueldelivery` is private, PythonAnywhere can't
clone it with a plain `git clone` URL. Use a GitHub **fine-grained personal
access token**, scoped as narrowly as possible:

1. On github.com: **Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. **Repository access**: "Only select repositories" → pick exactly
   `adeeljhorad308-svg/ajorafueldelivery`.
3. **Permissions**: Repository permissions → **Contents: Read-only**. Nothing
   else.
4. **Expiration**: 30 days.
5. Generate it and copy the token once — GitHub only shows it that one time.

In the PythonAnywhere Bash console, clone with the token typed directly into
the command (never save it to a file, never put it in a script):

```
git clone https://<token>@github.com/adeeljhorad308-svg/ajorafueldelivery.git ajora
cd ajora
```

Immediately afterwards, strip the token back out of the stored remote URL, so
it doesn't sit on disk in `.git/config`:

```
git remote set-url origin https://github.com/adeeljhorad308-svg/ajorafueldelivery.git
```

With the token stripped, a later `git pull` (including inside
`deploy/pythonanywhere_update.sh`) will prompt for credentials on a private
repo, since there's no saved token anymore. PythonAnywhere has no GUI for SSH
deploy keys on a free account, so for an ongoing deploy you have two realistic
options:

- Paste a fresh token into the remote URL each time before pulling (repeat the
  `git remote set-url origin https://<token>@github.com/...` line, then set it
  back to the plain URL afterwards), or
- Generate an SSH key pair on the PythonAnywhere console (`ssh-keygen`), add
  the public key as a **deploy key** on the GitHub repo (Settings → Deploy
  keys, read-only is enough), and clone/pull over `git@github.com:...` instead
  — this is the lower-friction option if you'll be updating often, since it
  needs no token renewal every 30 days.

If the repo is public, skip this section:

```
git clone https://github.com/adeeljhorad308-svg/ajorafueldelivery.git ajora
cd ajora
```

## 2. Run the setup script

```
bash deploy/pythonanywhere_setup.sh
```

This is idempotent — safe to rerun after a later `git pull`. It:

- Creates a virtualenv named `ajora` (python3.12) if one doesn't already exist,
  and installs `requirements.txt` into it (never `requirements-dev.txt` — pytest,
  locust, playwright etc. are development-only and never belong on the server).
- Creates `.env` from `.env.example` only if `.env` doesn't already exist — it
  generates a fresh `SECRET_KEY`, and sets `FLASK_ENV=production`, `DEBUG=0`,
  `TRUSTED_PROXY_COUNT=1`, `RATELIMIT_STORAGE_URI=memory://`. It never prints
  the key, and never touches an existing `.env`.
  - `TRUSTED_PROXY_COUNT=1` because PythonAnywhere terminates HTTPS and
    proxies to the app over one hop, so this must be `1` for
    `X-Forwarded-For`/`X-Forwarded-Proto` to be trusted (and for client IPs
    used by rate limiting to be correct) — never set this on an account that
    isn't actually behind a trusted proxy, since that lets clients spoof
    their IP.
  - `DEMO_PASSWORD` is left blank; fill it in yourself only if you plan to run
    `seed --demo` (see below).
- Creates `instance/` and `logs/`.
- Runs `flask --app wsgi init-db` only if no database file exists yet — it
  never wipes an existing database on a rerun.
- Prints the remaining manual steps (below), with your actual project path
  already filled in.

## 3. The manual steps the script prints

**Demo data** (optional, for showing the project — never on a real production
account with real users). Fill `DEMO_PASSWORD` in `.env` first, then:

```
workon ajora && cd ~/ajora && flask --app wsgi seed --demo
```

`seed` without `--demo` refuses to run when `FLASK_ENV=production` (`app/cli.py`).

**Real admin account** (interactive, prompts for email and password in the
terminal; password is not echoed — admins are never created any other way):

```
workon ajora && cd ~/ajora && flask --app wsgi create-admin
```

**WSGI file** — in the PythonAnywhere Web tab, open the WSGI configuration file
for the app (something like `/var/www/<username>_pythonanywhere_com_wsgi.py`)
and replace its contents with what the setup script printed:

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

**Virtualenv and static files mapping** — in the Web tab:

- **Virtualenv**: `/home/<username>/.virtualenvs/ajora`.
- **Static files**: add a mapping
  - URL: `/static/`
  - Directory: `/home/<username>/ajora/app/static/`

**Force HTTPS and reload**:

- In the Web tab, turn **Force HTTPS** on.
- Click **Reload** for the web app.
- Visit `https://<username>.pythonanywhere.com/health` — should return
  `{"status": "ok"}`.

## 4. How to update

```
bash deploy/pythonanywhere_update.sh
```

In order: `git pull`, `pip install -r requirements.txt` into the `ajora`
virtualenv, then `flask --app wsgi backup` right before you reload, so the
backup reflects the database exactly as it stood at deploy time. The script
does **not** reload the app — PythonAnywhere only exposes Reload as a Web tab
click, so click **Reload** when it finishes. If `app/schema.sql` changed, run
the appropriate migration/`init-db` manually, and only after the script's
backup has completed — `init-db` drops existing data, so never run it against
a live database without a fresh backup first.

## 5. How to back up by hand

```
workon ajora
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
   running `cd ~/ajora && workon ajora && flask --app wsgi backup`.
2. Stay on the free tier and run the backup command by hand once a day, then
   download the file — acceptable for the FYP demo period, but not a real
   production guarantee.

## 6. Uptime monitoring

Add `https://<username>.pythonanywhere.com/health` to
[UptimeRobot](https://uptimerobot.com) as an HTTP(s) monitor. It returns
`{"status": "ok"}` with 200 when the app and database are reachable, and 503
otherwise.
