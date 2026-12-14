/* ============================================================
   MORE TOOLS: net worth, rebalancing, real return (XIRR), retirement risk
   test, tax saver, safety net, risk profile.
   POST /tools/*, POST /goals/fire-risk
   ============================================================ */
const ASSET_CATS = ["Cash & bank", "Equity (stocks, funds)", "Debt (FD, PPF, EPF, bonds)", "Gold", "Real estate", "Other"];
const LIAB_CATS = ["Home loan", "Car loan", "Personal / education loan", "Credit card", "Other"];
const REB_FIELDS = { "Equity (stocks, funds)": ["rbEquity", "rbtEquity"], "Debt (FD, PPF, EPF, bonds)": ["rbDebt", "rbtDebt"], "Gold": ["rbGold", "rbtGold"], "Cash & bank": ["rbCash", "rbtCash"] };
const todayISO = () => new Date().toISOString().slice(0, 10);
const catOptions = (cats, chosen) => cats.map(c => `<option${c === chosen ? " selected" : ""}>${escapeHtml(c)}</option>`).join("");

/* ---------------------------- net worth ---------------------------- */
const NW = Object.assign({ assets: [{ name: "", category: "Cash & bank", value: 0 }], liabs: [], history: [] }, LS.get("fs-networth", {}));
let NW_LAST = null;

function saveNW(){
  LS.set("fs-networth", NW);
  if(AUTH.user) api("PUT", "/user/data/networth", { value: NW }).catch(() => {});
}
function applyNetWorth(saved){           // called after login with what the account holds
  if(!saved || typeof saved !== "object") return;
  NW.assets = saved.assets || NW.assets; NW.liabs = saved.liabs || NW.liabs; NW.history = saved.history || NW.history;
  LS.set("fs-networth", NW); nwRender();
}
function nwRows(kind, cats){
  const list = NW[kind];
  return list.map((it, i) => `<div class="row nw-row">
      <div class="field"><input type="text" value="${escapeHtml(it.name)}" placeholder="${kind === "assets" ? "e.g. Savings account" : "e.g. Home loan"}" aria-label="Name" oninput="nwEdit('${kind}',${i},'name',this.value)"></div>
      <div class="field"><select aria-label="Type" onchange="nwEdit('${kind}',${i},'category',this.value)">${catOptions(cats, it.category)}</select></div>
      <div class="field"><input type="number" min="0" value="${it.value || ""}" placeholder="Amount (₹)" aria-label="Amount in rupees" oninput="nwEdit('${kind}',${i},'value',this.value)"></div>
      <button type="button" class="btn secondary sm" onclick="nwRemove('${kind}',${i})" aria-label="Remove this row">Remove</button></div>`).join("")
    || `<p class="muted">Nothing added yet.</p>`;
}
function nwRender(){
  document.getElementById("nwAssets").innerHTML = nwRows("assets", ASSET_CATS);
  document.getElementById("nwLiabs").innerHTML = nwRows("liabs", LIAB_CATS);
}
function nwEdit(kind, i, key, v){ NW[kind][i][key] = key === "value" ? (+v || 0) : v; saveNW(); }
function nwAdd(kind){ NW[kind].push({ name: "", category: kind === "assets" ? ASSET_CATS[0] : LIAB_CATS[0], value: 0 }); nwRender(); saveNW(); }
function nwRemove(kind, i){ NW[kind].splice(i, 1); nwRender(); saveNW(); }
function nwSample(){
  NW.assets = [{ name: "Savings account", category: "Cash & bank", value: 200000 }, { name: "Mutual funds", category: "Equity (stocks, funds)", value: 800000 },
    { name: "PPF and EPF", category: "Debt (FD, PPF, EPF, bonds)", value: 600000 }, { name: "Gold", category: "Gold", value: 150000 }, { name: "Flat", category: "Real estate", value: 5000000 }];
  NW.liabs = [{ name: "Home loan", category: "Home loan", value: 2500000 }, { name: "Car loan", category: "Car loan", value: 300000 }];
  nwRender(); saveNW(); calcNetWorth();
}
async function calcNetWorth(){
  try{
    const r = await api("POST", "/tools/net-worth", { assets: NW.assets, liabilities: NW.liabs });
    NW_LAST = r; showError("nwError", null);
    document.getElementById("nwStats").innerHTML = `
      <div class="stat">Net worth<b class="${r.net_worth >= 0 ? "badge-good" : "badge-warn"}">${rupees(r.net_worth)}</b></div>
      <div class="stat">Total you own<b>${rupees(r.total_assets)}</b></div>
      <div class="stat">Total you owe<b>${rupees(r.total_liabilities)}</b></div>
      <div class="stat">Easy to sell<b>${rupees(r.liquid_assets)}</b></div>`;
    document.getElementById("nwInsightText").textContent = r.insight;
    setHidden(["nwStats", "nwInsight", "nwSaveRow"], false);
    document.getElementById("nwCharts").hidden = !r.categories.length;
    if(r.categories.length) doughnutChart("nwPie", "nwpie", r.categories.map(c => c.category), r.categories.map(c => Math.round(c.value)));
    nwTrend();
  }catch(e){ showError("nwError", e); setHidden(["nwStats", "nwInsight", "nwSaveRow", "nwCharts"], true); }
}
function nwTrend(){
  const h = NW.history;
  document.getElementById("nwSnapNote").textContent = h.length ? `${h.length} snapshot${h.length > 1 ? "s" : ""} saved. Save one each month to see your progress.` : "Save a snapshot each month to see your progress.";
  if(!h.length){ destroyChart("nwtrend"); return; }
  lineChart("nwTrend", "nwtrend", h.map(x => x.date), [{ label: "Net worth", data: h.map(x => x.net), borderColor: "#1F3A68", backgroundColor: "rgba(31,58,104,.12)", fill: true, pointRadius: 4, tension: .2 }]);
}
function nwSnapshot(){
  if(!NW_LAST) return;
  const month = todayISO().slice(0, 7);
  NW.history = NW.history.filter(x => x.date.slice(0, 7) !== month).concat([{ date: todayISO(), net: Math.round(NW_LAST.net_worth) }]).slice(-60);
  saveNW(); nwTrend(); toast("Snapshot saved for this month.");
}

/* ---------------------------- rebalancing ---------------------------- */
function rbFromNetWorth(){
  const sums = {}; NW.assets.forEach(a => sums[a.category] = (sums[a.category] || 0) + (+a.value || 0));
  Object.entries(REB_FIELDS).forEach(([cat, [now]]) => document.getElementById(now).value = Math.round(sums[cat] || 0));
  toast("Filled from your net worth. Real estate and other items are left out.");
}
function rbFromRisk(){
  const mix = LS.get("fs-risk-mix", null);
  if(!mix){ toast("Answer the questions in 29 Risk Profile first.", "warn"); return; }
  Object.entries(REB_FIELDS).forEach(([cat, [, tgt]]) => document.getElementById(tgt).value = mix[cat] || 0);
}
async function calcRebalance(){
  try{
    const holdings = {}, targets = {};
    Object.entries(REB_FIELDS).forEach(([cat, [now, tgt]]) => { holdings[cat] = val(now); targets[cat] = val(tgt); });
    const r = await api("POST", "/tools/rebalance", { holdings, targets, tolerance: val("rbTol"), new_money: val("rbNew") });
    showError("rbError", null);
    const t = document.getElementById("rbTable"); t.hidden = false;
    t.innerHTML = `<tr><th>Part</th><th>Now</th><th>Now %</th><th>Target %</th><th>What to do</th></tr>` + r.rows.map(x => `<tr>
      <td>${escapeHtml(x.category)}</td><td>${rupees(x.value)}</td><td>${x.current_pct.toFixed(1)}%</td><td>${x.target_pct.toFixed(1)}%</td>
      <td>${x.action === "ok" ? `<span class="badge-good">Fine as it is</span>` : `<b class="${x.action === "buy" ? "badge-good" : "badge-warn"}">${x.action === "buy" ? "Buy" : "Sell"} ${rupees(Math.abs(x.move))}</b>`}</td></tr>`).join("");
    document.getElementById("rbInsightText").textContent = r.insight; document.getElementById("rbInsight").hidden = false;
  }catch(e){ showError("rbError", e); setHidden(["rbTable", "rbInsight"], true); }
}

/* ---------------------------- real return (XIRR) ---------------------------- */
const XR = LS.get("fs-xirr", null) || [{ date: new Date(Date.now() - 365 * 864e5).toISOString().slice(0, 10), amount: 0 }];
function xrRender(){
  document.getElementById("xrRows").innerHTML = XR.map((x, i) => `<div class="row nw-row">
    <div class="field"><input type="date" value="${x.date}" max="${todayISO()}" aria-label="Date of deposit" onchange="xrEdit(${i},'date',this.value)"></div>
    <div class="field"><input type="number" min="0" value="${x.amount || ""}" placeholder="Amount put in (₹)" aria-label="Amount in rupees" oninput="xrEdit(${i},'amount',this.value)"></div>
    <button type="button" class="btn secondary sm" onclick="xrRemove(${i})" aria-label="Remove this deposit">Remove</button></div>`).join("");
}
function xrEdit(i, key, v){ XR[i][key] = key === "amount" ? (+v || 0) : v; LS.set("fs-xirr", XR); }
function xrAdd(){ XR.push({ date: todayISO(), amount: 0 }); xrRender(); LS.set("fs-xirr", XR); }
function xrRemove(i){ XR.splice(i, 1); if(!XR.length) XR.push({ date: todayISO(), amount: 0 }); xrRender(); LS.set("fs-xirr", XR); }
async function calcXirr(){
  try{
    const flows = XR.filter(x => x.amount > 0 && x.date).map(x => ({ date: x.date, amount: x.amount }));
    const r = await api("POST", "/tools/xirr", { flows, current_value: val("xrNow") });
    showError("xrError", null);
    document.getElementById("xrStats").innerHTML = `
      <div class="stat">Yearly return (XIRR)<b class="${(r.xirr_pct || 0) >= 0 ? "badge-good" : "badge-warn"}">${r.xirr_pct == null ? "—" : r.xirr_pct.toFixed(1) + "%"}</b></div>
      <div class="stat">Money put in<b>${rupees(r.invested)}</b></div>
      <div class="stat">Worth today<b>${rupees(r.current_value)}</b></div>
      <div class="stat">Gain or loss<b class="${r.gain >= 0 ? "badge-good" : "badge-warn"}">${signed(r.gain)}</b></div>`;
    document.getElementById("xrInsightText").textContent = r.insight;
    setHidden(["xrStats", "xrInsight"], false);
  }catch(e){ showError("xrError", e); setHidden(["xrStats", "xrInsight"], true); }
}

/* ---------------------------- retirement risk test ---------------------------- */
async function calcFireRisk(){
  try{
    const r = await api("POST", "/goals/fire-risk", {
      current_age: val("fiAge"), retire_age: val("fiRetire"), life_expectancy: val("fiLife"), monthly_expenses: val("fiExpenses"),
      current_corpus: val("fiCorpus"), monthly_investment: val("fiMonthly"), inflation: val("fiInflation"),
      return_pre: val("fiPre"), return_post: val("fiPost"), withdrawal_rate: val("fiSwr"),
      risk_pre: val("frRiskPre"), risk_post: val("frRiskPost"), part_time_income: val("frPart") });
    showError("frError", null);
    const cls = r.level === "good" ? "badge-good" : "badge-warn";
    document.getElementById("frStats").innerHTML = `
      <div class="stat">Chance your money lasts<b class="${cls}">${r.success_pct.toFixed(0)}% · ${r.verdict}</b></div>
      <div class="stat">Middle case at ${val("fiRetire")}<b>${rupees(r.median_at_retirement)}</b></div>
      <div class="stat">Bad case at ${val("fiRetire")}<b>${rupees(r.bad_case_at_retirement)}</b></div>
      <div class="stat">Coast FIRE number<b class="${r.coast_reached ? "badge-good" : ""}">${rupees(r.coast_number)}</b></div>
      <div class="stat">Barista FIRE number<b>${rupees(r.barista_number)}</b></div>
      <div class="stat">Full FIRE number<b>${rupees(r.fire_number)}</b></div>`;
    lineChart("frChart", "frisk", r.bands.map(b => b.age), [
      { label: "Good case", data: r.bands.map(b => Math.round(b.p90)), borderColor: "#2E7D4F", borderDash: [5, 4], pointRadius: 0 },
      { label: "Middle case", data: r.bands.map(b => Math.round(b.p50)), borderColor: "#1F3A68", pointRadius: 0, borderWidth: 2.5 },
      { label: "Bad case", data: r.bands.map(b => Math.round(b.p10)), borderColor: "#A63232", borderDash: [5, 4], pointRadius: 0 }], { y: { beginAtZero: true } });
    CHARTS.frisk.options.scales.x.title = { display: true, text: "Age", color: themeColors().muted }; CHARTS.frisk.update();
    document.getElementById("frInsightText").textContent = r.insight;
    setHidden(["frStats", "frChartBox", "frInsight"], false);
  }catch(e){ showError("frError", e); setHidden(["frStats", "frChartBox", "frInsight"], true); }
}

/* ---------------------------- tax saver ---------------------------- */
async function calcTaxSaver(){
  try{
    const r = await api("POST", "/tools/tax-saver", { gross_income: val("tsIncome"), age_group: document.getElementById("tsAge").value,
      salaried: document.getElementById("tsSalaried").value === "1", sec80c: val("ts80c"), nps_80ccd1b: val("tsNps"), sec80d: val("ts80d"),
      home_loan_interest: val("tsHome"), hra_exemption: val("tsHra") });
    showError("tsError", null);
    document.getElementById("tsStats").innerHTML = `
      <div class="stat">Old-system tax now<b>${rupees(r.old_tax_now)}</b></div>
      <div class="stat">If 80C and NPS are full<b>${rupees(r.old_tax_if_full)}</b></div>
      <div class="stat">You could save<b class="badge-good">${rupees(r.extra_tax_saved)}</b></div>
      <div class="stat">New-system tax<b>${rupees(r.new_tax)}</b></div>`;
    document.getElementById("tsBars").innerHTML = r.sections.map(x => `<div style="margin-top:14px;">
      <div class="bar-label"><b>${escapeHtml(x.section)}</b><span class="muted" style="margin:0;">${rupees(x.used)} of ${rupees(x.limit)} used · ${rupees(x.remaining)} left${x.over_limit ? " · you entered more than the limit" : ""}</span></div>
      <div class="progress-track" role="progressbar" aria-valuenow="${x.used_pct.toFixed(0)}" aria-valuemin="0" aria-valuemax="100"><div class="progress-fill ${x.used_pct >= 100 ? "buy" : x.used_pct >= 50 ? "hold" : "sell"}" style="width:${Math.min(x.used_pct, 100)}%"></div></div>
      <div class="muted" style="margin:4px 0 0;">${escapeHtml(x.examples)}</div></div>`).join("");
    document.getElementById("tsInsightText").textContent = r.insight;
    setHidden(["tsStats", "tsInsight"], false);
  }catch(e){ showError("tsError", e); setHidden(["tsStats", "tsInsight"], true); document.getElementById("tsBars").innerHTML = ""; }
}

/* ---------------------------- safety net ---------------------------- */
async function calcSafety(){
  try{
    const r = await api("POST", "/tools/safety-net", { monthly_expenses: val("snExpenses"), savings: val("snSavings"), annual_income: val("snIncome"),
      age: val("snAge"), dependents: Math.round(val("snDeps")), job_type: document.getElementById("snJob").value, loans: val("snLoans"),
      existing_life_cover: val("snLife"), existing_health_cover: val("snHealth"), family_size: Math.max(1, Math.round(val("snFamily"))),
      metro: document.getElementById("snMetro").value === "1" });
    showError("snError", null);
    const f = r.emergency_fund, l = r.life_cover, h = r.health_cover;
    const block = (title, need, have, gap, note) => `<div class="stat-strip">
      <div class="stat" style="flex:2;min-width:200px;"><b style="font-size:16px;">${title}</b><span class="meta">${note}</span></div>
      <div class="stat">Needed<b>${rupees(need)}</b></div><div class="stat">You have<b>${rupees(have)}</b></div>
      <div class="stat">Still to add<b class="${gap > 0 ? "badge-warn" : "badge-good"}">${gap > 0 ? rupees(gap) : "Nothing"}</b></div></div>`;
    document.getElementById("snOut").innerHTML =
      block("Emergency fund", f.target, val("snSavings"), f.gap, `${f.months_needed} months of expenses. Your savings cover ${f.months_covered.toFixed(1)} months.`) +
      block("Life insurance (term)", l.needed, l.existing, l.gap, escapeHtml(l.basis.charAt(0).toUpperCase() + l.basis.slice(1))) +
      block("Health insurance", h.needed, h.existing, h.gap, "Hospital bills can wipe out savings quickly.");
    document.getElementById("snInsightText").textContent = r.insight; document.getElementById("snInsight").hidden = false;
  }catch(e){ showError("snError", e); document.getElementById("snOut").innerHTML = ""; document.getElementById("snInsight").hidden = true; }
}

/* ---------------------------- risk profile ---------------------------- */
let RISK_Q = null, RISK_LAST = null;
async function loadRiskQuestions(){
  const box = document.getElementById("rkQuestions");
  try{
    RISK_Q = (await api("GET", "/tools/risk-questions")).questions;
    box.innerHTML = RISK_Q.map((q, i) => `<fieldset class="rk-q"><legend>${i + 1}. ${escapeHtml(q.q)}</legend>${q.options.map((o, j) =>
      `<label class="rk-opt"><input type="radio" name="rq${i}" value="${j + 1}"> ${escapeHtml(o)}</label>`).join("")}</fieldset>`).join("");
  }catch(e){ box.innerHTML = `<div class="result-box sell">Could not load the questions: ${escapeHtml(e.message)}</div>`; }
}
function resetRisk(){ document.querySelectorAll("#rkQuestions input").forEach(i => i.checked = false); document.getElementById("rkOut").hidden = true; showError("rkError", null); }
async function calcRisk(){
  try{
    const answers = RISK_Q.map((_, i) => { const c = document.querySelector(`input[name="rq${i}"]:checked`); return c ? +c.value : 0; });
    if(answers.includes(0)) throw new Error("Please answer every question.");
    const r = await api("POST", "/tools/risk-profile", { answers }); RISK_LAST = r; showError("rkError", null);
    document.getElementById("rkStats").innerHTML = `<div class="stat">Your profile<b>${escapeHtml(r.profile)}</b></div><div class="stat">Score<b>${r.score} of ${r.max_score}</b></div>` +
      Object.entries(r.mix).map(([k, v]) => `<div class="stat">${escapeHtml(k.split(" (")[0])}<b>${v}%</b></div>`).join("");
    document.getElementById("rkInsight").textContent = r.insight;
    document.getElementById("rkOut").hidden = false;
    doughnutChart("rkPie", "rkpie", Object.keys(r.mix), Object.values(r.mix));
  }catch(e){ showError("rkError", e); document.getElementById("rkOut").hidden = true; }
}
function useRiskMix(){
  if(!RISK_LAST) return;
  LS.set("fs-risk-mix", { ...RISK_LAST.mix, "Cash & bank": 0 });
  showTab("networth"); rbFromRisk(); document.getElementById("rbTable").scrollIntoView({ block: "center" });
  toast("Your risk-profile mix is now the target. Fill in what you hold and press Show what to do.");
}

/* ---------------------------- first use of each tab ---------------------------- */
function toolsTabShown(name){
  if(name === "networth"){ nwRender(); xrRender(); if(NW.assets.some(a => a.value) || NW.liabs.some(a => a.value)) calcNetWorth(); }
  if(name === "risk" && !RISK_Q) loadRiskQuestions();
  if(name === "screener" && typeof screenerTabShown === "function") screenerTabShown();
  if(name === "scams" && typeof scamsTabShown === "function") scamsTabShown();
  if(name === "debt") dbRender();
}

/* ---------------------------- salary take-home ---------------------------- */
async function calcSalary(){
  try{
    const r = await api("POST", "/tools/salary", { ctc: val("slCtc"), basic_pct: val("slBasic"), hra_pct_of_basic: val("slHra"), variable_pay: val("slVar"),
      pf_on_full_basic: document.getElementById("slPfFull").value === "1", include_gratuity: document.getElementById("slGrat").value === "1",
      professional_tax: val("slPt"), extra_80c: val("sl80c"), hra_exemption: val("slHraEx"), age_group: document.getElementById("slAge").value });
    showError("slError", null);
    const best = r[r.better];
    document.getElementById("slStats").innerHTML = `
      <div class="stat">Monthly in hand<b class="badge-good">${rupees(best.take_home_month)}</b></div>
      <div class="stat">Better tax system<b>${r.better === "new" ? "New" : "Old"}</b></div>
      <div class="stat">Yearly tax<b>${rupees(best.tax)}</b></div>
      <div class="stat">Your PF a year<b>${rupees(r.employee_pf)}</b></div>`;
    const t = document.getElementById("slTable"); t.hidden = false;
    t.innerHTML = `<tr><th>Part of your CTC</th><th>Per month</th><th>Per year</th></tr>` + r.components.map(c => `<tr><td>${escapeHtml(c.name)}</td><td>${rupees(c.month)}</td><td>${rupees(c.year)}</td></tr>`).join("");
    const g = document.getElementById("slRegimes"); g.hidden = false;
    const line = (label, f) => `<tr><td>${label}</td><td>${f(r.new)}</td><td>${f(r.old)}</td></tr>`;
    g.innerHTML = `<tr><th>From your pay</th><th>New tax system</th><th>Old tax system</th></tr>` +
      `<tr><td>Gross pay (a year)</td><td>${rupees(r.gross_salary)}</td><td>${rupees(r.gross_salary)}</td></tr>` +
      `<tr><td>Your PF (a year)</td><td>−${rupees(r.employee_pf)}</td><td>−${rupees(r.employee_pf)}</td></tr>` +
      `<tr><td>Professional tax (a year)</td><td>−${rupees(r.professional_tax)}</td><td>−${rupees(r.professional_tax)}</td></tr>` +
      line("Income tax (a year)", x => "−" + rupees(x.tax)) + line("<b>In hand per month</b>", x => `<b>${rupees(x.take_home_month)}</b>`);
    document.getElementById("slInsightText").textContent = r.insight;
    const n = document.getElementById("slNote"); n.textContent = r.assumptions; n.hidden = false;
    document.getElementById("slInsight").hidden = false; document.getElementById("slStats").hidden = false;
  }catch(e){ showError("slError", e); setHidden(["slStats", "slTable", "slRegimes", "slInsight", "slNote"], true); }
}

/* ---------------------------- debt payoff ---------------------------- */
const DEBTS = LS.get("fs-debts", null) || [{ name: "", balance: 0, rate: 0, min_payment: 0 }];
function dbSave(){ LS.set("fs-debts", DEBTS); }
function dbRender(){
  const head = `<div class="row nw-head"><div class="field"><label>Name</label></div><div class="field"><label>Amount owed (₹)</label></div><div class="field"><label>Interest (% a year)</label></div><div class="field"><label>Minimum a month (₹)</label></div><span style="width:78px;"></span></div>`;
  document.getElementById("dbRows").innerHTML = head + DEBTS.map((d, i) => `<div class="row nw-row">
    <div class="field"><input type="text" value="${escapeHtml(d.name)}" placeholder="e.g. Credit card" aria-label="Name" oninput="dbEdit(${i},'name',this.value)"></div>
    <div class="field"><input type="number" min="0" value="${d.balance || ""}" placeholder="Amount owed (₹)" aria-label="Amount owed" oninput="dbEdit(${i},'balance',this.value)"></div>
    <div class="field"><input type="number" min="0" step="0.1" value="${d.rate || ""}" placeholder="Interest (% a year)" aria-label="Interest rate a year" oninput="dbEdit(${i},'rate',this.value)"></div>
    <div class="field"><input type="number" min="0" value="${d.min_payment || ""}" placeholder="Minimum a month (₹)" aria-label="Minimum payment a month" oninput="dbEdit(${i},'min_payment',this.value)"></div>
    <button type="button" class="btn secondary sm" onclick="dbRemove(${i})" aria-label="Remove this debt">Remove</button></div>`).join("");
}
function dbEdit(i, key, v){ DEBTS[i][key] = key === "name" ? v : (+v || 0); dbSave(); }
function dbAdd(){ DEBTS.push({ name: "", balance: 0, rate: 0, min_payment: 0 }); dbRender(); dbSave(); }
function dbRemove(i){ DEBTS.splice(i, 1); if(!DEBTS.length) DEBTS.push({ name: "", balance: 0, rate: 0, min_payment: 0 }); dbRender(); dbSave(); }
function dbSample(){
  DEBTS.splice(0, DEBTS.length, { name: "Credit card", balance: 50000, rate: 36, min_payment: 2500 }, { name: "Car loan", balance: 300000, rate: 9, min_payment: 8000 }, { name: "Phone EMI", balance: 20000, rate: 15, min_payment: 1500 });
  dbRender(); dbSave(); calcDebt();
}
const yearsMonths = m => m == null ? "more than 50 years" : `${Math.floor(m / 12)} yr ${m % 12} mo`;
async function calcDebt(){
  try{
    const r = await api("POST", "/tools/debt-payoff", { debts: DEBTS.filter(d => d.balance > 0), extra_monthly: val("dbExtra") });
    showError("dbError", null);
    const b = r.plans[r.best], mn = r.plans.minimum;
    document.getElementById("dbStats").innerHTML = `
      <div class="stat">Total owed<b>${rupees(r.total_debt)}</b></div>
      <div class="stat">Paying each month<b>${rupees(r.monthly_budget)}</b></div>
      <div class="stat">Debt-free in<b class="badge-good">${yearsMonths(b.months)}</b></div>
      <div class="stat">Interest you pay<b>${rupees(b.total_interest)}</b></div>
      <div class="stat">Saved by paying extra<b class="badge-good">${val("dbExtra") > 0 && mn.finished ? rupees(mn.total_interest - b.total_interest) : "—"}</b></div>`;
    const labels = r.plans.avalanche.curve.map((_, i) => i * r.chart_step_months);
    const ds = [{ label: "Highest interest first", data: r.plans.avalanche.curve.map(Math.round), borderColor: "#1F3A68", pointRadius: 0, borderWidth: 2.5 },
                { label: "Smallest first", data: r.plans.snowball.curve.map(Math.round), borderColor: "#B9840E", pointRadius: 0, borderDash: [6, 4] }];
    if(val("dbExtra") > 0) ds.push({ label: "Minimum payments only", data: r.plans.minimum.curve.map(Math.round), borderColor: "#A63232", pointRadius: 0, borderDash: [2, 4] });
    lineChart("dbChart", "debt", labels, ds, { y: { beginAtZero: true } });
    CHARTS.debt.options.scales.x.title = { display: true, text: "Months from now", color: themeColors().muted }; CHARTS.debt.update();
    const t = document.getElementById("dbOrder"); t.hidden = false;
    t.innerHTML = `<tr><th>Order to clear (${r.best === "avalanche" ? "highest interest first" : "smallest first"})</th><th>Cleared after</th></tr>` +
      b.order.map((o, i) => `<tr><td>${i + 1}. ${escapeHtml(o.name)}</td><td>${yearsMonths(o.month)}</td></tr>`).join("");
    document.getElementById("dbInsightText").textContent = r.insight;
    setHidden(["dbStats", "dbChartBox", "dbInsight"], false);
  }catch(e){ showError("dbError", e); setHidden(["dbStats", "dbChartBox", "dbOrder", "dbInsight"], true); }
}
