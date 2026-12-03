#!/usr/bin/env python3
"""The feed promise: an issue already sent never looks new again.

    python3 scripts/check_feed.py                 # working feed.xml vs HEAD
    python3 scripts/check_feed.py --base REF      # vs any commit (CI: the push's "before")
    python3 scripts/check_feed.py --allow GUID    # a recorded, deliberate title change

Buttondown mails every feed item it has not seen. An item is known by its GUID, and
the safe rule (CLAUDE.md, since August) is that every item already in the feed keeps
its GUID, link, pubDate and title byte for byte. Until 2026-12-03 that rule was kept by
care alone. This makes it a check: any existing item that moved, or vanished, fails.
New items are fine; that is a publish.

Part of the publishing overhaul (tracking/tqm-overhaul.md, rule 4): published issues
can be edited in place because this proves the feed did not notice.
"""
import argparse
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
ITEM = re.compile(r"<item>(.*?)</item>", re.S)
FIELDS = ("guid", "link", "pubDate", "title")


def items(xml):
    out = {}
    for body in ITEM.findall(xml):
        row = {}
        for f in FIELDS:
            m = re.search(rf"<{f}[^>]*>(.*?)</{f}>", body, re.S)
            row[f] = m.group(1).strip() if m else None
        out[row["guid"]] = row
    return out


def compare(old, new, allow=()):
    """Returns a list of problems; empty means the feed kept its promise."""
    bad = []
    for guid, o in old.items():
        n = new.get(guid)
        if n is None:
            bad.append(f"GONE     {guid}")
            continue
        for f in FIELDS:
            if o[f] != n[f] and not (f == "title" and guid in allow):
                bad.append(f"CHANGED  {guid}  {f}: {o[f]!r} -> {n[f]!r}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--allow", action="append", default=[])
    a = ap.parse_args()
    try:
        old_xml = subprocess.run(["git", "show", f"{a.base}:feed.xml"], cwd=REPO,
                                 capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError:
        print(f"check_feed: no feed.xml at {a.base}; nothing to compare")
        return 0
    old, new = items(old_xml), items((REPO / "feed.xml").read_text(encoding="utf-8"))
    bad = compare(old, new, set(a.allow))
    added = len(set(new) - set(old))
    if bad:
        print(f"check_feed: FAIL, {len(bad)} sent item(s) would look new or changed to subscribers")
        print("\n".join("  " + b for b in bad[:40]))
        return 1
    print(f"check_feed: PASS, {len(old)} sent items unchanged, {added} new")
    return 0


if __name__ == "__main__":
    sys.exit(main())
