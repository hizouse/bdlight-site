# MLB H+ / Decisions / Contact / Power pages by season (rebuilt Dec 10, 2026)

The original 2026 pages were built in an earlier session without saved scripts. These scripts reconstruct the method and were checked
against the live 2026 pages (same 462 hitters; most columns exact or within rounding; decision value, heart and chase swing% at r >= 0.995).

1. `pull.py 2025 2026` - Statcast pitch-by-pitch (regular season, 2-day windows) -> sc/*.pkl; combine to all_{year}.pkl (see build notes).
2. `build_year.py` - build(year) -> one row per hitter with 400+ pitches. Inputs: all_{year}.pkl plus Savant custom leaderboard
   (sv_custom_{year}.csv: Z/O-swing, Z/O-contact, whiff, PA, SLG/xSLG/xBA, batted-ball types, wOBA/xwOBA) and bat tracking (sv_bat_{year}.csv).
   - Decision value: swings/takes with location and run value; bins 3 in (mirrored for lefties) x 12.5% of the hitter's zone height x 12 counts;
     value = league mean run value of the choice in the bin minus the bin's mean (no minimum bin size); per 100 such pitches.
   - Heart (adj.): |x| <= 6.7 in, 2 in inside the top and bottom of the zone; excludes 3-0 and 0-strike non-fastballs. Chase: outside shadow
     (|x| <= 13.3 in, zone +/- 5 in), within |x| <= 20 in and zone +/- 13 in.
   - Swings: swings (incl. bunt attempts) with a pitch location. EV90 = linear 90th percentile of batted-ball exit velocity.
   - z-scores vs hitters with 1,000+ pitches (sample SD). H+ = D + 2C + 3P.
3. `gen_pages.py SITE` - writes index_2025, decisions_2025, contact_2025, power_2025 from the 2026 pages' templates, and adds year links.
`targets.py` / `base.match` were used for the 2026 validation.
