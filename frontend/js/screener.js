/* ============================================================
   26 STOCK SCREENER -> GET /screener/presets, POST /screener/run
   ============================================================ */
const SC_INPUTS = { min_roe: "scRoe", max_pe: "scPe", max_pb: "scPb", max_debt_to_equity: "scDe", min_dividend_yield: "scDiv",
                    min_margin: "scMargin", min_revenue_growth: "scGrowth", min_market_cap_cr: "scCap" };
let SC_READY = false, SC_POLLS = 0, SC_TIMER = null;

async function screenerTabShown(){
  if(SC_READY) return;
  SC_READY = true;
  try{
    const p = await api("GET", "/screener/presets");
    document.getElementById("scPresets").innerHTML = Object.entries(p.presets).map(([k, label]) =>
      `<button type="button" class="btn secondary sm" onclick="runScreen('${k}')">${escapeHtml(label)}</button>`).join("");
  }catch(e){ /* the custom filters still work */ }
  runScreen();
}
function clearScreen(){ Object.values(SC_INPUTS).forEach(id => document.getElementById(id).value = ""); document.getElementById("scSector").value = ""; runScreen(); }

async function runScreen(preset){
  clearTimeout(SC_TIMER);
  const status = document.getElementById("scStatus");
  try{
    const filters = {};
    if(!preset) Object.entries(SC_INPUTS).forEach(([k, id]) => { const v = document.getElementById(id).value; if(v !== "") filters[k] = +v; });
    const r = await api("POST", "/screener/run", { preset: preset || null, filters, sector: document.getElementById("scSector").value || null,
      sort_by: document.getElementById("scSort").value, descending: document.getElementById("scSort").value !== "pe" });
    if(preset) Object.entries(SC_INPUTS).forEach(([k, id]) => document.getElementById(id).value = r.filters[k] ?? "");   // show the limits the list uses
    const sel = document.getElementById("scSector");
    if(sel.options.length <= 1 && r.sectors.length) r.sectors.forEach(s => sel.add(new Option(s, s)));

    if(!r.universe){
      status.hidden = false; status.className = "result-box";
      status.textContent = "Gathering company numbers. This takes about a minute the first time. The table will fill in by itself.";
      document.getElementById("scTable").hidden = true;
      if(SC_POLLS++ < 12) SC_TIMER = setTimeout(() => runScreen(preset), 8000);
      return;
    }
    SC_POLLS = 0;
    const when = r.updated ? new Date(r.updated * 1000).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "";
    status.hidden = false; status.className = "result-box";
    status.textContent = `${r.count} of ${r.universe} companies match.` + (when ? ` Company numbers updated ${when}.` : "");
    const f = (v, d = 1) => v == null ? "—" : (+v).toFixed(d);
    const t = document.getElementById("scTable"); t.hidden = !r.matches.length;
    t.innerHTML = `<tr><th>Company</th><th>Sector</th><th>Price (₹)</th><th>P/E</th><th>P/B</th><th>ROE %</th><th>Debt/Equity</th><th>Dividend %</th><th>Margin %</th><th>Sales growth %</th><th>Size (₹ Cr)</th><th>From 52-wk high</th></tr>` +
      r.matches.map(x => `<tr><td><b>${escapeHtml(x.name)}</b><br><span class="muted" style="margin:0;">${escapeHtml(x.symbol)}</span></td><td>${escapeHtml(x.sector)}</td><td>${f(x.price, 0)}</td><td>${f(x.pe)}</td><td>${f(x.pb)}</td>
        <td>${f(x.roe)}</td><td>${f(x.debt_to_equity, 2)}</td><td>${f(x.dividend_yield, 2)}</td><td>${f(x.profit_margin)}</td><td>${f(x.revenue_growth)}</td>
        <td>${x.market_cap_cr == null ? "—" : Math.round(x.market_cap_cr).toLocaleString("en-IN")}</td><td>${x.from_high_pct == null ? "—" : x.from_high_pct.toFixed(0) + "%"}</td></tr>`).join("");
    const n = document.getElementById("scNote"); n.hidden = false; n.textContent = r.note;
    if(!r.matches.length) status.textContent += " Try loosening a limit.";
  }catch(e){ status.hidden = false; status.className = "result-box sell"; status.textContent = "Error: " + (e.message || e); document.getElementById("scTable").hidden = true; }
}
