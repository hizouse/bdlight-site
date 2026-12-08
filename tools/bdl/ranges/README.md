# Scoresheet range projections, 2027 (combined method, Dec 5, 2026)

`combined_range.py` is the range model behind Proj Rng on 2027 Rankings, Defense, FT Hitters, and FT Roster. Use it for any new line
instead of refitting from the page.

- **Outfielders, and infielders with 200+ innings at the position in 2025–26:** the DRS/FRV plays formula. Runs = (DRS + FRV) / 2,
  outs = runs / 0.75 (IF) or / 0.9 (OF), plus errors minus league errors per inning at the spot × innings, then 500 innings of
  average play blended in. OF: DRS re-centered (+0.05 runs/9 CF, −0.03 LF/RF), CF scaled down by 1.4, spots combined, blend target
  2.07 + 0.08 × (CF inn + 60) / (OF inn + 160).
- **Infielders under 200 innings:** the v2 model (`v2_2027.csv`, from the Nov 2026 workbook): DRS parts + OAA + excess errors,
  900-inning regression, DH games at 1B, and 6–9% of the 2026 range's distance from average.
- **Cap:** within ±.07 of the 2026 Scoresheet range. No 2025–26 MLB innings → position average (OF 2.10).
- Back-test on 2026 ranges: R² .869, RMSE .0147, exact hit 64%.

Inputs: FanGraphs fielding leaderboards 2025 and 2026 (`/api/leaders/major-league/data?pos=all&stats=fld&qual=0&season=Y&season1=Y&pageitems=3000&type=1`)
and `https://www.scoresheet.com/FOR_WWW/BL_Players_2026.tsv`.

Page convention: Def adj = (Proj Rng − position average + Err adj) × 0.54; TR (Adj OPS) = OR + SB adj + Def adj; TRvR/TRvL move with TR.
