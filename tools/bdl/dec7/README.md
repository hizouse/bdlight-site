# Dec 7, 2026: Rankings expansion

The Rankings page (scoresheet.html) used to list only hitters Steamer600 projects for 1.0+ WAR. It now also lists every hitter with:
- a blend OPS above .700 (average of Steamer600 and BDL), or
- a projected 2027 Scoresheet range .02+ above the position average at any of his positions.

This added 106 hitters (117 lines; 651 → 768). 27 of them, mostly prospects, were also added to projections_h.html so that refresh_projections.py can match every Rankings row.

The original range model code was not in the repo when this was built; it is now in `tools/bdl/ranges/` (Dec 7), and the 57 new lines whose refit range differed were reset to it. These scripts rebuild it from the page's own numbers:
- **Range** (rngmodel.py, rng.py): refit per position on the existing lines (200+ innings, not at the ±.07 clip). Inputs are 2025–26 (DRS+FRV)/2 and errors per (innings + 500), plus CF share for OF. The fit's residual SD is about .01.
- **Under 200 innings** (infield): 0.245 × (2026 range − average) plus the same runs and errors terms.
- **Clip:** ±.07 of the 2026 Scoresheet range (BL_Players_2026.tsv).
- **Errors** (errmodel.py): errors per chance for 2024–26, weighted 1/2/3, regressed with K = 1B 4000, 2B 2000, 3B 1300, SS 800, OF 1600, C 7000 chances. Matches the existing lines to RMSE 0.001.
- **SB adj:** max(0, .0010944·SB − .0022923·CS − .0043473), from Steamer600 SB/CS.
- **Catchers** (cat.py): C SB/CS are regressed on the 2026 Scoresheet ratings and the 2025–26 SB/9 innings and CS%. C def = .01659 − .09474·SB + .23778·CS.
- **RR roles** come from scoresheet_depth.html. **L/R** comes from FanGraphs Bats, with MLB.com used for 2 prospects.
- **Ages** come from the Chadwick register (age on June 30, 2027).

The FT Hitters page and the FT poach board are unchanged; they still use the 651 lines from the poach draft.

## Correction (Dec 7, evening): `add5.py`
Under the real range model (`tools/bdl/ranges/combined_range.py`), the membership changed:
- **Removed:** Jared Oliva and Kenedy Corona. Their projected ranges are below +.02. Corona was also removed from projections_h.html: he has no 2026 MLB PA and had been added only for the Rankings.
- **Added:** Christian Koss (SS +.03; 3B line too), Oswald Peraza (2B +.02; 3B line too), Shay Whitcomb (3B +.02), Bryce Johnson (OF +.02), and Kahlil Watson (OF +.02). Their ranges come from `combined_range.py`, not the refit.
- The page now has 773 lines: 109 hitters and 122 lines added in total. Rk, Pos Rk, and VORP were recomputed.
