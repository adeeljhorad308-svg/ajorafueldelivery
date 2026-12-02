"""C4: customer home (docs/SPEC.md screen 4) - tiles, active/last order cards,
emergency button."""

from decimal import Decimal

from app.db import get_db
from app.queries import assignments as assignment_queries
from app.queries import drivers as driver_queries
from app.queries import orders as order_queries
from app.queries import services as service_queries

PASSWORD = "StrongPass1"  # noqa: S105 (test fixture password, not a secret)


def _login(client, email="user@example.com", password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def test_home_shows_a_tile_only_for_each_available_service(app, client, make_user):
    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Petrol", "Fuel", "litre", Decimal("252.00"))
        service_queries.create_service(db, "Generator fuel", "Fuel", "litre", Decimal("260.00"))
        service_queries.create_service(
            db, "Battery help", "Assistance", "service", Decimal("500.00")
        )
        db.commit()
    make_user()
    _login(client)
    body = client.get("/app").data.decode()
    assert "Petrol and diesel" in body
    assert "Generator fuel" in body
    assert "Machinery fuel" in body  # same row, reused price, routeless-by-name tile
    assert "Battery help" in body
    assert "Car wash" not in body  # not seeded, so no tile


def test_home_has_no_fuel_tile_when_no_fuel_service_is_available(app, client, make_user):
    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Tyre help", "Assistance", "service", Decimal("300.00"))
        db.commit()
    make_user()
    _login(client)
    body = client.get("/app").data.decode()
    assert "Petrol and diesel" not in body
    assert "Tyre help" in body


def test_home_shows_active_order_card_without_a_driver_yet(app, client, make_user):
    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Petrol", "Fuel", "litre", Decimal("252.00"))
        db.commit()
    user_id = make_user()
    with app.app_context():
        db = get_db()
        service_id = service_queries.find_by_name(db, "Petrol")["service_id"]
        order_queries.insert_order(
            db, user_id, service_id, "k1", 20, "5040.00", "Addr", "DHA", None, None, None
        )
        db.commit()
    _login(client)
    body = client.get("/app").data.decode()
    assert "ORD-0001" in body


def test_home_shows_active_order_card_with_driver_once_assigned(app, client, make_user):
    from app import timeutil
    from app.areas import AREAS

    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Petrol", "Fuel", "litre", Decimal("252.00"))
        db.commit()
    user_id = make_user()
    with app.app_context():
        db = get_db()
        service_id = service_queries.find_by_name(db, "Petrol")["service_id"]
        order_id = order_queries.insert_order(
            db, user_id, service_id, "k1", 20, "5040.00", "Addr", "DHA", None, None, None
        )
        lat, lng = AREAS["DHA"]
        driver_id = driver_queries.create_driver(
            db, "Driver One", "03001112233", "LEA-1234", "DHA", "Busy", lat, lng, Decimal("4.5")
        )
        assignment_queries.create_assignment(
            db,
            order_id,
            driver_id,
            17,
            timeutil.to_sql(timeutil.utcnow()),
            distance_km=Decimal("6.0"),
        )
        order_queries.update_status(db, order_id, "Assigned")
        db.commit()
    _login(client)
    body = client.get("/app").data.decode()
    assert "Driver One" in body
    assert "LEA-1234" in body
    assert "6.0 km away" in body


def test_home_shows_last_order_card_with_litres_for_fuel(app, client, make_user):
    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Petrol", "Fuel", "litre", Decimal("252.00"))
        db.commit()
    user_id = make_user()
    with app.app_context():
        db = get_db()
        service_id = service_queries.find_by_name(db, "Petrol")["service_id"]
        order_id = order_queries.insert_order(
            db, user_id, service_id, "k1", 20, "5040.00", "Addr", "DHA", None, None, None
        )
        order_queries.update_status(db, order_id, "Delivered")
        db.commit()
    _login(client)
    body = client.get("/app").data.decode()
    assert "20 L" in body
    assert "PKR 5,040" in body


def test_home_last_order_card_has_no_litres_for_a_per_service_item(app, client, make_user):
    with app.app_context():
        db = get_db()
        service_queries.create_service(
            db, "Battery help", "Assistance", "service", Decimal("500.00")
        )
        db.commit()
    user_id = make_user()
    with app.app_context():
        db = get_db()
        service_id = service_queries.find_by_name(db, "Battery help")["service_id"]
        order_id = order_queries.insert_order(
            db, user_id, service_id, "k1", 1, "500.00", "Addr", "DHA", None, None, None
        )
        order_queries.update_status(db, order_id, "Delivered")
        db.commit()
    _login(client)
    body = client.get("/app").data.decode()
    assert "Battery help · PKR 500" in body


def test_home_emergency_button_goes_to_emergency_form_with_no_open_emergency(
    app, client, make_user
):
    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Petrol", "Fuel", "litre", Decimal("252.00"))
        db.commit()
    make_user()
    _login(client)
    body = client.get("/app").data.decode()
    assert "/app/order/emergency" in body


def test_home_emergency_button_goes_to_open_emergencys_track_page(app, client, make_user):
    with app.app_context():
        db = get_db()
        service_queries.create_service(db, "Petrol", "Fuel", "litre", Decimal("252.00"))
        db.commit()
    user_id = make_user()
    with app.app_context():
        db = get_db()
        service_id = service_queries.find_by_name(db, "Petrol")["service_id"]
        order_id = order_queries.insert_order(
            db,
            user_id,
            service_id,
            "k1",
            10,
            "2520.00",
            "Addr",
            "DHA",
            None,
            None,
            None,
            is_emergency=1,
        )
        db.commit()
    _login(client)
    body = client.get("/app").data.decode()
    assert f"/app/orders/{order_id}" in body
