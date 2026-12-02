"""Pure unit tests for app/customer/scheduling.py (generator days/slots, car wash slots)."""

from datetime import datetime, timedelta

from app import timeutil
from app.customer import scheduling


def _utc(y, m, d, h, mi=0):
    return timeutil.from_karachi_date_and_hour(datetime(y, m, d).date(), h) + timedelta(minutes=mi)


def test_generator_days_returns_next_7_days_starting_today():
    now = _utc(2026, 6, 10, 9)  # Wednesday
    days = scheduling.generator_days(now)
    assert len(days) == 7
    assert days[0]["value"] == "2026-06-10"
    assert days[0]["label"] == "Wed 10"
    assert days[6]["value"] == "2026-06-16"


def test_generator_slots_lists_all_6_fixed_slots():
    slots = scheduling.generator_slots()
    assert [s["value"] for s in slots] == ["8", "10", "12", "14", "16", "18"]
    assert slots[0]["label"] == "8–10 am"


def test_is_valid_slot_hour_accepts_only_the_6_fixed_hours():
    assert scheduling.is_valid_slot_hour(8) is True
    assert scheduling.is_valid_slot_hour(18) is True
    assert scheduling.is_valid_slot_hour(9) is False
    assert scheduling.is_valid_slot_hour(20) is False


def test_slot_datetime_rejects_bad_date_or_bad_hour():
    assert scheduling.slot_datetime("not-a-date", 8) is None
    assert scheduling.slot_datetime(None, 8) is None
    assert scheduling.slot_datetime("2026-06-10", 9) is None


def test_slot_datetime_returns_utc_datetime_for_a_valid_slot():
    result = scheduling.slot_datetime("2026-06-10", 14)
    assert result == timeutil.from_karachi_date_and_hour(datetime(2026, 6, 10).date(), 14)


def test_car_wash_slots_drops_slots_already_fully_past():
    now = _utc(2026, 6, 10, 15)  # mid-afternoon
    slots = scheduling.car_wash_slots(now)
    values = [s["value"] for s in slots]
    assert "8" not in values  # 8-10am ended hours ago
    assert "16" in values


def test_car_wash_slots_marks_too_soon_slots_unavailable():
    now = _utc(2026, 6, 10, 15, 30)  # 3:30pm
    slots = scheduling.car_wash_slots(now)
    by_value = {s["value"]: s for s in slots}
    # 4-6pm starts in 30 min: under the 2h lead time, but still listed (not fully past yet).
    assert by_value["16"]["available"] is False
    # 6-8pm starts in 2h30: at/after the 2h lead time -> available.
    assert by_value["18"]["available"] is True


def test_is_car_wash_time_valid_needs_at_least_2_hours():
    now = _utc(2026, 6, 10, 10)
    assert scheduling.is_car_wash_time_valid(now + timedelta(hours=2), now) is True
    assert scheduling.is_car_wash_time_valid(now + timedelta(hours=1, minutes=59), now) is False
