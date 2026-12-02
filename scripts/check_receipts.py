#!/usr/bin/env python3
"""No number without a receipt that runs.

    python3 scripts/check_receipts.py queue/NNN-slug.html     # exit 1 on a mismatch
    python3 scripts/check_receipts.py --survey queue/*.html   # who still has no receipts

The first half of the editor's 2026-11-30 rule. In the week before, four
published numbers were wrong (Issues #1, #24, #26, #32) and every one had the same
cause: the number in the text was never re-run against the code that was supposed
to produce it. The code said 76 wins and the issue said 80-82; the code said 34%
DO recover and the issue said 34% never do.

HOW A PIECE CARRIES ITS RECEIPT

1. Mark each estimate in the text with the name of the value it reports:

       about <span data-claim="projected_wins">76</span> wins

2. Name the script that computes those values in PUBLISH-META:

       receipt: scripts/receipts/250-halfway.py

3. The script prints one JSON object, {"projected_wins": 76.34, ...}, in the
   units the text uses (34 for "34%", not 0.34). Build it on
   scripts/estimators.py, whose methods are proven by scripts/known_answer.py.

HONEST LIMIT: it checks the number, not the sentence around it. Issue #1's
error was a right number (34) attached to the wrong outcome ("never returns"
instead of "returns"). Name each value for what it means (skenes_recover_pct,
not p1) so the mismatch is in plain sight; a person still reads the sentence.

A number the text rounds on purpose says so: "about <span data-claim="n_80"
data-round="100">900</span> carries" passes for 897.8 and would fail for 960.
Without data-round, "900" is held to 899.5-900.5.

THE CHECK runs the receipt and compares every marked number with the value it
names, to the precision the text printed it at: "76" passes for 76.34 and fails
for 79.7; "0.11" passes for 0.108. A marked number with no receipt, a name the
receipt does not report, or a receipt that crashes all fail.

The publisher runs this on every piece (scripts/autopublish.py) next to the score
check: a failure holds that piece, the next one goes out, and a GitHub issue
names the number. A piece with no marked numbers passes; --survey lists pieces
whose wording suggests an estimate ("in 100", "chance", "projected") but that
carry no receipt, so they can be brought in.
"""
import json
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
RECEIPTS = REPO / "scripts" / "receipts"
CLAIM = re.compile(r'<(\w+)([^>]*\bdata-claim="([\w.-]+)"[^>]*)>(.*?)</\1>', re.S)
ROUND = re.compile(r'\bdata-round="(\d+(?:\.\d+)?)"')
ESTIMATE_WORDS = re.compile(r"\b(\d+ in (?:100|every 100)|chance|probability|projected|expected to|"
                            r"credible interval|forecast|would win about|repeats? at|comes? back \.\d+|correlation|"
                            r"area under the curve|95% intervals?)\b", re.I)


def meta(text):
    m = re.search(r"<!--\s*PUBLISH-META(.*?)-->", text, re.S)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    if "receipt" not in out:                       # a published page keeps only this line
        r = re.search(r"<!--\s*receipt:\s*(\S+)\s*-->", text)
        if r:
            out["receipt"] = r.group(1)
    return out


def printed_number(raw):
    """'about 76' -> (76.0, 0); '&minus;0.57' -> (-0.57, 2); '34%' -> (34.0, 0)."""
    t = re.sub(r"<[^>]+>", "", raw)
    t = (t.replace("&minus;", "-").replace("−", "-").replace("&ndash;", "-")
          .replace(",", "").replace("&nbsp;", " "))
    m = re.search(r"[-+]?\d*\.?\d+", t)
    if not m:
        return None, None
    s = m.group(0)
    decimals = len(s.split(".")[1]) if "." in s else 0
    return float(s), decimals


def run_receipt(path):
    rel = pathlib.Path(path)
    full = (REPO / rel).resolve()
    if RECEIPTS.resolve() not in full.parents or full.suffix != ".py":
        raise ValueError(f"receipt must be a .py file under scripts/receipts/, not {path}")
    p = subprocess.run([sys.executable, str(full)], cwd=REPO, capture_output=True, text=True, timeout=600)
    if p.returncode != 0:
        raise RuntimeError(f"receipt exited {p.returncode}: {p.stderr.strip()[-400:]}")
    lines = [l for l in p.stdout.strip().splitlines() if l.strip()]
    return json.loads(lines[-1])


def check(path):
    """Returns (ok, lines)."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    claims = []
    for _, attrs, k, raw in CLAIM.findall(text):
        r = ROUND.search(attrs)
        claims.append((k, raw, float(r.group(1)) if r else None))
    rec = meta(text).get("receipt")
    out = []
    if not claims and not rec:
        return True, [f"{pathlib.Path(path).name}: no marked estimates"]
    if claims and not rec:
        return False, [f"{pathlib.Path(path).name}: {len(claims)} marked estimate(s) but no receipt: in PUBLISH-META"]
    try:
        values = run_receipt(rec)
    except Exception as e:                                   # a broken receipt is a failed receipt
        return False, [f"{pathlib.Path(path).name}: receipt {rec} failed: {e}"]
    ok = True
    for key, raw, rounding in claims:
        shown, dec = printed_number(raw)
        if key not in values:
            ok = False; out.append(f"  MISSING  {key}: the receipt does not report it"); continue
        if shown is None:
            ok = False; out.append(f"  NO NUMBER  {key}: marked text has no number ({raw!r})"); continue
        want = float(values[key])
        tol = (rounding / 2 if rounding else 0.5 * 10 ** (-dec)) + 1e-9
        good = abs(shown - want) <= tol
        ok &= good
        out.append(f"  {'OK      ' if good else 'WRONG   '} {key}: printed {shown:g}, receipt says {want:.4g}")
    head = f"{pathlib.Path(path).name}: {'PASS' if ok else 'FAIL'} ({len(claims)} estimate(s), receipt {rec})"
    return ok, [head] + out


def survey(paths):
    for p in paths:
        text = pathlib.Path(p).read_text(encoding="utf-8")
        body = re.sub(r"<style.*?</style>|<script.*?</script>", "", text, flags=re.S)
        hits = len(ESTIMATE_WORDS.findall(re.sub(r"<[^>]+>", " ", body)))
        has = bool(meta(text).get("receipt"))
        marked = len(CLAIM.findall(text))
        status = "receipt" if has else ("NO RECEIPT" if hits else "no estimates found")
        print(f"  {pathlib.Path(p).name:45s} {status:18s} marked {marked:2d}  estimate words {hits}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--survey" in sys.argv:
        survey(args)
        return 0
    worst = 0
    for p in args:
        ok, lines = check(p)
        print("\n".join(lines))
        worst = max(worst, 0 if ok else 1)
    return worst


if __name__ == "__main__":
    sys.exit(main())
