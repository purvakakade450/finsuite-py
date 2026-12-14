"""
More planning tools: net worth, rebalancing, real return (XIRR), a retirement
risk test (Monte Carlo), a tax-saving checker, a safety-net (emergency fund and
insurance) calculator and a risk-profile questionnaire.

Pure functions with no network calls. Insurance and risk-profile figures are
rules of thumb for learning, not advice.
"""
from __future__ import annotations

from datetime import date

import numpy as np

from . import mf
from .planning import CAPS, calc_income_tax

LAKH = 100_000


# ---------------------------------------------------------------------------
# Net worth
# ---------------------------------------------------------------------------
ASSET_CATEGORIES = ["Cash & bank", "Equity (stocks, funds)", "Debt (FD, PPF, EPF, bonds)", "Gold", "Real estate", "Other"]
LIABILITY_CATEGORIES = ["Home loan", "Car loan", "Personal / education loan", "Credit card", "Other"]
INVESTABLE = ["Cash & bank", "Equity (stocks, funds)", "Debt (FD, PPF, EPF, bonds)", "Gold"]


def _items(rows: list[dict], what: str) -> list[dict]:
    out = []
    for r in rows:
        value = float(r.get("value", 0))
        if value < 0:
            raise ValueError(f"{what} amounts must not be negative")
        if value:
            out.append({"name": str(r.get("name") or "").strip()[:60], "category": str(r.get("category") or "Other"), "value": value})
    return out


def calc_net_worth(assets: list[dict], liabilities: list[dict]) -> dict:
    assets, liabilities = _items(assets, "asset"), _items(liabilities, "loan")
    if not assets and not liabilities:
        raise ValueError("add at least one asset or loan")
    total_assets = sum(a["value"] for a in assets)
    total_debt = sum(l["value"] for l in liabilities)
    net = total_assets - total_debt

    by_cat: dict[str, float] = {}
    for a in assets:
        by_cat[a["category"]] = by_cat.get(a["category"], 0) + a["value"]
    categories = [{"category": c, "value": v, "pct": v / total_assets * 100 if total_assets else 0}
                  for c, v in sorted(by_cat.items(), key=lambda kv: -kv[1])]
    liquid = sum(v for c, v in by_cat.items() if c in INVESTABLE)
    ratio = total_debt / total_assets * 100 if total_assets else None

    if net < 0:
        insight = f"You owe ₹{-net:,.0f} more than you own. Paying down the loan with the highest interest rate first is the fastest way out."
    else:
        insight = f"After paying every loan you would still have ₹{net:,.0f}."
        if ratio is not None and ratio > 50:
            insight += f" Loans are {ratio:.0f}% of what you own, which is high; a drop in prices would hurt."
        elif total_assets and by_cat.get("Real estate", 0) / total_assets > 0.6:
            insight += " More than 60% of your wealth is property, which is hard to sell quickly. Some money in easy-to-sell investments gives you choices."
    return {"total_assets": total_assets, "total_liabilities": total_debt, "net_worth": net, "liquid_assets": liquid,
            "debt_to_assets_pct": ratio, "categories": categories, "assets": assets, "liabilities": liabilities, "insight": insight}


# ---------------------------------------------------------------------------
# Rebalancing
# ---------------------------------------------------------------------------
def calc_rebalance(holdings: dict[str, float], targets: dict[str, float], tolerance: float = 5, new_money: float = 0) -> dict:
    holdings = {k: float(v) for k, v in holdings.items() if float(v) > 0}
    targets = {k: float(v) for k, v in targets.items() if float(v) > 0}
    if not holdings:
        raise ValueError("enter the current value of at least one asset class")
    if abs(sum(targets.values()) - 100) > 0.5:
        raise ValueError(f"target percentages must add up to 100 (they add up to {sum(targets.values()):g})")
    if new_money < 0 or tolerance < 0:
        raise ValueError("new money and tolerance must not be negative")
    total = sum(holdings.values())
    new_total = total + new_money
    rows = []
    for cls in sorted(set(holdings) | set(targets), key=lambda c: -(holdings.get(c, 0))):
        now, tgt = holdings.get(cls, 0.0), targets.get(cls, 0.0)
        cur_pct = now / total * 100
        move = tgt / 100 * new_total - now                       # positive = buy, negative = sell
        drift = cur_pct - tgt
        action = "ok" if abs(drift) <= tolerance else ("buy" if move > 0 else "sell")
        rows.append({"category": cls, "value": now, "current_pct": cur_pct, "target_pct": tgt, "drift": drift,
                     "move": move, "action": action})
    off = [r for r in rows if r["action"] != "ok"]
    if not off:
        insight = f"Every part of your portfolio is within {tolerance:g} points of its target. No change is needed."
    else:
        parts = [f"{'buy' if r['move'] > 0 else 'sell'} about ₹{abs(r['move']):,.0f} of {r['category']}" for r in off]
        insight = "To get back to your target mix: " + "; ".join(parts) + "."
        insight += " Selling can create tax, so check the Portfolio & Tax tab first; adding new money to the low parts is gentler."
    return {"total": total, "new_money": new_money, "rows": rows, "insight": insight}


# ---------------------------------------------------------------------------
# Real return (XIRR)
# ---------------------------------------------------------------------------
def calc_xirr_return(flows: list[dict], current_value: float, as_of: date | None = None) -> dict:
    as_of = as_of or date.today()
    if current_value < 0:
        raise ValueError("current value must not be negative")
    if not flows:
        raise ValueError("add at least one investment")
    parsed = []
    for f in flows:
        d, amount = f["date"], float(f["amount"])
        if amount == 0:
            continue
        if d > as_of:
            raise ValueError("an investment date is in the future")
        parsed.append((d, amount))
    if not parsed:
        raise ValueError("investment amounts must not be zero")
    parsed.sort(key=lambda x: x[0])
    invested = sum(a for _d, a in parsed if a > 0) - sum(-a for _d, a in parsed if a < 0)   # negative amounts = withdrawals
    series = [(d, -a) for d, a in parsed] + [(as_of, current_value)]
    first = parsed[0][0]
    years = (as_of - first).days / 365
    rate = mf._xirr(series) if (as_of - first).days >= 1 else None
    gain = current_value - invested
    absolute = gain / invested * 100 if invested > 0 else None
    if rate is None:
        insight = "A yearly return could not be worked out from these numbers. Check the dates and amounts."
    else:
        insight = (f"Your money grew about {rate:.1f}% a year (XIRR). In total you put in ₹{invested:,.0f} and it is now worth ₹{current_value:,.0f}, "
                   f"a {'gain' if gain >= 0 else 'loss'} of ₹{abs(gain):,.0f}.")
        if years < 1:
            insight += " Your oldest investment is under a year old, so the yearly figure is only a rough guide."
    return {"xirr_pct": rate, "invested": invested, "current_value": current_value, "gain": gain, "absolute_return_pct": absolute,
            "years": years, "insight": insight}


# ---------------------------------------------------------------------------
# Retirement risk test: Monte Carlo, Coast FIRE and Barista FIRE
# ---------------------------------------------------------------------------
def calc_fire_risk(current_age: float, retire_age: float, life_expectancy: float, monthly_expenses: float,
                   current_corpus: float = 0, monthly_investment: float = 0, inflation: float = 6,
                   return_pre: float = 11, risk_pre: float = 14, return_post: float = 8, risk_post: float = 9,
                   withdrawal_rate: float = 4, part_time_income: float = 0, runs: int = 2000, seed: int | None = None) -> dict:
    if not current_age < retire_age < life_expectancy:
        raise ValueError("ages must satisfy current age < retirement age < life expectancy")
    if monthly_expenses <= 0 or withdrawal_rate <= 0:
        raise ValueError("expenses and withdrawal rate must be positive")
    if min(current_corpus, monthly_investment, part_time_income, risk_pre, risk_post) < 0:
        raise ValueError("amounts and risk must not be negative")
    runs = max(200, min(int(runs), 5000))
    rng = np.random.default_rng(seed)
    n_years = int(np.ceil(life_expectancy - current_age))
    retire_year = int(round(retire_age - current_age))
    infl = inflation / 100

    corpus = np.full(runs, float(current_corpus))
    alive = np.ones(runs, dtype=bool)
    bands = []
    for y in range(n_years + 1):
        age = current_age + y
        bands.append({"age": round(age, 1), **{f"p{q}": float(np.percentile(corpus, q)) for q in (10, 50, 90)}})
        if y == n_years:
            break
        if y < retire_year:
            r = np.clip(rng.normal(return_pre / 100, risk_pre / 100, runs), -0.6, 1.0)
            corpus = corpus * (1 + r) + monthly_investment * 12 * (1 + r / 2)
        else:
            r = np.clip(rng.normal(return_post / 100, risk_post / 100, runs), -0.6, 1.0)
            expense = monthly_expenses * 12 * (1 + infl) ** y
            corpus = (corpus - expense) * (1 + r)
            alive &= corpus >= 0
            corpus = np.maximum(corpus, 0)
    success = float(alive.mean() * 100)
    at_retire = [b for b in bands if abs(b["age"] - retire_age) < 0.51][0]

    years_to = retire_age - current_age
    expense_at_retire = monthly_expenses * (1 + infl) ** years_to
    fire_number = expense_at_retire * 12 / (withdrawal_rate / 100)
    coast_number = fire_number / (1 + return_pre / 100) ** years_to
    part_time_at_retire = part_time_income * (1 + infl) ** years_to
    barista_number = max(expense_at_retire - part_time_at_retire, 0) * 12 / (withdrawal_rate / 100)

    if success >= 90:
        verdict, level = "Strong", "good"
    elif success >= 75:
        verdict, level = "Fair", "warn"
    else:
        verdict, level = "At risk", "bad"
    insight = (f"In {success:.0f} of 100 imagined futures your money lasts until age {life_expectancy:g}. The middle case leaves about "
               f"₹{at_retire['p50']:,.0f} at {retire_age:g}; in a bad run it is only ₹{at_retire['p10']:,.0f}. ")
    if success < 90:
        insight += "To raise the odds, save more each month, retire a little later or spend less after retirement."
    else:
        insight += "Markets move up and down, so keep checking once a year."
    if current_corpus >= coast_number:
        insight += f" You have already reached your Coast FIRE number (₹{coast_number:,.0f}): even if you stop investing, growth alone can reach your target by {retire_age:g}."
    return {"success_pct": success, "verdict": verdict, "level": level, "bands": bands, "runs": runs,
            "median_at_retirement": at_retire["p50"], "bad_case_at_retirement": at_retire["p10"], "good_case_at_retirement": at_retire["p90"],
            "fire_number": fire_number, "coast_number": coast_number, "coast_reached": current_corpus >= coast_number,
            "barista_number": barista_number, "barista_saving": fire_number - barista_number, "insight": insight}


# ---------------------------------------------------------------------------
# Tax-saving checker (old regime deductions)
# ---------------------------------------------------------------------------
SAVER_SECTIONS = [
    ("sec80c", "Section 80C", "PPF, EPF, ELSS funds, life insurance premium, tax-saver FD, home loan principal, children's school fees"),
    ("nps_80ccd1b", "NPS extra (80CCD 1B)", "Extra deposit in the National Pension System"),
    ("sec80d", "Health insurance (80D)", "Premium for yourself, family and parents (the limit depends on age)"),
    ("home_loan_interest", "Home loan interest (24b)", "Interest paid on a home you live in"),
]


def calc_tax_saver(gross_income: float, age_group: str = "below60", salaried: bool = True, sec80c: float = 0,
                   nps_80ccd1b: float = 0, sec80d: float = 0, home_loan_interest: float = 0, hra_exemption: float = 0) -> dict:
    claimed = {"sec80c": sec80c, "nps_80ccd1b": nps_80ccd1b, "sec80d": sec80d, "home_loan_interest": home_loan_interest}
    base = dict(gross_income=gross_income, salaried=salaried, age_group=age_group, hra_exemption=hra_exemption)
    now = calc_income_tax(**base, **claimed)                    # validates the inputs
    full = calc_income_tax(**base, **{**claimed, "sec80c": CAPS["sec80c"], "nps_80ccd1b": CAPS["nps_80ccd1b"]})

    rows = []
    for key, label, examples in SAVER_SECTIONS:
        used = min(claimed[key], CAPS[key])
        rows.append({"key": key, "section": label, "examples": examples, "limit": CAPS[key], "used": used,
                     "remaining": CAPS[key] - used, "used_pct": used / CAPS[key] * 100,
                     "over_limit": claimed[key] > CAPS[key]})
    extra_tax_saved = max(now["old"]["total_tax"] - full["old"]["total_tax"], 0)
    room = rows[0]["remaining"] + rows[1]["remaining"]
    if room <= 0:
        insight = "You are using the full 80C and NPS limits."
    else:
        insight = (f"You still have ₹{room:,.0f} of room in 80C and NPS. Filling it could cut your old-regime tax by about ₹{extra_tax_saved:,.0f} "
                   f"(from ₹{now['old']['total_tax']:,.0f} to ₹{full['old']['total_tax']:,.0f}).")
    cmp_ = full["better"]
    if cmp_ == "new":
        insight += f" Even then the new regime would cost less (₹{full['new']['total_tax']:,.0f}), so it may be the better choice for you."
    elif cmp_ == "old":
        insight += f" With these deductions the old regime is cheaper than the new one (₹{full['new']['total_tax']:,.0f})."
    return {"sections": rows, "old_tax_now": now["old"]["total_tax"], "old_tax_if_full": full["old"]["total_tax"],
            "new_tax": now["new"]["total_tax"], "extra_tax_saved": extra_tax_saved, "better_if_full": cmp_, "insight": insight}


# ---------------------------------------------------------------------------
# Safety net: emergency fund and insurance
# ---------------------------------------------------------------------------
def calc_safety_net(monthly_expenses: float, savings: float = 0, annual_income: float = 0, age: float = 30, dependents: int = 0,
                    job_type: str = "salaried", loans: float = 0, existing_life_cover: float = 0, existing_health_cover: float = 0,
                    family_size: int = 1, metro: bool = True) -> dict:
    if monthly_expenses <= 0:
        raise ValueError("monthly expenses must be positive")
    if min(savings, annual_income, loans, existing_life_cover, existing_health_cover) < 0 or dependents < 0 or family_size < 1:
        raise ValueError("amounts must not be negative and family size must be at least 1")
    if job_type not in ("salaried", "self_employed"):
        raise ValueError("job_type must be salaried or self_employed")

    months = 6 if job_type == "salaried" else 9
    if dependents >= 1:
        months += 2
    target = months * monthly_expenses
    covered = savings / monthly_expenses
    fund = {"months_needed": months, "target": target, "months_covered": covered, "gap": max(target - savings, 0)}

    if dependents == 0:
        multiple, life_need = 0, loans
        basis = "nobody depends on your income, so cover is only needed for your loans"
    else:
        multiple = 15 if age <= 35 else 12 if age <= 45 else 10 if age <= 55 else 5
        life_need = multiple * annual_income + loans
        basis = f"about {multiple} times your yearly income plus your loans"
    life = {"multiple": multiple, "needed": life_need, "existing": existing_life_cover, "gap": max(life_need - existing_life_cover, 0), "basis": basis}

    base = 10 * LAKH if metro else 5 * LAKH
    health_need = base + (5 * LAKH if (family_size > 4 or age >= 55) else 0)
    health = {"needed": health_need, "existing": existing_health_cover, "gap": max(health_need - existing_health_cover, 0)}

    todo = []
    if fund["gap"] > 0:
        todo.append(f"build your emergency fund by ₹{fund['gap']:,.0f}, kept in a savings account or liquid fund")
    if life["gap"] > 0:
        todo.append(f"add about ₹{life['gap']:,.0f} of pure term life cover")
    if health["gap"] > 0:
        todo.append(f"raise health cover by ₹{health['gap']:,.0f} (a family floater plus a top-up is usually cheapest)")
    insight = ("Your safety net looks complete. Review it once a year or when your family or income changes." if not todo
               else "To be safer, " + "; ".join(todo) + ". These are rules of thumb for learning, not advice.")
    return {"emergency_fund": fund, "life_cover": life, "health_cover": health, "insight": insight}


# ---------------------------------------------------------------------------
# Risk profile
# ---------------------------------------------------------------------------
RISK_QUESTIONS = [
    {"q": "How old are you?", "options": ["Over 55", "46 to 55", "36 to 45", "35 or younger"]},
    {"q": "When will you need most of this money?", "options": ["Within 2 years", "In 3 to 5 years", "In 6 to 10 years", "After more than 10 years"]},
    {"q": "How steady is your income?", "options": ["Irregular or uncertain", "Fairly steady", "Steady, with a few ways to earn", "Very steady, with other income too"]},
    {"q": "Your investment falls 20% in three months. What do you do?", "options": ["Sell everything", "Sell some to be safe", "Wait and do nothing", "Buy more at the lower price"]},
    {"q": "How much have you invested in shares or equity funds before?", "options": ["Never", "A little, I was nervous", "Some, I am fairly comfortable", "A lot, for many years"]},
    {"q": "Do you have an emergency fund for 6 months of expenses?", "options": ["No", "About 1 to 3 months", "About 4 to 5 months", "Yes, 6 months or more"]},
    {"q": "What matters most to you?", "options": ["Not losing any money", "Steady, small growth", "Good growth, some ups and downs", "The highest growth, even with big swings"]},
    {"q": "How much of your monthly income can you invest and not touch?", "options": ["Under 5%", "5% to 15%", "15% to 30%", "Over 30%"]},
]
RISK_PROFILES = [   # (lowest score, name, equity, debt, gold, text)
    (8, "Conservative", 20, 70, 10, "You value safety. Most of your money should be in low-risk choices such as bank deposits, PPF and debt funds."),
    (16, "Moderately conservative", 35, 55, 10, "You like safety but accept a little risk for better growth."),
    (21, "Moderate", 50, 40, 10, "You can accept some ups and downs for growth. A balanced mix suits you."),
    (26, "Moderately aggressive", 65, 25, 10, "You are comfortable with swings and have time. Equity can be the main part."),
    (30, "Aggressive", 80, 10, 10, "You can bear big swings for the highest long-term growth. Keep an emergency fund separate."),
]


def calc_risk_profile(answers: list[int]) -> dict:
    if len(answers) != len(RISK_QUESTIONS):
        raise ValueError(f"answer all {len(RISK_QUESTIONS)} questions")
    if any(a < 1 or a > 4 for a in answers):
        raise ValueError("each answer must be a number from 1 to 4")
    score = sum(answers)
    name, equity, debt, gold, text = [p for p in RISK_PROFILES if score >= p[0]][-1][1:]
    return {"score": score, "max_score": 4 * len(RISK_QUESTIONS), "profile": name, "mix": {"Equity (stocks, funds)": equity, "Debt (FD, PPF, EPF, bonds)": debt, "Gold": gold},
            "insight": f"{name}: {text} A mix of about {equity}% equity, {debt}% debt and {gold}% gold may suit you. This is for learning, not advice."}


# ---------------------------------------------------------------------------
# CTC to take-home salary (India, FY 2025-26)
# ---------------------------------------------------------------------------
PF_WAGE_CAP = 15_000            # monthly pay on which many employers fix the PF
GRATUITY_PCT = 4.81


def calc_salary(ctc: float, basic_pct: float = 40, hra_pct_of_basic: float = 50, pf_on_full_basic: bool = False,
                include_gratuity: bool = False, variable_pay: float = 0, professional_tax: float = 2400,
                extra_80c: float = 0, hra_exemption: float = 0, age_group: str = "below60") -> dict:
    if ctc <= 0:
        raise ValueError("CTC must be positive")
    if not 10 <= basic_pct <= 70:
        raise ValueError("basic pay is usually 30% to 50% of CTC; enter a value between 10 and 70")
    if hra_pct_of_basic < 0 or min(variable_pay, professional_tax, extra_80c, hra_exemption) < 0:
        raise ValueError("amounts must not be negative")

    basic = ctc * basic_pct / 100
    hra = basic * hra_pct_of_basic / 100
    pf_wage = basic if pf_on_full_basic else min(basic, PF_WAGE_CAP * 12)
    employer_pf = pf_wage * 0.12
    gratuity = basic * GRATUITY_PCT / 100 if include_gratuity else 0.0
    special = ctc - basic - hra - employer_pf - gratuity - variable_pay
    if special < 0:
        raise ValueError("basic, HRA, PF and variable pay add up to more than the CTC; lower the basic, HRA or variable pay")
    gross = basic + hra + special + variable_pay          # what is paid out and taxed
    employee_pf = employer_pf

    def regime(tax: float) -> dict:
        in_hand = gross - employee_pf - professional_tax - tax
        return {"tax": tax, "take_home_year": in_hand, "take_home_month": in_hand / 12}

    t = calc_income_tax(gross, salaried=True, age_group=age_group, sec80c=employee_pf + extra_80c, hra_exemption=hra_exemption)
    new, old = regime(t["new"]["total_tax"]), regime(t["old"]["total_tax"])
    better = "new" if new["take_home_year"] >= old["take_home_year"] else "old"
    best = new if better == "new" else old
    parts = [("Basic pay", basic), ("House rent allowance (HRA)", hra), ("Special allowance", special), ("Variable pay", variable_pay),
             ("Employer PF (inside your CTC, goes to your PF account)", employer_pf), ("Gratuity (inside your CTC, paid when you leave)", gratuity)]
    insight = (f"Out of a CTC of ₹{ctc:,.0f}, about ₹{best['take_home_month']:,.0f} reaches your bank account each month under the "
               f"{better} tax system ({best['take_home_year'] / ctc * 100:.0f}% of CTC). ")
    insight += (f"The rest goes to your own PF (₹{employee_pf:,.0f} a year, which is still your money), tax (₹{best['tax']:,.0f}), "
                f"and the employer's PF and gratuity, which you receive later.")
    if abs(new["take_home_year"] - old["take_home_year"]) > 1:
        insight += f" The {better} system leaves you ₹{abs(new['take_home_year'] - old['take_home_year']) / 12:,.0f} a month more."
    return {"components": [{"name": n, "year": v, "month": v / 12} for n, v in parts if v], "gross_salary": gross,
            "employee_pf": employee_pf, "employer_pf": employer_pf, "professional_tax": professional_tax,
            "new": new, "old": old, "better": better, "insight": insight,
            "assumptions": "Variable pay is spread over 12 months. Employer PF and gratuity are not taxed here. HRA exemption for the old system is whatever you enter."}


# ---------------------------------------------------------------------------
# Debt payoff: avalanche (highest rate first) and snowball (smallest balance first)
# ---------------------------------------------------------------------------
MAX_PAYOFF_MONTHS = 600


def _simulate(debts: list[dict], budget: float, order_key) -> dict:
    bal = [d["balance"] for d in debts]
    names = [d["name"] for d in debts]
    rates = [d["rate"] / 1200 for d in debts]
    mins = [d["min_payment"] for d in debts]
    paid_off: dict[int, int] = {}
    curve, interest_total, month = [sum(bal)], 0.0, 0
    while any(b > 0.005 for b in bal) and month < MAX_PAYOFF_MONTHS:
        month += 1
        for i, b in enumerate(bal):                      # interest for the month
            if b > 0:
                charge = b * rates[i]
                bal[i] += charge
                interest_total += charge
        left = budget
        for i, b in enumerate(bal):                      # everyone gets their minimum first
            if b > 0:
                pay = min(mins[i], b, left)
                bal[i] -= pay
                left -= pay
        for i in order_key:                              # the rest, plus freed-up minimums, goes to the priority debt
            if left <= 0:
                break
            if bal[i] > 0:
                pay = min(left, bal[i])
                bal[i] -= pay
                left -= pay
        for i, b in enumerate(bal):
            if b <= 0.005 and i not in paid_off:
                paid_off[i] = month
                bal[i] = 0.0
        curve.append(sum(bal))
    done = not any(b > 0.005 for b in bal)
    return {"months": month if done else None, "total_interest": interest_total, "curve": curve, "finished": done,
            "order": [{"name": names[i], "month": m} for i, m in sorted(paid_off.items(), key=lambda kv: kv[1])]}


def calc_debt_payoff(debts: list[dict], extra_monthly: float = 0) -> dict:
    clean = []
    for d in debts:
        bal = float(d.get("balance", 0))
        if bal <= 0:
            continue
        rate, mn = float(d.get("rate", 0)), float(d.get("min_payment", 0))
        if rate < 0 or rate > 100 or mn < 0:
            raise ValueError("interest rate must be between 0 and 100 and payments must not be negative")
        name = str(d.get("name") or f"Debt {len(clean) + 1}").strip()[:40]
        if mn <= bal * rate / 1200 and mn < bal:
            raise ValueError(f"The minimum payment for {name} (₹{mn:,.0f}) does not even cover its monthly interest "
                             f"(₹{bal * rate / 1200:,.0f}), so the debt would never shrink. Enter a higher payment.")
        clean.append({"name": name, "balance": bal, "rate": rate, "min_payment": mn})
    if not clean:
        raise ValueError("add at least one debt with a balance")
    if extra_monthly < 0:
        raise ValueError("extra payment must not be negative")
    budget = sum(d["min_payment"] for d in clean) + extra_monthly
    idx = range(len(clean))
    plans = {
        "avalanche": _simulate(clean, budget, sorted(idx, key=lambda i: -clean[i]["rate"])),
        "snowball": _simulate(clean, budget, sorted(idx, key=lambda i: clean[i]["balance"])),
        "minimum": _simulate(clean, sum(d["min_payment"] for d in clean), list(idx)) if extra_monthly else None,
    }
    if plans["minimum"] is None:
        plans["minimum"] = plans["avalanche"]
    av, sn, mn = plans["avalanche"], plans["snowball"], plans["minimum"]
    best = "avalanche" if (av["total_interest"] <= sn["total_interest"] + 0.5) else "snowball"
    b = plans[best]
    if not b["finished"]:
        insight = "At this payment the debts are not cleared even in 50 years. Increase the monthly amount."
    else:
        y, m = divmod(b["months"], 12)
        insight = (f"Paying ₹{budget:,.0f} a month in total, you can be debt-free in {y} years {m} months and pay ₹{b['total_interest']:,.0f} interest. "
                   f"Clearing the {'highest-interest' if best == 'avalanche' else 'smallest'} debt first is the cheaper order here.")
        if extra_monthly and mn["finished"]:
            insight += f" Without the extra ₹{extra_monthly:,.0f} it would take {mn['months'] // 12} years {mn['months'] % 12} months and cost ₹{mn['total_interest']:,.0f} in interest, so the extra payment saves ₹{mn['total_interest'] - b['total_interest']:,.0f}."
        if best == "avalanche" and sn["finished"] and sn["total_interest"] - av["total_interest"] > 1:
            insight += f" Snowball (smallest first) costs ₹{sn['total_interest'] - av['total_interest']:,.0f} more but gives quicker small wins."
    step = max(1, max(len(p["curve"]) for p in plans.values()) // 120)
    return {"monthly_budget": budget, "best": best, "insight": insight,
            "plans": {k: {"months": p["months"], "total_interest": p["total_interest"], "finished": p["finished"], "order": p["order"], "curve": p["curve"][::step]} for k, p in plans.items()},
            "chart_step_months": step, "total_debt": sum(d["balance"] for d in clean)}
