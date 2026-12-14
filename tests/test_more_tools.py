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


# ------------------------------------------------------------------ salary
def test_salary_breakdown_adds_up_to_the_ctc():
    r = tools.calc_salary(1_200_000, include_gratuity=True, variable_pay=100_000)
    parts = {c["name"]: c["year"] for c in r["components"]}
    assert sum(parts.values()) == pytest.approx(1_200_000)
    assert parts["Basic pay"] == 480_000 and parts["Employer PF (inside your CTC, goes to your PF account)"] == 21_600   # capped at 15,000 a month
    assert r["gross_salary"] == pytest.approx(1_200_000 - 21_600 - 480_000 * 0.0481)


def test_salary_take_home_and_regime_choice():
    r = tools.calc_salary(1_800_000)
    for k in ("new", "old"):
        assert r[k]["take_home_month"] == pytest.approx(r[k]["take_home_year"] / 12) and 0 < r[k]["take_home_year"] < 1_800_000
    assert r["better"] in ("new", "old") and "reaches your bank account" in r["insight"]
    full = tools.calc_salary(1_800_000, pf_on_full_basic=True)
    assert full["employee_pf"] == pytest.approx(720_000 * 0.12) and full["employee_pf"] > r["employee_pf"]
    low = tools.calc_salary(500_000)
    assert low["new"]["tax"] == 0                          # rebate 87A


def test_salary_rejects_impossible_packages():
    with pytest.raises(ValueError):
        tools.calc_salary(0)
    with pytest.raises(ValueError):
        tools.calc_salary(1_000_000, basic_pct=60, hra_pct_of_basic=60, variable_pay=300_000)
    with pytest.raises(ValueError):
        tools.calc_salary(1_000_000, basic_pct=5)


# ------------------------------------------------------------------ debt payoff
DEBTS = [{"name": "Card", "balance": 50_000, "rate": 36, "min_payment": 2_500},
         {"name": "Car loan", "balance": 300_000, "rate": 9, "min_payment": 8_000},
         {"name": "Phone", "balance": 20_000, "rate": 15, "min_payment": 1_500}]


def test_avalanche_never_costs_more_than_snowball_and_extra_helps():
    r = tools.calc_debt_payoff(DEBTS, extra_monthly=5_000)
    av, sn, mn = r["plans"]["avalanche"], r["plans"]["snowball"], r["plans"]["minimum"]
    assert av["finished"] and sn["finished"] and mn["finished"]
    assert av["total_interest"] <= sn["total_interest"] + 0.5
    assert av["months"] < mn["months"] and av["total_interest"] < mn["total_interest"]
    assert av["curve"][0] == 370_000 and av["curve"][-1] == pytest.approx(0, abs=1)
    assert {o["name"] for o in av["order"]} == {"Card", "Car loan", "Phone"}


def test_payoff_order_follows_the_strategy():
    r = tools.calc_debt_payoff(DEBTS, extra_monthly=20_000)
    assert r["plans"]["avalanche"]["order"][0]["name"] == "Card"          # highest rate (and it is also the 2nd smallest)
    assert r["plans"]["snowball"]["order"][0]["name"] == "Phone"          # smallest balance


def test_single_debt_matches_the_emi_formula():
    # 100,000 at 12% with 10,000 a month: n = -ln(1 - P*r/pay) / ln(1+r)
    import math
    r = tools.calc_debt_payoff([{"name": "Loan", "balance": 100_000, "rate": 12, "min_payment": 10_000}])
    assert r["plans"]["avalanche"]["months"] == math.ceil(-math.log(1 - 100_000 * 0.01 / 10_000) / math.log(1.01))


def test_payoff_rejects_payments_that_never_clear_the_debt():
    with pytest.raises(ValueError, match="does not even cover"):
        tools.calc_debt_payoff([{"name": "Card", "balance": 100_000, "rate": 36, "min_payment": 1_000}])
    with pytest.raises(ValueError):
        tools.calc_debt_payoff([])


# ------------------------------------------------------------------ compare funds
def _fund(start_nav, monthly_growth, months=90, shake=0.0):
    from datetime import date, timedelta
    rows, nav, d = [], start_nav, date(2018, 1, 1)
    for i in range(months * 21):
        if i and i % 21 == 0:
            nav *= 1 + monthly_growth + (shake if (i // 21) % 7 == 0 else 0)
        rows.append({"date": d + timedelta(days=int(i * 30 / 21)), "nav": nav})
    return rows


@pytest.fixture()
def fake_funds(monkeypatch):
    from app import mf
    data = {1: _fund(10, 0.010), 2: _fund(50, 0.007, shake=-0.05), 3: _fund(20, 0.012)}
    names = {1: "Steady Fund", 2: "Bumpy Fund", 3: "Fast Fund"}
    monkeypatch.setattr(mf, "fund_history", lambda c: {"meta": {"scheme_name": names[c], "fund_house": "X", "scheme_category": "Equity"}, "rows": data[c]})
    return mf


def test_compare_funds_metrics(fake_funds):
    r = fake_funds.compare_funds([1, 2, 3], years=5)
    by = {f["code"]: f for f in r["funds"]}
    assert by[3]["window_cagr"] > by[1]["window_cagr"] > by[2]["window_cagr"]
    assert abs(by[2]["max_drawdown_pct"]) > abs(by[1]["max_drawdown_pct"]) and by[2]["volatility_pct"] > by[1]["volatility_pct"]
    assert by[1]["growth_of_10000"] > 10_000 and by[1]["rolling_3y"]["loss_pct"] == 0 and by[1]["rolling_3y"]["average"] > 0
    assert by[1]["window_cagr"] == pytest.approx(((1.010) ** 12 - 1) * 100, rel=0.05)
    assert r["chart"]["funds"]["1"][0] == 10_000 and len(r["chart"]["dates"]) >= 55
    assert "Fast Fund" in r["insight"] and ("Steady Fund" in r["insight"] or "fell the least" in r["insight"])


def test_compare_funds_validation(fake_funds):
    for bad in ([1], [1, 1], [1, 2, 3, 4, 5]):
        with pytest.raises(ValueError):
            fake_funds.compare_funds(bad)
    with pytest.raises(ValueError):
        fake_funds.compare_funds([1, 2], years=20)


def test_new_endpoints(client, fake_funds):
    assert client.post("/tools/salary", json={"ctc": 1_200_000}).json()["better"] in ("new", "old")
    assert client.post("/tools/salary", json={"ctc": -1}).status_code == 422
    assert client.post("/tools/debt-payoff", json={"debts": DEBTS, "extra_monthly": 3000}).json()["best"] in ("avalanche", "snowball")
    assert client.post("/tools/debt-payoff", json={"debts": []}).status_code == 422
    assert client.post("/mf/compare", json={"codes": [1, 3], "years": 3}).json()["funds"][0]["name"] == "Steady Fund"
    assert client.post("/mf/compare", json={"codes": [1]}).status_code == 422
