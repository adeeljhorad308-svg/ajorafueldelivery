"""Unit tests for the pure helpers in app/customer/shared.py (no Flask app context)."""

from decimal import Decimal

from app.customer import shared


def test_price_snapshot_matches_true_when_equal():
    assert shared.price_snapshot_matches({"price_snapshot": "252.00"}, Decimal("252.00")) is True


def test_price_snapshot_matches_false_when_changed():
    assert shared.price_snapshot_matches({"price_snapshot": "252.00"}, Decimal("258.00")) is False


def test_price_snapshot_matches_false_when_missing():
    assert shared.price_snapshot_matches({}, Decimal("252.00")) is False
    assert shared.price_snapshot_matches({"price_snapshot": ""}, Decimal("252.00")) is False


def test_price_snapshot_matches_false_on_garbage_value():
    assert (
        shared.price_snapshot_matches({"price_snapshot": "not-a-number"}, Decimal("252.00"))
        is False
    )


def test_prefill_text_trims_and_caps_length():
    assert shared.prefill_text({"note": "  hello  "}, "note", 200) == "hello"
    assert shared.prefill_text({"note": "x" * 300}, "note", 200) == "x" * 200
    assert shared.prefill_text({}, "note", 200) == ""


def test_prefill_area_rejects_unknown_area():
    assert shared.prefill_area({"area": "Johar Town"}) == "Johar Town"
    assert shared.prefill_area({"area": "Mars"}) == ""
    assert shared.prefill_area({}) == ""


def test_prefill_litres_clamps_to_range():
    assert shared.prefill_litres({"litres": "20"}, 5, 100, 20) == 20
    assert shared.prefill_litres({"litres": "1"}, 5, 100, 20) == 5
    assert shared.prefill_litres({"litres": "500"}, 5, 100, 20) == 100
    assert shared.prefill_litres({"litres": "not-a-number"}, 5, 100, 20) == 20
    assert shared.prefill_litres({}, 5, 100, 20) == 20
