#!/usr/bin/env python3
"""Build payroll-markets.html: payroll against city size, every season since 1985.

The interactive companion to Issue 231 (Tim's question). Reads
data/payroll/history.json, written by research/payroll/history.py --write, and
inlines it, so the page needs no fetch. Every number the page's prose quotes is
computed here from that file, so the words cannot drift from the chart.

    python3 research/payroll/history.py --write
    python3 scripts/build_payroll_markets.py

Shares the every-program.html stylesheet (copied at build time) so the two
interactive pages cannot drift apart in look.
"""
import json
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = REPO / "data/payroll/history.json"
OUT = REPO / "payroll-markets.html"


def era_mean(H, ruler, lo, hi, key="dbl"):
    v = [s["fits"][ruler][key] for y, s in H["seasons"].items()
         if lo <= int(y) <= hi and ruler in s["fits"]]
    return sum(v) / len(v)


def main():
    H = json.loads(DATA.read_text())
    ys = sorted(int(y) for y in H["seasons"])
    early = round(era_mean(H, "pop", 1985, 1994))
    late = round(era_mean(H, "pop", 2020, 2025))
    peak_y = max(ys, key=lambda y: H["seasons"][str(y)]["fits"]["pop"]["dbl"])
    low_y = min((y for y in ys if y >= 2007),
                key=lambda y: H["seasons"][str(y)]["fits"]["pop"]["dbl"])
    r2_early = round(100 * era_mean(H, "pop", 1985, 1994, "r2"))
    r2_late = round(100 * era_mean(H, "pop", 2020, 2025, "r2"))
    missing = [y for y in range(ys[0], ys[-1] + 1) if y not in ys]
    nums = {"EARLY": early, "LATE": late, "PEAK": peak_y, "LOW": low_y,
            "R2E": r2_early, "R2L": r2_late, "FIRST": ys[0], "LAST": ys[-1],
            "MISSING": f"{missing[0]}&ndash;{missing[-1]}" if missing else "none",
            "DROPPED": len(H["dropped"])}

    ep = (REPO / "every-program.html").read_text()
    shared = ep[ep.index('<link href="https://fonts'):ep.index("</style>")]
    page = TEMPLATE.replace("@@SHARED_CSS@@", shared)
    for k, v in nums.items():
        page = page.replace(f"@@{k}@@", str(v))
    page = page.replace("@@DATA@@", json.dumps(H, separators=(",", ":")))
    left = re.findall(r"@@[A-Z_]+@@", page)
    assert not left, left
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)} ({OUT.stat().st_size:,} bytes)", nums)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Sports Page &mdash; Payroll and City Size, Every Season Since 1985</title>
<meta name="description" content="Every MLB club's payroll against the size of its city, season by season since 1985, with three rulers for market size: people, income, and income after cost of living.">
<meta property="og:title" content="Payroll and City Size, Every Season Since 1985">
<meta property="og:description" content="A big city used to buy a club about @@EARLY@@% more payroll. Now it buys about @@LATE@@%. Slide through forty years.">
<meta property="og:url" content="https://thesportspage.net/payroll-markets.html">
<meta property="og:type" content="website">
<meta property="og:site_name" content="The Sports Page">
@@SHARED_CSS@@
svg{display:block;width:100%;height:auto;font-family:'Roboto Mono',monospace}
.readout{font-size:1.05rem;line-height:1.55;max-width:66ch}
.readout b{font-family:'Roboto Mono',monospace;color:var(--rust)}
.note{font-family:'Roboto Mono',monospace;font-size:12px;color:var(--muted)}
.ruler button{min-width:9em}
.yr{cursor:pointer}
</style>
<script data-goatcounter="https://thesportspage.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<script>addEventListener('load',function(){var s=document.createElement('script');s.src='https://static.cloudflareinsights.com/beacon.min.js';s.setAttribute('data-cf-beacon','{"token": "7992ee8f5e134982b2c06f6268da0670"}');document.head.appendChild(s)})</script>
<script src="assets/sitenav.js" defer></script>
</head>
<body>
<div class="masthead">
  <div class="kicker">Baseball &middot; A Reader Asks &middot; @@FIRST@@&ndash;@@LAST@@</div>
  <div class="title"><a href="https://thesportspage.net/"><style>@media(max-width:520px){img[data-emblem]{display:block!important;height:1.25em!important;margin:0 auto .2rem!important}}</style><img data-emblem src="https://thesportspage.net/assets/logo-badge.png" srcset="https://thesportspage.net/assets/logo-badge.png 1x, https://thesportspage.net/assets/logo-badge@2x.png 2x" alt="" width="40" height="40" style="display:inline-block;height:1.05em;width:auto;vertical-align:-.17em;margin-right:.28em;border:none">The Sports Page</a></div>
  <div class="tagline">Making the numbers mean something since the first pitch</div>
  <div class="datebar"><span>Payroll and City Size</span><span>Every Season @@FIRST@@&ndash;@@LAST@@</span><span>Answering Tim</span></div>
</div>
<div class="paper">
  <h1>Does a Big City Buy a Big Payroll? <em>More Than It Used To.</em></h1>
  <p class="deck">Each dot is one club in one season. Across is the size of its city; up is what it spent, against that year's middle club. The line is the rule of thumb for that year. In the late 1980s and early '90s, a city twice as big bought about @@EARLY@@% more payroll. Since 2020, about @@LATE@@%. Slide the years and watch the line tilt.</p>

  <div class="bar">
    <button id="play" class="primary" type="button">&#9654; Play</button>
    <div class="slider"><span class="clock" id="clock">@@LAST@@</span><input id="t" type="range" min="0" max="1" step="1" value="1" aria-label="Season"></div>
  </div>
  <div class="bar ruler">
    <span class="note">Measure the city by:</span>
    <div class="seg" role="group" aria-label="Market ruler">
      <button type="button" data-r="pop" aria-pressed="true">People</button>
      <button type="button" data-r="income" aria-pressed="false">Total income</button>
      <button type="button" data-r="real" aria-pressed="false">Income after prices</button>
    </div>
  </div>

  <p class="readout" id="readout"></p>
  <div id="scatter" role="img" aria-label="Scatter of club payroll against city size for the chosen season"></div>
  <p class="note" id="scnote"></p>

  <h2>The rule of thumb, season by season</h2>
  <p class="readout">Each mark answers one question for one season: <i>how much more did a club in a city twice as big spend?</i> The bar is the 95% range from re-drawing the clubs 2,000 times. Click a season to jump to it.</p>
  <div id="slopes" role="img" aria-label="Percent more payroll per doubling of city size, by season, with 95 percent ranges"></div>

  <div class="cols notes">
    <div>
      <h2>What to take home</h2>
      <p><b>The big-city edge has grown.</b> Averaged over @@FIRST@@&ndash;1994, doubling the city bought about @@EARLY@@% more payroll. Over 2020&ndash;@@LAST@@, about @@LATE@@%. The tilt was steepest in @@PEAK@@. One caution, and you should hold us to it: the payroll source changes between 2016 and 2020, so part of that last jump could be the ruler. The climb from the late '80s to the mid-2000s happens inside one source, and it is real.</p>
      <p><b>City size explains more of the spread than it used to.</b> It accounted for about @@R2E@@ of every 100 parts of the payroll spread in the early years and about @@R2L@@ now. That still leaves most of the spread to owners, not cities.</p>
      <p><b>Income is not a better ruler than people.</b> Switch the ruler and the line barely moves, because a metro's total income is mostly its headcount. Once population is in, income <i>per person</i> adds something we cannot pin down: in our test its 95% range ran from slightly below zero to large. Twenty-six U.S. cities are not enough to tell.</p>
    </div>
    <div>
      <h2>How this was built</h2>
      <p>Each season fits one straight line on the log scale: log payroll against log city size. A slope of 0.4 means a city twice as big spends 2<sup>0.4</sup> &minus; 1 &asymp; 32% more. The log scale is chosen for the shape of the data: city sizes span tenfold, and New York would otherwise hold the whole line by itself.</p>
      <p>Clubs that share a city each get the whole city. Cities are held to the same counties every year (2023 definitions), so a metro does not grow on paper because its border moved. Before 2001 the Canadian clubs are left out; Statistics Canada's consistent series starts that year. They are also left out of both income rulers, because no comparable measure exists.</p>
      <p><b>Gaps.</b> @@MISSING@@: no complete 30-club year-end list we could read. @@DROPPED@@ club-seasons with fewer than 20 salaried players in the Lahman database are dropped as incomplete. 2020 was paid for 60 games; that shifts the line down but not its tilt. Before 2017 the payrolls are summed player salaries; from 2020 they are the commissioner's year-end 40-man figures. The slope does not care about a method change that hits every club alike, but one that hits clubs unevenly would show up as a jump between the two.</p>
    </div>
  </div>
  <div class="src">Payrolls: Lahman Baseball Database 14.0, salaries 1985&ndash;2016 (summed by club); commissioner's office final payrolls 2020&ndash;2025 as published by the Associated Press (via theScore). Population and personal income: U.S. Bureau of Economic Analysis, CAINC1, counties summed to Census 2023 metro definitions; prices: BEA regional price parities (2008 on); Canada: Statistics Canada table 17-10-0148-01. Code: <a href="https://github.com/pem725/the-sports-page/blob/main/research/payroll/history.py" target="_blank" rel="noopener">research/payroll/history.py</a>.</div>
  <div class="foot"><span><a href="https://thesportspage.net/">&larr; The Sports Page</a></span><span>Payroll and City Size &middot; built from committed data</span></div>
</div>
<script>
(()=>{
const H=@@DATA@@;
const $=id=>document.getElementById(id);
const YS=Object.keys(H.seasons).map(Number).sort((a,b)=>a-b);
const LBL={pop:'people',income:'total income',real:'income after prices'};
const FOCUS=new Set(['Mets','Yankees','Dodgers','Milwaukee','Tampa Bay','Athletics','Boston','Kansas City']);
let ruler='pop', i=YS.length-1, playing=false, timer=null, pinned=new Set();
const slider=$('t'); slider.max=YS.length-1; slider.value=i;
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const col={ink:css('--ink'),rust:css('--rust'),steel:css('--steel'),muted:css('--muted'),div:css('--div'),gold:css('--gold'),card:css('--card')};
const RI={pop:3,income:4,real:5};
const fmt$=v=>v>=1e9?'$'+(v/1e9).toFixed(1)+' billion':'$'+Math.round(v/1e6)+' million';
const fmtP=v=>v>=1e6?(v/1e6).toFixed(1)+' million people':Math.round(v/1e3)+' thousand people';
const mult=v=>Math.abs(v-1)<1e-9?'1×':v>=1?(v<1.95?v.toFixed(1):Math.round(v))+'×':'1/'+(1/v<1.95?(1/v).toFixed(1):Math.round(1/v));
function median(a){a=[...a].sort((x,y)=>x-y);const n=a.length;return n%2?a[(n-1)/2]:(a[n/2-1]+a[n/2])/2;}

function scatter(){
  const y=YS[i], S=H.seasons[y], f=S.fits[ruler];
  const W=760,Hh=440,L=56,R=14,T=14,B=44;
  const pts=S.clubs.filter(c=>c[RI[ruler]]);
  if(!f||pts.length<20){ $('scatter').innerHTML=`<svg viewBox="0 0 ${W} 120"><text x="${W/2}" y="60" text-anchor="middle" fill="${col.muted}" font-size="14">Prices by city start in 2008. Pick another season or ruler.</text></svg>`; $('readout').textContent=''; $('scnote').textContent=''; return; }
  const mm=median(pts.map(c=>c[RI[ruler]])), mp=median(pts.map(c=>c[2]));
  const xs=pts.map(c=>Math.log2(c[RI[ruler]]/mm)), ys=pts.map(c=>Math.log2(c[2]/mp));
  const x0=-2.2,x1=2.6,y0=-2.2,y1=2.2;
  const X=v=>L+(v-x0)/(x1-x0)*(W-L-R), Y=v=>T+(y1-v)/(y1-y0)*(Hh-T-B);
  let s=`<svg viewBox="0 0 ${W} ${Hh}">`;
  for(const k of [-2,-1,0,1,2]){
    s+=`<line x1="${X(k)}" x2="${X(k)}" y1="${T}" y2="${Hh-B}" stroke="${col.div}" stroke-width="${k?0.6:1.2}"/>`;
    s+=`<text x="${X(k)}" y="${Hh-B+16}" text-anchor="middle" font-size="11" fill="${col.muted}">${mult(2**k)}</text>`;
    s+=`<line x1="${L}" x2="${W-R}" y1="${Y(k)}" y2="${Y(k)}" stroke="${col.div}" stroke-width="${k?0.6:1.2}"/>`;
    s+=`<text x="${L-6}" y="${Y(k)+4}" text-anchor="end" font-size="11" fill="${col.muted}">${mult(2**k)}</text>`;
  }
  s+=`<text x="${(L+W-R)/2}" y="${Hh-6}" text-anchor="middle" font-size="11.5" fill="${col.ink}">City size (${LBL[ruler]}), against the middle city that season</text>`;
  s+=`<text transform="translate(14 ${(T+Hh-B)/2}) rotate(-90)" text-anchor="middle" font-size="11.5" fill="${col.ink}">Payroll, against the middle club</text>`;
  // fit line in centered units: slope b on log scale is the same on log2
  const xbar=xs.reduce((a,b)=>a+b,0)/xs.length, ybar=ys.reduce((a,b)=>a+b,0)/ys.length;
  const ln=v=>ybar+f.b*(v-xbar);
  s+=`<line x1="${X(x0)}" y1="${Y(ln(x0))}" x2="${X(x1)}" y2="${Y(ln(x1))}" stroke="${col.rust}" stroke-width="2.2"/>`;
  const labels=[];
  pts.forEach((c,k)=>{
    const cx=X(Math.max(x0,Math.min(x1,xs[k]))), cy=Y(Math.max(y0,Math.min(y1,ys[k])));
    const hot=FOCUS.has(c[0])||pinned.has(c[0]);
    s+=`<circle cx="${cx}" cy="${cy}" r="${hot?5.5:4.2}" fill="${hot?col.steel:col.card}" stroke="${col.steel}" stroke-width="1.3" data-k="${k}" style="cursor:pointer"><title>${c[0]} (${c[1]}) ${y}: ${fmt$(c[2])}; ${ruler==='pop'?fmtP(c[3]):fmt$(c[RI[ruler]]*1e3)+' income'}</title></circle>`;
    if(hot) labels.push({cx,cy,t:c[0]});
  });
  // simple collision nudge: stack labels that overlap
  labels.sort((a,b)=>a.cy-b.cy); const placed=[];
  for(const l of labels){ let ly=l.cy-8, lx=l.cx+8, anchor='start'; if(lx>W-90){lx=l.cx-8;anchor='end';}
    for(const p of placed){ if(Math.abs(p.x-lx)<80&&Math.abs(p.y-ly)<12) ly=p.y+13; }
    placed.push({x:lx,y:ly});
    s+=`<text x="${lx}" y="${ly}" font-size="11.5" text-anchor="${anchor}" fill="${col.ink}" stroke="${col.card}" stroke-width="3" paint-order="stroke">${l.t}</text>`; }
  s+='</svg>'; $('scatter').innerHTML=s;
  $('scatter').querySelectorAll('circle').forEach(c=>c.addEventListener('click',()=>{const n=pts[+c.dataset.k][0]; pinned.has(n)?pinned.delete(n):pinned.add(n); scatter();}));
  const r2=Math.round(f.r2*100), lo=Math.round(f.dbl_lo), hi=Math.round(f.dbl_hi);
  $('readout').innerHTML=`In <b>${y}</b>, a club in a city twice as big (by ${LBL[ruler]}) spent about <b>${Math.round(f.dbl)}%</b> more, with a 95% range of ${lo}% to ${hi}%. City size accounts for about <b>${r2} of every 100</b> parts of the payroll spread that season. The middle club spent ${fmt$(S.median_pay)}.`;
  const notes=[]; if(y===2020) notes.push('2020 was paid for 60 games, so every payroll is about 37% of a full season; the tilt is unaffected.');
  if(ruler!=='pop') notes.push('Toronto (and Montreal) are left out of the income rulers.'); else if(y<2001) notes.push('Toronto and Montreal enter from 2001.');
  notes.push(`${pts.length} clubs. Click a dot to label it.`); $('scnote').textContent=notes.join(' ');
}

function slopes(){
  const W=760,Hh=260,L=56,R=14,T=14,B=34;
  const first=YS[0], last=YS[YS.length-1];
  const X=v=>L+(v-first+0.5)/(last-first+1)*(W-L-R);
  const vmin=-30,vmax=80, Y=v=>T+(vmax-v)/(vmax-vmin)*(Hh-T-B);
  let s=`<svg viewBox="0 0 ${W} ${Hh}">`;
  for(const k of [-20,0,20,40,60,80]){
    s+=`<line x1="${L}" x2="${W-R}" y1="${Y(k)}" y2="${Y(k)}" stroke="${col.div}" stroke-width="${k?0.6:1.2}"/>`;
    s+=`<text x="${L-6}" y="${Y(k)+4}" text-anchor="end" font-size="11" fill="${col.muted}">${k>0?'+':''}${k}%</text>`;
  }
  for(let yy=1985;yy<=last;yy+=5) s+=`<text x="${X(yy)}" y="${Hh-B+16}" text-anchor="middle" font-size="11" fill="${col.muted}">${yy}</text>`;
  if(YS.includes(2016)&&YS.includes(2020)) s+=`<text x="${X(2018)}" y="${Y(-22)}" text-anchor="middle" font-size="10" fill="${col.muted}">no list</text>`;
  YS.forEach((yy,k)=>{ const f=H.seasons[yy].fits[ruler]; if(!f) return;
    const on=k===i, c=on?col.rust:col.steel;
    s+=`<g class="yr" data-k="${k}"><rect x="${X(yy)-7}" y="${T}" width="14" height="${Hh-T-B}" fill="transparent"/>`;
    s+=`<line x1="${X(yy)}" x2="${X(yy)}" y1="${Y(Math.min(vmax,f.dbl_hi))}" y2="${Y(Math.max(vmin,f.dbl_lo))}" stroke="${c}" stroke-width="${on?2.4:1.4}" opacity="${on?1:.6}"/>`;
    s+=`<circle cx="${X(yy)}" cy="${Y(f.dbl)}" r="${on?5.5:3.4}" fill="${c}"><title>${yy}: +${Math.round(f.dbl)}% (${Math.round(f.dbl_lo)} to ${Math.round(f.dbl_hi)})</title></circle></g>`;
  });
  s+=`<text transform="translate(14 ${(T+Hh-B)/2}) rotate(-90)" text-anchor="middle" font-size="11" fill="${col.ink}">More payroll per doubling</text>`;
  s+='</svg>'; $('slopes').innerHTML=s;
  $('slopes').querySelectorAll('.yr').forEach(g=>g.addEventListener('click',()=>{stop(); i=+g.dataset.k; slider.value=i; draw();}));
}
function draw(){ $('clock').textContent=YS[i]; scatter(); slopes(); }
function stop(){ playing=false; clearInterval(timer); $('play').innerHTML='&#9654; Play'; }
$('play').addEventListener('click',()=>{ if(playing){stop();return;} if(i>=YS.length-1) i=0; playing=true; $('play').textContent='❚❚ Pause';
  timer=setInterval(()=>{ i++; if(i>=YS.length-1){i=YS.length-1; stop();} slider.value=i; draw(); },700); draw(); });
slider.addEventListener('input',()=>{stop(); i=+slider.value; draw();});
document.querySelectorAll('.ruler button').forEach(b=>b.addEventListener('click',()=>{ ruler=b.dataset.r;
  document.querySelectorAll('.ruler button').forEach(x=>x.setAttribute('aria-pressed',x===b)); draw(); }));
draw();
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
