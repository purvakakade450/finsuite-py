"""Builds docs/FinSuite_Similar_Websites_and_Ideas.pdf (HTML -> PDF with Playwright)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent

SITES = [
    ("Screener.in", "Fundamental stock screening with custom filters", "FinSuite has company analysis but no filter-based screener", "https://blog.finology.in/investing/top-stock-screeners-india"),
    ("Tickertape", "Stocks, funds, ETFs and indices; stock and mutual fund screeners", "FinSuite has the data but no screeners", "https://www.softwaresuggest.com/tickertape"),
    ("Groww", "Beginner investing app and broker", "It trades; FinSuite teaches and analyses", ""),
    ("Trendlyne, Chartink, StockEdge, Tijori", "Screeners and technical scans", "FinSuite has no scans", "https://sharpely.in/blogs/best-stock-screener-india-2026/"),
    ("INDmoney", "One dashboard for mutual funds, stocks, EPF, PPF, loans and cards", "FinSuite has a tracker, but entry is manual", "https://calcwise.finance/?p=2647"),
    ("Simplify Money, FinFolio", "Net worth, expenses, goals, credit score; FinFolio stresses privacy", "FinSuite has budget and goals but no single net-worth view", "https://multipl.in/best-personal-finance-apps-india-2026"),
    ("freefincal dashboard", "Goals tracked one by one with XIRR, tax, retirement and an AI assistant", "Closest match; FinSuite already has the AI assistant and tax", "https://freefincal.com/i-built-a-personal-portfolio-intelligence-dashboard-for-indian-investors-heres-what-it-does/"),
    ("My Financial Freedom Tracker", "Coast and Barista FIRE, Monte Carlo stress tests, ETF overlap", "FinSuite has FIRE but not these", "https://www.capterra.in/software/1105220/MyFinancialFreedomTracker"),
]

STRENGTHS = ["Hindi and Marathi", "AI assistant that uses the live calculators", "Walk-forward prediction models", "Bank-statement importer",
             "Alerts by email and push", "Free to use, no premium plan"]

IDEAS = [
    ("Most useful for users", [
        ("Stock screener", "Filter by P/E, ROE, debt, market cap and sector, with ready-made screens such as low debt and high growth.", "High"),
        ("Net-worth page", "One total of assets, loans and goals with a monthly trend, built from data FinSuite already holds.", "High"),
        ("Portfolio XIRR and rebalancing", "Real return per holding, and the move needed to reach a target mix.", "High"),
        ("Monte Carlo retirement test", "Chance the money lasts, next to FIRE; add Coast FIRE and Barista FIRE.", "Medium"),
        ("Mutual fund overlap and expense-ratio compare", "Show when two funds hold mostly the same stocks.", "Medium"),
        ("Tax-saving checker", "How much of 80C and NPS is used and what is left; old versus new regime.", "Medium"),
        ("Insurance and emergency-fund calculator", "Cover needed and months of expenses saved.", "Medium"),
    ]),
    ("Education and awareness (fits the purpose of the site)", [
        ("Glossary quiz and learning path", "Beginner to investor, with badges.", "Medium"),
        ("Scam and fraud awareness page", "Ponzi warning signs, fake apps, how to check a SEBI-registered adviser.", "High"),
        ("Risk-profile questionnaire", "Suggests an asset mix, clearly labelled as not advice.", "Medium"),
    ]),
    ("Trust and polish", [
        ("Methods and data-sources page", "Formulas, data dates and limits; suits an IIT Bombay project.", "High"),
        ("Share and print", "A PDF or link of any calculator result.", "Medium"),
        ("Feedback form and usage counter", "Shows how the site is being used.", "Low"),
        ("Plain-words privacy note", "What is stored and how to delete it.", "Medium"),
    ]),
    ("Bigger ideas, later", [
        ("CAMS / KFintech statement import", "Read mutual fund statements (PDF or CSV).", "Low"),
        ("Compare two scenarios", "Side by side for loans and SIPs.", "Low"),
    ]),
]

SOURCES = [
    ("Top 5 Stock Screeners in India", "https://blog.finology.in/investing/top-stock-screeners-india"),
    ("Tickertape overview", "https://www.softwaresuggest.com/tickertape"),
    ("freefincal portfolio dashboard", "https://freefincal.com/i-built-a-personal-portfolio-intelligence-dashboard-for-indian-investors-heres-what-it-does/"),
    ("Best Personal Finance Apps (Bosswallah)", "https://bosswallah.com/blog/finance/best-personal-finance-apps-to-track-expenses-and-grow-wealth-2025/"),
    ("Best Personal Finance Apps India 2026 (Multipl)", "https://multipl.in/best-personal-finance-apps-india-2026"),
    ("Best stock screener India 2026 (Sharpely)", "https://sharpely.in/blogs/best-stock-screener-india-2026/"),
    ("My Financial Freedom Tracker (Capterra)", "https://www.capterra.in/software/1105220/MyFinancialFreedomTracker"),
]


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


rows = "".join(f"<tr><td><b>{esc(n)}</b></td><td>{esc(k)}</td><td>{esc(c)}</td></tr>" for n, k, c, _u in SITES)
groups = ""
for title, items in IDEAS:
    body = "".join(f"<tr><td class='n'>{i}</td><td><b>{esc(a)}</b><br>{esc(b)}</td><td class='p {p.lower()}'>{p}</td></tr>"
                   for i, (a, b, p) in enumerate(items, 1))
    groups += f"<h2>{esc(title)}</h2><table class='ideas'><tr><th></th><th>Idea</th><th>Priority</th></tr>{body}</table>"
src = "".join(f"<li><a href='{u}'>{esc(t)}</a></li>" for t, u in SOURCES)
strengths = "".join(f"<li>{esc(s)}</li>" for s in STRENGTHS)

html = f"""<!doctype html><html><head><meta charset="utf-8"><title>FinSuite: similar websites and ideas</title><style>
@page {{ size: A4; margin: 18mm 16mm 18mm 16mm; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt; color: #1d2433; line-height: 1.45; }}
h1 {{ font-size: 21pt; margin: 0 0 2px; color: #14305a; }}
.sub {{ color: #5f6878; margin-bottom: 14px; }}
h2 {{ font-size: 13.5pt; color: #14305a; border-bottom: 1.5px solid #d9d3c4; padding-bottom: 3px; margin: 20px 0 8px; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ border: 1px solid #ddd8cb; padding: 5px 8px; text-align: left; vertical-align: top; }}
th {{ background: #f1ede2; }}
td.n {{ width: 22px; text-align: center; color: #5f6878; }}
td.p {{ width: 64px; text-align: center; font-weight: 600; }}
.high {{ color: #1b6e3c; }} .medium {{ color: #8a6200; }} .low {{ color: #5f6878; }}
tr {{ page-break-inside: avoid; }}
.note {{ background: #f8f6f1; border-left: 3px solid #14305a; padding: 7px 10px; margin: 10px 0; }}
a {{ color: #14305a; word-break: break-all; }}
.foot {{ margin-top: 22px; font-size: 9pt; color: #5f6878; border-top: 1px solid #ddd8cb; padding-top: 6px; }}
</style></head><body>
<h1>FinSuite: similar websites and ideas to add</h1>
<div class="sub">Prepared for Ashish Singh, SJMSOM, IIT Bombay &nbsp;|&nbsp; FinSuite, https://finsuite.co.in &nbsp;|&nbsp; November 2026</div>
<div class="note">Based on two web searches that returned mostly blog and vendor pages. Feature lists are marketing claims and were not checked on the sites themselves. Pricing and availability were not verified.</div>

<h2>1. Similar websites</h2>
<table><tr><th>Site</th><th>Known for</th><th>Compared with FinSuite</th></tr>{rows}</table>

<h2>2. What FinSuite already has that most of these lack</h2>
<ul>{strengths}</ul>

<h2>3. Points we can add</h2>
{groups}

<h2>4. Suggested first step</h2>
<p>Start with the stock screener, the net-worth page, portfolio XIRR and rebalancing, and the methods and data-sources page.
They give the biggest visible gain and use data the site already holds.</p>

<h2>Sources</h2><ol>{src}</ol>
<div class="foot">Caution: This webpage is for education and awareness purpose only. &copy; Ashish Singh, SJMSOM, IIT Bombay</div>
</body></html>"""

out_html = HERE / "improvement_ideas.html"
out_html.write_text(html, encoding="utf-8")
out_pdf = HERE / "FinSuite_Similar_Websites_and_Ideas.pdf"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.goto(out_html.as_uri())
    pg.pdf(path=str(out_pdf), format="A4", print_background=True, prefer_css_page_size=True)
    b.close()
out_html.unlink()
print(out_pdf)
