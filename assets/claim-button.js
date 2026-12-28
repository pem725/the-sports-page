/* The CLAIM button: a bookmarklet the board clicks while reading a column.
   It copies the column's text with the header lines water_cooler.py --paste reads
   (Writer, Outlet, Sport, Date, Title, URL, Take), then opens an email to
   ideas@thesportspage.net with the subject filled in. The reader pastes and sends.
   It runs only in the reader's own browser, on a page they can already read; nothing
   is sent anywhere until they press Send. MODE is set by claim.html: "gmail", "mail" or "send" (v5: straight to the desk). */
(function () {
  var MODE = "__MODE__", TO = "ideas@thesportspage.net";
  // Anything the reader highlighted first (a reader comment, a chart caption) rides along
  // below the column, marked, because comment boxes load apart from the article.
  var picked = (window.getSelection ? String(window.getSelection()) : "").trim();
  var q = function (s) { return document.querySelector(s); };
  var meta = function (s) { var m = q(s); return m ? (m.content || "").trim() : ""; };
  // Article metadata: JSON-LD first (most news sites carry it), then meta tags.
  var ld = {};
  document.querySelectorAll('script[type="application/ld+json"]').forEach(function (s) {
    try {
      [].concat(JSON.parse(s.textContent)).forEach(function (o) {
        [].concat(o["@graph"] || o).forEach(function (x) {
          if (x && /Article|Posting/.test([].concat(x["@type"]).join(" "))) ld = x;
        });
      });
    } catch (e) {}
  });
  var names = function (a) { return [].concat(a || []).map(function (p) { return typeof p === "string" ? p : p && p.name; }).filter(Boolean); };
  var writer = names(ld.author).join("; ") || meta('meta[name="author"]') || meta('meta[property="article:author"]');
  if (!writer) {
    var seen = {};
    document.querySelectorAll('a[href*="/author/"], [rel="author"]').forEach(function (a) {
      var t = a.textContent.trim(); if (t && t.split(" ").length <= 4) seen[t] = 1;
    });
    writer = Object.keys(seen).join("; ");
  }
  var title = ld.headline || meta('meta[property="og:title"]') || document.title;
  var date = (ld.datePublished || meta('meta[property="article:published_time"]') || "").slice(0, 10);
  var url = location.href.split(/[?#]/)[0];
  var outlet = /nytimes\.com\/athletic\//.test(url) ? "The Athletic"
             : meta('meta[property="og:site_name"]') || location.hostname.replace(/^www\./, "");
  var u = url.toLowerCase();
  var sport = /college-football|ncaaf|\/cfb|ncf/.test(u) ? "CFB" : /\/nfl/.test(u) ? "NFL" : /\/mlb/.test(u) ? "MLB" :
              /\/nhl/.test(u) ? "NHL" : /basketball|\/nba|\/wnba/.test(u) ? "CBB" : "";
  // The text: paragraphs and subheads inside the article body, skipping widgets and captions.
  // The body: of the likely containers, the one holding the most paragraph text. The first
  // <article> on a page is sometimes an ad (ESPN's is), so never take it on faith.
  var pw = function (el) { var n = 0; el.querySelectorAll("p").forEach(function (p) { var k = (p.innerText || "").split(/\s+/).length; if (k >= 6) n += k; }); return n; };
  var root = document.body, best = 0;
  document.querySelectorAll('[itemprop="articleBody"], article, main, [class*="article-body"], [class*="story-body"], [class*="StoryBody"], [class*="article__body"]').forEach(function (el) {
    var n = pw(el); if (n > best) { best = n; root = el; }
  });
  // v6: some sites (ESPN) load the NEXT story below the one you are reading, and it can be
  // longer. On 2026-12-28 a Notre Dame layoff column arrived as Bill Connelly's coaching
  // grades. So prefer the container whose headline matches any of this page's titles
  // (ESPN's h1, og:title and <title> all differ); failing that, the FIRST container in
  // page order that carries an h1, because appended stories come after it.
  var norm = function (t) { return String(t || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); };
  var wants = [ld.headline, meta('meta[property="og:title"]'), document.title.split(/ [-|] /)[0]]
    .map(function (t) { return norm(t).slice(0, 25); }).filter(function (t) { return t.length > 12; });
  var cands = [].slice.call(document.querySelectorAll('[itemprop="articleBody"], article, main, [class*="article-body"], [class*="story-body"], [class*="StoryBody"], [class*="article__body"]'));
  var heads = function (el) { return [].slice.call((el.closest("article") || el).querySelectorAll("h1")); };
  var pick = null;
  cands.forEach(function (el) {
    if (pick || pw(el) < 120) return;
    if (heads(el).some(function (h) { var t = norm(h.innerText); return wants.some(function (w) { return t.indexOf(w) === 0; }); })) pick = el;
  });
  if (!pick && cands.filter(function (el) { return el.tagName === "ARTICLE" && pw(el) >= 120; }).length > 1)
    cands.forEach(function (el) { if (!pick && pw(el) >= 120 && heads(el).length) pick = el; });
  if (pick) { root = pick; best = pw(pick); }
  if (best < 120) root = document.body;
  var out = [], have = {};
  root.querySelectorAll("p, h2, h3, li, blockquote").forEach(function (el) {
    if (el.closest("figure, figcaption, nav, aside, footer, form, [aria-hidden='true']")) return;
    var t = (el.innerText || "").replace(/\s+/g, " ").trim();
    var isHead = /^H[23]$/.test(el.tagName);
    if (!t || have[t] || (!isHead && t.split(" ").length < 6)) return;
    // Page furniture that sits inside the body: polls, puzzle ads, feedback asks, photo credits.
    if (/\b\d[\d,]* votes\b|% Picked|^Connections:|Spot the pattern|Find the hidden link|^What did you think of this story/i.test(t)) return;
    if (/ \/ (Getty|AP|USA Today|Imagn|Reuters)\b[^.]*$/.test(t) && t.split(" ").length < 40) return;
    have[t] = 1; out.push(t);
  });
  // Tables (projection odds, stat lines): one row per line, cells split by " | ".
  root.querySelectorAll("table").forEach(function (tb) {
    if (tb.closest("nav, aside, footer, form")) return;
    var rows = [];
    tb.querySelectorAll("tr").forEach(function (tr) {
      var cells = [].map.call(tr.querySelectorAll("th, td"), function (c) { return (c.innerText || "").replace(/\s+/g, " ").trim(); });
      if (cells.join("").length) rows.push(cells.join(" | "));
    });
    if (rows.length > 1) out.push("[table]\n" + rows.join("\n"));
  });
  if (!sport) {                                                  // the URL did not say; the words will
    var probe = (title + " " + out.slice(0, 6).join(" "));
    sport = /College Football Playoff|\bCFP\b|college football|Heisman|bowl game/i.test(probe) ? "CFB" :
            /\bNFL\b|Super Bowl/.test(probe) ? "NFL" : /\bMLB\b|World Series/.test(probe) ? "MLB" :
            /\bNHL\b|Stanley Cup/.test(probe) ? "NHL" : "";
  }
  var words = out.join(" ").split(" ").length;
  if (words < 120) { alert("The CLAIM button found only " + words + " words here. Select the column's text, copy it yourself, and email it to " + TO + "."); return; }
  var take = prompt("CLAIM: " + out.length + " paragraphs found (" + words + " words)." +
    (picked ? "\nPlus the text you highlighted (" + picked.split(/\s+/).length + " words), added at the end." : "") + "\n\nOptional: in one line, what does it get wrong?", "");
  if (take === null) return;                                    // Cancel means cancel
  var head = ["Writer: " + writer, "Outlet: " + outlet, "Sport: " + sport,
              "Date: " + date, "Title: " + title, "URL: " + url];
  if (take.trim()) head.push("Take: " + take.trim());
  var text = head.join("\n") + "\n\n" + out.join("\n\n") + "\n" +
    (picked ? "\n[highlighted by the sender: comments or other text, not the column]\n" + picked + "\n" : "");
  var subject = "CLAIM: " + (writer.split(";")[0] || location.hostname) + " — " + title;
  var enc = function (v) { return encodeURIComponent(v).replace(/%20/g, "+"); };
  var GMAIL = "https://mail.google.com/mail/?view=cm&fs=1&to=" + TO + "&su=" + enc(subject) + "&body=";
  // Gmail refuses a compose link much past 8,000 characters (tested 2026-12-28: 7,000 opened,
  // 10,600 got "Bad Request"), so a short column rides in the link and a long one is pasted.
  var LIMIT = 7500;
  function notice(msg, link) {
    var box = document.createElement("div");
    box.textContent = msg;
    box.style.cssText = "position:fixed;z-index:2147483647;top:16px;right:16px;max-width:360px;background:#1a1208;color:#f5f0e8;font:600 16px/1.4 Georgia,serif;padding:12px 16px;border-left:4px solid #b83a1e;box-shadow:0 4px 16px rgba(0,0,0,.3);cursor:pointer";
    document.body.appendChild(box);
    // Never open the tab by itself: Chrome blocks a tab opened seconds after the click,
    // sometimes silently. A click on this notice is a fresh click it always allows.
    box.onclick = function () { window.open(link, "_blank"); box.remove(); };
  }
  if (MODE === "send") {                                         // v5: straight to the desk, no email
    notice("CLAIM (v6): " + words + " words ready. Click HERE to send them to the desk.",
           "https://thesportspage.net/claim-send.html#" + encodeURIComponent(JSON.stringify({ subject: subject, text: text })));
    return;
  }
  if (MODE === "gmail" && (GMAIL + enc(text)).length <= LIMIT) {  // v5: short column, no paste
    notice("CLAIM (v6): the email is filled in. Click HERE to open it, then press Send.", GMAIL + enc(text));
    return;
  }
  function copied(ok) {
    var note = ok ? "(The column is on your clipboard. Paste it here with Ctrl+V or Cmd+V, then Send.)"
                  : "(Copying failed. Go back, select the column's text, copy it, and paste it here.)";
    var link = MODE === "gmail" ? GMAIL + enc(note + "\n\n")
      : "mailto:" + TO + "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(note + "\n\n");
    if (MODE !== "gmail") { location.href = link; return; }
    notice((ok ? "Copied (v6). " : "Could not copy (v6). ") + "This column is too long to fill in. Click HERE to open the email, then paste.", link);
  }
  function fallback() {
    var ta = document.createElement("textarea"); ta.value = text; ta.style.cssText = "position:fixed;top:-1000px";
    document.body.appendChild(ta); ta.select(); var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) {}
    ta.remove(); copied(ok);
  }
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(function () { copied(true); }, fallback);
  else fallback();
})();
