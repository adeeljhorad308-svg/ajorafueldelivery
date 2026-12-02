from decimal import Decimal

from app.db import get_db
from app.queries import orders as order_queries
from app.queries import services as service_queries

PASSWORD = "StrongPass1"  # noqa: S105 (test fixture password, not a secret)


def _seed_fuel_services(app):
    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Petrol", "Fuel", "litre", Decimal("252.00"))
        service_queries.create_service(db, "Diesel", "Fuel", "litre", Decimal("258.00"))
        db.commit()


def _login(client, email="user@example.com", password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def _payload(**overrides):
    payload = {
        "fuel_type": "Diesel",
        "litres": 250,
        "generator_type": "Generator",
        "address": "Farm 7, Mauza Kot",
        "area": "Township",
        "latitude": None,
        "longitude": None,
        "timing": "asap",
        "order_key": "generator-key-1",
        "price_snapshot": "258.00",
    }
    payload.update(overrides)
    return payload


def test_19_litres_is_refused(app, client, make_user):
    _seed_fuel_services(app)
    make_user()
    _login(client)
    response = client.post("/app/order/generator", json=_payload(litres=19))
    assert response.status_code == 400
    assert "litres" in response.get_json()["errors"]


def test_501_litres_is_refused(app, client, make_user):
    _seed_fuel_services(app)
    make_user()
    _login(client)
    response = client.post("/app/order/generator", json=_payload(litres=501))
    assert response.status_code == 400
    assert "litres" in response.get_json()["errors"]


def test_201_litres_sets_call_confirmed_false_and_stays_pending(app, client, make_user):
    _seed_fuel_services(app)
    make_user()
    _login(client)
    response = client.post("/app/order/generator", json=_payload(litres=201))
    assert response.status_code == 200
    order_id = int(response.get_json()["redirect"].split("/")[3])
    with app.app_context():
        order = order_queries.find_by_id_for_user(get_db(), order_id, 1)
    assert order["status"] == "Pending"
    assert order["call_confirmed"] == 0


def test_asap_order_at_or_under_200l_is_dispatched_immediately(app, client, make_user):
    from app.areas import AREAS
    from app.queries import drivers as driver_queries

    _seed_fuel_services(app)
    make_user()
    with app.app_context():
        db = get_db()
        lat, lng = AREAS["Township"]
        driver_queries.create_driver(
            db,
            "Driver One",
            "03001112233",
            "LEA-1234",
            "Township",
            "Available",
            lat,
            lng,
            Decimal("4.5"),
        )
        db.commit()
    _login(client)
    response = client.post("/app/order/generator", json=_payload(litres=150))
    assert response.status_code == 200
    order_id = int(response.get_json()["redirect"].split("/")[3])
    with app.app_context():
        order = order_queries.find_by_id_for_user(get_db(), order_id, 1)
    assert order["status"] == "Assigned"


def test_scheduled_delivery_needs_a_valid_day_and_slot(app, client, make_user):
    _seed_fuel_services(app)
    make_user()
    _login(client)
    missing_slot = client.post(
        "/app/order/generator", json=_payload(timing="scheduled", day="2026-06-10", slot="")
    )
    assert missing_slot.status_code == 400
    assert "timing" in missing_slot.get_json()["errors"]

    missing_timing = client.post(
        "/app/order/generator", json=_payload(timing="", day="2026-06-10", slot="8")
    )
    assert missing_timing.status_code == 400
    assert "timing" in missing_timing.get_json()["errors"]


def test_scheduled_delivery_with_valid_day_and_slot_stays_pending_not_dispatched(
    app, client, make_user
):
    _seed_fuel_services(app)
    make_user()
    _login(client)
    response = client.post(
        "/app/order/generator",
        json=_payload(litres=150, timing="scheduled", day="2026-06-10", slot="8"),
    )
    assert response.status_code == 200
    order_id = int(response.get_json()["redirect"].split("/")[3])
    with app.app_context():
        order = order_queries.find_by_id_for_user(get_db(), order_id, 1)
    assert order["status"] == "Pending"
    assert order["scheduled_at"] is not None


def test_stale_price_shows_price_updated_state_and_does_not_place_order(app, client, make_user):
    _seed_fuel_services(app)
    make_user()
    _login(client)
    response = client.post("/app/order/generator", json=_payload(price_snapshot="999.00"))
    assert response.status_code == 409
    assert response.get_json()["status"] == "price_updated"
    with app.app_context():
        count = order_queries.count_for_user(get_db(), 1)
    assert count == 0


def test_double_submit_with_same_order_key_makes_one_order(app, client, make_user):
    _seed_fuel_services(app)
    make_user()
    _login(client)
    first = client.post("/app/order/generator", json=_payload())
    second = client.post("/app/order/generator", json=_payload())
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.get_json()["redirect"] == second.get_json()["redirect"]
    with app.app_context():
        count = order_queries.count_for_user(get_db(), 1)
    assert count == 1
