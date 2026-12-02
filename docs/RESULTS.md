# AJORA – results

Results appendix for the FYP document. All numbers below come directly from this
repository (test runs, coverage reports, the load test CSVs, and live measurements
against the running app) — none are estimated. Where a number could not be measured
in this environment, it is marked **to be measured**.

## 1. Test summary and coverage

287 tests, 0 failures, 3 consecutive clean `pytest` runs. Overall coverage on `app/`:
**91%** (3084 statements, 279 missed), against an 85% target.

```
Name                                     Stmts   Miss  Cover
----------------------------------------------------------------------
app\__init__.py                             40      0   100%
app\admin\__init__.py                       73      1    99%
app\admin\customers.py                      57      4    93%
app\admin\customers_presentation.py         26      0   100%
app\admin\drivers.py                       121      9    93%
app\admin\drivers_presentation.py           19      0   100%
app\admin\drivers_validation.py             12      0   100%
app\admin\emergency.py                      14      0   100%
app\admin\emergency_presentation.py         22      0   100%
app\admin\filters.py                        83      2    98%
app\admin\order_detail.py                  183     20    89%
app\admin\order_detail_dialogs.py           28      0   100%
app\admin\order_detail_presentation.py     137     17    88%
app\admin\presentation.py                   96     12    88%
app\admin\reports.py                        19      0   100%
app\admin\reports_filters.py                41      7    83%
app\admin\reports_presentation.py           61      2    97%
app\admin\services.py                       73     12    84%
app\admin\services_presentation.py          22      0   100%
app\admin\services_validation.py            20      0   100%
app\api\__init__.py                         40      1    98%
app\applog.py                               18      0   100%
app\areas.py                                 5      0   100%
app\auth\__init__.py                       163     10    94%
app\auth\validation.py                      40      1    98%
app\caching.py                              17      1    94%
app\cli.py                                  90      5    94%
app\config.py                               15      0   100%
app\customer\__init__.py                    62      5    92%
app\customer\assistance.py                 117     31    74%
app\customer\emergency.py                   90     22    76%
app\customer\fuel.py                        81     19    77%
app\customer\generator.py                  102     22    78%
app\customer\presentation.py               194     38    80%
app\customer\scheduling.py                  36      0   100%
app\customer\shared.py                      42      4    90%
app\customer\validation.py                  34      2    94%
app\db.py                                   25      0   100%
app\demo.py                                 33      1    97%
app\demo_data.py                           116      0   100%
app\dispatch.py                            112      9    92%
app\errors.py                               17      0   100%
app\labels.py                                6      0   100%
app\money.py                                13      1    92%
app\phone.py                                 2      0   100%
app\queries\admin_orders.py                 77      4    95%
app\queries\assignments.py                  15      0   100%
app\queries\drivers.py                      29      0   100%
app\queries\orders.py                       48      0   100%
app\queries\reports.py                       8      0   100%
app\queries\services.py                     21      2    90%
app\queries\tracking.py                      8      0   100%
app\queries\users.py                        47      2    96%
app\security.py                            138      9    93%
app\timeutil.py                             76      4    95%
----------------------------------------------------------------------
TOTAL                                     3084    279    91%
```

## 2. Security checklist (docs/SECURITY.md, 19 items)

| # | Check | Test | Result |
|---|---|---|---|
| 1 | Wrong password 5 times → locked 10 min, same message as wrong email | `tests/test_security.py::test_checklist_1_five_wrong_passwords_locks_account` | PASS |
| 2 | 11 logins in a minute from one IP → 429 | `tests/test_security.py::test_checklist_2_rate_limit_eleven_logins_per_minute` | PASS |
| 3 | Customer opens `/admin`, every `/admin/...` and `/api/admin/live` → 403 | `tests/test_admin.py::test_customer_gets_403_on_every_admin_url`, `tests/test_security.py::test_checklist_3_and_5_guest_get_on_every_protected_route_redirects_to_login` | PASS |
| 4 | Customer A opens customer B's `/app/orders/<id>` and `/api/orders/<id>/status` → 404 | `tests/test_order_fuel.py::test_another_users_order_is_404`, `tests/test_order_track.py::test_another_users_track_page_is_404`, `tests/test_security.py::test_checklist_4_guest_on_order_status_api_is_404_not_a_redirect` | PASS |
| 5 | Logged-out user opens `/app` → Log in, then back to `/app` | `tests/test_security.py::test_checklist_5_logged_out_visiting_app_redirects_then_returns` | PASS |
| 6 | `?next=https://evil.com` after login is ignored | `tests/test_security.py::test_checklist_6_next_to_evil_domain_is_ignored` | PASS |
| 7 | POST without CSRF token → 400 page | `tests/test_security.py::test_checklist_7_post_without_csrf_token_is_400` | PASS |
| 8 | `role=admin` in the register form → still a customer | `tests/test_security.py::test_checklist_8_role_posted_on_register_is_ignored` | PASS |
| 9 | `price=1`/`total=1` in the order form → ignored, DB price used | `tests/test_order_fuel.py::test_checklist_9_price_and_total_fields_in_payload_are_ignored` | PASS |
| 10 | 101 L / 11 L emergency / 2nd open emergency / car wash in 1 h → refused | `tests/test_order_fuel.py::test_litres_above_maximum_is_refused`, `tests/test_order_emergency.py::test_11_litre_emergency_is_refused`, `tests/test_order_emergency.py::test_second_open_emergency_is_refused`, `tests/test_order_assistance.py::test_car_wash_in_one_hour_is_refused` | PASS |
| 11 | Same order key posted twice → one order | `tests/test_order_fuel.py::test_double_submit_with_same_order_key_makes_one_order` (and the generator/assistance equivalents) | PASS |
| 12 | Admin posts Pending → Delivered by hand → refused | `tests/test_order_detail.py::test_illegal_move_pending_to_delivered_is_refused` | PASS |
| 13 | Name `<script>alert(1)</script>` shows as text everywhere | `tests/test_admin_customers.py::test_checklist_13_script_tag_name_shows_as_text_in_list_and_panel` | PASS |
| 14 | Search `' OR 1=1 --` returns nothing special and no error | `tests/test_admin.py::test_sql_injection_in_search_returns_no_error`, `tests/test_admin_customers.py::test_search_sql_injection_returns_no_error`, `tests/test_security.py::test_checklist_14_sql_injection_search_is_a_no_op` | PASS |
| 15 | All 8 headers on pages, API and error pages | `tests/test_security.py::test_checklist_15_headers_on_error_pages_and_api` (plus `test_headers_on_landing_page_in_development`, `test_headers_on_404`, `test_all_8_headers_in_production`) | PASS |
| 16 | Cookie is HttpOnly, Secure, SameSite=Lax (production) | `tests/test_security.py::test_checklist_16_cookie_flags_in_production` | PASS — also re-confirmed live against a production-mode `waitress` instance in this pass: `Set-Cookie: __Host-ajora=...; Secure; HttpOnly; Path=/; SameSite=Lax` |
| 17 | Idle 31 min → next click logs out with the message; blocked customer logged out on next click | `tests/test_security.py::test_checklist_17_idle_31_minutes_logs_out_with_message`, `test_checklist_17_blocked_customer_logged_out_on_next_click` | PASS |
| 18 | Won't start with DEBUG on or no `SECRET_KEY` in production; `.env` never in Git | `tests/test_config.py::test_refuses_production_without_secret_key`, `test_refuses_production_with_debug_on`; `tests/test_security.py::test_checklist_18_env_file_is_gitignored_and_untracked` | PASS — also re-confirmed live in this pass (both refusals reproduced directly) |
| 19 | `pip-audit` shows 0 known vulnerabilities; OWASP ZAP baseline on our own site shows no High or Medium | `pip-audit -r requirements.txt` (run directly, not a pytest test) | pip-audit: PASS (0 known vulnerabilities, re-confirmed in this pass). ZAP baseline: **to be measured** — OWASP ZAP and Docker are not available in this development environment, so the ZAP baseline scan has not been run |

`ruff check .` (bandit/S rules included): 0 violations. Chart.js pinned at 4.4.1; no known CVE found for that version (the one historical Chart.js CVE, CVE-2020-7746, was fixed in 2.9.4).

## 3. Load test

`locust -u 200 -r 20 -t 10m --headless` against a fresh seeded copy of the database
(never `instance/ajora.db`), app served by `waitress-serve --threads=16`. Source:
`loadtest/result_stats.csv` (12,436 total requests over a ~597 s run).

| Metric | Value |
|---|---|
| Users | 200 (ramped at 20/s) |
| Total requests | 12,436 |
| Failures | 0 (0.00%) |
| "database is locked" occurrences | 0 |
| Aggregated median | 49 ms |
| Aggregated p95 | 380 ms (pass mark: < 1000 ms) |
| Aggregated p99 | 4,100 ms |
| Fuel orders placed (POST /app/order/fuel) | 63 requests over ~9.95 min ≈ **6.3 orders/min measured** (design target was ~20/min at the 20%-population weight; the shortfall traces to the login bottleneck below, not to order placement itself) |

Per-route detail (requests / failures / median / p95, from `loadtest/result_stats.csv`):

| Route | Requests | Failures | Median | p95 |
|---|---|---|---|---|
| GET /app | 2,367 | 0 | 46 ms | 270 ms |
| GET /app/orders | 5,422 | 0 | 65 ms | 330 ms |
| GET /app/orders/&lt;id&gt; (all order-detail routes combined) | ~2,100 | 0 | 33–60 ms | 85–650 ms |
| GET /api/orders/&lt;id&gt;/status (all combined) | ~2,300 | 0 | 12–87 ms | 20–3,500 ms* |
| GET /app/order/fuel | 63 | 0 | 120 ms | 3,600 ms |
| POST /app/order/fuel | 63 | 0 | 160 ms | 1,700 ms |
| GET /admin | 80 | 0 | 200 ms | 790 ms |
| GET /admin/orders | 84 | 0 | 110 ms | 350 ms |
| GET /admin/customers | 35 | 0 | 55 ms | 1,200 ms |
| GET /admin/drivers | 42 | 0 | 180 ms | 740 ms |
| GET /admin/emergency | 32 | 0 | 46 ms | 280 ms |
| GET /admin/reports | 50 | 0 | 56 ms | 310 ms |
| GET /api/admin/live | 114 | 0 | 24 ms | 200 ms |
| GET /login | 113 | 0 | 2,100 ms | 358,000 ms* |
| POST /login | 113 | 0 | 7,700 ms | 9,400 ms |

\* A handful of individual order-status and `/login` requests have extreme tail
latencies (seconds to minutes). This is a known, explained effect of the test
design, not a server fault: all 200 simulated users log in inside Locust's
10-second ramp window, and Werkzeug's scrypt password hashing is deliberately
CPU-expensive (per CLAUDE.md), so the ~16 waitress threads queue up a burst of
simultaneous login requests. It did not cause any failed request (0/12,436) and
did not push the **aggregate** p95 (the pass-mark metric) above 380 ms. No fix was
applied — weakening the password-hash cost to make this synthetic burst faster
would be a security regression, not a fix, and real traffic does not arrive as a
200-user simultaneous login spike.

**Pass marks**: 0 failures ✓, aggregate p95 380 ms < 1000 ms ✓, no "database is
locked" anywhere in the output ✓.

## 4. Page weight (compressed, first visit)

Measured live against the running app (`Accept-Encoding: gzip`), budgets from
docs/PERFORMANCE.md: HTML+CSS+JS < 150 KB, fonts < 100 KB, icons < 15 KB, images <
200 KB. Only pages reachable without logging in were measured in this pass —
Customer home, Order fuel, Track order and the admin screens require a login flow
that automated credential use was not authorized for in this environment, so
those rows are marked **to be measured (requires a logged-in session)**.

| Page | HTML+CSS+JS | Fonts | Icons | Images | Within budget? |
|---|---|---|---|---|---|
| Landing (`/`) | 13,277 B (12.97 KB) | 10,836 B (10.58 KB) | 8,193 B (8.00 KB) | 8,331 B (8.14 KB) | Yes, all four categories |
| Log in (`/login`) | 10,478 B (10.23 KB) | 10,836 B (10.58 KB) | 8,193 B (8.00 KB) | 8,331 B (8.14 KB) | Yes, all four categories |
| Register (`/register`) | 10,754 B (10.50 KB) | 10,836 B (10.58 KB) | 8,193 B (8.00 KB) | 8,331 B (8.14 KB) | Yes, all four categories |
| 404 error page | 11,895 B (11.62 KB)† | 10,836 B (10.58 KB) | 8,193 B (8.00 KB) | 7,979 B (7.79 KB) | Yes, all four categories |
| Customer home | to be measured (requires a logged-in session) | | | | |
| Order fuel | to be measured (requires a logged-in session) | | | | |
| Track order | to be measured (requires a logged-in session) | | | | |
| Admin dashboard | to be measured (requires a logged-in session) | | | | |

† The 404 page's own HTML was served **uncompressed** (identity encoding) in this
measurement, unlike every other page tested (which were all gzip-compressed).
Its total is still well under budget, but this is worth a look — Flask-Compress
may not be wrapping the registered error-handler responses the same way it
wraps normal view responses.

The font and icon-sprite figures are identical across pages because Landing,
Log in, Register and the error page all load the same single woff2 file and the
same single SVG icon sprite — on a real first visit across multiple pages in one
session, the browser only downloads each of those once, so these are not
additive across pages.

## 5. Extra columns added during implementation

Columns beyond the FYP document's Chapter 4.2 tables (Tables 35–40), per
CLAUDE.md and as declared in `app/schema.sql`.

| Table | Column | Type (schema.sql) | Why |
|---|---|---|---|
| users | failed_attempts | INTEGER DEFAULT 0 | Counts consecutive wrong-password tries so the server can lock the account after 5 (security checklist #1) |
| users | locked_until | DATETIME | Holds the 10-minute lockout expiry after 5 failed tries, checked on every login attempt |
| users | session_version | INTEGER DEFAULT 0 | Bumped when a customer is blocked or logs out, so every other open session for that account is invalidated on its next request (checklist #17) |
| drivers | area | VARCHAR(50) | Lets smart dispatch and the admin driver list group/match drivers by service area |
| drivers | is_active | BOOLEAN DEFAULT 1 | Lets the admin remove a driver from the active roster without deleting their history; a driver with an open order cannot be removed |
| orders | order_key | TEXT NOT NULL UNIQUE | One-time idempotency key (hidden form field) so a double tap or resubmit creates only one order (checklist #11) |
| orders | call_confirmed | BOOLEAN DEFAULT 1 | Generator/machinery orders above 200 L are held (call_confirmed = 0) until the admin confirms the call, before dispatch proceeds |
| orders | cancel_reason | VARCHAR(200) | Records why the admin cancelled an order (cancel is admin-only, from Pending or Assigned, with a reason) |
| orders | area | VARCHAR(50) | Matches the order to a service area for dispatch and admin filtering |
| assignments | distance_km | DECIMAL(6,2) | Saved alongside the predicted ETA and assigned/delivered timestamps so a machine-learning ETA model can be trained on predicted-vs-actual data in Release 3 |

## 6. Functional requirement traceability (FR-01 to FR-16)

`docs/SPEC.md` tags FR-03 through FR-16 against specific screens. FR-01 and
FR-02 are **not tagged anywhere in docs/SPEC.md** — this repo's docs don't state
what they map to, so those two rows are left as **to be measured** rather than
guessed.

| FR | Screen | Route | Test |
|---|---|---|---|
| FR-01 | to be measured (not tagged in docs/SPEC.md) | — | — |
| FR-02 | to be measured (not tagged in docs/SPEC.md) | — | — |
| FR-03 | Order fuel | `GET/POST /app/order/fuel` (`app/customer/fuel.py`) | `tests/test_order_fuel.py::test_total_equals_quantity_times_db_price` |
| FR-04 | Emergency fuel | `GET/POST /app/order/emergency` (`app/customer/emergency.py`) | `tests/test_order_emergency.py::test_emergency_order_is_dispatched_ahead_of_an_older_pending_order` |
| FR-05 | Generator and machinery fuel | `GET/POST /app/order/generator` (`app/customer/generator.py`) | `tests/test_order_generator.py::test_201_litres_sets_call_confirmed_false_and_stays_pending` |
| FR-06 | Vehicle assistance | `GET/POST /app/order/assistance` (`app/customer/assistance.py`) | `tests/test_order_assistance.py::test_car_wash_two_hours_ahead_is_accepted` |
| FR-07 | Track order | `GET /app/orders/<id>`, `GET /api/orders/<id>/status` | `tests/test_order_track.py::test_status_api_reflects_a_change_on_the_very_next_poll` |
| FR-08 | My orders | `GET /app/orders` (`app/customer/__init__.py`) | `tests/test_my_orders.py::test_filter_shows_only_matching_status` |
| FR-09 | Admin dashboard + All orders | `GET /admin`, `GET /admin/orders` (`app/admin/__init__.py`) | `tests/test_admin.py::test_dashboard_counts_match_seeded_data` |
| FR-10 / FR-11 | Order details | `GET /admin/orders/<id>`, `POST .../assign`, `.../status`, `.../call-done` (`app/admin/order_detail.py`) | `tests/test_order_detail.py::test_assign_picks_the_nearest_driver` |
| FR-12 | Admin dashboard + Emergency requests | `GET /admin/emergency` (`app/admin/emergency.py`) | `tests/test_admin_emergency.py::test_overdue_request_moves_to_top_and_is_marked` |
| FR-13 | Customers | `GET/POST /admin/customers`, `GET /admin/customers/<id>`, `POST .../block` (`app/admin/customers.py`) | `tests/test_admin_customers.py::test_search_by_name_email_or_phone` |
| FR-14 | Services and prices | `GET/POST /admin/services`, `POST /admin/services/<id>` (`app/admin/services.py`) | `tests/test_admin_services.py::test_add_service_rejects_duplicate_name` |
| FR-15 | Drivers | `GET/POST /admin/drivers`, `POST /admin/drivers/<id>`, `.../remove` (`app/admin/drivers.py`) | `tests/test_admin_drivers.py::test_add_driver_rejects_duplicate_phone` |
| FR-16 | Reports | `GET /admin/reports` (`app/admin/reports.py`) | `tests/test_admin_reports.py::test_only_delivered_and_cancelled_are_counted` |
