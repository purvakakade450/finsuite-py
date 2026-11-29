"""Builds docs/FinSuite_Similar_Websites_and_Ideas.pdf (HTML -> PDF with Playwright)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent

SITES = [
    ("Screener.in", "Helps you search for good stocks using filters", "FinSuite shows company details but cannot filter stocks yet", ""),
    ("Tickertape", "Shows stocks, funds and indices, and lets you filter stocks and mutual funds", "FinSuite has the data but no filters yet", ""),
    ("Groww", "An app to buy and sell investments; good for beginners", "Groww is for buying; FinSuite is for learning and checking", ""),
    ("Trendlyne, Chartink, StockEdge, Tijori", "Stock filters and chart-based scans", "FinSuite has no scans yet", ""),
    ("INDmoney", "Shows all your money in one place: funds, stocks, PF, loans, cards", "FinSuite has a tracker, but you type the data yourself", ""),
    ("Simplify Money, FinFolio", "Shows total wealth, spending, goals and credit score; FinFolio keeps data private", "FinSuite has budget and goals but no single wealth total yet", ""),
    ("freefincal dashboard", "Tracks each goal, returns, tax, retirement and has an AI helper", "Most like FinSuite; FinSuite already has the AI helper and tax", ""),
    ("My Financial Freedom Tracker", "Early-retirement plans (Coast and Barista FIRE) and risk tests", "FinSuite has FIRE but not these extras", ""),
]


ADD = {
    "Screener.in": "A stock filter with ready-made lists (low debt, good profit)",
    "Tickertape": "Stock and mutual fund filters; compare funds side by side",
    "Groww": "Simple beginner lessons and a risk questionnaire (we should not add buying and selling)",
    "Trendlyne, Chartink, StockEdge, Tijori": "A few ready-made chart scans, explained in simple words",
    "INDmoney": "A total wealth page; later, import mutual fund statements",
    "Simplify Money, FinFolio": "A total wealth page with a monthly graph, and a clear privacy note",
    "freefincal dashboard": "Real returns for each goal and investment, and rebalancing advice",
    "My Financial Freedom Tracker": "Coast FIRE, Barista FIRE and a retirement risk test",
}

STRENGTHS = ["Works in Hindi and Marathi", "AI helper that uses the real calculators to answer", "Price prediction models that are tested honestly",
             "Reads your bank statement for you", "Sends alerts by email and phone notification", "Free for everyone, no paid plan"]

IDEAS = [
    ("Most useful for users", [
        ("Stock filter", "Pick stocks by simple rules such as low debt, good profit, or company size. Add ready-made lists.", "High"),
        ("Total wealth page", "One number for everything you own minus what you owe, with a monthly graph. We already have the data.", "High"),
        ("Real returns and rebalancing", "Show the true yearly return of each investment, and tell what to buy or sell to get back to your target mix.", "High"),
        ("Retirement risk test", "Show how likely the money is to last for life. Add Coast FIRE and Barista FIRE plans.", "Medium"),
        ("Compare mutual funds", "Show when two funds hold almost the same stocks, and compare their yearly fees.", "Medium"),
        ("Tax-saving checker", "Show how much of the 80C and NPS limit is used and how much is left. Compare old and new tax systems.", "Medium"),
        ("Insurance and emergency fund calculator", "How much insurance you need and for how many months your savings can last.", "Medium"),
    ]),
    ("Learning and awareness (fits the aim of the site)", [
        ("Quiz and learning path", "Step by step from beginner to investor, with badges.", "Medium"),
        ("Fraud awareness page", "Signs of scams, fake apps, and how to check if an adviser is registered with SEBI.", "High"),
        ("Risk questionnaire", "A few questions to suggest a safe mix of investments. It will say clearly that this is not advice.", "Medium"),
    ]),
    ("Trust and polish", [
        ("How we calculate page", "Show the formulas, where data comes from, and the limits. Good for an IIT Bombay project.", "High"),
        ("Share and print", "Save any result as a PDF or share it as a link.", "Medium"),
        ("Feedback form and visitor count", "Shows how many people use the site and what they think.", "Low"),
        ("Simple privacy note", "Say what we save and how to delete it.", "Medium"),
    ]),
    ("Bigger ideas for later", [
        ("Import mutual fund statements", "Read statements from CAMS or KFintech (PDF or CSV).", "Low"),
        ("Compare two choices", "Put two loans or two SIPs side by side.", "Low"),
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


rows = "".join(f"<tr><td><b>{esc(n)}</b></td><td>{esc(k)}</td><td>{esc(c)}</td><td>{esc(ADD[n])}</td></tr>" for n, k, c, _u in SITES)
groups = ""
for title, items in IDEAS:
    body = "".join(f"<tr><td class='n'>{i}</td><td><b>{esc(a)}</b><br>{esc(b)}</td><td class='p {p.lower()}'>{p}</td></tr>"
                   for i, (a, b, p) in enumerate(items, 1))
    groups += f"<h2>{esc(title)}</h2><table class='ideas'><tr><th></th><th>Idea</th><th>How important</th></tr>{body}</table>"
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
<h1>FinSuite: websites like ours and things to add</h1>

<div class="note">This comes from two web searches, mostly blogs and company pages. The feature lists are what the sites say about themselves. We did not open each site to check them, and we did not check prices.</div>

<h2>1. Websites like FinSuite</h2>
<table><tr><th>Site</th><th>What it does</th><th>Compared with FinSuite</th><th>What we should add</th></tr>{rows}</table>

<h2>2. What FinSuite has that most of them do not</h2>
<ul>{strengths}</ul>

<h2>3. Things we can add</h2>
{groups}

<h2>4. Where to start</h2>
<p>Start with the stock filter, the total wealth page, real returns and rebalancing, and the how-we-calculate page. People will notice them most, and we already have most of the data.</p>

<h2>Where this information came from</h2><ol>{src}</ol>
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
