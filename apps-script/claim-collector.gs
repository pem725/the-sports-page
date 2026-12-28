/* The CLAIM collector: a Google Apps Script web app that takes a column from the
   CLAIM -> Desk button (via thesportspage.net/claim-send.html) and files it as an
   email to ideas@thesportspage.net, so nobody has to paste anything.

   It runs in the editor's own Google account. It sends ONLY to ideas@, ONLY a body
   that looks like a column, ONLY with the board code, at most 30 an hour.
   The board code lives in Script Properties (BOARD_CODE), never in this file.

   Set up once (about five minutes): see the comment block at the bottom. */

var TO = "ideas@thesportspage.net";
var PER_HOUR = 30;

function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents);
    var code = PropertiesService.getScriptProperties().getProperty("BOARD_CODE");
    if (!code || String(d.code || "").trim() !== code) return out({ ok: false, error: "That board code isn't right. Check it with Patrick." });

    var subject = String(d.subject || "").slice(0, 250);
    var text = String(d.text || "");
    if (subject.indexOf("CLAIM:") !== 0 || text.indexOf("URL: ") < 0 || text.length < 500 || text.length > 200000)
      return out({ ok: false, error: "That doesn't look like a column, so it wasn't sent." });

    var cache = CacheService.getScriptCache();
    var n = Number(cache.get("sent") || 0);
    if (n >= PER_HOUR) return out({ ok: false, error: "The desk has had " + PER_HOUR + " columns this hour. Try again later." });
    cache.put("sent", String(n + 1), 3600);

    // First name only: the ledger never keeps more.
    var name = String(d.sent_by || "").replace(/[^A-Za-z' -]/g, "").trim().split(/\s+/)[0].slice(0, 30);
    GmailApp.sendEmail(TO, subject, "Sent-by: " + name + "\n" + text, { name: "CLAIM button" });
    return out({ ok: true });
  } catch (err) {
    return out({ ok: false, error: "The desk hit a snag: " + err });
  }
}

function out(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

/* SET UP ONCE
   1. Go to script.google.com, signed in as the paper's Gmail. New project; name it "CLAIM collector".
   2. Replace Code.gs with this file.
   3. Project Settings (gear) -> Script Properties -> Add: BOARD_CODE = a short word you pick.
      Share it with the board on Signal. Change it to shut someone out.
   4. Deploy -> New deployment -> type "Web app". Execute as: Me. Who has access: Anyone.
      Google asks you to allow it to send email as you. That is the one thing it does.
   5. Copy the web app URL (ends in /exec) and give it to the desk; it goes in claim-send.html.
   Changing the code later: Deploy -> Manage deployments -> edit -> New version (same URL). */
