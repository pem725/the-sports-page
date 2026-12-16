#!/usr/bin/env python3
"""Build a harmonized school-by-year panel from the Equity in Athletics (EADA) data files.

Input : the extracted EADA zips, one folder per academic END year
        (~/.local/share/sports-page/sources/eada/x/2003 is 2002-03 ... /2025 is 2024-25).
Output: data/eada/eada-panel.csv, one row per school per year, nominal dollars.

Usage:
    python3 data/eada/build_eada_panel.py [--src DIR] [--out FILE] [--years 2003-2025]

Needs pandas plus an Excel reader: python-calamine (preferred) or xlrd/openpyxl.

Rules this script keeps (see data/eada/eada-columns.md for the why):
  * A cell is blank when the source year does not report that item. Nothing is imputed.
  * A sport cell (football, men's/women's basketball) is blank when the school filed no
    row for that sport that year; a filed row with a 0 stays 0.
  * Every school is kept, not only Division I. classification_code is the raw EADA code;
    classification_name is the year's own label (2003 and 2004 files carry only the code,
    so the label there is decoded from the 2004-05 codebook and says so in the notes).
  * The source files are read as data only.
"""
import argparse
import glob
import os
import sys
import warnings

import pandas as pd

warnings.filterwarnings("ignore")

DEFAULT_SRC = os.path.expanduser("~/.local/share/sports-page/sources/eada/x")
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "eada")
DEFAULT_OUT = os.path.join(HERE, "eada-panel.csv")

OUT_COLS = [
    "year", "unitid", "school", "state", "classification_code", "classification_name",
    "enrollment_total", "grand_total_revenue", "grand_total_expense",
    "football_revenue", "football_expense", "mbb_revenue", "mbb_expense",
    "wbb_revenue", "wbb_expense", "men_teams_expense", "women_teams_expense",
    "student_aid_total", "recruiting_total",
    "head_coach_salary_men_avg", "head_coach_salary_women_avg",
    "asst_coach_salary_men_avg", "asst_coach_salary_women_avg",
    "participants_men", "participants_women",
]

# 2002-03 and 2003-04 carry only the numeric classification code. Their labels are the
# ones the 2004-05 file prints beside the same codes (codes 1-16 are identical in all
# three years' codebooks).
CODE_LABELS_2005 = {
    1: "NCAA Division I-A", 2: "NCAA Division I-AA", 3: "NCAA Division I-AAA",
    4: "NCAA Division II (with football)", 5: "NCAA Division II (without football)",
    6: "NCAA Division III (with football)", 7: "NCAA Division III (without football)",
    8: "Other", 9: "NAIA Division I", 10: "NAIA Division II", 11: "NAIA Division III",
    12: "NJCAA Division I", 13: "NJCAA Division II", 14: "NJCAA Division III",
    15: "NCCAA Division I", 16: "NCCAA Division II",
}

# ---------------------------------------------------------------------------------------
# Column maps. Keys are output columns; values are source column names in that year's
# institution-level file. Sport-level columns are handled separately (see SPORT_*).
# ---------------------------------------------------------------------------------------

# 2002-03: institution file has aid / recruiting / salaries; the grand totals and the
# men's/women's team totals live on the A3 == 50 "summary" row of the per-sport file.
INST_2003 = {
    "unitid": "UNITID", "school": "INSTNM", "state": "STATE",
    "classification_code": "CLSCODE", "enrollment_total": "EFRACE18",
    "student_aid_total": "A6", "recruiting_total": "A11",
    "head_coach_salary_men_avg": "A12", "head_coach_salary_women_avg": "A13",
    "asst_coach_salary_men_avg": "A20", "asst_coach_salary_women_avg": "A21",
}
SUMROW_2003 = {  # read from the A3 == 50 row of the per-sport file
    "grand_total_revenue": "RVGRDT", "grand_total_expense": "EXPGRDT",
    "men_teams_expense": "EXPMT", "women_teams_expense": "EXPWT",
}

# 2003-04: one "single record file" sheet. TRAP: A4 is WOMEN's aid and A5 is the TOTAL
# (the dictionary says men / women), so the file's AIDTOTAL = A4 + A5 double-counts
# women's aid. Proved by the ratio columns: A4 / A5 == A7 (women's share) for every
# school. student_aid_total is therefore A5.
INST_2004 = {
    "unitid": "UNITID", "school": "INSTNM", "state": "STATE",
    "classification_code": "CLSCODE", "enrollment_total": "EFRACE24",
    "grand_total_revenue": "RVGRDT", "grand_total_expense": "EXPGRDT",
    "men_teams_expense": "EXPMT", "women_teams_expense": "EXPWT",
    "student_aid_total": "A5", "recruiting_total": "A10",
    "head_coach_salary_men_avg": "A11", "head_coach_salary_women_avg": "A12",
    "asst_coach_salary_men_avg": "A19", "asst_coach_salary_women_avg": "A20",
}

# 2004-05: coded columns, documented in the workbook's "codebook" sheet.
INST_2005 = {
    "unitid": "unitid", "school": "institution_name", "state": "state_cd",
    "classification_code": "ClassificationCode", "classification_name": "value_name",
    "enrollment_total": "EFRACE24",
    "grand_total_revenue": "d105", "grand_total_expense": "d114",
    "student_aid_total": "A7", "recruiting_total": "A13",
    "head_coach_salary_men_avg": "A14", "head_coach_salary_women_avg": "A15",
    "asst_coach_salary_men_avg": "A26", "asst_coach_salary_women_avg": "A27",
    "participants_men": "b8", "participants_women": "b9",
}

# 2005-06: same coded layout plus a coed recruiting column (A13), which shifts every
# A-column from A13 on by one. Documented in InstlevelDataDoc.doc.
INST_2006 = dict(INST_2005)
INST_2006.update({
    "enrollment_total": "EFTotalCount",
    "recruiting_total": "A14",
    "head_coach_salary_men_avg": "A15", "head_coach_salary_women_avg": "A16",
    "asst_coach_salary_men_avg": "A27", "asst_coach_salary_women_avg": "A28",
})

# 2006-07 onward: named columns, stable through 2024-25 (2018-19 renames
# classification_name to ClassificationName; 2021-22 on adds OPEID).
INST_NAMED = {
    "unitid": "unitid", "school": "institution_name", "state": "state_cd",
    "classification_code": "ClassificationCode", "classification_name": "classification_name",
    "enrollment_total": "EFTotalCount",
    "grand_total_revenue": "GRND_TOTAL_REVENUE", "grand_total_expense": "GRND_TOTAL_EXPENSE",
    "student_aid_total": "STUDENTAID_TOTAL", "recruiting_total": "RECRUITEXP_TOTAL",
    "head_coach_salary_men_avg": "HDCOACH_SALARY_MEN",
    "head_coach_salary_women_avg": "HDCOACH_SALARY_WOMEN",
    "asst_coach_salary_men_avg": "ASCOACH_SALARY_MEN",
    "asst_coach_salary_women_avg": "ASCOACH_SALARY_WOMEN",
    "participants_men": "IL_SUM_PARTIC_MEN", "participants_women": "IL_SUM_PARTIC_WOMEN",
}

# Sport-level files: (sport-id column, football id, basketball id, column map)
#   football_* = the whole sport's total; mbb_* = men's side of basketball, wbb_* = women's.
SPORT_OLD = {  # 2002-03 and 2003-04 multiple-record files; sport ids are numeric codes
    "sport_col": "A3", "football": 7, "basketball": 2,
    "football_revenue": "A54", "football_expense": "A57",
    "mbb_revenue": "A52", "mbb_expense": "A55",
    "wbb_revenue": "A53", "wbb_expense": "A56",
    "partic_men": ["A4", "A6", "A8", "A10"], "partic_women": ["A5", "A7", "A9", "A11"],
}
SPORT_CODED = {  # 2004-05 and 2005-06 Schools files
    "sport_col": "sportscode", "football": "Football", "basketball": "Basketball",
    "football_revenue": "A105", "football_expense": "A114",
    "mbb_revenue": "A103", "mbb_expense": "A112",
    "wbb_revenue": "A104", "wbb_expense": "A113",
    "men_teams_expense": "A112", "women_teams_expense": "A113",
    "partic_men": ["A8"], "partic_women": ["A9"],
}
SPORT_NAMED = {  # 2006-07 onward
    "sport_col": "Sports", "football": "Football", "basketball": "Basketball",
    "football_revenue": "TOTAL_REVENUE_ALL", "football_expense": "TOTAL_EXPENSE_ALL",
    "mbb_revenue": "REVENUE_MENALL", "mbb_expense": "EXPENSE_MENALL",
    "wbb_revenue": "REVENUE_WOMENALL", "wbb_expense": "EXPENSE_WOMENALL",
    "men_teams_expense": "EXPENSE_MENALL", "women_teams_expense": "EXPENSE_WOMENALL",
    "partic_men": ["SUM_PARTIC_MEN"], "partic_women": ["SUM_PARTIC_WOMEN"],
}

# 2002-03 / 2003-04 sport rows that are not sports: 39 = "all sports except football and
# basketball" subtotal, 50 = institution summary row (2002-03 only).
OLD_NON_SPORT_CODES = {39, 50}
OLD_PARTIC_MEN = ["A4", "A6", "A8", "A10"]     # men, teams 1-4 (e.g. indoor/outdoor/xc)
OLD_PARTIC_WOMEN = ["A5", "A7", "A9", "A11"]


def read_sheet(path, sheet=0):
    """Read one worksheet as data, with stripped headers and stripped text cells."""
    try:
        df = pd.read_excel(path, sheet_name=sheet, engine="calamine")
    except Exception:
        df = pd.read_excel(path, sheet_name=sheet)
    df.columns = [str(c).strip() for c in df.columns]
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            df[c] = df[c].map(lambda v: v.strip() if isinstance(v, str) else v)
    return df


def find_file(folder, prefix):
    hits = [p for p in glob.glob(os.path.join(folder, "*.xls*"))
            if os.path.basename(p).lower().startswith(prefix)]
    if len(hits) != 1:
        raise FileNotFoundError(f"{folder}: expected one {prefix}* workbook, found {hits}")
    return hits[0]


def year_sources(src, y):
    """(inst path, inst sheet, inst map, sport path, sport sheet, sport map)."""
    d = os.path.join(src, str(y))
    if y == 2003:
        return (os.path.join(d, "EADA 2002-2003 institution--institution file.xls"),
                "EADA 2002-2003", INST_2003,
                os.path.join(d, "EADA 2002-2003 institution--multiple records rev and exp.xls"),
                "2004 EADA institution--multiple", SPORT_OLD)
    if y == 2004:
        p = os.path.join(d, "EADA 2003-2004.xls")
        return p, "single record file", INST_2004, p, "multiple record file", SPORT_OLD
    if y == 2005:
        return (os.path.join(d, "EADA 2004-2005 Institution--inst file.xls"), "instleveldata",
                INST_2005,
                os.path.join(d, "EADA 2004-2005 institution--multiple records rev and exp.xls"),
                "schools", SPORT_CODED)
    if y == 2006:
        return (find_file(d, "inst"), 0, INST_2006, find_file(d, "school"), 0, SPORT_CODED)
    return (find_file(d, "inst"), 0, INST_NAMED, find_file(d, "school"), 0, SPORT_NAMED)


def num(s):
    """Coerce to numbers; '.', '', and other non-numeric placeholders become blank."""
    return pd.to_numeric(s, errors="coerce")


def build_year(src, y):
    ipath, isheet, imap, spath, ssheet, smap = year_sources(src, y)
    inst = read_sheet(ipath, isheet)
    if "ClassificationName" in inst.columns and "classification_name" not in inst.columns:
        inst = inst.rename(columns={"ClassificationName": "classification_name"})
    inst = inst[num(inst[imap["unitid"]]).notna()].copy()   # 2002-03 has 88 empty rows

    out = pd.DataFrame({"year": y, "unitid": num(inst[imap["unitid"]]).astype("int64")})
    for col, srccol in imap.items():
        if col == "unitid":
            continue
        if srccol not in inst.columns:
            raise KeyError(f"{y}: {srccol} not in {os.path.basename(ipath)}")
        v = inst[srccol]
        out[col] = v if col in ("school", "state", "classification_name") else num(v)
    out["classification_code"] = out["classification_code"].astype("Int64")
    if "classification_name" not in out.columns:
        out["classification_name"] = out["classification_code"].map(CODE_LABELS_2005)

    sp = read_sheet(spath, ssheet)
    sid = "UNITID" if "UNITID" in sp.columns else "unitid"
    sp = sp[num(sp[sid]).notna()].copy()
    n0 = len(sp)
    sp = sp.drop_duplicates()   # 2002-03 lists St. Edward's (227845) twice, row for row
    if len(sp) != n0:
        print(f"{y}: dropped {n0 - len(sp)} exact-duplicate sport rows", file=sys.stderr)
    sp["_uid"] = num(sp[sid]).astype("int64")
    scol = smap["sport_col"]
    if smap is SPORT_OLD:
        sp["_sport"] = num(sp[scol])
    else:
        sp["_sport"] = sp[scol].astype(str).str.strip()
    key = sp[sp["_sport"].isin([smap["football"], smap["basketball"]])]
    if key.duplicated(["_uid", "_sport"]).any():
        raise ValueError(f"{y}: a school has two different football or basketball rows")

    def per_school(mask, cols):
        sub = sp.loc[mask, ["_uid"] + list(cols.values())].copy()
        for c in cols.values():
            sub[c] = num(sub[c])
        # min_count=1 keeps an all-blank group blank instead of turning it into 0
        g = sub.groupby("_uid").sum(min_count=1)
        return g.rename(columns={v: k for k, v in cols.items()})

    fb = per_school(sp["_sport"] == smap["football"],
                    {k: smap[k] for k in ("football_revenue", "football_expense")})
    bb = per_school(sp["_sport"] == smap["basketball"],
                    {k: smap[k] for k in ("mbb_revenue", "mbb_expense", "wbb_revenue", "wbb_expense")})
    out = out.join(fb, on="unitid").join(bb, on="unitid")

    # A basketball row covers both sides. Where a school has no team on one side, the
    # files print 0 (or a computed 0) for that side's money; blank it instead, so that
    # "no women's team" is not read as "a women's team that cost nothing". A side counts
    # as fielded when it lists at least one participant.
    bbrows = sp[sp["_sport"] == smap["basketball"]]
    for side, cols in (("mbb", smap["partic_men"]), ("wbb", smap["partic_women"])):
        n = bbrows[cols].apply(num).sum(axis=1, min_count=1).groupby(bbrows["_uid"]).sum(min_count=1)
        fielded = out["unitid"].map(n).fillna(0) > 0
        out.loc[~fielded, [f"{side}_revenue", f"{side}_expense"]] = float("nan")

    # TRAP: from 2004-05 on, the institution file's men's/women's revenue and expense
    # totals (b112/b113, IL_EXPENSE_MENALL ...) cover every sport EXCEPT football and
    # basketball. The all-teams total is the sum of the sport rows.
    if "men_teams_expense" in smap:
        tot = per_school(sp["_sport"].notna() & (sp["_sport"] != "nan"),
                         {k: smap[k] for k in ("men_teams_expense", "women_teams_expense")})
        out = out.join(tot, on="unitid")

    if smap is SPORT_OLD:
        real = ~sp["_sport"].isin(OLD_NON_SPORT_CODES)
        sub = sp.loc[real, ["_uid"] + OLD_PARTIC_MEN + OLD_PARTIC_WOMEN].copy()
        for c in OLD_PARTIC_MEN + OLD_PARTIC_WOMEN:
            sub[c] = num(sub[c])
        sub["participants_men"] = sub[OLD_PARTIC_MEN].sum(axis=1, min_count=1)
        sub["participants_women"] = sub[OLD_PARTIC_WOMEN].sum(axis=1, min_count=1)
        part = sub.groupby("_uid")[["participants_men", "participants_women"]].sum(min_count=1)
        out = out.join(part, on="unitid")
    if y == 2003:
        summ = sp[sp["_sport"] == 50].copy()
        if summ["_uid"].duplicated().any():
            raise ValueError("2003: more than one summary (A3=50) row for a school")
        summ = summ.set_index("_uid")[list(SUMROW_2003.values())].apply(num)
        summ.columns = list(SUMROW_2003.keys())
        out = out.join(summ, on="unitid")

    if out["unitid"].duplicated().any():
        dups = out.loc[out["unitid"].duplicated(keep=False), "unitid"].unique()
        raise ValueError(f"{y}: duplicate unitids in institution file: {dups[:10]}")
    return out.reindex(columns=OUT_COLS)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--years", default="2003-2025", help="e.g. 2003-2025 or 2016")
    a = ap.parse_args(argv)
    lo, _, hi = a.years.partition("-")
    years = range(int(lo), int(hi or lo) + 1)

    frames = []
    for y in years:
        df = build_year(a.src, y)
        print(f"{y}: {len(df):5d} schools", file=sys.stderr)
        frames.append(df)
    panel = pd.concat(frames, ignore_index=True)
    panel = panel.sort_values(["year", "unitid"]).reset_index(drop=True)
    money_and_counts = OUT_COLS[6:]
    for c in money_and_counts:
        panel[c] = panel[c].round(0).astype("Int64")
    for c in ("school", "state", "classification_name"):   # early files pad with spaces
        panel[c] = panel[c].astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    panel.to_csv(a.out, index=False)
    print(f"wrote {len(panel)} rows to {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
