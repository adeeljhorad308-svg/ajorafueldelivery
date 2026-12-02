"""Unit tests for the pure query-string filter parsing in app/admin/filters.py."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from werkzeug.datastructures import MultiDict

from app import timeutil
from app.admin import filters

KARACHI = ZoneInfo("Asia/Karachi")
NOW = datetime(2026, 6, 15, 12, 0, tzinfo=KARACHI).astimezone(ZoneInfo("UTC"))


def _args(**kwargs):
    return MultiDict(kwargs)


def test_search_matches_order_number_in_any_case_or_padding():
    result = filters.parse_order_filters(_args(q="ORD-0042"), now=NOW)
    assert result["search_kind"] == "order"
    assert result["search_value"] == 42
    result2 = filters.parse_order_filters(_args(q="ord42"), now=NOW)
    assert result2["search_kind"] == "order"
    assert result2["search_value"] == 42


def test_search_falls_back_to_phone_digits():
    result = filters.parse_order_filters(_args(q="0300-1234567"), now=NOW)
    assert result["search_kind"] == "phone"
    assert result["search_value"] == "03001234567"


def test_search_with_no_digits_and_no_order_match_is_ignored():
    result = filters.parse_order_filters(_args(q="hello"), now=NOW)
    assert result["search_kind"] is None
    assert result["search_value"] is None


def test_blank_search_is_ignored():
    result = filters.parse_order_filters(_args(q="   "), now=NOW)
    assert result["search_kind"] is None


def test_date_mode_today_starts_at_karachi_midnight():
    result = filters.parse_order_filters(_args(date="today"), now=NOW)
    start = timeutil.from_sql(result["date_from"])
    assert timeutil.to_karachi(start).hour == 0
    assert result["date_to"] is None


def test_date_mode_7days_is_now_minus_7_days():
    result = filters.parse_order_filters(_args(date="7days"), now=NOW)
    assert timeutil.from_sql(result["date_from"]) == NOW - timedelta(days=7)


def test_unknown_date_mode_falls_back_to_default_30days():
    result = filters.parse_order_filters(_args(date="bogus"), now=NOW)
    assert result["date_mode"] == filters.DEFAULT_DATE
    assert timeutil.from_sql(result["date_from"]) == NOW - timedelta(days=30)


def test_custom_range_with_both_dates_set():
    result = filters.parse_order_filters(
        _args(date="custom", **{"from": "2026-06-01", "to": "2026-06-10"}), now=NOW
    )
    date_from = timeutil.to_karachi(timeutil.from_sql(result["date_from"])).date()
    date_to = timeutil.to_karachi(timeutil.from_sql(result["date_to"])).date()
    assert date_from == date(2026, 6, 1)
    assert date_to == date(2026, 6, 11)  # exclusive upper bound (start of next day)


def test_custom_range_with_bad_dates_falls_back_to_30_days():
    result = filters.parse_order_filters(
        _args(date="custom", **{"from": "not-a-date", "to": "also-not"}), now=NOW
    )
    assert timeutil.from_sql(result["date_from"]) == NOW - timedelta(days=30)
    assert result["date_to"] is None


def test_custom_range_with_neither_date_falls_back_to_30_days():
    result = filters.parse_order_filters(_args(date="custom"), now=NOW)
    assert timeutil.from_sql(result["date_from"]) == NOW - timedelta(days=30)


def test_service_id_outside_known_ids_is_ignored():
    result = filters.parse_order_filters(_args(service="99"), now=NOW, service_ids=(1, 2, 3))
    assert result["service"] is None


def test_service_id_within_known_ids_is_kept():
    result = filters.parse_order_filters(_args(service="2"), now=NOW, service_ids=(1, 2, 3))
    assert result["service"] == 2


def test_page_defaults_to_1_and_cannot_go_below_1():
    assert filters.parse_order_filters(_args(), now=NOW)["page"] == 1
    assert filters.parse_order_filters(_args(page="0"), now=NOW)["page"] == 1
    assert filters.parse_order_filters(_args(page="-5"), now=NOW)["page"] == 1


def test_active_filter_count_counts_each_changed_filter():
    base = filters.parse_order_filters(_args(), now=NOW)
    assert filters.active_filter_count(base) == 0

    changed = filters.parse_order_filters(
        _args(status=["Pending", "Assigned"], service="1", date="today", emergency="1"),
        now=NOW,
        service_ids=(1,),
    )
    # 2 statuses + 1 service + 1 date-mode-changed + 1 emergency = 5
    assert filters.active_filter_count(changed) == 5


def test_query_args_round_trips_every_non_default_filter():
    parsed = filters.parse_order_filters(
        _args(status=["Pending"], service="1", date="custom", **{"from": "2026-06-01"}, q="0300"),
        now=NOW,
        service_ids=(1,),
    )
    args = filters.query_args(parsed)
    assert args["status"] == ["Pending"]
    assert args["service"] == 1
    assert args["date"] == "custom"
    assert args["from"] == "2026-06-01"
    assert "to" not in args
    assert args["q"] == "0300"


def test_query_args_omits_default_values():
    parsed = filters.parse_order_filters(_args(), now=NOW)
    args = filters.query_args(parsed)
    assert args == {}


def test_query_args_overrides_win_over_parsed_values():
    parsed = filters.parse_order_filters(_args(), now=NOW)
    args = filters.query_args(parsed, page=3)
    assert args["page"] == 3
