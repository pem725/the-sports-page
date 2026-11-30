"""Shared by the What Repeats receipts: one season paired with the same player's next."""
import csv
import pathlib

FB = pathlib.Path(__file__).resolve().parents[2] / "research" / "constructs" / "football"


def rows(rel):
    with open(FB / rel, newline="") as f:
        return list(csv.DictReader(f))


def pairs(data, key="gsis", last_year=2025):
    """(this season, next season) for every player with back-to-back seasons in data."""
    by = {(r[key], int(r["year"])): r for r in data if int(r["year"]) <= last_year}
    return [(r, by[(k, y + 1)]) for (k, y), r in sorted(by.items()) if (k, y + 1) in by]


def norm(name):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", name.lower()) if c.isalpha())
