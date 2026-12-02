"""AJORA load test (docs/PERFORMANCE.md): run against a fresh seeded DB copy,
never instance/ajora.db.

    waitress-serve --threads=16 --port=8080 loadtest.run_app:app
    locust -f loadtest/locustfile.py --host http://127.0.0.1:8080 \
        -u 200 -r 20 -t 10m --headless --csv loadtest/result

User mix (population weights, docs/PERFORMANCE.md): 70% browse/track/poll,
20% place orders (at least ~20/min total - see OrderingCustomer's wait_time
and docstring for why it is tuned tighter than a naive "1 every 2 min" would
suggest), 10% admin pages. Every user logs in with a seeded demo account; the
password comes from the DEMO_PASSWORD env var set in loadtest/.env.loadtest,
never a literal in this file.
"""

import os
import random
import re
from pathlib import Path

from dotenv import load_dotenv
from locust import HttpUser, between, task

load_dotenv(Path(__file__).parent / ".env.loadtest")

DEMO_PASSWORD = os.environ["DEMO_PASSWORD"]
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin.load@example.com")

CUSTOMER_EMAILS = [
    "ali.raza@example.com",
    "sana.iqbal@example.com",
    "bilal.khan@example.com",
    *[f"customer{i}@example.com" for i in range(1, 48)],
]

AREAS = ["DHA", "Gulberg", "Johar Town", "Model Town", "Bahria Town", "Township"]

CSRF_RE = re.compile(r'name="csrf_token"\s+value="([^"]+)"')
ORDER_KEY_RE = re.compile(r'name="order_key"\s+value="([^"]+)"')
PRICE_SNAPSHOT_RE = re.compile(r'name="price_snapshot"[\s\S]*?value="([^"]*)"')
ORDER_LINK_RE = re.compile(r"/app/orders/(\d+)(?![/\w])")


def _extract(pattern, html, group=1):
    match = pattern.search(html)
    return match.group(group) if match else None


class _LoggedInUser(HttpUser):
    abstract = True

    def _login(self, email, password):
        page = self.client.get("/login")
        token = _extract(CSRF_RE, page.text)
        if token is None:
            return False
        response = self.client.post(
            "/login",
            data={"email": email, "password": password, "csrf_token": token},
        )
        return response.ok

    def on_start(self):
        self.logged_in = self._login(self.email, self.password)

    def _active_order_id(self):
        listing = self.client.get("/app/orders")
        ids = ORDER_LINK_RE.findall(listing.text)
        return ids[0] if ids else None


class BrowsingCustomer(_LoggedInUser):
    """70% of the population: home, order list, order detail, status poll."""

    weight = 70
    wait_time = between(3, 8)

    def on_start(self):
        self.email = random.choice(CUSTOMER_EMAILS)
        self.password = DEMO_PASSWORD
        super().on_start()

    @task(3)
    def home(self):
        self.client.get("/app")

    @task(2)
    def my_orders(self):
        self.client.get("/app/orders")

    @task(2)
    def track_order(self):
        order_id = self._active_order_id()
        if order_id:
            self.client.get(f"/app/orders/{order_id}")

    @task(3)
    def poll_status(self):
        order_id = self._active_order_id()
        if order_id:
            self.client.get(f"/api/orders/{order_id}/status")


class OrderingCustomer(_LoggedInUser):
    """20% of the population: places fuel orders, one every ~20-40s each.

    A first tuning (wait_time 90-150s, "one every ~2 minutes") assumed all
    ~40 of these users would be actively looping for nearly the full 10
    minutes. In practice, Locust's 200-user ramp fires every user's login
    within the first ~10s, and Werkzeug's scrypt password check (CLAUDE.md -
    deliberately expensive, never weakened for a test) queues up under that
    burst: /login saw multi-second to multi-minute tail latencies, eating
    into the window before many of these users ever reached their first
    place_fuel_order call. That measured only ~6.3 orders/min, well under the
    20/min target. Tightening wait_time here (not the login path, which is
    the app's deliberate cost, not a bug) gives each user far more order
    attempts in whatever time it actually gets inside the run, so the
    aggregate rate clears 20/min even with a slow, uneven start.
    """

    weight = 20
    wait_time = between(20, 40)

    def on_start(self):
        self.email = random.choice(CUSTOMER_EMAILS)
        self.password = DEMO_PASSWORD
        super().on_start()

    @task
    def place_fuel_order(self):
        if not self.logged_in:
            return
        page = self.client.get("/app/order/fuel")
        csrf = _extract(CSRF_RE, page.text)
        order_key = _extract(ORDER_KEY_RE, page.text)
        price_snapshot = _extract(PRICE_SNAPSHOT_RE, page.text)
        if not (csrf and order_key and price_snapshot):
            return

        body = {
            "fuel_type": "Petrol",
            "litres": random.randint(5, 100),
            "address": "House 12, Street 4, Block C",
            "area": random.choice(AREAS),
            "note": "",
            "latitude": None,
            "longitude": None,
            "order_key": order_key,
            "price_snapshot": price_snapshot,
        }
        with self.client.post(
            "/app/order/fuel",
            json=body,
            headers={"X-CSRFToken": csrf},
            catch_response=True,
        ) as response:
            if response.status_code not in (200, 409):
                response.failure(f"order placement returned {response.status_code}")


class AdminViewer(_LoggedInUser):
    """10% of the population: the admin screens, polling /api/admin/live."""

    weight = 10
    wait_time = between(10, 20)

    def on_start(self):
        self.email = ADMIN_EMAIL
        self.password = DEMO_PASSWORD
        super().on_start()

    @task(2)
    def dashboard(self):
        self.client.get("/admin")

    @task(2)
    def orders(self):
        self.client.get("/admin/orders")

    @task
    def customers(self):
        self.client.get("/admin/customers")

    @task
    def drivers(self):
        self.client.get("/admin/drivers")

    @task
    def emergency(self):
        self.client.get("/admin/emergency")

    @task
    def reports(self):
        self.client.get("/admin/reports")

    @task(3)
    def live_poll(self):
        self.client.get("/api/admin/live")
