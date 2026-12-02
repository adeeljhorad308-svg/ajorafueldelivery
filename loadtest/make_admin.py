"""One-shot: create the load-test admin account on the loadtest DB copy.

Same effect as `flask create-admin`, without its interactive terminal
prompt (which does not work over a piped, non-tty stdin). Run with:
    python -m loadtest.make_admin
"""

import os

from werkzeug.security import generate_password_hash

from app.db import get_db
from app.queries import users as user_queries
from loadtest.run_app import app

with app.app_context():
    db = get_db()
    email = os.environ.get("ADMIN_EMAIL", "admin.load@example.com")
    if user_queries.find_by_email(db, email) is None:
        password_hash = generate_password_hash(app.config["DEMO_PASSWORD"], method="scrypt")
        user_queries.create_user(db, "Load Admin", email, "03009999999", password_hash, "admin")
        db.commit()
        print(f"Admin created: {email}")
    else:
        print(f"Admin already exists: {email}")
