"""Loadtest-only entry point: same app as wsgi.py, pointed at a throwaway
database copy (loadtest/.env.loadtest sets DATABASE_PATH=instance/loadtest.db,
never instance/ajora.db) and with the per-IP login rate limit switched off.

That limit (docs/SECURITY.md: 10/min and 50/hour per IP) is already proven by
tests/test_security.py's dedicated rate-limit test. It cannot be exercised
honestly from this single load-test machine, where every one of the 200
simulated users shares one source IP: it would 429 almost the whole
population within seconds of ramp-up and the run would be measuring the
rate limiter, not dispatch/DB throughput under concurrent order placement.
Every other control (CSRF, security headers, session rules, the per-user
order rate limit) stays exactly as in production.
"""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # project .env, if present
load_dotenv(Path(__file__).parent / ".env.loadtest", override=True)

from app import create_app  # noqa: E402 (must load env first)

app = create_app({"RATELIMIT_ENABLED": False})
