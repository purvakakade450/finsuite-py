"""Net worth, rebalancing, XIRR, retirement risk test, tax saver, safety net, risk profile, screener, feedback."""
from datetime import date

import pytest

from app import screener, store, tools


# ------------------------------------------------------------------ net worth
def test_net_worth_adds_up_and_flags_risks():
    r = tools.calc_net_worth([{"name": "Flat", "category": "Real estate", "value": 8_000_000},
                              {"name": "Funds", "category": "Equity (stocks, funds)", "value": 1_000_000},
                              {"name": "Zero", "category": "Gold", "value": 0}],
                             [{"name": "Home loan", "category": "Home loan", "value": 3_000_000}])
    assert r["net_worth"] == 6_000_000 and r["total_assets"] == 9_000_000 and r["liquid_assets"] == 1_000_000
    assert r["categories"][0]["category"] == "Real estate" and abs(sum(c["pct"] for c in r["categories"]) - 100) < 1e-9
    assert "property" in r["insight"]
    assert tools.calc_net_worth([{"category": "Cash & bank", "value": 100}], [{"value": 500}])["net_worth"] == -400


def test_net_worth_rejects_empty_and_negative():
    with pytest.raises(ValueError):
        tools.calc_net_worth([], [])
    with pytest.raises(ValueError):
        tools.calc_net_worth([{"value": -5}], [])


# ------------------------------------------------------------------ rebalance
def test_rebalance_tells_what_to_buy_and_sell():
    r = tools.calc_rebalance({"Equity": 800_000, "Debt": 200_000}, {"Equity": 60, "Debt": 40})
    rows = {x["category"]: x for x in r["rows"]}
    assert round(rows["Equity"]["move"]) == -200_000 and rows["Equity"]["action"] == "sell"
    assert round(rows["Debt"]["move"]) == 200_000 and rows["Debt"]["action"] == "buy"
    assert "sell about" in r["insight"]


def test_rebalance_with_new_money_and_tolerance():
    r = tools.calc_rebalance({"Equity": 620_000, "Debt": 380_000}, {"Equity": 60, "Debt": 40}, tolerance=5)
    assert all(x["action"] == "ok" for x in r["rows"]) and "No change" in r["insight"]
    r = tools.calc_rebalance({"Equity": 700_000, "Debt": 300_000}, {"Equity": 60, "Debt": 40}, tolerance=1, new_money=500_000)
    rows = {x["category"]: x for x in r["rows"]}
    assert round(rows["Equity"]["move"]) == 200_000 and round(rows["Debt"]["move"]) == 300_000   # only buying


def test_rebalance_validates_targets():
    with pytest.raises(ValueError):
        tools.calc_rebalance({"Equity": 1}, {"Equity": 50, "Debt": 40})
    with pytest.raises(ValueError):
        tools.calc_rebalance({}, {"Equity": 100})


# ------------------------------------------------------------------ XIRR
def test_xirr_matches_a_known_return():
    r = tools.calc_xirr_return([{"date": date(2024, 1, 1), "amount": 100_000}], 110_000, as_of=date(2025, 1, 1))
    assert r["xirr_pct"] == pytest.approx(10.0, abs=0.2) and r["gain"] == 10_000 and r["absolute_return_pct"] == pytest.approx(10)


def test_xirr_with_several_investments_and_errors():
    flows = [{"date": date(2023, 1, 1), "amount": 50_000}, {"date": date(2024, 1, 1), "amount": 50_000}]
    r = tools.calc_xirr_return(flows, 130_000, as_of=date(2025, 1, 1))
    assert 10 < r["xirr_pct"] < 25 and r["invested"] == 100_000
    with pytest.raises(ValueError):
        tools.calc_xirr_return([{"date": date(2999, 1, 1), "amount": 1}], 1)
    with pytest.raises(ValueError):
        tools.calc_xirr_return([], 1)


# ------------------------------------------------------------------ retirement risk
RISK_ARGS = dict(current_age=30, retire_age=55, life_expectancy=85, monthly_expenses=50_000, current_corpus=500_000, monthly_investment=30_000)


def test_retirement_risk_is_repeatable_and_ordered():
    a = tools.calc_fire_risk(**RISK_ARGS, seed=7)
    b = tools.calc_fire_risk(**RISK_ARGS, seed=7)
    assert a["success_pct"] == b["success_pct"] and 0 <= a["success_pct"] <= 100
    assert a["bad_case_at_retirement"] <= a["median_at_retirement"] <= a["good_case_at_retirement"]
    assert a["bands"][0]["age"] == 30 and a["bands"][-1]["age"] == 85


def test_more_saving_means_better_odds():
    poor = tools.calc_fire_risk(**{**RISK_ARGS, "monthly_investment": 5_000}, seed=1)
    rich = tools.calc_fire_risk(**{**RISK_ARGS, "monthly_investment": 120_000}, seed=1)
    assert rich["success_pct"] > poor["success_pct"] and rich["success_pct"] > 90
    assert rich["verdict"] == "Strong" and poor["verdict"] == "At risk"


def test_coast_and_barista_numbers():
    r = tools.calc_fire_risk(**RISK_ARGS, part_time_income=20_000, seed=3)
    assert r["coast_number"] < r["fire_number"] and r["barista_number"] < r["fire_number"] and r["barista_saving"] > 0
    assert not r["coast_reached"]
    big = tools.calc_fire_risk(**{**RISK_ARGS, "current_corpus": r["fire_number"]}, seed=3)
    assert big["coast_reached"] and "Coast FIRE" in big["insight"]
    with pytest.raises(ValueError):
        tools.calc_fire_risk(**{**RISK_ARGS, "retire_age": 20})


# ------------------------------------------------------------------ tax saver
def test_tax_saver_shows_room_and_savings():
    r = tools.calc_tax_saver(1_500_000, sec80c=50_000)
    sec = {x["key"]: x for x in r["sections"]}
    assert sec["sec80c"]["remaining"] == 100_000 and sec["nps_80ccd1b"]["remaining"] == 50_000
    assert r["extra_tax_saved"] > 0 and r["old_tax_if_full"] < r["old_tax_now"]
    full = tools.calc_tax_saver(1_500_000, sec80c=150_000, nps_80ccd1b=50_000)
    assert full["extra_tax_saved"] == 0 and "full 80C and NPS" in full["insight"]
    assert tools.calc_tax_saver(1_500_000, sec80c=999_999)["sections"][0]["over_limit"]


# ------------------------------------------------------------------ safety net
def test_safety_net_numbers():
    r = tools.calc_safety_net(50_000, savings=100_000, annual_income=1_200_000, age=32, dependents=2, loans=2_000_000, metro=True)
    assert r["emergency_fund"]["months_needed"] == 8 and r["emergency_fund"]["gap"] == 300_000
    assert r["life_cover"]["multiple"] == 15 and r["life_cover"]["needed"] == 15 * 1_200_000 + 2_000_000
    assert r["health_cover"]["needed"] == 1_000_000 and "term life cover" in r["insight"]


def test_safety_net_no_dependants_and_complete_plan():
    r = tools.calc_safety_net(30_000, savings=900_000, annual_income=800_000, age=28, dependents=0, loans=0,
                              existing_health_cover=1_000_000, metro=True)
    assert r["life_cover"]["needed"] == 0 and "complete" in r["insight"]
    assert tools.calc_safety_net(30_000, job_type="self_employed")["emergency_fund"]["months_needed"] == 9
    with pytest.raises(ValueError):
        tools.calc_safety_net(0)


# ------------------------------------------------------------------ risk profile
def test_risk_profile_extremes_and_validation():
    assert tools.calc_risk_profile([1] * 8)["profile"] == "Conservative"
    assert tools.calc_risk_profile([4] * 8)["profile"] == "Aggressive"
    mid = tools.calc_risk_profile([3, 2, 3, 3, 2, 3, 2, 3])
    assert sum(mid["mix"].values()) == 100 and mid["score"] == 21 and mid["profile"] == "Moderate"
    with pytest.raises(ValueError):
        tools.calc_risk_profile([1, 2])
    with pytest.raises(ValueError):
        tools.calc_risk_profile([5] * 8)


# ------------------------------------------------------------------ screener
FAKE = [
    {"symbol": "AAA", "name": "A Ltd", "sector": "Technology", "price": 100, "pe": 15, "pb": 2, "roe": 30, "debt_to_equity": 0.1, "dividend_yield": 2.5, "profit_margin": 20, "revenue_growth": 12, "market_cap_cr": 500000, "from_high_pct": -5},
    {"symbol": "BBB", "name": "B Ltd", "sector": "Financial Services", "price": 200, "pe": 30, "pb": 5, "roe": 12, "debt_to_equity": 2.0, "dividend_yield": 0.5, "profit_margin": 8, "revenue_growth": 5, "market_cap_cr": 900000, "from_high_pct": -20},
    {"symbol": "CCC", "name": "C Ltd", "sector": "Technology", "price": 50, "pe": None, "pb": 1, "roe": 25, "debt_to_equity": None, "dividend_yield": 3, "profit_margin": 15, "revenue_growth": 20, "market_cap_cr": 100000, "from_high_pct": -50},
]


@pytest.fixture()
def fake_screener(monkeypatch):
    monkeypatch.setitem(screener._state, "rows", list(FAKE))
    monkeypatch.setitem(screener._state, "updated", 9e12)
    return screener


def test_screen_presets_and_filters(fake_screener):
    q = screener.run_screen(preset="quality")
    assert [r["symbol"] for r in q["matches"]] == ["AAA"]                 # CCC has no debt figure, so it cannot pass
    assert {r["symbol"] for r in screener.run_screen(filters={"min_dividend_yield": 2})["matches"]} == {"AAA", "CCC"}
    assert screener.run_screen(sector="Technology")["count"] == 2
    assert screener.run_screen(sort_by="roe")["matches"][0]["symbol"] == "AAA"
    assert screener.run_screen(sort_by="pe", descending=False)["matches"][-1]["symbol"] == "CCC"   # blanks go last


def test_screen_rejects_unknown_names(fake_screener):
    for bad in ({"preset": "nope"}, {"filters": {"min_x": 1}}, {"sort_by": "colour"}):
        with pytest.raises(ValueError):
            screener.run_screen(**bad)


def test_screener_values_are_cleaned(monkeypatch):
    class Info:
        def __init__(self, s): pass
        info = {"currentPrice": 100, "fiftyTwoWeekHigh": 125, "returnOnEquity": 0.2, "debtToEquity": 50, "marketCap": 1e12, "trailingPE": float("nan"), "shortName": "X"}
    monkeypatch.setattr(screener.yf, "Ticker", Info)
    r = screener._fetch_one("X")
    assert r["roe"] == 20 and r["debt_to_equity"] == 0.5 and r["market_cap_cr"] == 100000 and r["pe"] is None and r["from_high_pct"] == -20


def test_screener_keeps_old_data_when_a_refresh_returns_nothing(monkeypatch, fake_screener):
    monkeypatch.setattr(screener, "_fetch_one", lambda s: None)
    assert screener.refresh() == 0 and len(screener._state["rows"]) == 3


# ------------------------------------------------------------------ API
def test_endpoints(client, fake_screener):
    assert client.post("/tools/net-worth", json={"assets": [{"category": "Gold", "value": 100}], "liabilities": []}).json()["net_worth"] == 100
    assert client.post("/tools/net-worth", json={"assets": [], "liabilities": []}).status_code == 422
    r = client.post("/tools/rebalance", json={"holdings": {"Equity": 100}, "targets": {"Equity": 50, "Debt": 50}}).json()
    assert r["rows"][0]["action"] in ("sell", "ok")
    assert client.post("/tools/xirr", json={"flows": [{"date": "2024-01-01", "amount": 1000}], "current_value": 1200}).json()["gain"] == 200
    assert client.post("/goals/fire-risk", json={**RISK_ARGS, "runs": 300}).json()["verdict"] in ("Strong", "Fair", "At risk")
    assert client.post("/tools/tax-saver", json={"gross_income": 1_200_000}).json()["sections"][0]["limit"] == 150_000
    assert client.post("/tools/safety-net", json={"monthly_expenses": 40000}).json()["emergency_fund"]["months_needed"] == 6
    qs = client.get("/tools/risk-questions").json()["questions"]
    assert len(qs) == 8 and all(len(q["options"]) == 4 for q in qs)
    assert client.post("/tools/risk-profile", json={"answers": [2] * 8}).json()["profile"]
    assert client.get("/screener/presets").json()["universe"] == 50
    run = client.post("/screener/run", json={"preset": "value"}).json()
    assert run["universe"] == 3 and "Yahoo" in run["note"]
    assert client.post("/screener/run", json={"preset": "zzz"}).status_code == 422


def test_visits_and_feedback(client):
    a = client.post("/site/visit").json()["visits"]
    assert client.post("/site/visit").json()["visits"] == a + 1 and client.get("/site/visits").json()["visits"] == a + 1
    assert client.post("/feedback", json={"message": "Nice site", "rating": 5, "page": "networth"}).json() == {"ok": True}
    assert client.post("/feedback", json={"message": "x"}).status_code == 422
    assert client.post("/feedback", json={"message": "fine", "rating": 9}).status_code == 422
    with store.db() as conn:
        assert conn.execute("SELECT COUNT(*) c FROM feedback WHERE message='Nice site'").fetchone()["c"] == 1


def test_networth_can_be_saved_to_an_account(client, user):
    r = client.put("/user/data/networth", json={"value": {"assets": [], "history": []}}, headers=user["headers"])
    assert r.status_code == 200
