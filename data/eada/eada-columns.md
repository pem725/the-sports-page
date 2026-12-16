# EADA panel: where each column comes from, and the traps

`eada-panel.csv` is one row per school per year, built by `scripts/build_eada_panel.py` from the
U.S. Department of Education's Equity in Athletics Disclosure Act data files
(https://ope.ed.gov/athletics/), academic years 2002-03 through 2024-25. 46,751 rows.

- **year** is the END of the academic year: 2016 means 2015-16. Most schools' fiscal year
  ends June 30 of that year.
- **Dollars are nominal.** No inflation adjustment.
- **Blank means the file did not report it.** Nothing is imputed. A 0 is a 0 the school filed.
- **Every school is kept.** Filter on `classification_code` (1 = FBS / I-A in every year).

Rebuild: `python3 scripts/build_eada_panel.py` (reads `~/.local/share/sports-page/sources/eada/x/<year>/`,
the zips unpacked one folder per end year; `--src`, `--out`, `--years 2003-2025` override).
It is deterministic: two runs give byte-identical CSVs. It needs pandas plus python-calamine
or xlrd/openpyxl.

## Files read

| year | institution-level file (sheet) | sport-level file (sheet) |
|---|---|---|
| 2003 | `EADA 2002-2003 institution--institution file.xls` (`EADA 2002-2003`) | `EADA 2002-2003 institution--multiple records rev and exp.xls` (`2004 EADA institution--multiple`) |
| 2004 | `EADA 2003-2004.xls` (`single record file`) | same workbook (`multiple record file`) |
| 2005 | `EADA 2004-2005 Institution--inst file.xls` (`instleveldata`) | `EADA 2004-2005 institution--multiple records rev and exp.xls` (`schools`) |
| 2006 | `Instleveldata.xls` | `Schools.xls` |
| 2007-2025 | `instleveldata.xls` / `instLevel.xls(x)` / `InstLevel.xlsx` | `schools.xls` / `Schools.xls(x)` |

The dictionaries used: the `DATA DICTIONARY` / `data dictionary` / `codebook` sheets inside
the 2003-2005 workbooks, `InstlevelDataDoc*.doc` and `SchoolsDoc*.doc` from 2006 on.

## Source column for each output column

Sport-level columns come from the row whose sport is Football or Basketball
(2003-04: numeric sport code `A3` = 7 football, 2 basketball; 2005-06: `sportscode`;
2007+: `Sports`).

| output | 2003 | 2004 | 2005 | 2006 | 2007-2025 |
|---|---|---|---|---|---|
| unitid | UNITID | UNITID | unitid | unitid | unitid |
| school | INSTNM | INSTNM | institution_name | institution_name | institution_name |
| state | STATE | STATE | state_cd | state_cd | state_cd |
| classification_code | CLSCODE | CLSCODE | ClassificationCode | ClassificationCode | ClassificationCode |
| classification_name | *decoded from code* | *decoded from code* | value_name | value_name | classification_name (2019: ClassificationName) |
| enrollment_total | EFRACE18 | EFRACE24 | EFRACE24 | EFTotalCount | EFTotalCount |
| grand_total_revenue | RVGRDT (sport file, A3=50 row) | RVGRDT | d105 | d105 | GRND_TOTAL_REVENUE |
| grand_total_expense | EXPGRDT (A3=50 row) | EXPGRDT | d114 | d114 | GRND_TOTAL_EXPENSE |
| football_revenue | A54, sport 7 | A54, sport 7 | A105, Football | A105, Football | TOTAL_REVENUE_ALL, Football |
| football_expense | A57, sport 7 | A57, sport 7 | A114, Football | A114, Football | TOTAL_EXPENSE_ALL, Football |
| mbb_revenue / mbb_expense | A52 / A55, sport 2 | A52 / A55, sport 2 | A103 / A112, Basketball | A103 / A112 | REVENUE_MENALL / EXPENSE_MENALL, Basketball |
| wbb_revenue / wbb_expense | A53 / A56, sport 2 | A53 / A56, sport 2 | A104 / A113, Basketball | A104 / A113 | REVENUE_WOMENALL / EXPENSE_WOMENALL, Basketball |
| men_teams_expense | EXPMT (A3=50 row) | EXPMT | sum of A112 over all sport rows | same | sum of EXPENSE_MENALL over all sport rows |
| women_teams_expense | EXPWT (A3=50 row) | EXPWT | sum of A113 over all sport rows | same | sum of EXPENSE_WOMENALL over all sport rows |
| student_aid_total | A6 | **A5** (see trap 1) | A7 | A7 | STUDENTAID_TOTAL |
| recruiting_total | A11 | A10 | A13 | A14 | RECRUITEXP_TOTAL |
| head_coach_salary_men_avg | A12 | A11 | A14 | A15 | HDCOACH_SALARY_MEN |
| head_coach_salary_women_avg | A13 | A12 | A15 | A16 | HDCOACH_SALARY_WOMEN |
| asst_coach_salary_men_avg | A20 | A19 | A26 | A27 | ASCOACH_SALARY_MEN |
| asst_coach_salary_women_avg | A21 | A20 | A27 | A28 | ASCOACH_SALARY_WOMEN |
| participants_men | sum A4+A6+A8+A10 over sport rows | same | b8 | b8 | IL_SUM_PARTIC_MEN |
| participants_women | sum A5+A7+A9+A11 over sport rows | same | b9 | b9 | IL_SUM_PARTIC_WOMEN |

Definitions that hold across the run:

- **Coaching salaries are "per position"**, the institution's average annual salary over
  the number of head (or assistant) coaching positions on men's (or women's) teams,
  volunteers and coaches paid by outside entities excluded. The files also carry a
  per-FTE version (2003 A16/A17, 2004 A15/A16, 2005 A20/A21, 2006 A21/A22, 2007+
  `HDCOACH_SAL_FTE_*`); it is not used. Checked against Notre Dame's own 2023-24 EADA
  report: "Dollars per Position, Men's Teams $1,142,426" = our 2024 value.
- **Coed** teams start in 2004-05. From 2005 on, the men's columns include coed men and the
  women's include coed women. 2003-04 had no coed category.
- **Participants are a duplicated count**: an athlete on indoor track, outdoor track and
  cross-country counts three times. The unduplicated count exists from 2004 on
  (`UNDUP_CT_PARTIC_*`) but is not used.

## Traps

1. **2003-04 student aid: the dictionary's A4/A5 labels are wrong.** It calls A4 men's
   aid and A5 women's aid, and the file's own `AIDTOTAL` is A4 + A5. In fact A4 is
   women's aid and A5 is the total: A4 / A5 equals the printed women's share (A7) for 99%
   of 1,285 schools. Using `AIDTOTAL` inflates aid by about 57% that year (median
   school-to-school ratio 1.57 vs 1.08 using A5). Panel uses A5.

2. **From 2004-05 on, the institution file's men's/women's money totals EXCLUDE football and
   basketball.** `IL_EXPENSE_MENALL`, `IL_REVENUE_MENALL`, `b112`, `b113` look like "all
   men's teams" but are "all other men's sports". Ohio State 2015-16: IL_EXPENSE_MENALL
   $17.6M; summing every men's sport row gives $64.1M. Using the IL column made the FBS
   median men's-team expense fall from $12.4M (2004) to $2.4M (2005). Panel sums the sport
   rows. (The participant columns `IL_SUM_PARTIC_*` do include football and basketball;
   checked against the sport-row sum for OSU 2007 and 2016.)

3. **Football revenue equal to football expense, by construction.** The share of FBS
   schools filing football revenue exactly equal to football expense rose from 7% (2003)
   to 16% (2008), 32% (2016) and 45-52% (2021-2025). The same holds for basketball
   (54% of FBS men's programs in 2024) and for the grand totals (11% in 2003, 66% in
   2025). These schools book institutional support and similar transfers as revenue until
   the books balance. **Football "profit" from EADA is zero for about half of FBS by
   reporting convention, not by economics.** Do not average profit across schools without
   splitting out the balancers.

4. **The federal file and a school's own EADA report can split revenue differently.** Notre
   Dame 2023-24: its own report (fightingirish.com) shows men's basketball revenue
   $9,761,050 against $12,732,337 expense, and $57.4M not allocated by gender; the federal
   data file shows men's basketball revenue = expense = $12,732,337 and $14.0M not
   allocated. Grand totals, football, expenses, recruiting, salary and participants match
   to the dollar. Sport-level revenue for non-football sports is the least reliable item.

5. **Grand totals always include the not-allocated money.** Checked every year:
   2003-04 RVGRDT = RVT + RVNOSPT for 100% of schools; 2005-2025 grand total = sum of
   every sport row + not-allocated for 99-100% of schools (expense side too). No year in
   2003-2025 switches definition. Debt service and capital expenses are excluded throughout
   (stated on the EADA form), which is the main reason EADA expense is lower than a school's
   NCAA financial report (Ohio State 2018-19: EADA $198.6M, NCAA report $220.6M).

6. **Enrollment changes definition in 2006.** 2003-2005 carry total enrollment from IPEDS
   (`enrollment_description` = "data from IPEDS"; Ohio State 50,995 in 2004-05). From
   2005-06 the field is the school's full-time undergraduate count (Ohio State 33,817).
   Median school-to-school ratio 2005 to 2006: 0.67. **Do not compare enrollment across
   the 2005/2006 seam.**

7. **2003 and 2004 participant counts are not comparable with later years.** The old files
   give up to four "team" slots per sport (A4/A6/A8/A10 men, A5/A7/A9/A11 women); "All
   Track Combined" spreads indoor, outdoor and cross-country across them, and some schools
   put numbers in the second slot even for football. Summing the slots gives D-I medians
   about 9-12% above 2004 and 2004 about 5-10% above 2005 (Ohio State: 737 men in 2003,
   506 in 2004, 516 in 2005). Track reporting also swings between the combined row and the
   separate indoor/outdoor/cross-country rows in 2004 and 2005. Use participants from 2006
   on for trends.

8. **Classification labels change; codes do not.** Code 1 is "NCAA Division I-A" through
   2014-15 and "NCAA Division I-FBS" from 2015-16; code 2 I-AA then I-FCS; code 3 I-AAA
   then "NCAA Division I without football"; codes 4-7 drop their parentheses in 2016;
   codes 17-20 (CCCAA, Independent, NWAC, USCAA) appear in 2016. Some years' labels had
   trailing spaces (now stripped). The 2002-03 and 2003-04 files carry only the code; their
   `classification_name` is decoded from the 2004-05 codebook (codes 1-16 are identical).

9. **Classification is self-reported and sometimes wrong.** Code 1 includes, in some
   years, Chipola College (2003-2012), Brevard CC, Bryan College, Jefferson State CC,
   Garden City CC, Colorado Mountain College, Blackfeet CC, Oakwood, Gonzaga, Belmont,
   Georgetown, Quinnipiac, Hampton, New Orleans, Kennesaw State, UNO, Wagner, Elon (2016),
   UMass-Lowell. Most have no football row. For a clean FBS set use
   `classification_code == 1 and football_expense > 0` and check transitions by hand.
   Butler is coded "Other" in 2014-15.

10. **unitid is not always stable.** Penn State filed 2020-21 and 2021-22 under unitid
    **495767** ("The Pennsylvania State University", the IPEDS system-wide id) and is
    missing under 214777 those two years; it returns to 214777 in 2022-23. Join them
    yourself if you need Penn State continuous. A gap check over D-I schools found no other
    switch, but it would not catch one outside D-I.

11. **Missing school-years that are real.** Tulane has no 2004-05 file (Hurricane Katrina).
    Harvard, Yale and other schools that cancelled 2020-21 seasons are absent from 2021.
    UAB has no football rows in 2016 and 2017 (program shut down), UConn and Old Dominion
    none in 2021 (cancelled season). The 2020-21 file has 1,844 schools against ~2,040
    in neighboring years, mostly junior colleges that did not file.

12. **2020-21 is a COVID year, not a data error.** Recruiting fell to 21-57% of the prior
    year (dead period), revenue fell about 10%, then rebounded 20% in 2021-22.

13. **Blank vs zero.** 2003-04 files use "." for not reported; it is read as blank. Later
    files leave the cell empty. A sport cell is blank when the school filed no row for that
    sport. For basketball, a side (men's or women's) with no participants is set blank even
    though the files print 0 or a computed 0 for its money, so "no women's team" is never
    read as "a women's team that cost nothing". Ratios such as "percent of grand total"
    should drop blanks, not treat them as zero.

14. **Duplicate rows.** The 2002-03 sport file lists St. Edward's University (227845)
    twice, row for row; exact duplicates are dropped. The 2002-03 institution sheet has 88
    empty trailing rows, dropped. No unitid is duplicated within any year's institution
    file after that (the script refuses to run if one is). Several distinct unitids share a
    school name within a year (branch campuses); always key on unitid.

15. **Old-file sport codes 39 and 50 are not sports.** In 2002-03 and 2003-04, A3 = 39 is a
    subtotal row and (2002-03 only) A3 = 50 holds the institution's grand totals. They are
    excluded from every sum.

16. **Small-school revenue is noisy in the early years.** Between 2003 and 2005 about 100
    schools a year (mostly NJCAA, NAIA, "Other") show revenue jumping or falling by more
    than 10x, e.g. one school $900 then $551K. These are as filed; the expense side is much
    steadier. D-I medians move 3-11% a year throughout.

17. **FBS head-coach averages rise fast in the mid-2000s, and that appears to be real.**
    The FBS median of the men's head-coach average rose 16-17% in 2004 and 15% in 2005,
    while all schools rose 4% and the FTE version tracks the per-position one. No column
    shift was found. Individual schools swing because the average covers every men's head
    coach: Ohio State $1.04M (2018) then $727K (2019); Notre Dame $462K (2018) then $1.02M
    (2019).

## Validation

Year-over-year check: for every column, the median of each D-I school's ratio to its own
prior year sits between 0.95 and 1.31 in every year, except the definition breaks named
above (enrollment 2006, participants 2004-05) and COVID recruiting (2020-2022). Before the
fixes, three columns failed this check: student aid 2004 (1.57), men's-team expense 2005
(about 0.2) and women's (falling instead of rising).

FBS (classification_code 1, as filed), nominal dollars:

| year | schools | with football | revenue $bn | expense $bn | median football expense $M | median men's head-coach avg $K |
|---|---|---|---|---|---|---|
| 2003 | 124 | 122 | 3.38 | 3.05 | 6.6 | 113 |
| 2004 | 122 | 119 | 3.71 | 3.52 | 7.4 | 164 |
| 2005 | 120 | 117 | 4.00 | 3.79 | 7.6 | 197 |
| 2006 | 120 | 118 | 4.54 | 4.29 | 8.2 | 200 |
| 2007 | 122 | 117 | 4.95 | 4.68 | 9.2 | 231 |
| 2008 | 124 | 119 | 5.36 | 5.02 | 9.8 | 251 |
| 2009 | 125 | 120 | 5.64 | 5.38 | 11.1 | 305 |
| 2010 | 122 | 118 | 5.89 | 5.50 | 12.1 | 344 |
| 2011 | 121 | 119 | 6.26 | 5.87 | 12.6 | 379 |
| 2012 | 125 | 121 | 6.70 | 6.34 | 13.8 | 402 |
| 2013 | 123 | 123 | 7.15 | 6.80 | 14.6 | 449 |
| 2014 | 127 | 126 | 7.64 | 7.31 | 15.3 | 453 |
| 2015 | 128 | 126 | 8.22 | 7.78 | 15.9 | 486 |
| 2016 | 127 | 126 | 8.78 | 8.35 | 17.3 | 519 |
| 2017 | 126 | 125 | 9.26 | 8.80 | 19.2 | 606 |
| 2018 | 127 | 127 | 9.99 | 9.46 | 20.0 | 617 |
| 2019 | 127 | 127 | 10.34 | 9.94 | 22.3 | 656 |
| 2020 | 127 | 127 | 10.14 | 9.73 | 21.9 | 688 |
| 2021 | 127 | 125 | 8.74 | 8.48 | 18.9 | 674 |
| 2022 | 127 | 127 | 11.57 | 10.95 | 23.8 | 790 |
| 2023 | 127 | 127 | 12.77 | 12.30 | 27.7 | 893 |
| 2024 | 129 | 129 | 13.96 | 13.49 | 30.2 | 840 |
| 2025 | 128 | 128 | 15.09 | 14.66 | 32.6 | 962 |

Spot checks against outside figures (checked 2026-12-16):

| school, year | panel | outside source | verdict |
|---|---|---|---|
| Notre Dame 2024 | grand rev $234,746,125; exp $209,049,396; football $150.21M / $68.80M; recruiting $4,193,604; HC men $1,142,426; participants 495 / 392 | ND's own FY24 EADA report (fightingirish.com): identical | match (men's basketball revenue differs, trap 4) |
| Notre Dame 2025 | football $195,723,436 / $93,255,797 | EADA figures quoted by College Factual / press | match |
| Notre Dame 2022 | football $136.69M, total $215.30M | EADA figures quoted on a Notre Dame forum | match |
| Alabama 2017 | revenue $174.31M; football $108.12M rev, $62.25M exp | CBS Sports, 2018: $174.3M revenue, football $108.2M revenue and $45.9M profit (= $62.3M expense) | match |
| Ohio State 2018, 2019 | revenue $203.5M, $209.1M; expense $187.2M, $198.6M | OSU NCAA report: revenue $205.6M, $210.5M; expense $220.6M (2019) | revenue within 1%; expense lower because EADA excludes debt service and capital (trap 5) |
