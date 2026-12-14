/* ============================================================
   21 MUTUAL FUNDS & SIP -> GET /mf/search, /mf/nav, POST /mf/sip
   ============================================================ */
let MF_FUND = null, MF_RESULTS = [];
async function searchFunds(){
  const q = document.getElementById("mfQuery").value.trim(), out = document.getElementById("mfResults");
  if(q.length < 2){ out.innerHTML = `<div class="muted">Type at least 2 letters of a fund name.</div>`; return; }
  out.innerHTML = `<div class="muted">Searching AMFI data…</div>`;
  try{
    MF_RESULTS = (await api("GET", `/mf/search?q=${encodeURIComponent(q)}&limit=12`)).results;
    out.innerHTML = MF_RESULTS.length ? MF_RESULTS.map((f,i)=>`<div class="fund-item${MF_FUND&&MF_FUND.code===f.code?" sel":""}" onclick="selectFund(${i})"><div class="nm">${escapeHtml(f.name)}</div>
        <div class="meta">NAV ₹${f.nav.toLocaleString("en-IN")} on ${escapeHtml(f.date)} · ${escapeHtml(f.category)} · ${escapeHtml(f.fund_house)} · code ${f.code}</div></div>`).join("")
      : `<div class="muted">No fund found for “${escapeHtml(q)}”. Try fewer words, e.g. “hdfc flexi”.</div>`;
  }catch(e){ out.innerHTML = `<div class="result-box sell">Error: ${escapeHtml(e.message)}</div>`; }
}
document.getElementById("mfQuery").addEventListener("keydown", e=>{ if(e.key==="Enter") searchFunds(); });
async function selectFund(i){
  MF_FUND = MF_RESULTS[i];
  document.querySelectorAll(".fund-item").forEach((el,k)=>el.classList.toggle("sel", k===i));
  document.getElementById("mfFundCard").hidden = false;
  document.getElementById("mfFundName").textContent = MF_FUND.name;
  document.getElementById("mfFundMeta").textContent = `${MF_FUND.fund_house} · ${MF_FUND.category} · latest NAV ₹${MF_FUND.nav} (${MF_FUND.date})`;
  setHidden(["mfSipStats","mfSipChartBox","mfSipInsight","mfSipError"], true); showExport("mf", false);
  document.getElementById("mfReturns").innerHTML = `<div class="stat">Loading NAV history…</div>`;
  try{
    const d = await api("GET", `/mf/nav?code=${MF_FUND.code}&years=5`);
    if(MF_FUND.code !== d.meta.scheme_code && String(MF_FUND.code) !== String(d.meta.scheme_code)) return;
    const ret = d.fund_returns;
    document.getElementById("mfReturns").innerHTML = ["1y","3y","5y"].map(k=>`<div class="stat">${k.replace("y"," year")} return (a year)<b class="${ret[k]==null?"":ret[k]>=0?"badge-good":"badge-warn"}">${ret[k]==null?"—":pct(ret[k],1)}</b></div>`).join("");
    lineChart("mfNavChart","mfnav", d.dates, [{ label:"NAV (₹)", data:d.nav, borderColor:"#1F3A68", backgroundColor:"rgba(31,58,104,.10)", fill:true, pointRadius:0, borderWidth:2, tension:.1 }]);
    document.getElementById("mfFundCard").scrollIntoView({behavior:"smooth", block:"start"});
  }catch(e){ document.getElementById("mfReturns").innerHTML = `<div class="stat">Could not load history: ${escapeHtml(e.message)}</div>`; }
}
async function calcFundSip(){
  if(!MF_FUND) return;
  try{
    const end = document.getElementById("mfEnd").value;
    const r = await api("POST","/mf/sip",{ code: MF_FUND.code, monthly: val("mfMonthly"), start: document.getElementById("mfStart").value, ...(end?{end}:{}) });
    showError("mfSipError", null);
    document.getElementById("mfSipStats").innerHTML = `
      <div class="stat">Invested (${r.installments} months)<b>${rupees(r.invested)}</b></div>
      <div class="stat">Value on ${new Date(r.nav_date).toLocaleDateString("en-IN")}<b>${rupees(r.value)}</b></div>
      <div class="stat">Gain<b class="${r.gain>=0?"badge-good":"badge-warn"}">${signed(r.gain)} (${pct(r.gain_pct,1)})</b></div>
      <div class="stat">XIRR (a year)<b>${r.xirr==null?"—":pct(r.xirr,1)}</b></div>
      <div class="stat">Same money as a lump sum<b>${rupees(r.lump_sum_value)}</b></div>`;
    lineChart("mfSipChart","mfsip", r.series.map(x=>x.date), [
      { label:"Value of your SIP", data:r.series.map(x=>x.value), borderColor:"#1F3A68", backgroundColor:"rgba(31,58,104,.12)", fill:true, pointRadius:0, borderWidth:2, tension:.15 },
      { label:"Money put in", data:r.series.map(x=>x.invested), borderColor:"#B9840E", borderDash:[6,4], pointRadius:0, borderWidth:1.5 },
    ]);
    document.getElementById("mfSipInsightText").textContent = r.insight;
    setHidden(["mfSipStats","mfSipChartBox","mfSipInsight"], false);
    LAST.mf = { inputs: readInputs({"Monthly SIP (Rs)":"mfMonthly", "Start date":"mfStart", "End date":"mfEnd"}), r };
    showExport("mf");
  }catch(e){ showError("mfSipError", e); setHidden(["mfSipStats","mfSipChartBox","mfSipInsight"], true); showExport("mf", false); }
}


/* ---------------------------- compare funds -> POST /mf/compare ---------------------------- */
const MF_CMP = [];
function mfCmpRender(){
  const box = document.getElementById("mfCmpList");
  box.innerHTML = MF_CMP.length ? MF_CMP.map((f, i) => `<span class="chip">${escapeHtml(f.name.length > 46 ? f.name.slice(0, 44) + "…" : f.name)} <button type="button" class="btn link" style="padding:0 0 0 6px;" aria-label="Remove ${escapeHtml(f.name)}" onclick="mfCmpRemove(${i})">✕</button></span>`).join("")
    : `<span class="muted" style="margin:0;">No funds chosen yet.</span>`;
}
function mfCmpAdd(){
  if(!MF_FUND) return;
  if(MF_CMP.some(f => f.code === MF_FUND.code)){ toast("That fund is already in the list."); return; }
  if(MF_CMP.length >= 4){ toast("You can compare up to 4 funds. Remove one first.", "warn"); return; }
  MF_CMP.push({ code: MF_FUND.code, name: MF_FUND.name }); mfCmpRender();
  toast(`Added. ${MF_CMP.length} fund${MF_CMP.length > 1 ? "s" : ""} chosen.` + (MF_CMP.length < 2 ? " Pick one more." : ""));
  if(MF_CMP.length >= 2) document.getElementById("mfCmpCard").scrollIntoView({ behavior: "smooth", block: "center" });
}
function mfCmpRemove(i){ MF_CMP.splice(i, 1); mfCmpRender(); }
function mfCmpClear(){ MF_CMP.length = 0; mfCmpRender(); setHidden(["mfCmpChartBox", "mfCmpTable", "mfCmpInsight", "mfCmpNote", "mfCmpError"], true); }
async function compareFunds(){
  try{
    if(MF_CMP.length < 2) throw new Error("Choose at least 2 funds first.");
    const r = await api("POST", "/mf/compare", { codes: MF_CMP.map(f => f.code), years: +document.getElementById("mfCmpYears").value });
    showError("mfCmpError", null);
    lineChart("mfCmpChart", "mfcmp", r.chart.dates, r.funds.map((f, i) => ({ label: f.name.length > 40 ? f.name.slice(0, 38) + "…" : f.name,
      data: r.chart.funds[String(f.code)], borderColor: PALETTE[i % PALETTE.length], pointRadius: 0, borderWidth: 2, tension: .1 })));
    const p = (v, d = 1) => v == null ? "—" : (+v).toFixed(d) + "%";
    const row = (label, fn) => `<tr><td>${label}</td>${r.funds.map(f => `<td>${fn(f)}</td>`).join("")}</tr>`;
    const t = document.getElementById("mfCmpTable"); t.hidden = false;
    t.innerHTML = `<tr><th></th>${r.funds.map(f => `<th>${escapeHtml(f.name)}<br><span class="muted" style="margin:0;font-weight:400;">${escapeHtml(f.category || "")}</span></th>`).join("")}</tr>` +
      row("₹10,000 became", f => `<b>${rupees(f.growth_of_10000)}</b>`) + row(`Yearly growth, last ${r.years} years`, f => p(f.window_cagr)) +
      row("1 year", f => p(f.returns["1y"])) + row("3 years (a year)", f => p(f.returns["3y"])) + row("5 years (a year)", f => p(f.returns["5y"])) +
      row("Ups and downs (yearly)", f => p(f.volatility_pct)) + row("Worst fall from a high", f => p(f.max_drawdown_pct, 0)) +
      row("Rolling 3-year: average", f => f.rolling_3y ? p(f.rolling_3y.average) : "—") + row("Rolling 3-year: worst", f => f.rolling_3y ? p(f.rolling_3y.worst) : "—") +
      row("Chance of a loss over 3 years", f => f.rolling_3y ? p(f.rolling_3y.loss_pct, 0) : "—");
    document.getElementById("mfCmpInsightText").textContent = r.insight;
    setHidden(["mfCmpChartBox", "mfCmpInsight", "mfCmpNote"], false);
  }catch(e){ showError("mfCmpError", e); setHidden(["mfCmpChartBox", "mfCmpTable", "mfCmpInsight", "mfCmpNote"], true); }
}
