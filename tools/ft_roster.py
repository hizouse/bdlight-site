#!/usr/bin/env python3
"""Build scoresheet_ft.html: the BL Final Table Team 18 roster page (post-poach).

Usage: python3 tools/ft_roster.py SITE_DIR PROJ_DIR "Dec 3"
  SITE_DIR  bdlight-site checkout (reads scoresheet_ft_hitters.html, projections_h.html,
            scoresheet_ft_prospects.html, ft_draft.js, tools/bdl/pitching/bdl_pitcher_era_2027.csv,
            tools/platoon/ss_platoon_projection_2027.csv)
  PROJ_DIR  folder with BL_Players_2026.tsv and the FanGraphs JSON pulls
            (bat_steamer.json, bat_steamer600.json, pit_steamer.json, pit_steamer600.json)
The roster itself (pins) is ROSTER below: the draft sheet's Team 18 rows after the poach draft.
"""
import csv, json, re, sys, unicodedata, html

SITE, PROJ, DAY = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else '')
TEAM = 18
# Team 18 after the poach draft: the sheet's 42 pre-poach players minus the 2 lost, plus the 5 drafted.
PRE = [101, 192, 235, 1016, 1149, 1159, 1200, 1209, 4058, 5019, 1245, 1264, 1278, 1346, 1371, 413, 1001, 4370,
       1399, 492, 1466, 1467, 1482, 462, 577, 773, 1567, 1570, 1577, 1585, 530, 4305, 5284, 5382, 1602, 642, 683,
       1688, 4115, 622, 1013, 1059]
PROT = {1001, 1399, 530, 1602, 622}
# Trades after the poach draft: pin -> date in; TRADED_OUT: pins sent away.
TRADED_IN = {491: 'Dec 8', 1647: 'Dec 8'}   # Andres Gimenez, Jacob Young
TRADED_OUT = set()
TRADE_COST = {491: 'R30 pick', 1647: 'R34 pick'}   # what Team 18 gave up

def rx(name, s):
    return json.loads(re.search(rf'const {name}=(\[.*?\]);', s, re.S).group(1))

def norm(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().lower()
    x = re.sub(r'\(.*?\)', '', x); x = re.sub(r'\b(jr|sr|ii|iii)\b\.?', '', x)
    return re.sub(r'[^a-z]', '', x)

# --- draft picks -----------------------------------------------------------
dj = open(f'{SITE}/ft_draft.js').read()
PICKS = [dict(pin=int(a), name=b, to=int(c), frm=int(d), rd=int(e), pk=int(f)) for a, b, c, d, e, f in
         re.findall(r"pin: (\d+), name: '((?:[^'\\]|\\.)*)', to: (\d+), from: (\d+), rd: (\d+), pk: (\d+)", dj)]
ADDED = [p for p in PICKS if p['to'] == TEAM]
LOST = [p for p in PICKS if p['frm'] == TEAM and p['to'] != TEAM]
ROSTER = [p for p in PRE if p not in {x['pin'] for x in LOST}] + [p['pin'] for p in ADDED if p['pin'] not in PRE]
ROSTER = [p for p in ROSTER if p not in TRADED_OUT] + [p for p in TRADED_IN if p not in ROSTER]
ADD = {p['pin']: p for p in ADDED}

def status(pin):
    if pin in PROT: return 'Protected'
    if pin in TRADED_IN: return f'Trade {TRADED_IN[pin]}'
    if pin in ADD: a = ADD[pin]; return f"Poached {a['rd']}.{a['pk']}"
    return 'Kept'

def scls(pin):
    return 'prot' if pin in PROT else 'trd' if pin in TRADED_IN else 'add' if pin in ADD else ''

# --- Scoresheet player list ------------------------------------------------
SS = {int(r['SSBB']): r for r in csv.DictReader(open(f'{PROJ}/BL_Players_2026.tsv'), delimiter='\t') if r['SSBB']}
def ssname(pin):
    r = SS[pin]; f = re.sub(r'\(.*?\)', '', r['firstName']); l = re.sub(r'\(.*?\)', '', r['lastName'])
    return f'{f} {l}'.strip()

# --- FanGraphs pulls ---------------------------------------------------------
def byid(fn):
    out = {}
    for x in json.load(open(f'{PROJ}/{fn}')):
        if x.get('xMLBAMID'): out[int(x['xMLBAMID'])] = x
    return out
BST, B600, PST, P600 = byid('bat_steamer.json'), byid('bat_steamer600.json'), byid('pit_steamer.json'), byid('pit_steamer600.json')
def mlbam(pin):
    m = SS[pin]['MLBAM']; return int(m) if m else None

# --- projected 2027 Scoresheet platoon adjustments (points; tools/platoon/project_platoon.py) -----------
PLAT = {int(r['MLBAM']): {k: int(r[k]) for k in ('OBvR', 'SLvR', 'OBvL', 'SLvL')}
        for r in csv.DictReader(open(f'{SITE}/tools/platoon/ss_platoon_projection_2027.csv'))}
ROOKIE = {r['bats']: {k: int(r[k]) for k in ('OBvR', 'SLvR', 'OBvL', 'SLvL')}    # Scoresheet's rating for a hitter with no MLB data
          for r in csv.DictReader(open(f'{SITE}/tools/platoon/ss_platoon_rookie_ratings.csv'))}
def platoon(pin, o, a, W):
    """OR/TR vs RHP and vs LHP: OR and TR plus (OBP weight x OBP adj + SLG adj)/1000 for that pitcher hand."""
    p = PLAT.get(mlbam(pin) or 0) or ROOKIE.get(SS[pin]['h'])
    if not p: return dict(orr=None, orl=None, trr=None, trl=None)
    dr = (W * p['OBvR'] + p['SLvR']) / 1000; dl = (W * p['OBvL'] + p['SLvL']) / 1000
    return dict(orr=round(o + dr, 3), orl=round(o + dl, 3), trr=round(a + dr, 3), trl=round(a + dl, 3))

# --- FT hitters page (rankings lines, base OBP weight 1.0) -----------------
fh = open(f'{SITE}/scoresheet_ft_hitters.html').read()
HC, HD, HP = rx('C', fh), rx('D', fh), rx('PIN', fh)
IX = {c['n']: i for i, c in enumerate(HC)}
KW, KD = 1.134, 1.189          # OBP weight 1.4: SB/catcher values x1.134, range/error values x1.189 (as on 2027 Rankings)
WEIGHTS = (1.4, 1.0)           # page toggle; 1.4 is the default
def vals(b, W):
    if W == 1.0:
        return b[IX['OPS']], b[IX['SB adj']], b[IX['Def adj']], b[IX['Adj OPS']]
    o = round(b[IX['OPS']] + (W - 1) * b[IX['OBP']], 3)
    sb = None if b[IX['SB adj']] is None else round(b[IX['SB adj']] * KW, 4)
    df = None if b[IX['Def adj']] is None else round(b[IX['Def adj']] * (KW if b[IX['Pos']] == 'C' else KD), 3)
    a = round(o + (sb or 0) + (df or 0), 3)
    return o, sb, df, a
REP = {}
for W in WEIGHTS:
    ALL = [(r, vals(r, W)) for r in HD]; R = {}
    for p in ['C', '1B', '2B', '3B', 'SS', 'OF']:
        v = sorted((t[3] for r, t in ALL if r[IX['Pos']] == p), reverse=True); n = 61 if p == 'OF' else 21
        R[p] = v[min(n, len(v)) - 1]
    R['DH'] = R['1B']; REP[W] = R

# --- projections page (Steamer600 vs BDL) ----------------------------------
ph = open(f'{SITE}/projections_h.html').read(); PC, PD = rx('C', ph), rx('D', ph)
PIX = {c['n']: i for i, c in enumerate(PC)}
PROJ_BY = {}
for r in PD: PROJ_BY.setdefault(norm(r[PIX['Player']]), []).append(r)
def projrow(name, team):
    c = PROJ_BY.get(norm(name), [])
    if len(c) > 1: c = [r for r in c if (r[PIX['Team']] or '') == (team or '')] or c
    return c[0] if c else None

# --- prospects page ---------------------------------------------------------
fp = open(f'{SITE}/scoresheet_ft_prospects.html').read(); QC, QD, QP = rx('C', fp), rx('D', fp), rx('PIN', fp)
QIX = {c['n']: i for i, c in enumerate(QC)}
PROS = {p: r for r, p in zip(QD, QP) if p}

# --- hitters ----------------------------------------------------------------
pitch_pins = [p for p in ROSTER if SS[p]['pos'] in ('P', 'SR')]
hit_pins = [p for p in ROSTER if p not in pitch_pins]
HROWS, OTHER = [], []
for pin in hit_pins:
    lines = [r for r, p in zip(HD, HP) if p == pin]
    m = mlbam(pin); st = BST.get(m) if m else None; s6 = B600.get(m) if m else None
    if lines:
        for r in lines:
            nm = r[IX['Player']].split(' ', 1)[1]
            d = dict(pin=pin, pos=r[IX['Pos']], nm=nm, tm=r[IX['Team']] or 'FA', age=r[IX['Age']], h=r[IX['L/R']],
                     st=status(pin), ob=r[IX['OBP']], sl=r[IX['SLG']], rng=r[IX['Proj Rng']], err=r[IX['Err adj']],
                     oth=r[IX['Other Pos']] or '')
            for W in WEIGHTS:
                o, sb, df, a = vals(r, W)
                d[W] = dict(mo=o, df=df, sb=sb, a=a, v=round(a - REP[W][r[IX['Pos']]], 3), **platoon(pin, o, a, W))
            HROWS.append(d)
    else:
        q = PROS.get(pin)
        OTHER.append(dict(pin=pin, nm=ssname(pin), pos=SS[pin]['pos'], tm=(st or s6 or {}).get('Team') or SS[pin]['team'].upper(),
                          age=int(SS[pin]['age']) + 1, h={'B': 'S'}.get(SS[pin]['h'], SS[pin]['h']), st=status(pin),
                          so=s6 and round(s6['OBP'], 3), ss=s6 and round(s6['SLG'], 3),
                          comb=q and q[QIX['Combined']], ba=q and q[QIX['BA']], fg=q and q[QIX['FG']],
                          lvl=q and q[QIX['Level']], eta=q and q[QIX['ETA']]))
# FT-page hitters with no Scoresheet position line but a prospects-page rank also get the prospect info
for r in HROWS:
    q = PROS.get(r['pin']); r['comb'] = q and q[QIX['Combined']]

# --- pitchers ---------------------------------------------------------------
ERA = {}
for r in csv.DictReader(open(f'{SITE}/tools/bdl/pitching/bdl_pitcher_era_2027.csv')):
    if r['mlbam']: ERA[int(float(r['mlbam']))] = r
PROWS = []
for pin in pitch_pins:
    m = mlbam(pin); st = PST.get(m) if m else None; s6 = P600.get(m) if m else None; e = ERA.get(m) if m else None
    g = lambda d, k, n=2: None if not d or d.get(k) is None else round(float(d[k]), n)
    role = 'RP' if SS[pin]['pos'] == 'SR' else 'SP'
    r9, r96 = g(st, 'RA9-WAR', 1), g(s6, 'RA9-WAR', 1)
    PROWS.append(dict(pin=pin, nm=ssname(pin), tm=(st or {}).get('Team') or SS[pin]['team'].upper(), age=int(SS[pin]['age']) + 1,
                      h=SS[pin]['h'], role=role, st=status(pin), ip=g(st, 'IP', 0), bera=g(e, 'BDL_ERA') if e else None,
                      era=g(st, 'ERA'), fip=g(st, 'FIP'), whip=g(st, 'WHIP'),
                      k=None if not st else round(st['K%'] * 100, 1), bb=None if not st else round(st['BB%'] * 100, 1),
                      r9=r9, ip6=g(s6, 'IP', 0), r96=r96,
                      avg=None if r9 is None or r96 is None else round((st['RA9-WAR'] + s6['RA9-WAR']) / 2, 2),
                      comb=(PROS.get(pin) or [None] * 20)[QIX['Combined']] if pin in PROS else None))

# --- page --------------------------------------------------------------------
HCOLS = [('Pos', 'txt', 'Scoresheet position for this line (one line per position with 20+ G in 2026)'),
         ('Player', 'txt', ''), ('Team', 'txt', 'MLB team (Steamer)'), ('Age', 'int', '2027 season age'),
         ('L/R', 'txt', 'Bats'), ('Status', 'txt', 'Protected, Poached (pick and source team), or Kept (unprotected and not taken)'),
         ('OBP', 'f3', 'Blend: average of Steamer600 and BDL'), ('SLG', 'f3', 'Blend: average of Steamer600 and BDL'),
         ('OR', 'f3', 'Offensive rating: OBP weight × OBP + SLG (blend)'),
         ('ORvR', 'f3', 'OR vs right-handed pitchers: OR + (OBP weight × OBP adj + SLG adj) from the projected 2027 Scoresheet platoon adjustments'),
         ('ORvL', 'f3', 'OR vs left-handed pitchers: same, using the vs-LHP adjustments'),
         ('Rng', 'f2', 'Projected 2027 Scoresheet range at this position (OF 2.16+ highlighted: above the ~2.15 average CF)'),
         ('Err adj', 'sz3', 'Error adjustment in range units (+ = fewer errors than average)'),
         ('Def adj', 'sz3', 'Defense adjustment on the selected scale: range + errors vs position average (catchers: SB/CS + errors)'),
         ('SB adj', 'sz3', 'Stolen-base adjustment on the selected scale'),
         ('TR', 'f3', 'Total rating: OR + Def adj + SB adj'),
         ('TRvR', 'f3', 'TR vs right-handed pitchers (ORvR + Def adj + SB adj)'),
         ('TRvL', 'f3', 'TR vs left-handed pitchers (ORvL + Def adj + SB adj)'),
         ('VORP 20', 'sz3', 'TR minus the TR of the 21st-ranked line at the position (61st OF; DH uses 1B), all MLB')]
HKEYS = ['pos', 'nm', 'tm', 'age', 'h', 'st', 'ob', 'sl', 'mo', 'orr', 'orl', 'rng', 'err', 'df', 'sb', 'a', 'trr', 'trl', 'v']
OCOLS = [('Pos', 'txt', 'Scoresheet position'), ('Player', 'txt', ''), ('Team', 'txt', 'MLB organization'), ('Age', 'int', '2027 season age'),
         ('L/R', 'txt', 'Bats'), ('Status', 'txt', ''),
         ('S600 OBP', 'f3', 'Steamer600 OBP'), ('S600 SLG', 'f3', 'Steamer600 SLG'), ('OR', 'f3', 'Steamer600 OBP weight × OBP + SLG'),
         ('Comb', 'f1', 'Combined prospect rank from the FT Prospects page (blank = not on it)'),
         ('BA', 'int', 'Baseball America top 100 rank'), ('FG', 'int', 'FanGraphs rank'), ('Level', 'txt', ''), ('ETA', 'int', '')]
OKEYS = ['pos', 'nm', 'tm', 'age', 'h', 'st', 'so', 'ss', 'mo', 'comb', 'ba', 'fg', 'lvl', 'eta']
PCOLS = [('Role', 'txt', 'SP = P on the Scoresheet list, RP = SR'), ('Player', 'txt', ''), ('Team', 'txt', 'MLB team (Steamer)'),
         ('Age', 'int', '2027 season age'), ('T', 'txt', 'Throws'), ('Status', 'txt', ''),
         ('IP', 'int', 'Steamer IP (with playing time)'), ('ERA*', 'f2', 'BDL 2027 ERA (see BDL P Projections); blank if no BDL line'),
         ('Stmr ERA', 'f2', 'Steamer ERA'), ('FIP', 'f2', 'Steamer FIP'), ('WHIP', 'f2', 'Steamer WHIP'),
         ('K%', 'f1', 'Steamer K%'), ('BB%', 'f1', 'Steamer BB%'), ('RA9-WAR', 'f1', 'Steamer RA9-WAR (with playing time)'),
         ('S600 IP', 'int', 'Steamer600 IP (full workload)'), ('S600 RA9-WAR', 'f1', 'Steamer600 RA9-WAR'),
         ('Avg RA9-WAR', 'f2', 'Average of Steamer and Steamer600 RA9-WAR')]
PKEYS = ['role', 'nm', 'tm', 'age', 'h', 'st', 'ip', 'bera', 'era', 'fip', 'whip', 'k', 'bb', 'r9', 'ip6', 'r96', 'avg']

POSORD = {p: i for i, p in enumerate(['C', '1B', '2B', '3B', 'SS', 'OF', 'DH'])}
HROWS.sort(key=lambda r: (POSORD.get(r['pos'], 9), -r[1.4]['a']))
OTHER.sort(key=lambda r: (r['comb'] is None, r['comb'] or 0, -((r['so'] or 0) * 1.4 + (r['ss'] or 0))))
PROWS.sort(key=lambda r: (r['role'] != 'SP', -(r['avg'] if r['role'] == 'SP' and r['avg'] is not None else (r['r96'] or -9))))

def pack(rows, keys, W=None):
    out = []
    for r in rows:
        x = {**r, **r[W]} if W else r
        if W: x['mo'] = x['mo']
        out.append([x.get(k) for k in keys] + [scls(r['pin']), 1 if (r.get('best') or {}).get(W) else 0])
    return out
def pack_h(W):   # rows in position order, by TR at this weight
    rows = sorted(HROWS, key=lambda r: (POSORD.get(r['pos'], 9), -r[W]['a']))
    return pack(rows, HKEYS, W)
for W in WEIGHTS:
    best = {}
    for r in HROWS:
        if r['pin'] not in best or r[W]['a'] > best[r['pin']][W]['a']: best[r['pin']] = r
    for r in HROWS: r.setdefault('best', {})[W] = best[r['pin']] is r

def cols(cs): return [dict(n=n, f=f, t=t) for n, f, t in cs]

nh = len({r['pin'] for r in HROWS}) + len(OTHER)
plist = lambda L, verb: ', '.join(f"{html.escape(p['name'])} ({p['rd']}.{p['pk']}, {verb} T{p['to'] if verb == 'to' else p['frm']})" for p in L)
head = open(f'{SITE}/scoresheet_ft_hitters.html').read()
head = head[:head.find('<body')].replace('<title>FT Hitters</title>', '<title>FT Team 18 Roster</title>')
css = ('<style>/*roster*/.wrap{max-height:none}.rt td.l{text-align:left}.rt tbody tr:nth-child(even){background:none}'
       '.rt tr.prot td{background:#a9dbb0!important}.rt tr.add td{background:#d6f0d6!important}.rt tr.trd td{background:#cfe8fc!important}.rt tr.alt td{color:var(--muted)}'
       '.rt td.cf{color:#b45309;font-weight:700}.rt td.pos{color:#1a7f37}.rt td.neg{color:#b42318}.rt tr.sep td{border-top:2px solid var(--fg)}'
       '.rt td:nth-child(2){font-weight:600}.box{border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:0 0 16px;font-size:.9rem;line-height:1.5}'
       'h2{font-size:1.05rem;margin:22px 0 8px}'
       '@media (prefers-color-scheme:dark){.rt tr.prot td{background:#2c5a3a!important}.rt tr.add td{background:#1e3a27!important}.rt tr.trd td{background:#1d3557!important}.rt td.cf{color:#f5a524}}</style></head>')
head = head[:head.rfind('</head>')] + css
nav = ('<nav><span class="lvl">SCORESHEET</span><a href="scoresheet.html">2027 Rankings</a><a href="scoresheet_defense.html">Defense</a>'
       '<a href="scoresheet_depth.html">Depth Charts</a><a href="scoresheet_nal_waivers.html">NAL</a><a href="scoresheet_ft.html" class="on">FT</a>'
       '<a class="jump" href="index.html">MLB &rarr;</a><a href="aaa.html">Minors &rarr;</a><a href="index.html" title="BDL home" style="padding:2px 0 4px 10px;border:0;line-height:0"><img src="/bdl-logo.svg" alt="BDL home" width="42" height="42"></a></nav>'
       '<div class="subnav"><span class="lvl">FT</span><a href="scoresheet_ft.html" class="on">Team 18 Roster</a>'
       '<a href="scoresheet_ft_poach.html">Poach Draft</a></div>')
body = f'''<body><main>
{nav}
<h1>FT Team 18 Roster (2027)</h1>
<p class="sub">BL Final Table Team 18 after the poach draft: {len(ROSTER)} players ({nh} hitters, {len(PROWS)} pitchers). Hitter values are on the OR scale (OBP weight 1.4 by default; switch to 1.0 for plain OPS). <b>OR</b> = offensive rating; <b>TR</b> = total rating = OR + defense + stolen-base adjustments; <b>vR</b> and <b>vL</b> columns add the projected 2027 Scoresheet platoon adjustments against right- and left-handed pitchers.</p>
<div class="box"><b>Poach draft.</b> Added: {plist(ADDED, 'from')}. Lost: {plist(LOST, 'to')}.{(' <b>Trades.</b> Acquired: ' + ', '.join(f"{html.escape(ssname(p))} ({d}, for {TRADE_COST[p]})" if p in TRADE_COST else f"{html.escape(ssname(p))} ({d})" for p, d in TRADED_IN.items()) + '.' + (' Traded away: ' + ', '.join(html.escape(ssname(p)) for p in sorted(TRADED_OUT)) + '.' if TRADED_OUT else '')) if TRADED_IN or TRADED_OUT else ''}<br>
<span style="background:#a9dbb0;padding:0 4px">Darker green</span> = protected; <span style="background:#d6f0d6;padding:0 4px">light green</span> = poached; <span style="background:#cfe8fc;padding:0 4px">light blue</span> = acquired by trade; white = kept (unprotected, not taken).</div>
<div class="controls"><label class="chk"><input type="checkbox" id="bestonly"> Best line per player only</label><span class="seg" role="radiogroup" aria-label="OBP weight">OBP weight <label><input type="radio" name="w" value="1"> 1.0</label><label><input type="radio" name="w" value="1.4" checked> 1.4</label></span></div>
<h2>Hitters</h2>
<div class="wrap dense"><table class="rt" id="h"><thead><tr></tr></thead><tbody></tbody></table></div>
<h2>Hitters without a BDL line</h2>
<p class="sub">Minor leaguers and others the rankings don&rsquo;t cover: Steamer600 only, no range projection. Sorted by combined prospect rank.</p>
<div class="wrap dense"><table class="rt" id="o"><thead><tr></tr></thead><tbody></tbody></table></div>
<h2>Pitchers</h2>
<div class="wrap dense"><table class="rt" id="p"><thead><tr></tr></thead><tbody></tbody></table></div>
<div class="explain"><b>Hitters</b> are listed by position (C, 1B, 2B, 3B, SS, OF, DH), one line per position where the player had 20+ games in 2026 (gray text marks a player&rsquo;s weaker lines), sorted by TR within each position. OBP and SLG are the 50/50 blend of Steamer600 and BDL used on <a href="scoresheet.html">2027 Rankings</a>; ranges, errors, and catcher SB/CS values are projected as described there and on the <a href="scoresheet_defense.html">Defense</a> tab. At OBP weight 1.4 (OR = 1.4 &times; OBP + SLG) the range and error adjustments are multiplied by 1.189 and stolen-base and catcher SB/CS values by 1.134, as on the rankings page; at 1.0 every value matches the rankings page&rsquo;s OPS scale. <b>ORvR, ORvL, TRvR, TRvL</b> add the platoon adjustments Scoresheet will apply to each hitter in 2027, projected with its published method (two seasons of splits vs RHP and LHP, plus 1,500 plate appearances of league average; Baseball Savant data, 2025&ndash;26; see tools/platoon). Each adjustment is (OBP weight &times; OBP adj + SLG adj) in points; batting-average adjustments are not used. Hitters with no MLB data in 2025&ndash;26 get Scoresheet&rsquo;s rookie rating for their batting side. <b>VORP 20</b> compares TR with the 21st-best line at the position across MLB (61st for OF; DH uses 1B). Replacement levels: <span id="replv"></span>.<br>
<b>Pitchers</b>: starters first, by Avg RA9-WAR (Steamer and Steamer600), then relievers by Steamer600 RA9-WAR. ERA* is the BDL 2027 ERA from BDL P Projections.</div>
<footer>Click a header to sort. Sources: BL Final Table draft sheet (rosters and poach picks), Scoresheet player list, Steamer and Steamer600 2027 projections (FanGraphs), BDL projections, bdlight.net range and error projections. Updated {DAY}, 2026.<p class="credit">Built with help from Claude (Anthropic).</p></footer>
'''
js = '''<script>
const HW={'1.4':__HD14__,'1':__HD10__},REPL={'1.4':__R14__,'1':__R10__};let W='1.4';
const T={h:[__HC__,HW[W]],o:[__OC__,__OD__],p:[__PC__,__PD__]};
const fmt=(v,f)=>v==null||v===''?'':f==='int'?String(Math.round(v)):f==='f1'?v.toFixed(1):f==='f2'?v.toFixed(2):f==='f3'?v.toFixed(3).replace(/^0/,''):f==='sz3'?(v>0?'+':v<0?'\\u2212':'')+Math.abs(v).toFixed(3).replace(/^0/,''):String(v);
const S={h:{k:null,d:1},o:{k:null,d:1},p:{k:null,d:1}};const bo=document.getElementById('bestonly');
function draw(id){T.h[1]=HW[W];const [C,D0]=T[id];let D=D0;
 if(id==='o'){const mi=C.findIndex(c=>c.n==='OR');D=D0.map(r=>{const x=r.slice();x[mi]=r[mi-2]==null?null:Math.round((+W*r[mi-2]+r[mi-1])*1000)/1000;return x})}const t=document.getElementById(id);const n=C.length;const ri=C.findIndex(c=>c.n==='Rng'),pi=0;
 let rows=D.slice();if(id==='h'&&bo.checked)rows=rows.filter(r=>r[n+1]);
 const s=S[id];if(s.k!=null)rows.sort((a,b)=>{const x=a[s.k],y=b[s.k];if(x==null&&y==null)return 0;if(x==null)return 1;if(y==null)return -1;return (typeof x==='string'?x.localeCompare(y):x-y)*s.d});
 const lab=c=>c.n;
 t.querySelector('thead tr').innerHTML=C.map((c,i)=>`<th data-k="${i}" class="${c.f==='txt'?'l':''}" title="${c.t}"${s.k===i?` aria-sort="${s.d>0?'ascending':'descending'}"`:''}>${lab(c)}</th>`).join('');
 let prev=null;t.querySelector('tbody').innerHTML=rows.map(r=>{const sep=id!=='o'&&s.k==null&&prev!=null&&r[0]!==prev;prev=r[0];
  const cl=[r[n],id==='h'&&!r[n+1]?'alt':'',sep?'sep':''].join(' ');
  return `<tr class="${cl}">`+C.map((c,i)=>{const v=r[i];const k=[c.f==='txt'?'l':'',c.f==='sz3'&&v!=null?(v>=0?'pos':'neg'):'',(id==='h'&&i===ri&&r[0]==='OF'&&v!=null&&v>=2.155)?'cf':''].join(' ');return `<td class="${k}">${fmt(v,c.f)}</td>`}).join('')+'</tr>'}).join('');
 const asc=c=>c.f==='txt'||['Age','FIP','WHIP','BB%','Comb','BA','FG','ETA'].includes(c.n)||c.n.includes('ERA');
 t.querySelectorAll('th').forEach(th=>th.onclick=()=>{const k=+th.dataset.k;if(s.k===k)s.d=-s.d;else{s.k=k;s.d=asc(C[k])?1:-1}draw(id)});}
const rl=()=>{document.getElementById('replv').innerHTML=['C','1B','2B','3B','SS','OF'].map(p=>`<b>${p}</b> ${REPL[W][p].toFixed(3).replace(/^0/,'')}`).join(' &middot; ')+` (OBP weight ${W==='1'?'1.0':'1.4'})`};
document.querySelectorAll('input[name=w]').forEach(x=>x.addEventListener('change',()=>{W=x.value;['h','o'].forEach(draw);rl()}));
['h','o','p'].forEach(draw);rl();bo.addEventListener('change',()=>draw('h'));
</script></main></body></html>'''
dump = lambda x: json.dumps(x, separators=(',', ':'), ensure_ascii=False)
R3 = lambda R: {p: round(x, 3) for p, x in R.items()}
for k, v in [('HD14', pack_h(1.4)), ('HD10', pack_h(1.0)), ('R14', R3(REP[1.4])), ('R10', R3(REP[1.0])), ('HC', cols(HCOLS)), ('OC', cols(OCOLS)), ('OD', pack(OTHER, OKEYS)), ('PC', cols(PCOLS)), ('PD', pack(PROWS, PKEYS))]:
    js = js.replace(f'__{k}__', dump(v))
open(f'{SITE}/scoresheet_ft.html', 'w').write(head + body + js)
print('roster', len(ROSTER), 'hitter lines', len(HROWS), 'other', len(OTHER), 'pitchers', len(PROWS))
print('pitchers missing Steamer:', [r['nm'] for r in PROWS if r['ip'] is None], 'missing BDL ERA:', [r['nm'] for r in PROWS if r['bera'] is None])
