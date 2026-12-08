#!/usr/bin/env python3
"""cfp-paths.html: the bracket machine. Every one of the playoff's 2,048 brackets, live.

    python3 scripts/build_cfp_paths_page.py

Reads data/cfp-2026-inputs.json (the frozen snapshot that Issue 228 and its receipt use,
from scripts/cfp_paths.py --freeze) and inlines it, so the page and the piece can never
disagree. The browser enumerates all 2,048 brackets itself (it takes a millisecond),
then conditions on whatever winners the reader locks in: each click throws away every
bracket that disagrees and re-weights the rest. That is conditional probability, done by
counting. The game-chance formula below must stay the same as cfp_paths.models().
"""
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[1]
F = json.loads((REPO / "data/cfp-2026-inputs.json").read_text())
SEEDS = ["Georgia", "Utah", "Notre Dame", "Wake Forest", "Texas", "Tennessee",
         "Miami", "BYU", "Indiana", "Texas Tech", "Iowa", "Boise State"]
R = F["records"]
RC = R["calib"]
FEAT = {"sp": [F["teams"][t]["sp"] for t in SEEDS], "ypp": [F["teams"][t]["ypp_net"] for t in SEEDS]}
for k in ("wp", "sos", "mov", "srs"):
    FEAT[k] = [R["teams"][t][k] for t in SEEDS]
C = F["calib"]
bowl = lambda m: f"called {RC[m]['right']} of {RC[m]['n']} bowl winners, 2005-25"  # noqa: E731
MODELS = [  # key, label, what it knows, features, weights, sd, how it was tested
    ("coin", "Coin flips", "nothing: counting only", [], [], 1, "every game a coin"),
    ("record", "Record", "wins and losses", ["wp"], RC["record"]["coef"], RC["record"]["sd"], bowl("record")),
    ("record_sos", "Record + schedule", "wins, losses, and how good the opponents were",
     ["wp", "sos"], RC["record_sos"]["coef"], RC["record_sos"]["sd"], bowl("record_sos")),
    ("margin", "Scoring margin", "points for and against", ["mov"], RC["margin"]["coef"], RC["margin"]["sd"], bowl("margin")),
    ("srs", "Margin + schedule", "points, adjusted for opponents and home field (SRS)",
     ["srs"], RC["srs"]["coef"], RC["srs"]["sd"], bowl("srs")),
    ("sp", "SP+", "five factors from every play: efficiency, explosiveness, field position, finishing drives, turnovers",
     ["sp"], [C["sp_out"]["slope"]], C["sp_out"]["sd"],
     f"called {C['sp_out']['right']} of {C['sp_out']['n']} winners a week ahead, 2026"),
    ("ypp", "Yards per play", "yards per snap, offense and defense, adjusted for opponents",
     ["ypp"], [C["ypp_out"]["slope"]], C["ypp_out"]["sd"],
     f"called {C['ypp_out']['right']} of {C['ypp_out']['n']} winners a week ahead, 2026"),
    ("naive", "Yards per play, face value", "the same, NOT shrunk: what overconfidence looks like",
     ["ypp"], [C["ypp_in"]["slope"]], C["ypp_in"]["sd"],
     f"fit to its own {C['ypp_in']['n']} games: flattered"),
]
DATA = {"seeds": SEEDS, "frozen": F["frozen"], "home": 2.5, "feat": FEAT,
        "order": [m[0] for m in MODELS],
        "models": {m[0]: {"label": m[1], "knows": m[2], "f": m[3], "w": m[4], "sd": m[5], "test": m[6],
                          "coin": m[0] == "coin"} for m in MODELS}}

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Sports Page &mdash; The Bracket Machine</title>
<meta name="description" content="All 2,048 ways the College Football Playoff can go. Lock in a winner and watch every other chance move.">
<meta property="og:title" content="The Bracket Machine: All 2,048 Ways the Playoff Can Go">
<meta property="og:description" content="Lock in a winner and watch every other chance move. Conditional, joint and marginal probability, done by counting.">
<meta property="og:url" content="https://thesportspage.net/cfp-paths.html">
<meta property="og:type" content="website">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;0,900;1,400;1,700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Roboto+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--ink:#1a1208;--cream:#f5f0e8;--aged:#e0d8c5;--rust:#b83a1e;--steel:#2c4a6e;--gold:#c9962a;--muted:#6b5e4a;--div:#c8b99a;--card:#ede5d2}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
body{background:var(--aged);color:var(--ink);font-family:'Libre Baskerville',Georgia,serif;font-size:16px;line-height:1.7;padding:1.5rem 1rem 3rem}
.masthead{max-width:980px;margin:0 auto;text-align:center;border-top:4px solid var(--ink);padding:.5rem 0 0}
.kicker{font-family:'Roboto Mono',monospace;font-size:.68rem;letter-spacing:.22em;text-transform:uppercase;color:var(--muted)}
.title{font-family:'Playfair Display',serif;font-size:clamp(1.6rem,4vw,2.6rem);font-weight:700;letter-spacing:.04em;text-transform:uppercase;margin:.1rem 0}
.title a{color:inherit;text-decoration:none}
.datebar{display:flex;justify-content:space-between;font-family:'Roboto Mono',monospace;font-size:.65rem;color:var(--muted);letter-spacing:.1em;border-top:1px solid var(--ink);border-bottom:3px double var(--ink);padding:.3rem 0;margin-top:.3rem}
.paper{max-width:980px;margin:.8rem auto 0;background:var(--cream);padding:2rem 2.2rem 2.4rem;box-shadow:0 6px 40px rgba(0,0,0,.2);border:1px solid var(--div)}
@media(max-width:600px){.paper{padding:1.2rem .8rem}}
h1{font-family:'Playfair Display',serif;font-size:clamp(1.7rem,4vw,2.4rem);font-weight:900;line-height:1.12;margin-bottom:.4rem}
h2{font-family:'Playfair Display',serif;font-size:1.25rem;font-weight:900;margin:1.4rem 0 .4rem}
.deck{font-style:italic;font-size:1rem;color:var(--muted);border-left:3px solid var(--rust);padding-left:.9rem;margin:.6rem 0 1.2rem;line-height:1.5}
.chips{display:flex;gap:.3rem;flex-wrap:wrap;margin:.3rem 0 .8rem;font-family:'Roboto Mono',monospace;font-size:.68rem}
.chips button,.btn{font:inherit;font-family:'Roboto Mono',monospace;font-size:.68rem;letter-spacing:.06em;padding:.3rem .6rem;border:1px solid var(--div);background:var(--card);color:var(--ink);cursor:pointer}
.chips button[aria-pressed="true"]{background:var(--ink);color:var(--cream);border-color:var(--ink)}
.chips .lab{color:var(--muted);align-self:center;margin-right:.2rem;text-transform:uppercase;letter-spacing:.12em}
.status{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:.6rem;margin:.4rem 0 1rem}
.status div{background:#fffdf7;border:1px solid var(--div);padding:.5rem .7rem}
.status b{display:block;font-family:'Roboto Mono',monospace;font-size:1.5rem;font-weight:600;color:var(--steel);line-height:1.2}
.status span{font-size:.75rem;color:var(--muted);line-height:1.3;display:block}
.bracket{display:grid;grid-template-columns:repeat(4,1fr);gap:.6rem;align-items:stretch}
.col{display:flex;flex-direction:column}
@media(max-width:760px){.bracket{grid-template-columns:1fr}}
.col h3{font-family:'Roboto Mono',monospace;font-size:.62rem;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin-bottom:.3rem}
.col .games{display:flex;flex-direction:column;justify-content:space-around;gap:.6rem;flex:1}
.game{background:#fffdf7;border:1px solid var(--div);padding:.3rem .4rem}
.game .gl{font-family:'Roboto Mono',monospace;font-size:.56rem;color:var(--muted);letter-spacing:.08em;text-transform:uppercase}
.tm{display:grid;grid-template-columns:1fr 3.2rem;align-items:center;gap:.3rem;font-size:.78rem;line-height:1.25;padding:.18rem .25rem;cursor:pointer;border:1px solid transparent;position:relative}
.tm:hover{border-color:var(--div)}
.tm .bg{position:absolute;left:0;top:0;bottom:0;background:rgba(44,74,110,.13);z-index:0}
.tm span,.tm em{position:relative;z-index:1}
.tm em{font-style:normal;font-family:'Roboto Mono',monospace;font-size:.72rem;text-align:right}
.tm.locked{border-color:var(--rust);background:rgba(184,58,30,.08)}
.tm.locked span::before{content:"\2713  ";color:var(--rust);font-weight:700}
.tm.dead{opacity:.32;cursor:default}
.tm.dead:hover{border-color:transparent}
.sd{font-family:'Roboto Mono',monospace;font-size:.62rem;color:var(--muted)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:1.2rem}
@media(max-width:760px){.two{grid-template-columns:1fr}}
.row{display:grid;grid-template-columns:9.5rem 1fr 3.4rem;align-items:center;gap:.4rem;font-size:.8rem;margin:.12rem 0}
.row .b{height:10px;background:var(--card);position:relative}
.row .b i{position:absolute;left:0;top:0;bottom:0;background:var(--rust)}
.row em{font-style:normal;font-family:'Roboto Mono',monospace;font-size:.72rem;text-align:right}
.lad{width:100%;border-collapse:collapse;font-size:.78rem;margin:.4rem 0 .6rem}
.lad th{font-family:'Roboto Mono',monospace;font-size:.6rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);text-align:left;border-bottom:1.5px solid var(--steel);padding:.3rem .4rem;font-weight:400}
.lad td{padding:.35rem .4rem;border-bottom:1px solid var(--div);vertical-align:top;line-height:1.35}
.lad .n{text-align:right;font-family:'Roboto Mono',monospace;white-space:nowrap}
.lad .t{font-size:.7rem;color:var(--muted)}
.lad tr[data-m]{cursor:pointer}
.lad tr[data-m]:hover{background:rgba(44,74,110,.06)}
.lad tr.on{background:rgba(184,58,30,.08)}
.how{border-top:1px solid var(--div);margin-top:1.6rem;padding-top:.9rem;font-size:.9rem}
.how p{margin:.5rem 0}
.note{font-family:'Roboto Mono',monospace;font-size:.68rem;color:var(--muted)}
a{color:var(--steel)}
.footer{border-top:3px double var(--ink);padding-top:.7rem;margin-top:2rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:.3rem;font-family:'Roboto Mono',monospace;font-size:.63rem;color:var(--muted);letter-spacing:.07em}
</style>
<script src="assets/sitenav.js" defer></script>
__ANALYTICS__</head>
<body>
<div class="masthead">
  <div class="kicker">College Football &middot; Probability &middot; Plainly</div>
__MAST__  <div class="datebar"><span>The Bracket Machine</span><span>ratings frozen __FROZEN__</span></div>
</div>
<div class="paper">
  <h1>All 2,048 Ways the Playoff Can Go</h1>
  <p class="deck">Eleven games, two outcomes each. Every number below is computed from all 2,048 brackets at once. Click a team to lock it in as a winner: every bracket that disagrees drops out, and every other chance moves. That&rsquo;s conditional probability, done by counting.</p>

  <div class="chips" id="model" role="group" aria-label="Which rating sets the game chances">
    <span class="lab">Rating</span>
    <span id="chipset" style="display:contents"></span>
    <button class="btn" id="best" style="margin-left:auto">Show the likeliest bracket</button><button class="btn" id="reset">Clear all picks</button>
  </div>

  <p class="note" id="knows" style="margin:-.3rem 0 .7rem"></p>
  <div class="status">
    <div><b id="alive">2,048</b><span>brackets still possible, of 2,048</span></div>
    <div><b id="joint">100 in 100</b><span id="jointlab">chance of everything you&rsquo;ve locked in (a joint chance)</span></div>
    <div><b id="top">&nbsp;</b><span>the likeliest complete bracket still possible</span></div>
  </div>

  <div class="bracket" id="bracket"></div>

  <div class="two">
    <div><h2>Who wins it all</h2><div id="champs"></div></div>
    <div><h2>Every possible title game</h2><div id="finals"></div><button class="btn" id="more" style="margin-top:.4rem">Show all 36</button></div>
  </div>

  <h2>The same bracket, rating by rating</h2>
  <p style="font-size:.88rem">Each row runs all 2,048 brackets with a different rating, from knowing nothing to knowing a lot. Watch the likeliest bracket get likelier, and the number of brackets you need to cover half the chance shrink, as the rating learns more. Click a row to load it above.</p>
  <div id="ladder" style="overflow-x:auto"></div>

  <div class="how">
    <h2>How it works</h2>
    <p><strong>Conditional chance:</strong> the chance one team beats another, <em>if</em> they meet. It comes from a rating gap turned into a predicted margin, then into a chance with a normal curve. That&rsquo;s the number on each team in a first-round box.</p>
    <p><strong>Joint chance:</strong> the chance of several things all happening. A full bracket&rsquo;s joint chance is its eleven conditional chances multiplied together. The top box shows the joint chance of the picks you&rsquo;ve locked in.</p>
    <p><strong>Marginal chance:</strong> the chance a team gets somewhere by any route. Add up the joint chance of every bracket that takes it there. Every number in a later-round box is a marginal chance, and after you lock picks, a conditional one: the chance given what you&rsquo;ve locked.</p>
    <p><strong>Share it:</strong> the address bar keeps your picks, so the link you copy opens your bracket.</p>
    <p><strong>Heads in a row</strong> puts a chance on a coin: 1 in 8 is three heads straight, 1 in 256 is eight.</p>
    <p><strong>Why so many ratings?</strong> To show what each piece of information buys. Record, schedule and scoring margin come from the regular season alone; each was tested on every bowl and playoff game from 2005 to 2025, games it never saw, and that test sets how far a rating gap moves the chance. Record alone barely beats a coin there. SP+ and yards per play were tested a week ahead, all season. A rating built from games already played fits them too well, so every one is shrunk by what that test found. &ldquo;Face value&rdquo; skips the shrinking, so you can see what overconfidence looks like: the favorites swell and the long shots vanish. The full story is in <a href="https://thesportspage.net/published/228-bracket-paths.html">the issue</a>.</p>
    <p class="note">Seeds from the committee&rsquo;s December 6 bracket. First round on the higher seed&rsquo;s campus (2.5 points), later rounds neutral. SP+ from CollegeFootballData; adjusted yards per play is our own rating. Ratings frozen __FROZEN__ and not updated. Code: scripts/cfp_paths.py and scripts/build_cfp_paths_page.py.</p>
  </div>

  <div class="footer"><span>The Sports Page &middot; one question per issue, answered with numbers</span><a href="https://thesportspage.net/">thesportspage.net</a></div>
</div>
<script>
(function(){
var D = __DATA__;
var S = D.seeds, N = S.length;
function Phi(x){ // Abramowitz-Stegun erf, plenty for display
  var t = 1/(1+0.3275911*Math.abs(x)/Math.SQRT2), y = 1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-x*x/2);
  return x >= 0 ? 0.5*(1+y) : 0.5*(1-y); }
// games: [label, a, b, home]  a/b are seed numbers (1-12) or {g: game index}
var G = [["First round",5,12,1],["First round",6,11,1],["First round",7,10,1],["First round",8,9,1],
         ["Quarterfinal",1,{g:3},0],["Quarterfinal",4,{g:0},0],["Quarterfinal",3,{g:1},0],["Quarterfinal",2,{g:2},0],
         ["Semifinal",{g:4},{g:5},0],["Semifinal",{g:7},{g:6},0],["Title game",{g:8},{g:9},0]];
var COLS = [["First round",[3,0,2,1]],["Quarterfinals",[4,5,7,6]],["Semifinals",[8,9]],["Title game",[10]]];
var model = "sp", locks = {}, B = [], showAll = false;
function pwinM(mk, a, b, home){ var m = D.models[mk]; if (m.coin) return 0.5;
  var gap = 0; for (var i = 0; i < m.f.length; i++) gap += m.w[i]*(D.feat[m.f[i]][a]-D.feat[m.f[i]][b]);
  return Phi((gap + D.home*home)/m.sd); }
function pwin(a, b, home){ return pwinM(model, a, b, home); }
function enumerate(mk){ var out = [];
  for (var bits = 0; bits < 2048; bits++){
    var w = [], p = 1;
    for (var g = 0; g < 11; g++){
      var a = typeof G[g][1] === "number" ? G[g][1]-1 : w[G[g][1].g];
      var b = typeof G[g][2] === "number" ? G[g][2]-1 : w[G[g][2].g];
      var pa = pwinM(mk, a, b, G[g][3]), bit = (bits >> (10-g)) & 1;
      p *= bit ? 1-pa : pa; w.push(bit ? b : a); }
    out.push({w:w, p:p}); }
  return out; }
function ladder(){ var h = '<table class="lad"><thead><tr><th>Rating</th><th>What it knows</th><th>Favorite</th><th class="n">Likeliest bracket</th><th class="n">Brackets for half the chance</th><th>How it was tested</th></tr></thead><tbody>';
  D.order.forEach(function(mk){ var E = enumerate(mk), ch = {};
    E.forEach(function(x){ ch[x.w[10]] = (ch[x.w[10]]||0) + x.p; });
    var fav = Object.keys(ch).sort(function(a,b){ return ch[b]-ch[a]; }), top = ch[fav[0]];
    var tied = fav.filter(function(t){ return Math.abs(ch[t]-top) < 1e-9; });
    var ps = E.map(function(x){ return x.p; }).sort(function(a,b){ return b-a; }), c = 0, k = 0;
    while (c < 0.5) { c += ps[k]; k++; }
    var m = D.models[mk];
    h += '<tr data-m="' + mk + '"' + (mk === model ? ' class="on"' : '') + '><td><b>' + m.label + '</b></td><td>' + m.knows + '</td><td>' +
      (tied.length > 1 ? tied.length + " tied, 1 in " + oneIn(top) + " each" : S[fav[0]] + " " + fmt(top)) + '</td><td class="n">1 in ' + oneIn(ps[0]) + '</td><td class="n">' + k.toLocaleString() + '</td><td class="t">' + m.test + '</td></tr>'; });
  document.getElementById("ladder").innerHTML = h + '</tbody></table>'; }
function build(){ B = [];
  for (var bits = 0; bits < 2048; bits++){
    var w = [], p = 1;
    for (var g = 0; g < 11; g++){
      var a = typeof G[g][1] === "number" ? G[g][1]-1 : w[G[g][1].g];
      var b = typeof G[g][2] === "number" ? G[g][2]-1 : w[G[g][2].g];
      var pa = pwin(a, b, G[g][3]), bit = (bits >> (10-g)) & 1;
      p *= bit ? 1-pa : pa; w.push(bit ? b : a); }
    B.push({w:w, p:p}); } }
function live(){ return B.filter(function(x){ for (var g in locks) if (x.w[g] !== locks[g]) return false; return true; }); }
function fmt(v){ var c = 100*v; if (c >= 99.5) return c >= 99.95 ? "100" : c.toFixed(1); if (c >= 10) return c.toFixed(0); if (c >= 1) return c.toFixed(1); if (c >= 0.1) return c.toFixed(2); return c > 0 ? "<0.1" : "0"; }
function oneIn(v){ var n = 1/v; return n < 10 ? (Math.abs(n - Math.round(n)) < 0.05 ? String(Math.round(n)) : n.toFixed(1)) : n < 1000 ? Math.round(n).toString() : Math.round(n).toLocaleString(); }
function heads(v){ return Math.round(-Math.log(v)/Math.LN2); }
function saveUrl(){ var k = Object.keys(locks).map(function(g){ return g + "-" + (locks[g]+1); }).join(".");
  var q = (model !== "sp" ? "m=" + model : "") + (k ? (model !== "sp" ? "&" : "") + "picks=" + k : "");
  try { history.replaceState(null, "", location.pathname + (q ? "?" + q : "")); } catch (e) {} }
function render(){
  saveUrl();
  var L = live(), tot = L.reduce(function(s,x){ return s+x.p; }, 0), nl = Object.keys(locks).length;
  document.getElementById("alive").textContent = L.length.toLocaleString();
  document.getElementById("joint").textContent = nl ? "1 in " + oneIn(tot) : "all of it";
  document.getElementById("jointlab").textContent = nl ? "chance of the " + nl + " pick" + (nl>1?"s":"") + " you’ve locked, all together (a joint chance): as rare as " + heads(tot) + " heads in a row" : "lock a pick to see its joint chance";
  var best = L.reduce(function(m,x){ return x.p > m.p ? x : m; }, L[0]);
  document.getElementById("top").textContent = "1 in " + oneIn(best.p) + (nl ? " (1 in " + oneIn(best.p/tot) + " given your picks)" : "");
  var html = "";
  COLS.forEach(function(col){
    html += '<div class="col"><h3>' + col[0] + '</h3><div class="games">';
    col[1].forEach(function(g){
      var share = {}; L.forEach(function(x){ share[x.w[g]] = (share[x.w[g]]||0) + x.p; });
      var cand = [];
      B.forEach(function(x){ if (cand.indexOf(x.w[g]) < 0) cand.push(x.w[g]); });
      cand.sort(function(a,b){ return a-b; });
      html += '<div class="game"><div class="gl">' + G[g][0] + (G[g][3] ? ", on campus" : "") + '</div>';
      cand.forEach(function(t){
        var v = (share[t]||0)/tot, cls = locks[g] === t ? "tm locked" : v === 0 ? "tm dead" : "tm";
        html += '<div class="' + cls + '" data-g="' + g + '" data-t="' + t + '" role="button" tabindex="0"><i class="bg" style="width:' + (100*v).toFixed(1) + '%"></i><span><span class="sd">' + (t+1) + '</span> ' + S[t] + '</span><em>' + fmt(v) + '</em></div>'; });
      html += '</div>'; });
    html += '</div></div>'; });
  document.getElementById("bracket").innerHTML = html;
  var ch = {}, fi = {};
  L.forEach(function(x){ ch[x.w[10]] = (ch[x.w[10]]||0) + x.p; var k = S[x.w[8]] + " vs. " + S[x.w[9]]; fi[k] = (fi[k]||0) + x.p; });
  var cs = S.map(function(_,i){ return [i,(ch[i]||0)/tot]; }).sort(function(a,b){ return b[1]-a[1]; });
  var mx = cs[0][1];
  document.getElementById("champs").innerHTML = cs.map(function(c){
    return '<div class="row"><span>' + S[c[0]] + '</span><span class="b"><i style="width:' + (100*c[1]/mx).toFixed(1) + '%"></i></span><em>' + fmt(c[1]) + '</em></div>'; }).join("") +
    '<p class="note">chance in 100</p>';
  var fs = Object.keys(fi).map(function(k){ return [k, fi[k]/tot]; }).sort(function(a,b){ return b[1]-a[1]; });
  var mf = fs.length ? fs[0][1] : 1, show = showAll ? fs : fs.slice(0, 12);
  document.getElementById("finals").innerHTML = show.map(function(f){
    return '<div class="row" style="grid-template-columns:12.5rem 1fr 3.4rem"><span>' + f[0] + '</span><span class="b"><i style="width:' + (100*f[1]/mf).toFixed(1) + '%;background:var(--steel)"></i></span><em>' + fmt(f[1]) + '</em></div>'; }).join("") +
    '<p class="note">' + fs.length + ' title game' + (fs.length===1?"":"s") + ' still possible; chance in 100</p>';
  document.getElementById("more").style.display = fs.length > 12 ? "" : "none";
  document.getElementById("more").textContent = showAll ? "Show the top 12" : "Show all " + fs.length;
}
document.getElementById("bracket").addEventListener("click", function(e){
  var el = e.target.closest(".tm"); if (!el || el.classList.contains("dead")) return;
  var g = +el.dataset.g, t = +el.dataset.t;
  if (locks[g] === t) delete locks[g]; else locks[g] = t;
  render(); });
document.getElementById("bracket").addEventListener("keydown", function(e){ if ((e.key === "Enter" || e.key === " ") && e.target.classList.contains("tm")){ e.preventDefault(); e.target.click(); } });
function setModel(mk){ model = mk;
  [].forEach.call(document.querySelectorAll("#chipset button"), function(x){ x.setAttribute("aria-pressed", x.dataset.m === mk); });
  [].forEach.call(document.querySelectorAll("#ladder tr[data-m]"), function(x){ x.className = x.dataset.m === mk ? "on" : ""; });
  document.getElementById("knows").textContent = D.models[mk].label + ": " + D.models[mk].knows + ". " + D.models[mk].test.charAt(0).toUpperCase() + D.models[mk].test.slice(1) + ".";
  build(); if (!live().length) locks = {}; render(); }
document.getElementById("chipset").innerHTML = D.order.map(function(mk){ return '<button data-m="' + mk + '" aria-pressed="' + (mk === model) + '">' + D.models[mk].label + '</button>'; }).join("");
document.getElementById("chipset").addEventListener("click", function(e){ var b = e.target.closest("button"); if (b) setModel(b.dataset.m); });
document.getElementById("ladder").addEventListener("click", function(e){ var r = e.target.closest("tr[data-m]"); if (r) { setModel(r.dataset.m); window.scrollTo({top: document.getElementById("model").offsetTop - 60, behavior: "smooth"}); } });
document.getElementById("reset").addEventListener("click", function(){ locks = {}; render(); });
document.getElementById("more").addEventListener("click", function(){ showAll = !showAll; render(); });
document.getElementById("best").addEventListener("click", function(){
  var best = B.reduce(function(m,x){ return x.p > m.p ? x : m; }, B[0]); locks = {};
  best.w.forEach(function(t,g){ locks[g] = t; }); render(); });
(function(){ var q = new URLSearchParams(location.search), m = q.get("m");
  if (m && D.models[m]) model = m;
  (q.get("picks") || "").split(".").forEach(function(p){ var a = p.split("-"); if (a.length === 2 && +a[0] >= 0 && +a[0] < 11 && +a[1] >= 1 && +a[1] <= 12) locks[+a[0]] = +a[1] - 1; });
})();
ladder();
setModel(model);
})();
</script>
</body>
</html>
"""


def main():
    html = (HTML.replace("__DATA__", json.dumps(DATA)).replace("__FROZEN__", F["frozen"])
            .replace("__MAST__", MAST).replace("__ANALYTICS__", ANALYTICS))
    (REPO / "cfp-paths.html").write_text(html)
    print(f"wrote {REPO / 'cfp-paths.html'}")


MAST = '  <div class="title"><a href="https://thesportspage.net/"><style>@media(max-width:520px){img[data-emblem]{display:block!important;height:1.25em!important;margin:0 auto .2rem!important}}</style><img data-emblem src="https://thesportspage.net/assets/logo-badge.png" srcset="https://thesportspage.net/assets/logo-badge.png 1x, https://thesportspage.net/assets/logo-badge@2x.png 2x" alt="" width="40" height="40" style="display:inline-block;height:1.05em;width:auto;vertical-align:-.17em;margin-right:.28em;border:none">The Sports Page</a></div>\n'
ANALYTICS = '<script>\n/* Collapse the GitHub Pages path namespace into the custom domain\'s. Half of all\n   recorded traffic arrived as /the-sports-page/... because the site answers on\n   both pem725.github.io/the-sports-page and thesportspage.net, and GoatCounter\n   counted them as different pages. Also folds /index.html into /. */\nwindow.goatcounter = { path: function (p) {\n  return (p.replace(/^\\/the-sports-page/, \'\').replace(/\\/index\\.html$/, \'/\')) || \'/\';\n} };\n</script>\n<script data-goatcounter="https://thesportspage.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>\n<script defer src=\'https://static.cloudflareinsights.com/beacon.min.js\' data-cf-beacon=\'{"token": "7992ee8f5e134982b2c06f6268da0670"}\'></script>\n\n'

if __name__ == "__main__":
    main()
