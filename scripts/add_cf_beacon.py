#!/usr/bin/env python3
"""
Put the Cloudflare Web Analytics beacon beside every GoatCounter tag.

Added 2026-11-29 on the editor's ask for a Cloudflare view of traffic without
disturbing GoatCounter, which stays the count of record (the Sunday Edition's
most-read block and the board both read it). The beacon goes ONLY where the
GoatCounter tag already is, so the two counters always cover the same pages and
their numbers can be compared.

The token is a public site key (it is served in every page), not a secret.

Idempotent: a file that already carries the beacon is left alone. Covers HTML
pages and the Python builders that emit the GoatCounter tag. Builders that fill
their template with an f-string or str.format get doubled braces, because the
beacon's attribute is JSON.

    python3 scripts/add_cf_beacon.py            # apply (also moves old parsed tags to after-load)
    python3 scripts/add_cf_beacon.py --check    # list GoatCounter pages missing it
"""
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
TOKEN = "7992ee8f5e134982b2c06f6268da0670"
GC = re.compile(r'<script data-goatcounter="https://thesportspage\.goatcounter\.com/count"[^>]*></script>')
MARKER = "static.cloudflareinsights.com/beacon.min.js"
# Injected after the page's load event, never as a parsed tag. Where DNS stalls on this host
# (the editor's home network: 20 s, then failure, measured 2026-12-22) a parsed beacon, async
# or defer, holds the load event, so the tab spinner never stops. After `load` it cannot.
BEACON = ("<script>addEventListener('load',function(){var s=document.createElement('script');"
          "s.src='https://static.cloudflareinsights.com/beacon.min.js';"
          "s.setAttribute('data-cf-beacon','{\"token\": \"" + TOKEN + "\"}');"
          "document.head.appendChild(s)})</script>")
OLD = re.compile(r"<script (?:defer|async) src='https://static\.cloudflareinsights\.com/beacon\.min\.js' "
                 r"data-cf-beacon='[^']*'></script>")

# The Sunday template is read-only by rule; the editor approved this one line on 2026-11-30.
SKIP = set()


def escaped(text: str, path: pathlib.Path) -> str:
    """Return the beacon as it must be written inside this file."""
    if path.suffix != ".py":
        return BEACON
    src = path.read_text(encoding="utf-8")
    # f-string or str.format templates need literal braces doubled
    if 'f"""' in src or ".format(" in src:
        return BEACON.replace("{", "{{").replace("}", "}}")
    return BEACON


def targets():
    for p in REPO.rglob("*"):
        if ".git" in p.parts or p.suffix not in (".html", ".py") or not p.is_file():
            continue
        if p.name == "add_goatcounter.py" or p == pathlib.Path(__file__).resolve():
            continue
        rel = p.relative_to(REPO).as_posix()
        if rel in SKIP:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if GC.search(text):
            yield p, rel, text


def main():
    check = "--check" in sys.argv
    done = added = migrated = 0
    missing = []
    for p, rel, text in targets():
        if OLD.search(text) and not check:                       # migrate a parsed tag
            def swap(m):
                return BEACON.replace("{", "{{").replace("}", "}}") if "{{" in m.group(0) else BEACON
            p.write_text(OLD.sub(swap, text), encoding="utf-8")
            migrated += 1
            continue
        if MARKER in text:
            done += 1
            continue
        if check:
            missing.append(rel)
            continue
        beacon = escaped(text, p)
        new, n = GC.subn(lambda m: m.group(0) + "\n" + beacon, text, count=1)
        if n:
            p.write_text(new, encoding="utf-8")
            added += 1
    if check:
        print(f"{done} carry the beacon; {len(missing)} missing")
        for r in missing:
            print("  " + r)
        sys.exit(1 if missing else 0)
    print(f"beacon added to {added} files; {migrated} moved to after-load; {done} already right")


if __name__ == "__main__":
    main()
