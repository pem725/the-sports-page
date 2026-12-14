/**
 * Bowl Pick'em backend: a private Google Sheet plus this Apps Script web app.
 *
 * The page (thesportspage.net/pool/bowls/) never sees anyone's picks but your own.
 *   POST {k, game, pick, pickName, sure, line, chance}  -> appends ONE row to "Log".
 *        Every change is kept; the last row per person per game before kickoff is the pick.
 *   GET  ?k=KEY   -> that person's latest picks only.
 *   GET  ?all=1   -> everyone's picks, refused until REVEAL.
 *
 * The server checks kickoff itself (from ESPN), so a pick after kickoff is refused
 * even if someone edits the page.
 *
 * Setup (once): new private Sheet -> Extensions -> Apps Script -> paste this -> Save.
 * Reload the Sheet: a "Bowl Pick'em" menu appears. Type first names in the Players
 * tab (column A), then "Make links". Deploy -> New deployment -> Web app,
 * Execute as: Me, Who has access: Anyone -> copy the /exec URL.
 */
const REVEAL = new Date('2027-01-26T12:00:00Z');   // the morning after the title game
const PAGE = 'https://thesportspage.net/pool/bowls/';
const FEED = 'https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard' +
             '?seasontype=3&week=1&groups=80&limit=300';
const LOG_HEAD = ['received', 'player', 'game_id', 'pick_team_id', 'pick_name', 'sure',
                  'line_at_pick', 'chance_at_pick', 'kickoff'];

function onOpen() {
  SpreadsheetApp.getUi().createMenu("Bowl Pick'em")
    .addItem('Make links for new players', 'makeLinks').addToUi();
  sheet_('Players', ['name', 'key', 'link']);
  sheet_('Log', LOG_HEAD);
}

function makeLinks() {
  const s = sheet_('Players', ['name', 'key', 'link']);
  const rows = s.getDataRange().getValues();
  for (let i = 1; i < rows.length; i++) {
    if (rows[i][0] && !rows[i][1]) {
      const key = Utilities.getUuid().replace(/-/g, '').slice(0, 10);
      s.getRange(i + 1, 2, 1, 2).setValues([[key, PAGE + '?k=' + key]]);
    }
  }
}

function sheet_(name, head) {
  const ss = SpreadsheetApp.getActive();
  let s = ss.getSheetByName(name);
  if (!s) { s = ss.insertSheet(name); s.appendRow(head); s.setFrozenRows(1); }
  return s;
}

function players_() {
  const m = {};
  sheet_('Players', ['name', 'key', 'link']).getDataRange().getValues().slice(1)
    .forEach(r => { if (r[0] && r[1]) m[String(r[1])] = String(r[0]); });
  return m;
}

function games_() {
  const cache = CacheService.getScriptCache();
  let j = cache.get('games');
  if (!j) {
    const d = JSON.parse(UrlFetchApp.fetch(FEED, {muteHttpExceptions: true}).getContentText());
    const g = {};
    (d.events || []).forEach(e => {
      const c = e.competitions[0];
      g[e.id] = {kick: e.date, teams: c.competitors.map(x => String(x.team.id))};
    });
    j = JSON.stringify(g);
    cache.put('games', j, 300);
  }
  return JSON.parse(j);
}

function latest_(rows, who) {
  const out = {};
  rows.forEach(r => {
    if (who && r[1] !== who) return;
    if (new Date(r[0]) >= new Date(r[8])) return;          // never count a post-kickoff row
    out[r[1] + '|' + r[2]] = {player: r[1], game: String(r[2]), pick: String(r[3]),
      pickName: r[4], sure: r[5], line: r[6], chance: r[7], at: r[0]};
  });
  return Object.values(out);
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  const p = e.parameter || {};
  const rows = sheet_('Log', LOG_HEAD).getDataRange().getValues().slice(1);
  if (p.all) {
    if (new Date() < REVEAL) return json_({ok: false, hidden: true, until: REVEAL.toISOString()});
    return json_({ok: true, picks: latest_(rows, null), changes: rows.length});
  }
  const who = players_()[p.k];
  if (!who) return json_({ok: false, error: 'unknown key'});
  return json_({ok: true, name: who, picks: latest_(rows, who)});
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const b = JSON.parse(e.postData.contents);
    const who = players_()[b.k];
    if (!who) return json_({ok: false, error: 'unknown key'});
    const g = games_()[b.game];
    if (!g) return json_({ok: false, error: 'unknown game'});
    if (new Date() >= new Date(g.kick)) return json_({ok: false, error: 'locked'});
    if (g.teams.indexOf(String(b.pick)) < 0) return json_({ok: false, error: 'not in this game'});
    const sure = Number(b.sure);
    sheet_('Log', LOG_HEAD).appendRow([new Date(), who, String(b.game), String(b.pick),
      String(b.pickName || '').slice(0, 60), sure >= 50 && sure <= 100 ? sure : '',
      String(b.line || '').slice(0, 30), Number(b.chance) || '', new Date(g.kick)]);
    return json_({ok: true, name: who});
  } finally {
    lock.releaseLock();
  }
}
