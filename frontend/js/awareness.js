/* ============================================================
   30 SCAM AWARENESS, plus the footer tools (visit counter, copy link)
   and the feedback form on the About page
   ============================================================ */
const SCAM_SIGNS = [
  "It promises fixed or guaranteed high returns, for example 2% a week.",
  "I am told to decide today or the offer will end.",
  "The person contacted me first, by call, WhatsApp, Telegram or social media.",
  "I am asked to pay by gift card, crypto or into a personal account.",
  "The adviser or company is not registered with SEBI, RBI or another regulator.",
  "I cannot withdraw my money, or I must first pay a fee or tax to withdraw.",
  "They ask for my OTP, PIN or password, or to install a screen-sharing app.",
  "They want me to bring friends or family in so we can all earn more.",
];
const SCAMS = [
  ["Guaranteed-return and Ponzi schemes", "They promise high, steady returns and pay early members with new members' money. It collapses when new members stop joining.", "No honest investment guarantees high returns. Ask for the regulator's registration number and check it yourself."],
  ["Fake trading apps and tip groups", "A stranger adds you to a WhatsApp group full of \"profits\" and sends a link to a trading app. The app shows false gains until you try to withdraw.", "Trade only through apps of SEBI-registered brokers, downloaded from the official app store."],
  ["Fake IPO or allotment offers", "You are told to pay to get shares allotted before listing.", "A real IPO is applied for only through your broker or bank, with UPI mandate, and never needs a private payment."],
  ["UPI collect and refund scams", "A \"buyer\" sends a request and says to enter your PIN to receive money. A PIN is only ever needed to pay.", "You never need a PIN to receive money. Decline any request you did not expect."],
  ["KYC update and account-blocked messages", "A message says your account will close today unless you click a link and enter details.", "Banks do not ask for details by link or call. Open the bank's own app or visit the branch."],
  ["Loan-app harassment", "A quick-loan app takes your contacts and photos, then threatens you or shames you to pay far more than you borrowed.", "Borrow only from banks and NBFCs listed by the RBI. Do not give access to contacts or gallery."],
  ["Fake officials and \"digital arrest\"", "Callers claim to be police, customs or a court, say you are in trouble, and demand money to \"settle\" it over a video call.", "No agency arrests anyone over a video call or takes payment this way. Hang up and call 1930."],
  ["Crypto romance and investment traps", "A friendly online contact slowly persuades you to \"invest\" in a platform they control.", "Be careful with anyone you have never met who talks about money. Never send money to a platform a stranger recommends."],
  ["Deepfake endorsements", "A video of a famous person seems to recommend an investment. It is made by software.", "Real celebrities do not sell schemes through ads. Check the offer with the regulator."],
];
const QUIZ = [
  ["A scheme guarantees 3% return every week. This is most likely:", ["A normal fixed deposit", "A scam", "A government bond", "A mutual fund"], 1, "3% a week is over 300% a year. No safe investment gives this."],
  ["Inflation means:", ["Prices rise, so money buys less", "Your salary rises", "Banks pay more interest", "Shares go up"], 0, "If prices rise 6% a year, ₹100 buys only about ₹94 worth next year."],
  ["At 8% a year, money doubles in about (Rule of 72):", ["5 years", "9 years", "12 years", "20 years"], 1, "72 ÷ 8 = 9 years."],
  ["Where is the best place for an emergency fund?", ["Shares", "A savings account or liquid fund", "Gold jewellery", "A new business"], 1, "It must be safe and available the same day."],
  ["Diversification means:", ["Putting all money in one stock", "Spreading money over different investments", "Selling when prices fall", "Borrowing to invest"], 1, "If one investment falls, the others can cushion it."],
  ["Someone says they are from your bank and asks for your OTP. You should:", ["Give it quickly", "Give half of it", "Hang up and call the bank's official number", "Ask them to message you"], 2, "A bank never asks for your OTP."],
  ["SIP stands for:", ["Single Interest Plan", "Systematic Investment Plan", "Secure Income Policy", "Stock Index Product"], 1, "You invest a fixed amount every month."],
  ["Which body regulates the share market in India?", ["RBI", "SEBI", "IRDAI", "NABARD"], 1, "SEBI is the Securities and Exchange Board of India."],
  ["An investment with a higher possible return usually has:", ["Lower risk", "No risk", "Higher risk", "Guaranteed profit"], 2, "Return and risk go together."],
  ["What helps your credit score most?", ["Paying EMIs and card bills on time", "Applying for many loans", "Paying only the minimum", "Closing your oldest card"], 0, "On-time payment is the biggest factor."],
];
let QZ = { i: 0, score: 0 };

function scamsTabShown(){
  const checks = document.getElementById("scamChecks");
  if(!checks.children.length){
    checks.innerHTML = SCAM_SIGNS.map((t, i) => `<label class="rk-opt"><input type="checkbox" onchange="scamCheck()" aria-label="${escapeHtml(t)}"> ${escapeHtml(t)}</label>`).join("");
    document.getElementById("scamList").innerHTML = SCAMS.map(s => `<div class="card scam-card"><h3>${escapeHtml(s[0])}</h3><p><b>How it works:</b> ${escapeHtml(s[1])}</p><p><b>Protect yourself:</b> ${escapeHtml(s[2])}</p></div>`).join("");
    quizRender();
  }
}
function scamCheck(){
  const n = document.querySelectorAll("#scamChecks input:checked").length, box = document.getElementById("scamResult");
  box.hidden = n === 0;
  if(!n) return;
  const [cls, msg] = n === 1 ? ["hold", "One warning sign. Slow down and check the offer with the regulator before you do anything."]
    : n <= 3 ? ["sell", `${n} warning signs. This is very likely a scam. Do not send money or share any code.`]
    : ["sell", `${n} warning signs. Almost certainly a scam. Stop now, do not pay anything and call 1930 if you already did.`];
  box.className = "result-box " + cls; box.textContent = msg;
}
function quizRender(){
  const box = document.getElementById("quizBox");
  if(QZ.i >= QUIZ.length){
    const best = Math.max(QZ.score, LS.get("fs-quiz-best", 0)); LS.set("fs-quiz-best", best);
    const badge = QZ.score >= 9 ? "Money Expert" : QZ.score >= 6 ? "Smart Saver" : "Beginner";
    box.innerHTML = `<div class="stat-strip"><div class="stat">Your score<b>${QZ.score} of ${QUIZ.length}</b></div><div class="stat">Your badge<b>${badge}</b></div><div class="stat">Best score<b>${best} of ${QUIZ.length}</b></div></div>
      <p class="muted">Read the Knowledge Center to learn more, then try again.</p><button class="btn" onclick="QZ={i:0,score:0};quizRender()">Try again</button>`;
    return;
  }
  const [q, opts] = QUIZ[QZ.i];
  box.innerHTML = `<p class="muted" style="margin:0 0 6px;">Question ${QZ.i + 1} of ${QUIZ.length}</p><p style="font-weight:600;margin:0 0 10px;">${escapeHtml(q)}</p>` +
    opts.map((o, j) => `<button type="button" class="btn secondary quiz-opt" onclick="quizAnswer(${j})">${escapeHtml(o)}</button>`).join("") + `<div id="quizFeedback" aria-live="polite"></div>`;
}
function quizAnswer(j){
  const [, , right, why] = QUIZ[QZ.i];
  document.querySelectorAll(".quiz-opt").forEach((b, k) => { b.disabled = true; if(k === right) b.classList.add("quiz-right"); else if(k === j) b.classList.add("quiz-wrong"); });
  if(j === right) QZ.score++;
  document.getElementById("quizFeedback").innerHTML = `<div class="result-box ${j === right ? "buy" : "sell"}" style="margin-top:10px;">${j === right ? "Correct. " : "Not quite. "}${escapeHtml(why)}</div>
    <button class="btn" style="margin-top:10px;" onclick="QZ.i++;quizRender()">${QZ.i + 1 === QUIZ.length ? "See my score" : "Next question"}</button>`;
}

/* ---------------------------- footer tools ---------------------------- */
async function copyPageLink(){
  try{ await navigator.clipboard.writeText(location.href); toast("Link copied. It opens this same page."); }
  catch(e){ toast("Copy this address from the browser bar: " + location.href); }
}
(async function visitCounter(){
  const el = document.getElementById("visitCount");
  try{
    let seen = false; try{ seen = !!sessionStorage.getItem("fs-visited"); }catch(e){}
    const r = await api(seen ? "GET" : "POST", seen ? "/site/visits" : "/site/visit");
    try{ sessionStorage.setItem("fs-visited", "1"); }catch(e){}
    el.textContent = "Visits: " + (+r.visits).toLocaleString("en-IN");
  }catch(e){ el.hidden = true; }
})();

/* ---------------------------- feedback ---------------------------- */
async function sendFeedback(){
  const box = document.getElementById("fbStatus");
  try{
    const rating = document.getElementById("fbRating").value;
    await api("POST", "/feedback", { message: document.getElementById("fbMessage").value, rating: rating ? +rating : null,
      email: document.getElementById("fbEmail").value || null, page: LS.get("fs-tab", "") });
    box.hidden = false; box.className = "result-box buy"; box.textContent = "Thank you. Your feedback was sent.";
    document.getElementById("fbMessage").value = "";
  }catch(e){ box.hidden = false; box.className = "result-box sell"; box.textContent = "Error: " + (e.message || e); }
}
