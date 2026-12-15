/**
 * Bowl Pick'em backend: a private Google Sheet plus this Apps Script web app.
 *
 * The page (thesportspage.net/pool/bowls/) never sees anyone's picks but your own.
 *   POST {k, picks:[{game, pick, pickName, sure, line, chance, kick, teams}]} -> appends a row
 *        to "Log" only for games whose pick or "how sure" changed (one write per Submit).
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
const FEED = '/apis/site/v2/sports/football/college-football/scoreboard' +
             '?seasontype=3&week=1&groups=80&limit=300';
const LOG_HEAD = ['received', 'player', 'game_id', 'pick_team_id', 'pick_name', 'sure',
                  'line_at_pick', 'chance_at_pick', 'kickoff', 'source'];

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

// The schedule, for the kickoff lock. ESPN sometimes answers Google's servers with a web page
// instead of data, so: try two hosts with a browser-like header, keep the last good copy in
// Script Properties, and if ESPN is unreachable AND the game is unknown, fall back to the
// kickoff the page sent (flagged 'page' in the Log's source column). The analysis re-checks
// every row's received time against ESPN's real kickoff, so a late pick never counts anyway.
const HOSTS = ['https://site.api.espn.com', 'https://site.web.api.espn.com'];
function fetchGames_() {
  for (const h of HOSTS) {
    try {
      const r = UrlFetchApp.fetch(h + FEED, {muteHttpExceptions: true,
        headers: {'User-Agent': 'Mozilla/5.0 (compatible; SportsPagePickem/1.0)', 'Accept': 'application/json'}});
      if (r.getResponseCode() !== 200) continue;
      const d = JSON.parse(r.getContentText());
      const g = {};
      (d.events || []).forEach(e => {
        g[e.id] = {kick: e.date, teams: e.competitions[0].competitors.map(x => String(x.team.id))};
      });
      if (Object.keys(g).length) return g;
    } catch (err) { /* try the next host */ }
  }
  return null;
}

function games_() {
  const cache = CacheService.getScriptCache();
  const hit = cache.get('games');
  if (hit) return JSON.parse(hit);
  const props = PropertiesService.getScriptProperties();
  const g = fetchGames_();
  if (g) {
    const j = JSON.stringify(g);
    cache.put('games', j, 300);
    try { props.setProperty('games', j); } catch (err) {}
    return g;
  }
  const kept = props.getProperty('games');
  if (kept) { cache.put('games', kept, 120); return JSON.parse(kept); }
  return {};
}

/** Run this from the editor to see whether Google can reach ESPN. */
function testFeed() {
  const g = fetchGames_();
  Logger.log(g ? ('ESPN OK: ' + Object.keys(g).length + ' games') : 'ESPN unreachable from Google');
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

// One request per Submit. Accepts {k, picks:[...]} (or one pick, the old shape). Under one
// lock it reads the Log once, compares each pick with the player's latest saved row, and
// appends ONLY the games whose team or "how sure" changed, in a single write. History stays
// one row per real change of mind, not one per tap.
function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const b = JSON.parse(e.postData.contents);
    const who = players_()[b.k];
    if (!who) return json_({ok: false, error: 'unknown key'});
    const list = Array.isArray(b.picks) ? b.picks : [b];
    const log = sheet_('Log', LOG_HEAD);
    const prev = {};
    latest_(log.getDataRange().getValues().slice(1), who).forEach(p => { prev[p.game] = p; });
    const games = games_(), now = new Date(), rows = [], res = {saved: [], same: [], locked: [], bad: []};
    list.slice(0, 100).forEach(p => {
      const id = String(p.game || '');
      let g = games[id], source = 'espn';
      if (!g && p.kick && Array.isArray(p.teams)) { g = {kick: String(p.kick), teams: p.teams.map(String)}; source = 'page'; }
      if (!g || isNaN(new Date(g.kick)) || g.teams.indexOf(String(p.pick)) < 0) { res.bad.push(id); return; }
      if (now >= new Date(g.kick)) { res.locked.push(id); return; }
      const sure = Number(p.sure) >= 50 && Number(p.sure) <= 100 ? Number(p.sure) : '';
      const old = prev[id];
      if (old && String(old.pick) === String(p.pick) && String(old.sure) === String(sure)) { res.same.push(id); return; }
      rows.push([now, who, id, String(p.pick), String(p.pickName || '').slice(0, 60), sure,
                 String(p.line || '').slice(0, 30), Number(p.chance) || '', new Date(g.kick), source]);
      res.saved.push(id);
    });
    if (rows.length) log.getRange(log.getLastRow() + 1, 1, rows.length, rows[0].length).setValues(rows);
    return json_(Object.assign({ok: true, name: who}, res));
  } finally {
    lock.releaseLock();
  }
}
