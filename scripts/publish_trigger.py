#!/usr/bin/env python3
"""Our own 4:31am trigger for the daily publish, run from machines we control.

    publish_trigger.py --fire      # start the publish if today's issue is not out yet
    publish_trigger.py --report    # say whether today's issue is live (desktop notice)
    publish_trigger.py --report --alarm   # same, and open a GitHub issue if it is not
    add --dry-run to see what it would do

Approved by the editor 2026-12-03 (tracking/tqm-overhaul.md, rule 1). GitHub's own
schedule fires whenever GitHub gets to it: two hours late all fall, right on time
this week, and three bugs hid behind that drift. A manual dispatch starts within
seconds, so the machines here start the run and GitHub's crons stay as backups.

Runs on two boxes, staggered so they never race:
  Omen (the editor's daily driver)  31 4 * * 1-6  --fire;  5 5 and 0 7  --report
  AI box                            41 4 * * 1-6  --fire  (a no-op when the Omen got there)

Stdlib only, one file, so it runs on a box without the repo. It dispatches with the
GitHub CLI when present (the Omen) or the REST API with GITHUB_DISPATCH_TOKEN, a
token limited to this repo's Actions (the AI box). It never prints the token.

Safe to fire twice: it does nothing when today's issue is live or a publish run is
already going, it never fires before 4:30am ET or on a Sunday, and the publisher's
own once-a-day guard is behind all of that.

A network failure is retried: 4 tries, a minute apart (added 2026-12-07).
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

REPO = "pem725/the-sports-page"
WORKFLOW = "autopublish.yml"
EARLIEST = datetime.time(4, 30)
DRY = "--dry-run" in sys.argv


def now_et():
    os.environ["TZ"] = "America/New_York"
    if hasattr(__import__("time"), "tzset"):
        __import__("time").tzset()
    return datetime.datetime.now()


def notify(msg):
    print(msg)
    if shutil.which("notify-send"):
        env = dict(os.environ)
        env.setdefault("DBUS_SESSION_BUS_ADDRESS", f"unix:path=/run/user/{os.getuid()}/bus")
        subprocess.run(["notify-send", "The Sports Page", msg], env=env, timeout=10, check=False)


class NoCredentials(Exception):
    """Not a network failure, so never retried."""


def api(path, method="GET", body=None):
    """GitHub REST: through gh when it is installed and logged in, else with the token."""
    if shutil.which("gh"):
        cmd = ["gh", "api", "-X", method, path]
        if body:
            cmd += ["--input", "-"]
        p = subprocess.run(cmd, input=json.dumps(body) if body else None,
                           capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            raise RuntimeError(f"gh api {path}: {p.stderr.strip()[:200]}")
        return json.loads(p.stdout) if p.stdout.strip() else {}
    tok = os.environ.get("GITHUB_DISPATCH_TOKEN")
    if not tok:
        raise NoCredentials("no gh and no GITHUB_DISPATCH_TOKEN; cannot reach GitHub")
    req = urllib.request.Request(f"https://api.github.com/{path.lstrip('/')}", method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {tok}",
                                          "Accept": "application/vnd.github+json",
                                          "User-Agent": "sports-page-trigger"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return json.loads(data) if data.strip() else {}


def todays_issue(today):
    """(number, headline) if today's issue is already on main.

    First asks the API for a "Publish Issue #N" commit made since midnight ET. The API is
    not cached. raw.githubusercontent.com is: on 2026-12-07 it still served Sunday's index
    10+ minutes after Issue #252 landed, so it alone would have reported "not live"."""
    day = datetime.datetime.combine(today, datetime.time(0, 0)).astimezone(datetime.timezone.utc)
    iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        commits = api(f"/repos/{REPO}/commits?sha=main&per_page=20"
                      f"&since={iso(day)}&until={iso(day + datetime.timedelta(days=1))}")
    except (OSError, RuntimeError) as e:   # e.g. 403: the AI box's token reads Actions only
        print(f"commit check unavailable ({type(e).__name__}); using index.html")
        commits = []
    for c in commits:
        m = re.match(r"Publish Issue #(\d+): (.*)", c["commit"]["message"])
        if m:
            return int(m.group(1)), m.group(2).splitlines()[0]
    url = f"https://raw.githubusercontent.com/{REPO}/main/index.html"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Cache-Control": "no-cache"}),
                                timeout=60) as r:
        html = r.read().decode("utf-8", "replace")
    m = re.search(r'class="issue-num">(\d+)<.*?class="issue-date">([^<]+)<.*?class="issue-hed">(.*?)</div>',
                  html, re.S)
    if m and m.group(2).strip() == today.strftime("%B %-d, %Y"):
        return int(m.group(1)), re.sub(r"<[^>]+>", "", m.group(3)).strip()
    return None


def run_active():
    runs = api(f"/repos/{REPO}/actions/workflows/{WORKFLOW}/runs?per_page=5")["workflow_runs"]
    return [r for r in runs if r["status"] in ("queued", "in_progress", "waiting", "pending")]


def fire():
    t = now_et()
    if t.weekday() == 6:
        return print("Sunday: the Sunday Edition is manual. Nothing to fire.")
    if t.time() < EARLIEST:
        return print(f"{t:%H:%M} ET is before 4:30. Not firing.")
    got = todays_issue(t.date())
    if got:
        return print(f"Already live: Issue #{got[0]}. Not firing.")
    if run_active():
        return print("A publish run is already going. Not firing.")
    if DRY:
        return print("Would dispatch the publish now.")
    api(f"/repos/{REPO}/actions/workflows/{WORKFLOW}/dispatches", "POST", {"ref": "main"})
    print(f"{t:%H:%M} ET: publish dispatched.")


def report(alarm):
    t = now_et()
    if t.weekday() == 6:
        return
    got = todays_issue(t.date())
    if got:
        return notify(f"Issue #{got[0]} is live: {got[1][:90]}")
    runs = api(f"/repos/{REPO}/actions/workflows/{WORKFLOW}/runs?per_page=1")["workflow_runs"]
    last = runs[0] if runs else {}
    state = f"last run {last.get('status')} / {last.get('conclusion')}: {last.get('html_url', '')}"
    notify(f"No issue yet today ({t:%H:%M} ET). {state}")
    if alarm and not DRY and shutil.which("gh"):
        subprocess.run(["gh", "issue", "create", "-R", REPO, "--label", "publish-failure",
                        "--title", f"No issue by {t:%H:%M} ET, {t:%Y-%m-%d}",
                        "--body", f"publish_trigger.py --report --alarm found no issue dated today.\n\n{state}"],
                       check=False, timeout=60)


TRIES, WAIT = 4, 60     # 2026-12-07: the Omen fired at 4:31 before its network was up
#                         ("Temporary failure in name resolution") and gave up. Retrying the
#                         WHOLE step is safe: fire() re-checks "already live" and "run going"
#                         every time, so a dispatch that landed but lost its reply is never
#                         sent twice.


def with_retries(step):
    for n in range(1, TRIES + 1):
        try:
            return step()
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as e:   # URLError is an OSError
            if n == TRIES:
                raise
            print(f"attempt {n} of {TRIES} failed ({type(e).__name__}: {str(e)[:120]}); "
                  f"retrying in {WAIT}s")
            time.sleep(WAIT)


if __name__ == "__main__":
    try:
        if "--fire" in sys.argv:
            with_retries(fire)
        elif "--report" in sys.argv:
            with_retries(lambda: report("--alarm" in sys.argv))
        else:
            print(__doc__)
    except Exception as e:                      # a trigger that dies quietly is the bug we are fixing
        notify(f"publish trigger error after {TRIES} tries: {type(e).__name__}: {e}"[:200])
        sys.exit(1)
