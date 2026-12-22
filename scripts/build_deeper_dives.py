#!/usr/bin/env python3
"""
Bulk-generate Deeper Dive supplements for methodology pieces.
Same three-tier structure as the Jets and CFB JND pilots.

Each PIECE entry has its own The Idea / The Math / The Code body content;
SHELL holds the broadsheet+steel CSS shell and structural HTML once.
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLISHED = os.path.join(REPO, "published")

SHELL = """<!-- DEEPER DIVE for Issue #{issue_num} -->
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Deeper Dive — {supplement_title_plain} — The Sports Page</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;0,900;1,400;1,700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Roboto+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{--ink:#1a1208;--cream:#f5f0e8;--aged:#e0d8c5;--rust:#b83a1e;--steel:#2c4a6e;--gold:#c9962a;--muted:#6b5e4a;--div:#c8b99a;--card:#ede5d2;--green:#2a6e3f;--code-bg:#1a2330}}
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--aged);color:var(--ink);font-family:'Libre Baskerville',Georgia,serif;font-size:16px;line-height:1.72;padding:1.5rem 1rem 3rem}}
.masthead{{max-width:820px;margin:0 auto;text-align:center;border-top:4px solid var(--steel);padding:.5rem 0 0}}
.kicker{{font-family:'Roboto Mono',monospace;font-size:.68rem;letter-spacing:.22em;text-transform:uppercase;color:var(--steel);font-weight:600}}
.title{{font-family:'Playfair Display',serif;font-size:clamp(2rem,5vw,3.2rem);font-weight:700;line-height:1.1;letter-spacing:.04em;text-transform:uppercase;margin:.1rem 0}}
.tagline{{font-family:'Playfair Display',serif;font-style:italic;font-size:.95rem;color:var(--muted);margin:.2rem 0 .4rem}}
.datebar{{display:flex;justify-content:space-between;font-family:'Roboto Mono',monospace;font-size:.65rem;color:var(--muted);letter-spacing:.1em;border-top:1px solid var(--steel);border-bottom:3px double var(--steel);padding:.3rem 0;margin-top:.3rem}}
.paper{{max-width:820px;margin:.8rem auto 0;background:var(--cream);padding:2.5rem 3rem 2.8rem;box-shadow:0 6px 40px rgba(0,0,0,.2);border:1px solid var(--div)}}
@media(max-width:600px){{.paper{{padding:1.6rem 1.4rem}}}}
.hed{{font-family:'Playfair Display',serif;font-size:clamp(1.8rem,4.5vw,2.6rem);font-weight:900;line-height:1.15;margin-bottom:.4rem}}
.hed em{{color:var(--steel);font-style:italic}}
.deck{{font-family:'Libre Baskerville',serif;font-style:italic;font-size:1.05rem;color:var(--muted);border-left:3px solid var(--steel);padding-left:.9rem;margin:.8rem 0 1.2rem;line-height:1.5}}
.byline{{font-family:'Roboto Mono',monospace;font-size:.68rem;letter-spacing:.1em;color:var(--muted);text-transform:uppercase;margin-bottom:1.4rem}}
.toc{{background:var(--card);border:1px solid var(--div);padding:1rem 1.2rem;margin:1.2rem 0;font-family:'Roboto Mono',monospace;font-size:.78rem}}
.toc strong{{color:var(--steel);letter-spacing:.1em;text-transform:uppercase;font-size:.7rem;display:block;margin-bottom:.5rem}}
.toc a{{color:var(--ink);text-decoration:none;border-bottom:1px solid var(--div)}}
.toc a:hover{{border-bottom-color:var(--steel)}}
.toc-sep{{color:var(--muted);margin:0 .35rem}}
.back-link{{font-family:'Roboto Mono',monospace;font-size:.7rem;letter-spacing:.08em}}
.back-link a{{color:var(--rust);text-decoration:none;border-bottom:1px solid rgba(184,58,30,.3)}}
.tier{{margin:2.4rem 0 1.5rem;padding-top:1.5rem;border-top:3px double var(--steel)}}
.tier-kicker{{font-family:'Roboto Mono',monospace;font-size:.68rem;letter-spacing:.22em;text-transform:uppercase;color:var(--steel);font-weight:600;margin-bottom:.3rem}}
.tier-hed{{font-family:'Playfair Display',serif;font-size:1.6rem;font-weight:900;line-height:1.2;margin-bottom:.6rem}}
.tier-hed em{{color:var(--steel);font-style:italic}}
p{{margin-bottom:.9rem}}
.callout{{background:var(--card);border-left:4px solid var(--gold);padding:.9rem 1.1rem;margin:1.2rem 0;font-size:.92rem;line-height:1.65}}
.callout strong{{color:var(--rust)}}
table.def{{width:100%;border-collapse:collapse;font-size:.88rem;margin:1rem 0}}
table.def th{{font-family:'Roboto Mono',monospace;font-size:.63rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);border-bottom:2px solid var(--steel);padding:.4rem .6rem;text-align:left;background:var(--card)}}
table.def td{{padding:.55rem .6rem;border-bottom:1px solid var(--div);vertical-align:top}}
table.def tr:last-child td{{border-bottom:none}}
table.def .lab{{font-family:'Roboto Mono',monospace;font-size:.74rem;color:var(--steel);font-weight:600;width:80px;white-space:nowrap}}
.math-block{{font-family:'Roboto Mono',monospace;background:var(--steel);color:#dce8f5;padding:1rem 1.2rem;font-size:.82rem;line-height:1.85;margin:1rem 0;white-space:pre-wrap;overflow-x:auto}}
.math-block .accent{{color:var(--gold);font-weight:600}}
pre.code{{background:var(--code-bg);color:#e0e8f5;padding:1.2rem 1.4rem;font-family:'Roboto Mono',monospace;font-size:.78rem;line-height:1.65;overflow-x:auto;margin:1rem 0;border-left:4px solid var(--steel)}}
pre.code .kw{{color:#ff8b6b}}
pre.code .str{{color:#a8e0c8}}
pre.code .num{{color:#c9b890}}
pre.code .com{{color:#7d8a9c;font-style:italic}}
pre.code .fn{{color:#88c8ff}}
.snapshot-note{{font-family:'Roboto Mono',monospace;font-size:.66rem;color:var(--muted);letter-spacing:.05em;margin-top:-.5rem;margin-bottom:1.2rem;padding:.5rem .8rem;background:var(--card);border-left:3px solid var(--gold);font-style:italic}}
.snapshot-note a{{color:var(--steel)}}
.worked-example{{background:#fff;border:1px solid var(--div);padding:1rem 1.2rem;margin:1rem 0;font-size:.92rem}}
.worked-example h4{{font-family:'Playfair Display',serif;font-size:1.05rem;font-weight:700;color:var(--rust);margin-bottom:.5rem}}
.worked-example .step{{margin-left:1.2rem;margin-bottom:.4rem}}
.worked-example .verdict{{font-family:'Roboto Mono',monospace;font-size:.78rem;color:var(--rust);font-weight:600;letter-spacing:.05em;margin-top:.6rem}}
.footer{{border-top:3px double var(--steel);padding-top:.7rem;margin-top:2.5rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:.3rem;font-family:'Roboto Mono',monospace;font-size:.63rem;color:var(--muted);letter-spacing:.07em}}
.skip-link{{position:absolute;top:-40px;left:0;background:var(--ink);color:var(--cream);padding:.5rem 1rem;z-index:100;font-family:"Roboto Mono",monospace;font-size:.75rem;transition:top .2s}}.skip-link:focus{{top:0}}
hr{{border:none;border-top:1px solid var(--div);margin:1.5rem 0}}
</style>
<script data-goatcounter="https://thesportspage.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<script>addEventListener('load',function(){{var s=document.createElement('script');s.src='https://static.cloudflareinsights.com/beacon.min.js';s.setAttribute('data-cf-beacon','{{"token": "7992ee8f5e134982b2c06f6268da0670"}}');document.head.appendChild(s)}})</script>
</head>
<body>
<a href="#main-content" class="skip-link">Skip to main content</a>

<div class="masthead">
  <div class="kicker">Deeper Dive &middot; Methodology Supplement</div>
  <div class="title"><a href="../index.html" style="color:inherit;text-decoration:none">The Sports Page</a></div>
  <div class="tagline">Where the math lives</div>
  <div class="datebar">
    <span>Supplement to Issue No. {issue_num}</span>
    <span>{datebar_subject}</span>
    <span>For readers who want the math</span>
  </div>
</div>

<nav style="max-width:820px;margin:.4rem auto 0" class="back-link" aria-label="Page navigation">
  <a href="../index.html">&larr; Back to Archive</a> &middot;
  <a href="{main_filename}">Read the original article &rarr;</a>
</nav>

<div id="main-content" class="paper">

  <h1 class="hed">{supplement_title}</h1>

  <div class="deck">
    {deck}
  </div>

  <div class="byline">Methodology Supplement &middot; Issue #{issue_num} &middot; {byline_date}</div>

  <div class="toc" role="navigation" aria-label="Sections of this supplement">
    <strong>Three sections, jump to your level</strong>
    <a href="#the-idea">The Idea</a>
    <span class="toc-sep">&middot;</span>
    <a href="#the-math">The Math</a>
    <span class="toc-sep">&middot;</span>
    <a href="#the-code">The Code</a>
  </div>

  <section id="the-idea" class="tier" aria-labelledby="the-idea-hed">
    <div class="tier-kicker">The Idea</div>
{the_idea}
  </section>

  <section id="the-math" class="tier" aria-labelledby="the-math-hed">
    <div class="tier-kicker">The Math</div>
{the_math}
  </section>

  <section id="the-code" class="tier" aria-labelledby="the-code-hed">
    <div class="tier-kicker">The Code</div>
{the_code}
  </section>

  <hr>

  <p style="text-align:center;font-family:'Libre Baskerville',serif;font-style:italic;color:var(--muted);margin-top:1.5rem">
    Read the article that uses this analysis: <a href="{main_filename}" style="color:var(--rust)">{main_title} &rarr;</a>
  </p>

  <div class="footer">
    <span>The Sports Page &middot; Deeper Dive</span>
    <span>Methodology Supplement to Issue No. {issue_num}</span>
    <span>Reproducibility receipts on every methodology piece</span>
  </div>

</div>

</body>
</html>
"""


# ---------------------------------------------------------------------------
# Issue #1 — Skenes ERA: Gamma-Poisson Bayesian recovery
# ---------------------------------------------------------------------------
SKENES = {
    "filename": "001-skenes-era-deeper.html",
    "issue_num": "1",
    "datebar_subject": "Skenes' Recovery Model",
    "supplement_title": 'How We Modeled <em>Skenes\' Recovery</em>',
    "supplement_title_plain": "How We Modeled Skenes' Recovery",
    "deck": "The companion piece to Issue #1, &ldquo;The Night Paul Skenes Posted a 67.5 ERA.&rdquo; Three sections walk you from &ldquo;why does a small denominator wreck a rate stat&rdquo; through the Gamma-Poisson conjugate update through the Python that runs 200,000 simulated futures.",
    "byline_date": "Originally published March 27, 2026",
    "main_filename": "001-skenes-era.html",
    "main_title": "The Night Paul Skenes Posted a 67.5 ERA",

    "the_idea": """    <h2 id="the-idea-hed" class="tier-hed">Why <em>five earned runs</em> in two-thirds of an inning is a math problem</h2>

    <p>ERA is a rate stat: earned runs allowed per nine innings pitched. Like all rate stats, it&rsquo;s a ratio &mdash; a fraction with two parts that interact in dramatic ways when one of them gets small.</p>

    <p>Open the season with five earned runs in two-thirds of an inning, and your ERA is 67.5. The number is real arithmetic; it just lives in a region where the ratio is so unstable that any single event can move it enormously. The same five earned runs spread across nine full innings would make for an awful start, but a 5.00 ERA &mdash; a number you encounter all the time. The same five runs spread over a full season&rsquo;s 200 innings makes a 0.23 ERA, far below any full season on record. The runs are identical. The denominator is doing the work.</p>

    <div class="callout">
      <strong>How this is commonly misread.</strong> &ldquo;Skenes has a 67.5 ERA&rdquo; on Opening Day reads as a season-killing crisis. It isn&rsquo;t. It&rsquo;s a single bad event whose effect is amplified by an extremely small denominator. By the time he&rsquo;s thrown 80 innings, those five runs are diluted into a normal early-season sample. The headline number is true and it&rsquo;s misleading at the same time.</p>
    </div>

    <p>The deeper question is the recovery question: <em>how many starts will it take to bring the ERA back to a target value?</em> That requires more than a denominator argument. It requires a model of what Skenes&rsquo; rate of giving up earned runs actually is &mdash; updated with all his prior career evidence plus the Opening Day disaster &mdash; and a way to simulate the future starts that follow. That&rsquo;s the Bayesian piece, and it&rsquo;s where the Gamma-Poisson conjugate prior earns its keep.</p>""",

    "the_math": """    <h2 id="the-math-hed" class="tier-hed">The <em>Gamma-Poisson</em> conjugate update, in three steps</h2>

    <p>Treat earned runs as Poisson events: each inning is an independent trial with some unknown rate &lambda; (earned runs per inning). Skenes&rsquo; career has 70 ER over 320&#8532; IP coming into 2026; that&rsquo;s about 0.22 ER per inning, a career ERA of 1.96 (MLB Stats API; Issue #1 printed 71 and 324, which gives the same ERA). The Bayesian framing says: we don&rsquo;t know &lambda; precisely; we have a distribution of plausible values, and that distribution updates as we observe new data.</p>

    <p>The Gamma distribution is the conjugate prior for a Poisson rate. That means if our prior belief about &lambda; is Gamma(&alpha;, &beta;) and we then observe k events in T trials, the posterior is also Gamma &mdash; specifically Gamma(&alpha; + k, &beta; + T). Conjugacy keeps the math closed-form. No MCMC, no numerical integration; just two additions.</p>

    <div class="math-block"><span class="accent">Prior:</span>     &lambda; ~ Gamma(&alpha;, &beta;)
<span class="accent">Observe:</span>   k earned runs in T innings
<span class="accent">Posterior:</span> &lambda; ~ Gamma(&alpha; + k, &beta; + T)</div>

    <p>For Skenes, we use a weakly informative prior of Gamma(0.1, 0.1) and let his career data dominate. Adding the career numbers and then adding the Opening Day disaster:</p>

    <div class="math-block"><span class="accent">Prior:</span>             &lambda; ~ Gamma(0.1, 0.1)
<span class="accent">After career:</span>     &lambda; ~ Gamma(0.1 + 70, 0.1 + 320.67)
                              = Gamma(70.1, 320.77)
<span class="accent">After Opening Day:</span> &lambda; ~ Gamma(70.1 + 5, 320.77 + 0.667)
                              = Gamma(75.1, 321.43)
<span class="accent">Posterior mean:</span>    75.1 / 321.43 = 0.23 ER/inning
<span class="accent">Posterior ERA:</span>     0.234 &times; 9 = <span class="accent">2.10</span></div>

    <p>The Opening Day disaster moved the posterior mean from 1.97 to 2.10 &mdash; a meaningful but not catastrophic shift. And it leaves the best guess at his true rate above the target, which is why recovery needs luck as well as skill. The point estimate isn&rsquo;t the interesting answer, though. The interesting answer is the distribution of trajectories: starting from his new career line of 75 ER over 321&#8531; IP, drawing future starts from the posterior, when does the running ERA cross the 1.97 target (his career ERA before Opening Day, used in the article as a recovery target)?</p>

    <div class="worked-example">
      <h4>Worked example: the recovery deficit</h4>
      <p>To recover to a target ERA, the deficit (the runs above what the target would have allowed) must be erased.</p>
      <div class="step"><strong>Deficit:</strong> 9 &times; career_ER &minus; target_ERA &times; career_IP &nbsp;=&nbsp; 9 &times; 75 &minus; 1.97 &times; 321.33 &nbsp;=&nbsp; 675 &minus; 633 &nbsp;=&nbsp; <strong>about 42 deficit units</strong></div>
      <div class="step"><strong>Per-start contribution to recovery:</strong> if a future start goes 6.5 IP and gives up 2 ER (a 2.77 ERA for the day), it contributes 1.97 &times; 6.5 &minus; 9 &times; 2 &nbsp;=&nbsp; 12.8 &minus; 18 &nbsp;=&nbsp; &minus;5.2 (a solid start that still makes the deficit bigger)</div>
      <div class="step"><strong>Average future start at 1.97 ERA exactly:</strong> contributes 0 &mdash; the deficit never closes. Recovery requires pitching <em>better</em> than the target, not equal to it.</div>
      <div class="verdict">This is the key insight: average performance locks the career ERA above target forever.</div>
    </div>

    <div class="worked-example">
      <h4>What actually happened</h4>
      <div class="step">Skenes got his career ERA back to 1.97 on May 12 against Colorado, eight scoreless innings in his eighth start after Opening Day. The model put that between its 10th-percentile mark (7 starts) and its 25th (11 starts): a fast recovery, but well inside the range.</div>
      <div class="step">One correction to the issue itself: it said there was &ldquo;a 34% probability he never returns to 1.97 this season.&rdquo; The model says the reverse. About 34 in 100 simulated seasons get back within 32 starts; about 66 do not. He was one of the 34.</div>
      <div class="verdict">Career line from the MLB Stats API game log. He finished 2026 at a 3.82 ERA, so the 1.97 did not hold; the model only ever asked whether he would get back to it.</div>
    </div>""",

    "the_code": """    <h2 id="the-code-hed" class="tier-hed">200,000 simulated seasons, in <em>thirty lines</em></h2>

    <p>The recovery model runs Monte Carlo simulations from the posterior. Each iteration draws a candidate &lambda; from the Gamma posterior, then simulates start-by-start until either the running career ERA crosses the target (recovery) or 162 starts pass &mdash; about five seasons of work. About half the paths recover inside that window, and only about a third inside one 32-start season. The article&rsquo;s recovery table gives percentiles among the paths that recover.</p>

<pre class="code"><span class="kw">import</span> numpy <span class="kw">as</span> np

<span class="com"># Career state before Opening Day disaster</span>
prior_ip = <span class="num">320.667</span>
prior_er = <span class="num">70</span>
target_era = <span class="num">1.97</span>          <span class="com"># Skenes' career ERA before this start</span>

<span class="com"># Post-disaster cumulative</span>
bad_ip, bad_er = <span class="num">0.667</span>, <span class="num">5</span>
cur_ip = prior_ip + bad_ip
cur_er = prior_er + bad_er

<span class="com"># Gamma-Poisson posterior parameters (alpha=shape, beta=rate)</span>
alpha = <span class="num">0.1</span> + cur_er
beta = <span class="num">0.1</span> + cur_ip

N_SIM = <span class="num">200_000</span>
ip_mu, ip_sigma = <span class="num">6.5</span>, <span class="num">1.2</span>     <span class="com"># MLB SP per-start IP distribution</span>

starts_needed = np.full(N_SIM, <span class="num">162</span>, dtype=<span class="kw">int</span>)

<span class="kw">for</span> i <span class="kw">in</span> <span class="fn">range</span>(N_SIM):
    <span class="com"># Draw a candidate true rate from the posterior</span>
    lam = np.random.gamma(shape=alpha, scale=<span class="num">1.0</span>/beta)
    er, ip = cur_er + <span class="num">0.0</span>, cur_ip + <span class="num">0.0</span>

    <span class="kw">for</span> s <span class="kw">in</span> <span class="fn">range</span>(<span class="num">1</span>, <span class="num">163</span>):
        ip_s = <span class="fn">float</span>(np.clip(np.random.normal(ip_mu, ip_sigma), <span class="num">1.0</span>, <span class="num">9.0</span>))
        er_s = <span class="fn">int</span>(np.random.poisson(lam * ip_s))
        er += er_s
        ip += ip_s
        <span class="kw">if</span> er * <span class="num">9.0</span> / ip &lt;= target_era:
            starts_needed[i] = s
            <span class="kw">break</span>

recovered = starts_needed[starts_needed &lt; <span class="num">162</span>]
<span class="fn">print</span>(<span class="str">f"P(recover within 162 starts): {len(recovered)/N_SIM:.0%}"</span>)   <span class="com"># about 51%</span>
<span class="fn">print</span>(<span class="str">f"P(recover within 32 starts): {(starts_needed &lt;= 32).mean():.0%}"</span>)   <span class="com"># about 34%</span>
<span class="kw">for</span> p <span class="kw">in</span> [<span class="num">10</span>, <span class="num">25</span>, <span class="num">50</span>, <span class="num">75</span>, <span class="num">90</span>]:
    <span class="fn">print</span>(<span class="str">f"  {p}th pct: {int(np.percentile(recovered, p))} starts"</span>)
</pre>

    <div class="snapshot-note">Snapshot from this issue's analysis. The canonical version of this Bayesian recovery template lives in the <a href="https://github.com/pem725/the-sports-page/blob/main/SKILL.md">sports-stat-storyteller skill</a> and is reused in the Sunday Edition prediction scorecards. Each use adapts the prior parameters to the player.</div>

    <p><strong>To run it on a different pitcher</strong>: replace the four constants at the top &mdash; <span style="font-family:'Roboto Mono',monospace;font-size:.85em;background:var(--card);padding:.1em .35em">prior_ip, prior_er, target_era, (bad_ip, bad_er)</span> &mdash; with that pitcher&rsquo;s career numbers and the bad event you&rsquo;re recovering from. The model is sport-general for any rate stat with a Poisson-like generative process.</p>

    <h3 style="font-family:'Playfair Display',serif;font-size:1.1rem;font-weight:700;color:var(--steel);margin-top:1.4rem;margin-bottom:.5rem">Caveats and known limitations</h3>
    <ul style="margin:.3rem 0 .6rem 1.4rem;font-size:.92rem">
      <li>The Gamma(0.1, 0.1) prior is weakly informative. The career data dominates within a few hundred innings, but the prior matters for very early-career pitchers.</li>
      <li>Per-start innings sampled from N(6.5, 1.2). Skenes actually averaged about 5.9 innings a start in 2025; using that shifts the median by about two starts.</li>
      <li>The Poisson assumption (independent runs per inning) is approximate. Real games cluster &mdash; runs come in bunches via crooked-number innings. We have not tested how much this clustering widens the spread; treat the percentiles as somewhat too narrow.</li>
      <li>The target ERA is a recovery threshold, not a prediction. Skenes might end the season above it; the simulations describe the probability of reaching it within a 162-start window.</li>
    </ul>"""
}


# ---------------------------------------------------------------------------
# Issue #7 — Soto calf: Bayesian severity model
# ---------------------------------------------------------------------------
SOTO = {
    "filename": "010-soto-calf-deeper.html",
    "issue_num": "7",
    "datebar_subject": "Injury Severity Model",
    "supplement_title": "How We Modeled <em>Soto&rsquo;s Calf</em>",
    "supplement_title_plain": "How We Modeled Soto's Calf",
    "deck": "The companion piece to Issue #7, &ldquo;The $765 Million Calf.&rdquo; The night it ran, the MRI was still pending. A four-scenario prior and 200,000 simulated recoveries put the chance he would miss 10 or more games at 54 in 100. He missed 15. Here is how the number was built, and what one outcome can and cannot tell you about it.",
    "byline_date": "Originally published April 4, 2026",
    "main_filename": "010-soto-calf.html",
    "main_title": "The $765 Million Calf",

    "the_idea": """    <h2 id="the-idea-hed" class="tier-hed">When the MRI is pending, <em>&ldquo;how long?&rdquo;</em> has several answers at once</h2>

    <p>Soto felt his calf tighten running first to third in the Mets&rsquo; eighth game. When Issue #7 went out, nobody knew how bad it was: the MRI had not come back and he was not on the injured list. So the honest forecast is not one number of days. It is several possible injuries, each with its own length, weighted by how often calf tightness turns out to be each one.</p>

    <p>That is a <strong>prior over scenarios</strong>. Day-to-day tightness that clears in a few days; a 10-day IL stint; a longer strain; a bad one. Each scenario gets a probability and a range of days. Then you simulate: pick a scenario by its probability, pick a length inside its range, turn days into games, and repeat 200,000 times. What comes out is a whole distribution of games missed, and any question you like can be read off it.</p>

    <div class="callout">
      <strong>How this is commonly misread.</strong> &ldquo;54% he misses 10 games&rdquo; sounds like a coin flip with a lean. It is really two very different futures glued together: about 40 in 100 he misses almost nothing, and in most of the rest he misses two weeks or more. The average (about 13 games) describes almost nobody. When a forecast is lumpy, read the lumps, not the average.
    </div>

    <p>The 10-game line was the issue&rsquo;s headline question because it separates &ldquo;a scare&rdquo; from &ldquo;a real absence&rdquo;. A 10-day IL stint alone usually crosses it.</p>""",

    "the_math": """    <h2 id="the-math-hed" class="tier-hed">Four scenarios, a range for each, and <em>days turned into games</em></h2>

    <p>The prior the issue printed, for calf tightness in position players:</p>

    <table class="def">
      <thead><tr><th>Scenario</th><th>Days out</th><th>Prior</th></tr></thead>
      <tbody>
        <tr><td class="lab">Day-to-day</td><td>1&ndash;3</td><td>40%</td></tr>
        <tr><td class="lab">10-day IL</td><td>10&ndash;18</td><td>35%</td></tr>
        <tr><td class="lab">Extended</td><td>20&ndash;40</td><td>20%</td></tr>
        <tr><td class="lab">Worst case</td><td>40&ndash;60</td><td>5%</td></tr>
      </tbody>
    </table>

    <p>Two modeling choices turn that table into games. First, inside each range every length is equally likely. Second, days become games at about <strong>0.89 games per day</strong>, because teams get off days. The issue did not print that rate; its own scenario table (about 11 games for 10&ndash;15 days, about 33 for 30&ndash;45) implies close to it, and 0.89 reproduces every number the issue printed.</p>

    <div class="math-block"><span class="accent">Expected games missed:</span>  each scenario&rsquo;s middle length &times; 0.89, weighted by its prior  &asymp; <span class="accent">13</span>
<span class="accent">P(misses 10+ games):</span>     most of the 10-day IL range + all of extended + worst case  &asymp; <span class="accent">54%</span>
<span class="accent">P(misses under 5):</span>        the day-to-day scenario  &asymp; <span class="accent">40%</span></div>

    <p>Notice where the 54% comes from. Nearly all of it is the 60 in 100 chance that this is a real strain. The 40% chance of nothing much is what holds it near the middle. If you had known that night he was headed to the IL, the same model would have said about 90 in 100.</p>

    <div class="worked-example">
      <h4>Worked example: how the forecast landed</h4>
      <div class="step"><strong>What happened:</strong> the MRI found a right calf strain. The Mets put him on the 10-day IL on April 6, backdated to April 4, and activated him April 22. He missed <strong>15 games</strong> over 18 days (MLB Stats API transactions and schedule; ESPN agrees on the games).</div>
      <div class="step"><strong>Where that sits:</strong> 18 days is the top edge of the 10-day IL scenario, and 15 games is past the 10-game line.</div>
      <div class="step"><strong>Was it a hit?</strong> The forecast gave the 10-or-more side 54 in 100, and that side came true. The single most likely scenario, day-to-day at 40 in 100, did not.</div>
      <div class="verdict">A hit on the more likely side, which is all one outcome can show. Whether &ldquo;54 in 100&rdquo; was the right size takes dozens of forecasts like it; that is what the picks ledger and the Sunday scorecards are for.</div>
    </div>""",

    "the_code": """    <h2 id="the-code-hed" class="tier-hed">200,000 recoveries in <em>twenty lines</em></h2>

    <p>The whole model is a weighted draw of scenarios, a uniform draw of days inside each, and one multiplication. Vectorized with NumPy it runs in well under a second.</p>

<pre class="code"><span class="kw">import</span> numpy <span class="kw">as</span> np

<span class="com"># The issue's prior: calf tightness in position players</span>
scenarios = [  <span class="com"># (name, probability, shortest days, longest days)</span>
    (<span class="str">"day-to-day"</span>, <span class="num">0.40</span>,  <span class="num">1</span>,  <span class="num">3</span>),
    (<span class="str">"10-day IL"</span>,  <span class="num">0.35</span>, <span class="num">10</span>, <span class="num">18</span>),
    (<span class="str">"extended"</span>,   <span class="num">0.20</span>, <span class="num">20</span>, <span class="num">40</span>),
    (<span class="str">"worst case"</span>, <span class="num">0.05</span>, <span class="num">40</span>, <span class="num">60</span>),
]
GAMES_PER_DAY = <span class="num">0.89</span>   <span class="com"># off days; reproduces the issue's figures</span>
N = <span class="num">200_000</span>

rng = np.random.default_rng(<span class="num">7</span>)
probs = [s[<span class="num">1</span>] <span class="kw">for</span> s <span class="kw">in</span> scenarios]
lo = np.array([s[<span class="num">2</span>] <span class="kw">for</span> s <span class="kw">in</span> scenarios])
hi = np.array([s[<span class="num">3</span>] <span class="kw">for</span> s <span class="kw">in</span> scenarios])

pick = rng.choice(<span class="fn">len</span>(scenarios), size=N, p=probs)   <span class="com"># which injury is it?</span>
days = rng.uniform(lo[pick], hi[pick])                 <span class="com"># how long, within that scenario</span>
games = days * GAMES_PER_DAY

<span class="fn">print</span>(<span class="str">f"expected games missed: {games.mean():.1f}"</span>)      <span class="com"># about 12.6</span>
<span class="fn">print</span>(<span class="str">f"median games missed:   {np.median(games):.1f}"</span>)  <span class="com"># about 10.9</span>
<span class="fn">print</span>(<span class="str">f"P(under 5 games):  {(games &lt; 5).mean():.0%}"</span>)     <span class="com"># about 40%</span>
<span class="fn">print</span>(<span class="str">f"P(10+ games):      {(games &gt;= 10).mean():.0%}"</span>)   <span class="com"># about 54%</span>
<span class="fn">print</span>(<span class="str">f"P(30+ games):      {(games &gt;= 30).mean():.0%}"</span>)   <span class="com"># about 11%</span>
</pre>

    <div class="snapshot-note">This reproduces the issue&rsquo;s printed figures (12.6 expected, 10.9 median, 39.9%, 54.4% and 11.1%) to within a few tenths. The original run was not saved, and its days-to-games rate was not printed; 0.89 is the rate that matches.</div>

    <p><strong>To run it on another injury</strong>: replace the four scenarios with that injury&rsquo;s, and set GAMES_PER_DAY for the sport. Then update when news arrives: once he is on the IL, set the day-to-day scenario to zero and renormalize the rest.</p>

    <h3 style="font-family:'Playfair Display',serif;font-size:1.1rem;font-weight:700;color:var(--steel);margin-top:1.4rem;margin-bottom:.5rem">Caveats and known limitations</h3>
    <ul style="margin:.3rem 0 .6rem 1.4rem;font-size:.92rem">
      <li>The scenario probabilities are judgment informed by how calf tightness usually goes, not a fitted base rate. That is the weakest link, and the place to spend effort next time.</li>
      <li>Every length inside a range is treated as equally likely. Real recoveries bunch near the short end of each range.</li>
      <li>One fixed games-per-day rate ignores the actual schedule. For Soto it was close: 15 games in 18 days is 0.83.</li>
      <li>No reaggravation. A strain that comes back is a new injury, not a longer stay; Soto&rsquo;s did not come back.</li>
    </ul>"""
}


# ---------------------------------------------------------------------------
# Issue #19 — Spurious correlation: phi coefficient + multiple-comparison bias
# ---------------------------------------------------------------------------
SPURIOUS = {
    "filename": "019-spurious-correlation-deeper.html",
    "issue_num": "24",
    "datebar_subject": "The Phi-Coefficient Search",
    "supplement_title": "How We Found the <em>S&amp;P 500 / Mets</em> Spurious Correlation",
    "supplement_title_plain": "How We Found the S&P 500 / Mets Spurious Correlation",
    "deck": "The companion piece to Issue #24, &ldquo;Want to Know If the Mets Lost? Check the S&amp;P 500.&rdquo; The article is a joke. The method behind it is serious: a phi coefficient for six teams&rsquo; win-loss records against the market&rsquo;s daily direction, with the strongest one reported. A free lesson in why the best of several searches always looks better than it is.",
    "byline_date": "Originally published April 21, 2026",
    "main_filename": "019-spurious-correlation.html",
    "main_title": "Want to Know If the Mets Lost? Check the S&P 500.",

    "the_idea": """    <h2 id="the-idea-hed" class="tier-hed">Why <em>any two yes-or-no records</em> can look like a relationship</h2>

    <p>Take any two yes-or-no records over the same days &mdash; coin flips, the market up or down, a team&rsquo;s wins and losses &mdash; and one number, the phi coefficient, measures how closely one tracks the other. Phi runs from &minus;1 (always opposite) through 0 (unrelated) to +1 (always together). Over 13 days, two records that have nothing to do with each other still wander off zero: a typical miss is about 0.29 either way.</p>

    <p>Now test several teams and report the strongest. The best of six is not a typical draw; it is the most extreme one you found. That is the multiple-comparisons trap, and it is the engine behind every &ldquo;Bears win, market falls&rdquo; column you have ever read.</p>

    <div class="callout">
      <strong>How this is commonly misread.</strong> Spurious correlations get told as cute coincidences. The real story is the search. Test enough candidates and something always looks &ldquo;significant&rdquo;: test 30 teams at the usual 5% bar and you get at least one false alarm about 79 times in 100. The phi is real arithmetic. The implied cause is not.
    </div>

    <p>Issue #24 is a joke piece, but the joke does real teaching work. It said plainly that we tested six teams against the S&amp;P 500 over the same 16 trading days and reported the strongest. Most columns like it hide the search. We named it.</p>""",

    "the_math": """    <h2 id="the-math-hed" class="tier-hed">The phi coefficient and <em>why running it six times finds something</em></h2>

    <p>For two yes-or-no records (X, Y) over n days, build the 2&times;2 table:</p>

    <table class="def">
      <thead><tr><th></th><th>Y = 1</th><th>Y = 0</th><th>Row sum</th></tr></thead>
      <tbody>
        <tr><td class="lab">X = 1</td><td>a</td><td>b</td><td>a+b</td></tr>
        <tr><td class="lab">X = 0</td><td>c</td><td>d</td><td>c+d</td></tr>
        <tr><td class="lab">Col sum</td><td>a+c</td><td>b+d</td><td>n</td></tr>
      </tbody>
    </table>

    <p>The phi coefficient is:</p>

    <div class="math-block"><span class="accent">&phi;</span> = (ad &minus; bc) / sqrt((a+b)(c+d)(a+c)(b+d))</div>

    <p>It is the ordinary correlation between two 0/1 variables. When the two are unrelated, its spread is about 1/sqrt(n). For the Mets&rsquo; 13 matched days, that is about 0.28; simulation of the actual setup gives 0.29.</p>

    <p>Now run it for six teams against the S&amp;P 500 over the 16 trading days from March 26 to April 17 (12 or 13 game days per team) and keep the largest, whatever its sign. Simulating six teams with no connection to the market at all:</p>

    <div class="math-block">Largest |&phi;| of 6 unrelated teams, on average  &asymp; <span class="accent">0.47</span>
Chance the largest reaches 0.57 or more        &asymp; <span class="accent">23 in 100</span></div>

    <p>So even with no real relationship anywhere, a search like ours turns up a phi as strong as the Mets&rsquo; almost one time in four. The right reading of &ldquo;phi = &minus;0.57, best of six&rdquo; is &ldquo;the most extreme result of a small search&rdquo;, not &ldquo;a connection.&rdquo;</p>

    <div class="worked-example">
      <h4>Worked example: the actual Mets vs. S&amp;P run</h4>
      <p>Over the 16 trading days from March 26 to April 17, the Mets played on 13. They went 3&ndash;10 on those days; the S&amp;P 500 rose on 10 of them and fell on 3.</p>
      <table class="def" style="margin-top:.4rem">
        <tbody>
          <tr><td></td><td><strong>S&amp;P up</strong></td><td><strong>S&amp;P down</strong></td></tr>
          <tr><td><strong>Mets win</strong></td><td>1 (a)</td><td>2 (b)</td></tr>
          <tr><td><strong>Mets loss</strong></td><td>9 (c)</td><td>1 (d)</td></tr>
        </tbody>
      </table>
      <div class="step" style="margin-top:.5rem"><strong>Phi:</strong> (1&times;1 &minus; 2&times;9) / sqrt((1+2)(9+1)(1+9)(2+1)) &nbsp;=&nbsp; &minus;17 / sqrt(900) &nbsp;=&nbsp; &minus;17 / 30 &nbsp;=&nbsp; <strong>&minus;0.57</strong></div>
      <div class="step"><strong>Was this the largest of the six?</strong> Yes. The next was the Braves at &minus;0.30.</div>
      <div class="step"><strong>One more catch.</strong> The issue called this &ldquo;p &lt; 0.05&rdquo;, from a chi-square test. That test needs about five days expected in every cell; the Mets-win, market-down cell expects fewer than one. Fisher&rsquo;s exact test, made for tables this small, gives p = 0.11.</div>
      <div class="verdict">A phi of &minus;0.57 looks impressive. Across six teams, pure noise gets that far about 23 times in 100, and the exact test does not clear the 5% bar. We found nothing like a market signal.</div>
    </div>""",

    "the_code": """    <h2 id="the-code-hed" class="tier-hed">Phi across six teams, and <em>what noise would do</em></h2>

    <p>The full script, <a href="https://github.com/pem725/the-sports-page/blob/main/scripts/spurious-correlation.py">scripts/spurious-correlation.py</a>, holds each day&rsquo;s market direction and each team&rsquo;s result, keyed by date, and keeps only the days that have both. This sample runs on that data, adds the exact test, and simulates what an unrelated team would produce.</p>

<pre class="code"><span class="kw">import</span> importlib.util, math, io, contextlib
<span class="kw">import</span> numpy <span class="kw">as</span> np
<span class="kw">from</span> scipy.stats <span class="kw">import</span> fisher_exact

<span class="com"># Load the issue's data (dates -> 1/0) without printing its report</span>
spec = importlib.util.spec_from_file_location(<span class="str">"sc"</span>, <span class="str">"scripts/spurious-correlation.py"</span>)
sc = importlib.util.module_from_spec(spec)
<span class="kw">with</span> contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(sc)

<span class="kw">def</span> <span class="fn">table</span>(team, market):
    days = <span class="fn">sorted</span>(<span class="fn">set</span>(team) &amp; <span class="fn">set</span>(market))       <span class="com"># game days the market was open</span>
    a = <span class="fn">sum</span>(team[d] == <span class="num">1</span> <span class="kw">and</span> market[d] == <span class="num">1</span> <span class="kw">for</span> d <span class="kw">in</span> days)
    b = <span class="fn">sum</span>(team[d] == <span class="num">1</span> <span class="kw">and</span> market[d] == <span class="num">0</span> <span class="kw">for</span> d <span class="kw">in</span> days)
    c = <span class="fn">sum</span>(team[d] == <span class="num">0</span> <span class="kw">and</span> market[d] == <span class="num">1</span> <span class="kw">for</span> d <span class="kw">in</span> days)
    d_ = <span class="fn">sum</span>(team[d] == <span class="num">0</span> <span class="kw">and</span> market[d] == <span class="num">0</span> <span class="kw">for</span> d <span class="kw">in</span> days)
    <span class="kw">return</span> a, b, c, d_

<span class="kw">def</span> <span class="fn">phi</span>(a, b, c, d):
    den = math.sqrt((a+b) * (c+d) * (a+c) * (b+d))
    <span class="kw">return</span> (a*d - b*c) / den <span class="kw">if</span> den <span class="kw">else</span> <span class="num">0.0</span>

<span class="kw">for</span> name, games <span class="kw">in</span> sc.teams.items():
    a, b, c, d = <span class="fn">table</span>(games, sc.sp500)
    p = fisher_exact([[a, b], [c, d]])[<span class="num">1</span>]
    <span class="fn">print</span>(<span class="str">f"{name:22s} phi {phi(a, b, c, d):+.2f}   exact p {p:.2f}"</span>)
<span class="com"># New York Mets  phi -0.57  exact p 0.11 ... next largest: Braves -0.30</span>

<span class="com"># What six unrelated teams produce: coin-flip results on 13 days, market up 10 of 13</span>
rng = np.random.default_rng(<span class="num">1</span>)
mkt = [<span class="num">1</span>] * <span class="num">10</span> + [<span class="num">0</span>] * <span class="num">3</span>
best = []
<span class="kw">for</span> _ <span class="kw">in</span> <span class="fn">range</span>(<span class="num">20_000</span>):
    sims = []
    <span class="kw">for</span> _ <span class="kw">in</span> <span class="fn">range</span>(<span class="num">6</span>):
        x = rng.integers(<span class="num">0</span>, <span class="num">2</span>, <span class="num">13</span>)
        a = <span class="fn">sum</span>(xi == <span class="num">1</span> <span class="kw">and</span> m == <span class="num">1</span> <span class="kw">for</span> xi, m <span class="kw">in</span> <span class="fn">zip</span>(x, mkt))
        b = <span class="fn">sum</span>(xi == <span class="num">1</span> <span class="kw">and</span> m == <span class="num">0</span> <span class="kw">for</span> xi, m <span class="kw">in</span> <span class="fn">zip</span>(x, mkt))
        c = <span class="fn">sum</span>(xi == <span class="num">0</span> <span class="kw">and</span> m == <span class="num">1</span> <span class="kw">for</span> xi, m <span class="kw">in</span> <span class="fn">zip</span>(x, mkt))
        d = <span class="fn">sum</span>(xi == <span class="num">0</span> <span class="kw">and</span> m == <span class="num">0</span> <span class="kw">for</span> xi, m <span class="kw">in</span> <span class="fn">zip</span>(x, mkt))
        sims.append(<span class="fn">abs</span>(<span class="fn">phi</span>(a, b, c, d)))
    best.append(<span class="fn">max</span>(sims))
best = np.array(best)
<span class="fn">print</span>(<span class="str">f"average best |phi|: {best.mean():.2f}"</span>)            <span class="com"># about 0.47</span>
<span class="fn">print</span>(<span class="str">f"best reaches 0.57: {(best &gt;= 0.567).mean():.0%}"</span>)  <span class="com"># about 23%</span>
</pre>

    <div class="snapshot-note">The data lives in <a href="https://github.com/pem725/the-sports-page/blob/main/scripts/spurious-correlation.py">scripts/spurious-correlation.py</a>: six teams&rsquo; game-by-game results and the S&amp;P 500&rsquo;s daily direction, March 26 to April 17, 2026. Run this from the repository&rsquo;s top folder.</div>

    <p><strong>To run it on a different pair of records</strong>: swap in any two yes-or-no records keyed by date. Then be honest, like the article was, about how many candidates you tested &mdash; and run the noise simulation with that many.</p>

    <h3 style="font-family:'Playfair Display',serif;font-size:1.1rem;font-weight:700;color:var(--steel);margin-top:1.4rem;margin-bottom:.5rem">Caveats and known limitations</h3>
    <ul style="margin:.3rem 0 .6rem 1.4rem;font-size:.92rem">
      <li>Six teams is a small search, and teams that play each other have linked results, so the six comparisons are not fully independent. Test all 30 and at least one false alarm at the 5% bar becomes close to certain.</li>
      <li>Thirteen days is short. Longer windows shrink what chance alone produces (the spread falls like 1/sqrt(n)).</li>
      <li>Trading days &ne; baseball days. We kept only dates with both a market close and a game: weekends, Good Friday and off days drop out, leaving 12 or 13 days per team.</li>
      <li>The article&rsquo;s thesis is the joke. The method is real.</li>
    </ul>"""
}


# ---------------------------------------------------------------------------
# Issue #26 — Mets slow-start: Beta-Binomial posterior
# ---------------------------------------------------------------------------
METS = {
    "filename": "023-mets-slow-start-deeper.html",
    "issue_num": "26",
    "datebar_subject": "Beta-Binomial Season Posterior",
    "supplement_title": "How We Updated the <em>Mets&rsquo; Win Total</em> After 21 Games",
    "supplement_title_plain": "How We Updated the Mets' Win Total After 21 Games",
    "deck": "The companion piece to Issue #26, &ldquo;The 2026 Mets Are 7-14.&rdquo; Beta-Binomial Bayesian inference, walked from the conjugate intuition through the closed-form posterior to the Python. It also shows the arithmetic slip that put 80-82 in the issue when the model said about 76.",
    "byline_date": "Originally published April 23, 2026",
    "main_filename": "023-mets-slow-start.html",
    "main_title": "The 2026 Mets Are 7-14",

    "the_idea": """    <h2 id="the-idea-hed" class="tier-hed">A bad start <em>shifts the posterior</em>, but doesn&rsquo;t replace it</h2>

    <p>The intuition: a baseball team has some &ldquo;true&rdquo; win probability per game &mdash; the rate at which they would win across many games against a representative schedule. We don&rsquo;t know this rate exactly. We have an estimate from preseason projections (PECOTA, ZiPS, FanGraphs Steamer): 83 wins out of 162, or about .512. Then they play 21 games and win 7 of them. The .333 actual is much worse than the .512 prior. How should that update our belief about the team&rsquo;s true rate?</p>

    <p>The wrong answer: replace the prior entirely with the observed data. .333 win rate &times; 162 = 54 wins. That extrapolation treats 21 games as definitive, which they&rsquo;re not.</p>

    <p>The right answer: combine the prior and the data, weighted by their respective sample sizes. The Beta-Binomial conjugate model does this in closed form. The prior carries the equivalent of, say, 162 trials of evidence (the projection). The 21 actual games carry 21 trials. The posterior is a weighted average.</p>

    <div class="callout">
      <strong>How this is commonly misread.</strong> &ldquo;The Mets are on pace for 54 wins&rdquo; is a number every announcer says when a team starts 7-14. It&rsquo;s not wrong arithmetic; it&rsquo;s wrong inference. Pace assumes the current rate is the true rate. Bayesian inference asks &ldquo;what does the current rate plus everything we knew before tell us about the true rate?&rdquo; The answer for the Mets wasn&rsquo;t 54 wins. It was about 76, with a wide range. (The issue printed 80-82; the math section below shows the slip. The Mets finished 74-88.)</p>
    </div>

    <p>The piece&rsquo;s key claim &mdash; &ldquo;the math is unhappy, not final&rdquo; &mdash; is exactly the Bayesian posterior&rsquo;s shape. The bad start moves the central estimate about seven wins below the preseason projection, but it doesn&rsquo;t collapse to 54. The data isn&rsquo;t enough yet to override 162 games of accumulated projection evidence.</p>""",

    "the_math": """    <h2 id="the-math-hed" class="tier-hed">Beta-Binomial: <em>two parameters, two additions, done</em></h2>

    <p>If our prior belief about the win probability p is Beta(&alpha;, &beta;), and we then observe k wins in n games, the posterior is also Beta &mdash; specifically Beta(&alpha; + k, &beta; + n &minus; k). Like the Gamma-Poisson model, conjugacy means closed-form math; no MCMC needed.</p>

    <div class="math-block"><span class="accent">Prior:</span>     p ~ Beta(&alpha;, &beta;)
<span class="accent">Observe:</span>   k wins in n games
<span class="accent">Posterior:</span> p ~ Beta(&alpha; + k, &beta; + n &minus; k)</div>

    <p>For the 2026 Mets, we encode the preseason 83-win projection as Beta(83, 79). The shape parameters represent &ldquo;effective trials&rdquo;: 83 prior wins and 79 prior losses. The Beta(83, 79) prior has a mean of 83/162 = 0.512 and a moderate spread &mdash; reasonable confidence in the projection but not certainty.</p>

    <p>After observing 7 wins in 21 games, the posterior is:</p>

    <div class="math-block"><span class="accent">Prior:</span>          p ~ Beta(83, 79)
<span class="accent">Observed:</span>       7 wins, 14 losses
<span class="accent">Posterior:</span>      p ~ Beta(83 + 7, 79 + 14)
                  = Beta(90, 93)
<span class="accent">Posterior mean:</span>  90 / 183 = <span class="accent">.49</span></div>

    <p>Now the step the issue got wrong. Notice what the posterior describes: the rate for games <em>not yet played</em>. Twenty-one games were already in the books, and the Mets had won 7 of them. Those wins are banked; they do not get re-estimated.</p>

    <div class="math-block"><span class="accent">Wrong (as printed):</span>  162 &times; .49 = <span class="accent">80</span>   <span style="color:var(--muted)">counts the 21 played games again</span>
<span class="accent">Right:</span>               7 banked + 141 &times; .49 = <span class="accent">76 wins</span></div>

    <p>Hold onto where the seven lost wins went, from the preseason 83 to 76. About four were already gone: the projection expected roughly 11 wins in the first 21 games, and the Mets got 7. Only about three come from the model lowering its belief about the games ahead. The bad start costs you mostly through the games it already lost.</p>

    <p>Then the range. There are two kinds of uncertainty, and you should add both. We are unsure of the true rate, and even a known rate produces lucky and unlucky stretches over 141 games:</p>

    <div class="math-block"><span class="accent">Rate uncertainty only:</span>  7 + 141 &times; Beta(90, 93) 5th&ndash;95th pct  = <span class="accent">68 to 85</span>
<span class="accent">Rate + game-to-game luck:</span>  7 + BetaBinomial(141, 90, 93) 5th&ndash;95th = <span class="accent">63 to 89</span></div>

    <p>The second range is the honest one for a final record, because the season still has to be played. The Mets finished 74-88: two wins under the central estimate, well inside the range. The printed 80-82 was six wins too high, and none of that error came from the model.</p>

    <div class="worked-example">
      <h4>Worked example: how the streak-ending shifted the posterior</h4>
      <p data-scorecheck="skip">The losing streak reached twelve games before the Mets beat Minnesota 3-2 on April 22 and 10-8 on April 23 (MLB Stats API and ESPN). Four more games in (a loss on April 19, a loss on April 21, then the two wins), the Mets stood at 9-16 after 25 games:</p>
      <div class="step"><strong>New posterior:</strong> Beta(83+9, 79+16) = Beta(92, 95), mean .49</div>
      <div class="step"><strong>New projection:</strong> 9 banked + 137 &times; .49 = <strong>about 76 wins</strong></div>
      <div class="step"><strong>Change:</strong> under a tenth of a win. Four games is small next to a posterior worth 187 games of evidence, so the streak ending barely moved the estimate.</div>
      <div class="verdict">As <a href="sunday-003.html">Sunday Edition No. 003</a> put it: &ldquo;The math wasn&rsquo;t actually saying that. It was saying &lsquo;wait.&rsquo; The streak ending is what wait looks like.&rdquo;</div>
    </div>""",

    "the_code": """    <h2 id="the-code-hed" class="tier-hed">Beta-Binomial in <em>fifteen lines</em></h2>

    <p>The Beta-Binomial model is small enough that scipy&rsquo;s Beta distribution does all the work. We use scipy.stats.beta for the percent-point function (inverse CDF) to get credible intervals.</p>

<pre class="code"><span class="kw">from</span> scipy.stats <span class="kw">import</span> beta

<span class="com"># Preseason projection encoded as Beta prior</span>
<span class="com"># Beta(83, 79) -> mean 83/162 = 0.512 (the 83-win projection)</span>
prior_alpha = <span class="num">83</span>
prior_beta = <span class="num">79</span>

<span class="com"># Observed through April 18 (21 games)</span>
wins_observed = <span class="num">7</span>
losses_observed = <span class="num">14</span>
games_remaining = <span class="num">162</span> - (wins_observed + losses_observed)

<span class="com"># Posterior parameters (closed-form Beta-Binomial conjugate update)</span>
post_alpha = prior_alpha + wins_observed
post_beta = prior_beta + losses_observed

<span class="com"># Central estimate</span>
posterior_mean_p = post_alpha / (post_alpha + post_beta)
projected_total_wins = wins_observed + posterior_mean_p * games_remaining

<span class="fn">print</span>(<span class="str">f"Posterior mean p: {posterior_mean_p:.4f}"</span>)
<span class="fn">print</span>(<span class="str">f"Projected total wins: {projected_total_wins:.1f}"</span>)

<span class="com"># 90% credible interval (5th and 95th percentiles of remaining wins)</span>
p_lower = beta.ppf(<span class="num">0.05</span>, post_alpha, post_beta)
p_upper = beta.ppf(<span class="num">0.95</span>, post_alpha, post_beta)
ci_low = wins_observed + p_lower * games_remaining
ci_high = wins_observed + p_upper * games_remaining
<span class="fn">print</span>(<span class="str">f"90% CI, rate only: [{ci_low:.0f}, {ci_high:.0f}]"</span>)   <span class="com"># [68, 85]</span>

<span class="com"># Add game-to-game luck: wins in the remaining games are Beta-Binomial</span>
<span class="kw">from</span> scipy.stats <span class="kw">import</span> betabinom
lo = wins_observed + betabinom.ppf(<span class="num">0.05</span>, games_remaining, post_alpha, post_beta)
hi = wins_observed + betabinom.ppf(<span class="num">0.95</span>, games_remaining, post_alpha, post_beta)
<span class="fn">print</span>(<span class="str">f"90% range, final record: [{lo:.0f}, {hi:.0f}]"</span>)   <span class="com"># [63, 89]</span>
</pre>

    <div class="snapshot-note">Snapshot from this issue's analysis. The Beta-Binomial template is reused across every season-projection piece (Issues #4, #18, #26). Lives inline rather than in a dedicated script because each piece needs its own preseason prior.</div>

    <p><strong>To run it on a different team or sport</strong>: change <span style="font-family:'Roboto Mono',monospace;font-size:.85em;background:var(--card);padding:.1em .35em">prior_alpha</span> and <span style="font-family:'Roboto Mono',monospace;font-size:.85em;background:var(--card);padding:.1em .35em">prior_beta</span> to encode that team&rsquo;s preseason projection (multiply expected wins and losses by however many &ldquo;effective trials&rdquo; you want the prior to weigh, typically a full season). Then plug in observed wins/losses and games_remaining.</p>

    <h3 style="font-family:'Playfair Display',serif;font-size:1.1rem;font-weight:700;color:var(--steel);margin-top:1.4rem;margin-bottom:.5rem">Caveats and known limitations</h3>
    <ul style="margin:.3rem 0 .6rem 1.4rem;font-size:.92rem">
      <li>Treats every game as an independent trial with the same win probability. Real schedules are strength-of-opponent variable; this model averages over that.</li>
      <li>Ignores injuries that change the team&rsquo;s true rate mid-season. A Lindor calf injury halfway through doesn&rsquo;t feature in the posterior; an extension of this model would condition on roster state.</li>
      <li>The preseason projection is itself a model output (PECOTA / ZiPS / Steamer), not ground truth. We treat it as the prior, but it has its own uncertainty.</li>
      <li>The 162-trial weighting of the prior is a judgment call. A weaker prior (say 50 trials) would let observed data swing the posterior more aggressively.</li>
    </ul>"""
}


# ---------------------------------------------------------------------------
# Issue #32 — Stabilization thresholds: split-half reliability
# ---------------------------------------------------------------------------
STABILIZATION = {
    "filename": "026-stabilization-thresholds-deeper.html",
    "issue_num": "32",
    "datebar_subject": "Where Stabilization Thresholds Come From",
    "supplement_title": "Where <em>Stabilization Thresholds</em> Come From",
    "supplement_title_plain": "Where Stabilization Thresholds Come From",
    "deck": "The companion piece to Issue #32, &ldquo;When the Number Starts to Mean Something.&rdquo; The reference card&rsquo;s numbers (batting average settles at about 910 at-bats, strikeout rate at about 60 plate appearances) come from published research by Russell Carleton, who measured them with split-half reliability. Three sections walk you through what reliability means, the formula behind it, and a Python check you can run yourself.",
    "byline_date": "Originally published April 29, 2026",
    "main_filename": "026-stabilization-thresholds.html",
    "main_title": "When the Number Starts to Mean Something",

    "the_idea": """    <h2 id="the-idea-hed" class="tier-hed">A stat &ldquo;stabilizes&rdquo; when it stops <em>bouncing around</em></h2>

    <p>Split a hitter&rsquo;s season in two: his odd-numbered plate appearances and his even-numbered ones. Compute his strikeout rate on each half. If the stat measures something real about him, the two halves should agree &mdash; not exactly, but closely. Do that for every hitter and correlate the halves. That correlation is the stat&rsquo;s <strong>reliability</strong> at that sample size.</p>

    <p>Reliability of 0.5 is the point where his own number and the league average deserve equal weight: half of what you see is him, half is luck. The published thresholds use a stricter bar. Russell Carleton called a stat stabilized when the two halves correlate at <strong>0.7</strong>, and that is the convention behind every number in Issue #32.</p>

    <p>Different stats settle at very different sizes. Strikeout rate settles fast: every plate appearance gives a clean answer about something very personal to the hitter. Batting average settles slowly, because most of it runs through balls in play, where defense, parks and luck all pile on.</p>

    <div class="callout">
      <strong>How this is commonly misread.</strong> &ldquo;He&rsquo;s hitting .380 through 50 plate appearances&rdquo; sounds like an MVP. But 50 is about 5% of the 910 at-bats where batting average stabilizes, and the league average (about .245) still predicts his rest of season better than his .380 does. A hitter striking out 40% of the time through 50 plate appearances <em>is</em> telling you something: strikeout rate settles at about 60.
    </div>""",

    "the_math": """    <h2 id="the-math-hed" class="tier-hed">From split-half reliability to <em>the threshold formula</em></h2>

    <p>Reliability at sample size n, written &rho;(n), runs from 0 (pure noise) to 1 (perfect measurement). If each plate appearance is one more noisy look at the same talent, reliability grows with n in a fixed shape:</p>

    <div class="math-block"><span class="accent">&rho;(n) = n / (n + n*)</span></div>

    <p>Here n* is the sample where reliability reaches 0.5. It equals the luck variance of a single plate appearance divided by the spread of true talent across players: little luck, or a wide spread of talent, and the stat settles fast. Every stat follows the same curve; only n* changes. Solve for n* from one measured reliability:</p>

    <div class="math-block"><span class="accent">n* = n &times; (1 &minus; &rho;) / &rho;</span></div>

    <p>One catch, and it matters. The published thresholds are not n*. &ldquo;Batting average stabilizes at 910 at-bats&rdquo; marks where reliability reaches 0.7. Put &rho; = 0.7 and n = 910 into the formula and n* &asymp; 390 at-bats: that is where batting average is half talent, half luck. The 0.7 point always sits at 7/3 of n*.</p>

    <p>The table from Issue #32, against Carleton&rsquo;s values as listed in <a href="https://library.fangraphs.com/principles/sample-size/" target="_blank" rel="noopener">FanGraphs&rsquo; sample-size library</a> (all at the 0.7 bar):</p>

    <table class="def">
      <thead><tr><th>Stat</th><th>Stabilizes at</th><th>Why it&rsquo;s fast or slow</th></tr></thead>
      <tbody>
        <tr><td class="lab">K%</td><td>~60 PA</td><td>One clean signal per PA, very player-specific</td></tr>
        <tr><td class="lab">BB%</td><td>~120 PA</td><td>Approach-driven; consistent</td></tr>
        <tr><td class="lab">HR rate</td><td>~170 PA</td><td>Power is sticky</td></tr>
        <tr><td class="lab">OBP</td><td>~460 PA</td><td>Walks help; balls in play drag</td></tr>
        <tr><td class="lab">SLG / ISO</td><td>~320 / ~160 AB</td><td>Issue #32 printed ~550 PA; that is the figure for slugging allowed by <em>pitchers</em></td></tr>
        <tr><td class="lab">BABIP</td><td>~820 balls in play</td><td>Mostly luck until very large samples</td></tr>
        <tr><td class="lab">BA</td><td>~910 AB</td><td>Many noise inputs on every ball in play</td></tr>
      </tbody>
    </table>

    <div class="worked-example">
      <h4>Worked example: a hitter at .380 through 50 at-bats</h4>
      <p>What should you expect from him the rest of the way?</p>
      <div class="step"><strong>Half-and-half point:</strong> n* = 910 &times; 0.3 / 0.7 &asymp; 390 at-bats</div>
      <div class="step"><strong>Reliability at 50:</strong> &rho;(50) = 50 / (50 + 390) &asymp; 0.11</div>
      <div class="step"><strong>Shrink toward the league:</strong> expected = &rho; &times; observed + (1 &minus; &rho;) &times; league &nbsp;=&nbsp; 0.11 &times; .380 + 0.89 &times; .245 &nbsp;&asymp;&nbsp; <strong>.26</strong></div>
      <div class="verdict">After 50 at-bats, the best guess for a .380 hitter is about .260: only 15 points above an ordinary hitter. The hot start has barely moved the needle.</div>
    </div>""",

    "the_code": """    <h2 id="the-code-hed" class="tier-hed">Measure n* yourself, and <em>check it on a known answer</em></h2>

    <p>The split-half correlation is already the reliability of a sample that size, so it gives n* directly; no further adjustment is needed. The sample below first builds a league where we know the right answer, then checks that the function finds it.</p>

<pre class="code"><span class="kw">import</span> numpy <span class="kw">as</span> np
<span class="kw">from</span> scipy.stats <span class="kw">import</span> pearsonr

<span class="kw">def</span> <span class="fn">stabilization_threshold</span>(first_half, second_half, n_per_half):
    <span class="str">&quot;&quot;&quot;Split-half reliability -&gt; the sample size where a stat is half signal.

    first_half, second_half: one rate per player, from odd and even PAs.
    n_per_half: how many PAs each half holds.
    &quot;&quot;&quot;</span>
    r, _ = pearsonr(first_half, second_half)      <span class="com"># reliability of an n_per_half sample</span>
    n_star = n_per_half * (<span class="num">1</span> - r) / r             <span class="com"># reliability 0.5: half signal, half luck</span>
    n_70 = n_star * <span class="num">0.7</span> / <span class="num">0.3</span>                     <span class="com"># reliability 0.7: the published convention</span>
    <span class="kw">return</span> r, n_star, n_70

<span class="com"># Check it on a league where we know the answer: 400 hitters,</span>
<span class="com"># true strikeout rates around .22 (spread .055), 150 PA in each half.</span>
rng = np.random.default_rng(<span class="num">7</span>)
talent = np.clip(rng.normal(<span class="num">0.22</span>, <span class="num">0.055</span>, <span class="num">400</span>), <span class="num">0.02</span>, <span class="num">0.6</span>)
n = <span class="num">150</span>
odd = rng.binomial(n, talent) / n
even = rng.binomial(n, talent) / n
r, n_star, n_70 = <span class="fn">stabilization_threshold</span>(odd, even, n)
true_n_star = (<span class="num">0.22</span> * <span class="num">0.78</span>) / <span class="num">0.055</span>**<span class="num">2</span>            <span class="com"># luck variance / talent variance</span>
<span class="fn">print</span>(<span class="str">f"split-half r {r:.2f}; n* {n_star:.0f} PA (true {true_n_star:.0f}); 0.7 point {n_70:.0f} PA"</span>)
<span class="com"># split-half r 0.72; n* 57 PA (true 57); 0.7 point 133 PA</span>
</pre>

    <div class="snapshot-note">The thresholds in Issue #32 are published values, not ours: the baseball numbers are Russell Carleton&rsquo;s (Baseball Prospectus; he also wrote as &ldquo;Pizza Cutter&rdquo;), collected in <a href="https://library.fangraphs.com/principles/sample-size/" target="_blank" rel="noopener">FanGraphs&rsquo; sample-size library</a>. We have not recomputed them from raw data; the code above shows the method and proves it on a league where the answer is known.</div>

    <p><strong>To run it on real data</strong>: take every hitter with enough plate appearances, split each one&rsquo;s season into odd and even plate appearances (a first-half/second-half split mixes in aging, injuries and slumps), compute the rate on each half, and pass the two arrays in. Use a fixed number of plate appearances per half for everyone.</p>

    <h3 style="font-family:'Playfair Display',serif;font-size:1.1rem;font-weight:700;color:var(--steel);margin-top:1.4rem;margin-bottom:.5rem">Caveats and known limitations</h3>
    <ul style="margin:.3rem 0 .6rem 1.4rem;font-size:.92rem">
      <li>The formula assumes every plate appearance is an equal, independent look at the same talent. Aging, injuries and changes of approach break that; treat n* as an approximation.</li>
      <li>The cutoff is a convention. The published thresholds use 0.7; the point where a player&rsquo;s own number and the league average get equal weight is 0.5, which comes much sooner (3/7 of the way).</li>
      <li>The thresholds are pooled across all hitters. A league with a wider spread of talent settles faster.</li>
      <li>Counting stats (HR, RBI, runs) have no threshold in this sense; the framework applies to rates.</li>
    </ul>"""
}


# ---------------------------------------------------------------------------
# Generate
# ---------------------------------------------------------------------------
def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=PUBLISHED, help="directory to write to (default: published/)")
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    pieces = [SKENES, SOTO, SPURIOUS, METS, STABILIZATION]
    for p in pieces:
        path = os.path.join(out, p["filename"])
        with open(path, "w", encoding="utf-8") as f:
            f.write(SHELL.format(**p))
        # Every page carries the emblem; stamp it here so a rebuild never drops it.
        import subprocess
        subprocess.run([sys.executable, os.path.join(REPO, "scripts", "add_emblem.py"), path],
                       check=True, capture_output=True)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
