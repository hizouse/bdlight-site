#!/usr/bin/env python3
"""Rankings page (scoresheet.html): L/R, ORvR, ORvL, platoon data, and RosterResource role shading.

Usage: python3 tools/rankings_cols.py SITE_DIR PROJ_DIR ["Dec 7"] [--cache DIR]
  SITE_DIR  bdlight-site checkout
  PROJ_DIR  folder with BL_Players_2026.tsv (Scoresheet player list: SSBB -> MLBAM)
  --cache   folder for downloaded RosterResource pages (default: fetch fresh, not kept)

Safe to re-run (weekly with the depth charts, or when the real 2027 platoon ratings replace the projection):
  - first run: adds the columns L/R, ORvR, ORvL, TRvR, TRvL (shown) and OBvR, SLvR, OBvL, SLvL, RR (hidden data), the OR/TR header labels
    (internal column names stay 'OPS' and 'Adj OPS' so refresh_projections.py, blend_site.py, etc. keep working), the controls,
    the shading CSS, the Catcher defense option, and the explanatory text;
  - every run: refreshes L/R, the platoon adjustments (points, tools/platoon/*.csv), and each hitter's RR role.
ORvR/ORvL are computed in the page from OR: OR + (OBP weight x OBvR + SLvR)/1000, so they follow BDL refreshes and the 1.0/1.4 toggle.
RR role (hitter, all of his lines): F = full-time starter (RosterResource lineup, no platoon tag), S = strong-side platoon
(lineup, vsR: starts against right-handers, the larger share), H = short-side platoon (bench, vsL: starts against left-handers).
"""
import csv, json, os, re, sys, unicodedata, collections
argv = sys.argv[1:]; CACHE = None
if '--cache' in argv: i = argv.index('--cache'); CACHE = argv[i + 1]; del argv[i:i + 2]
SITE, PROJ = argv[0], argv[1]; DAY = argv[2] if len(argv) > 2 else ''
sys.path.insert(0, f'{SITE}/tools'); sys.argv = sys.argv[:1]
import depth_charts as dc

def norm(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().lower()
    x = re.sub(r'\(.*?\)', '', x); x = re.sub(r'\b(jr|sr|ii|iii)\b\.?', '', x)
    return re.sub(r'[^a-z]', '', x)

page = open(f'{SITE}/scoresheet.html', encoding='utf-8').read()
mc = re.search(r'const C=(\[.*?\]);\n', page, re.S); md = re.search(r'const D=(\[.*?\]);\n', page, re.S)
C, D = json.loads(mc.group(1)), json.loads(md.group(1))

# ---- 1. columns -------------------------------------------------------------------------------------------------
def col(n, f, t, d='desc', g=False, **kw): return dict(n=n, f=f, t=t, d=d, g=g, **kw)
def insert(after, new):
    names = [c['n'] for c in C]
    if new[0]['n'] in names: return
    k = names.index(after) + 1
    C[k:k] = new
    for r in D: r[k:k] = [None] * len(new)
insert('Age', [col('L/R', 'txt', 'Bats: L, R, or S (switch)', 'asc')])
insert('OPS', [col('ORvR', 'f3', 'OR against right-handed pitchers: OR + (OBP weight × OBP adj + SLG adj) from the projected 2027 Scoresheet platoon adjustments'),
               col('ORvL', 'f3', 'OR against left-handed pitchers: same, using the vs-LHP adjustments')])
insert('Adj OPS', [col('TRvR', 'f3', 'TR against right-handed pitchers: TR + (OBP weight × OBP adj + SLG adj) from the projected 2027 Scoresheet platoon adjustments'),
                   col('TRvL', 'f3', 'TR against left-handed pitchers: same, using the vs-LHP adjustments')])
hidden = [('OBvR', 'int'), ('SLvR', 'int'), ('OBvL', 'int'), ('SLvL', 'int'), ('RR', 'txt')]
for n, f in hidden:
    if n not in [c['n'] for c in C]:
        C.append(col(n, f, '', 'asc', h=True))
        for r in D: r.append(None)
IX = {c['n']: i for i, c in enumerate(C)}
for n in ('C SB', 'C CS', 'C def'): C[IX[n]]['cc'] = True
C[IX['OPS']]['l'] = 'OR'; C[IX['Adj OPS']]['l'] = 'TR'
C[IX['OPS']]['t'] = ('OR (offensive rating): OBP + SLG at OBP weight 1.0, or 1.4 × OBP + SLG at 1.4. '
                     'Blend of Steamer600 and BDL OBP and SLG (see Projections)')
C[IX['Adj OPS']]['t'] = 'TR (total rating): OR + stolen-base value + defense (range/error or catcher), all on the same scale'
for n in ('Rk', 'Pos Rk'): C[IX[n]]['t'] = C[IX[n]]['t'].replace('Adj OPS', 'TR')
C[IX['Def adj']]['t'] = C[IX['Def adj']]['t'].replace('; 0 for DH', '; 0 for DH. Catcher part can be turned off with the Catcher defense option') \
    if 'Catcher defense option' not in C[IX['Def adj']]['t'] else C[IX['Def adj']]['t']

# ---- 2. identities: row -> bats, MLBAM -------------------------------------------------------------------------
fh = open(f'{SITE}/scoresheet_ft_hitters.html', encoding='utf-8').read()
FC = json.loads(re.search(r'const C=(\[.*?\]);\n', fh, re.S).group(1)); FD = json.loads(re.search(r'const D=(\[.*?\]);\n', fh, re.S).group(1))
FPIN = json.loads(re.search(r'const PIN=(\[.*?\]);', fh).group(1)); FX = {c['n']: i for i, c in enumerate(FC)}
FT = {(r[FX['Player']], r[FX['Team']]): (r[FX['L/R']], FPIN[n]) for n, r in enumerate(FD)}
pin2m = {}
for r in csv.DictReader(open(f'{PROJ}/BL_Players_2026.tsv', encoding='utf-8'), delimiter='\t'):
    if r['SSBB'] and r['MLBAM']: pin2m[int(r['SSBB'])] = int(float(r['MLBAM']))
bdl = collections.defaultdict(set)
for r in csv.DictReader(open(f'{SITE}/tools/bdl/bdl_site_values.csv', encoding='utf-8')): bdl[norm(r['Player'])].add(int(float(r['mlbam'])))
def mlbam(row):
    nm = row[IX['Player']].split(' ', 1)[1]; _, pin = FT.get((row[IX['Player']], row[IX['Team']]), (None, None))   # rows added Dec 7 are not on the FT page
    if pin and pin in pin2m: return pin2m[pin]
    c = bdl.get(norm(nm), set()); return next(iter(c)) if len(c) == 1 else None

# ---- 3. platoon adjustments (points) ------------------------------------------------------------------------------
PL = {int(r['MLBAM']): {k: int(r[k]) for k in ('OBvR', 'SLvR', 'OBvL', 'SLvL')}
      for r in csv.DictReader(open(f'{SITE}/tools/platoon/ss_platoon_projection_2027.csv'))}
LG = {r['bats']: {k: int(r[k]) for k in ('OBvR', 'SLvR', 'OBvL', 'SLvL')}      # no MLB data in 2025-26: Scoresheet's rookie rating for his batting side
      for r in csv.DictReader(open(f'{SITE}/tools/platoon/ss_platoon_rookie_ratings.csv'))}

# ---- 4. RosterResource roles ---------------------------------------------------------------------------------------
if CACHE: os.makedirs(CACHE, exist_ok=True)
by_id, by_tn, by_n = {}, {}, collections.defaultdict(dict)
loads = []
for abb in dc.SLUG:
    for r in dc.fetch(abb, CACHE):
        if r.get('loaddate'): loads.append(r['loaddate'][:10])
        if r['type'] not in ('mlb-sl', 'mlb-bn'): continue
        p = (r.get('platoon') or '').strip()
        role = 'F' if r['type'] == 'mlb-sl' and not p else 'S' if r['type'] == 'mlb-sl' and p == 'vsR' else 'H' if r['type'] == 'mlb-bn' and p == 'vsL' else None
        if not role: continue
        if r.get('mlbamid'): by_id[int(r['mlbamid'])] = role
        by_tn[(abb, norm(r['player']))] = role; by_n[norm(r['player'])][abb] = role
RR_ASOF = max(loads)
def role(row, m):
    if m in by_id: return by_id[m]
    nm = norm(row[IX['Player']].split(' ', 1)[1]); t = row[IX['Team']]
    if (t, nm) in by_tn: return by_tn[(t, nm)]
    c = set(by_n.get(nm, {}).values()); return c.pop() if len(c) == 1 else ''

# ---- 5. fill values ------------------------------------------------------------------------------------------------
n_pl = n_lg = 0; cnt = collections.Counter(); lines = collections.Counter()
seen = {}
for r in D:
    lr = FT.get((r[IX['Player']], r[IX['Team']]), (r[IX['L/R']], None))[0]; m = mlbam(r)
    r[IX['L/R']] = lr
    p = PL.get(m)
    if p: n_pl += 1
    else: p = LG['B' if lr == 'S' else lr]; n_lg += 1
    for k in ('OBvR', 'SLvR', 'OBvL', 'SLvL'): r[IX[k]] = p[k]
    r[IX['RR']] = role(r, m); lines[r[IX['RR']]] += 1
    seen[m or r[IX['Player']]] = r[IX['RR']]
    o = r[IX['OPS']]    # stored base is at OBP weight 1.0 (the page recomputes both on load)
    r[IX['ORvR']] = round(o + (p['OBvR'] + p['SLvR']) / 1000, 3); r[IX['ORvL']] = round(o + (p['OBvL'] + p['SLvL']) / 1000, 3)
    t = r[IX['Adj OPS']]
    r[IX['TRvR']] = round(t + (p['OBvR'] + p['SLvR']) / 1000, 3); r[IX['TRvL']] = round(t + (p['OBvL'] + p['SLvL']) / 1000, 3)
for v in seen.values(): cnt[v] += 1
page = page[:mc.start(1)] + json.dumps(C, ensure_ascii=False, separators=(',', ':')) + page[mc.end(1):]
md = re.search(r'const D=(\[.*?\]);\n', page, re.S)
page = page[:md.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + page[md.end(1):]

# ---- 6. page code, CSS, controls, text (first run only) ---------------------------------------------------------------
def sub(old, new, count=1):
    global page
    assert page.count(old) == count, (old[:70], page.count(old)); page = page.replace(old, new)
if 'id="cdef"' not in page:
    sub("RI=C.findIndex(c=>c.n==='Proj Rng');",
        "RI=C.findIndex(c=>c.n==='Proj Rng'),RRI=C.findIndex(c=>c.n==='RR'),RC={F:'rrF',S:'rrS',H:'rrH'};")
    sub("let W=1;try{", "let CDEF=true;try{if(localStorage.getItem('ss_cdef')==='0')CDEF=false}catch(e){}\nlet W=1;try{")
    sub("const k=KW[W],o=IX['OPS'],", "const k=KW[W],ovr=IX['ORvR'],ovl=IX['ORvL'],obr=IX['OBvR'],slr=IX['SLvR'],obl=IX['OBvL'],sll=IX['SLvL'],o=IX['OPS'],")
    sub("  r[sb]=b[sb]==null?null:Math.round(b[sb]*k*10000)/10000;",
        "  r[ovr]=Math.round((r[o]+(W*b[obr]+b[slr])/1000)*1000)/1000;r[ovl]=Math.round((r[o]+(W*b[obl]+b[sll])/1000)*1000)/1000;\n"
        "  r[sb]=b[sb]==null?null:Math.round(b[sb]*k*10000)/10000;")
    sub("r[df]=b[df]==null?null:Math.round(b[df]*(b[po]==='C'?k:KD[W])*1000)/1000;",
        "r[df]=b[df]==null?null:b[po]==='C'&&!CDEF?0:Math.round(b[df]*(b[po]==='C'?k:KD[W])*1000)/1000;")
    sub("const nm=W===1?['OPS','Adj OPS']:['mOPS','aOPS'];", "const nm=['OR','TR'];")
    sub(" document.getElementById('mlb').value=LG;",
        " document.getElementById('mlb').value=LG;document.getElementById('cdef').checked=CDEF;document.getElementById('t').classList.toggle('nocdef',!CDEF);")
    sub("document.querySelector('#t thead tr').innerHTML=C.map((c,i)=>`<th data-k=\"${i}\" class=\"${c.f==='txt'?'l':''} ${c.g?'grp':''}\" title=\"${c.t}\">${c.n}</th>`).join('');",
        "document.querySelector('#t thead tr').innerHTML=C.map((c,i)=>c.h?'':`<th data-k=\"${i}\" class=\"${c.f==='txt'?'l':''} ${c.g?'grp':''} ${c.cc?'cc':''}\" title=\"${c.t}\">${c.l||c.n}</th>`).join('');")
    sub("tb.innerHTML=rows.map(r=>'<tr>'+C.map((c,i)=>{const v=val(r,i);const cl=[c.f==='txt'?'l':'',c.g?'grp':'',",
        "tb.innerHTML=rows.map(r=>`<tr class=\"${RC[r[RRI]]||''}\">`+C.map((c,i)=>{if(c.h)return '';const v=val(r,i);const cl=[c.f==='txt'?'l':'',c.g?'grp':'',c.cc?'cc':'',")
    sub("q.addEventListener('input',render);",
        "document.getElementById('cdef').addEventListener('change',e=>{CDEF=e.target.checked;try{localStorage.setItem('ss_cdef',CDEF?'1':'0')}catch(x){}applyW();render();});\nq.addEventListener('input',render);")
    # CSS: the L/R column shifts Other Pos from 7th to 8th; shading must beat the sticky-column backgrounds
    sub("#t th:nth-child(7),#t td:nth-child(7){width:66px", "#t th:nth-child(8),#t td:nth-child(8){width:66px")
    sub("#t thead th:nth-child(4),#t thead th:nth-child(7){", "#t thead th:nth-child(4),#t thead th:nth-child(8){")
    sub(".wrap+.explain{margin-top:18px}</style>",
        ".wrap+.explain{margin-top:18px}#t th:nth-child(6),#t td:nth-child(6){width:36px;min-width:36px;text-align:center}"
        "#t.nocdef .cc{display:none}"
        "#t tbody tr.rrF td{background:#cdebd0!important}#t tbody tr.rrS td{background:#cfe2ff!important}#t tbody tr.rrH td{background:#fff1b0!important}"
        "@media (prefers-color-scheme:dark){#t tbody tr.rrF td{background:#1f4a2c!important}#t tbody tr.rrS td{background:#1d3557!important}#t tbody tr.rrH td{background:#574a12!important}}"
        ".legend{display:flex;gap:16px;flex-wrap:wrap;align-items:center;margin:0 0 10px;font-size:.85rem;color:var(--muted)}"
        ".legend i{display:inline-block;width:14px;height:14px;border-radius:3px;margin-right:5px;vertical-align:-2px;border:1px solid var(--line)}"
        ".legend i.rrF{background:#cdebd0}.legend i.rrS{background:#cfe2ff}.legend i.rrH{background:#fff1b0}"
        "@media (prefers-color-scheme:dark){.legend i.rrF{background:#1f4a2c}.legend i.rrS{background:#1d3557}.legend i.rrH{background:#574a12}}</style>")
    sub('</span><span id="count"></span></div>',
        '</span><span class="seg"><label><input type="checkbox" id="cdef"> Catcher defense</label></span><span id="count"></span></div>\n'
        '<div class="legend"><span><i class="rrF"></i>Full-time starter</span><span><i class="rrS"></i>Strong-side platoon (starts vs RHP)</span>'
        '<span><i class="rrH"></i>Short-side platoon (starts vs LHP)</span><span>per FanGraphs RosterResource</span></div>')
    # text
    sub("OBP/SLG/OPS are a 50/50 blend of Steamer600 and BDL projections.",
        "OBP and SLG are a 50/50 blend of Steamer600 and BDL projections; OR (offensive rating) is built from them, and TR (total rating) adds defense and stolen bases.")
    sub('<div class="explain"><b>Adj OPS</b> = blend OPS (the average of',
        '<div class="explain"><b>TR</b> (total rating) = <b>OR</b> (offensive rating: blend OPS, or 1.4 &times; OBP + SLG, from the average of')
    sub("the Adj OPS of the 21st-ranked line", "the TR of the 21st-ranked line")
    sub("<b>OBP weight.</b> At 1.0 the base is OPS. At 1.4 it is <b>mOPS = 1.4 × OBP + SLG</b>,",
        "<b>OBP weight.</b> At 1.0 OR is OPS. At 1.4 it is <b>OR = 1.4 × OBP + SLG</b>,")
    sub("so on the mOPS scale it counts 1.189 times as much as on the OPS scale,", "so on the 1.4 scale it counts 1.189 times as much as on the 1.0 scale,")
    sub("runs per point of OPS to runs per point of mOPS in the same data", "runs per point of OR at weight 1.0 to runs per point of OR at 1.4 in the same data")
    sub("<b>OBP weight.</b>",
        "<b>L/R, ORvR, and ORvL.</b> L/R is the hitter&rsquo;s batting side (S = switch). ORvR and ORvL are OR against right- and left-handed pitchers: OR plus the platoon adjustments "
        "Scoresheet will apply in 2027, (OBP weight &times; OBP adjustment + SLG adjustment) in points. They are projected with Scoresheet&rsquo;s published method (two seasons of splits "
        "against RHP and LHP plus 1,500 plate appearances of league average; Baseball Savant, 2025&ndash;26; see tools/platoon) and will be replaced by the real ratings when Scoresheet posts them. "
        "Hitters with no MLB plate appearances in 2025&ndash;26 get Scoresheet&rsquo;s rookie rating for their batting side.<br>"
        "<b>Shading</b> follows <a href=\"https://www.fangraphs.com/roster-resource/depth-charts\" target=\"_blank\" rel=\"noopener\">FanGraphs RosterResource</a> depth charts (as of " + RR_ASOF + "; see <a href=\"scoresheet_depth.html\">Depth Charts</a>) and covers all of a hitter&rsquo;s lines: "
        "green = in the projected lineup with no platoon tag (full-time starter); blue = lineup spot tagged vsR, the strong side of a platoon (starts against right-handers, the larger share of games); "
        "yellow = bench player tagged vsL, the short side (starts against left-handers). Unshaded hitters are bench players or not on a 2027 depth chart.<br>"
        "<b>Catcher defense.</b> Unchecking it removes the catcher defense adjustment (SB/CS value and errors) from catchers&rsquo; TR and VORP and hides the C SB, C CS, and C def columns; catchers keep their own stolen-base value.<br>"
        "<b>OBP weight.</b>")
    sub("range method updated Dec 5, 2026.", "range method updated Dec 5, 2026; L/R, platoon, and depth-chart shading added " + (DAY or 'Dec 7') + ", 2026.")
if 'r[tvr]' not in page:   # TRvR / TRvL (added after the first version of this script)
    sub("const k=KW[W],ovr=IX['ORvR'],", "const k=KW[W],tvr=IX['TRvR'],tvl=IX['TRvL'],ovr=IX['ORvR'],")
    sub("  r[a]=Math.round((r[o]+(r[sb]||0)+(r[df]||0))*1000)/1000;});",
        "  r[a]=Math.round((r[o]+(r[sb]||0)+(r[df]||0))*1000)/1000;\n"
        "  r[tvr]=Math.round((r[a]+(W*b[obr]+b[slr])/1000)*1000)/1000;r[tvl]=Math.round((r[a]+(W*b[obl]+b[sll])/1000)*1000)/1000;});")
    sub("OR (offensive rating) is built from them, and TR (total rating) adds defense and stolen bases.",
        "OR (offensive rating) is OPS when the OBP weight is set to 1.0 (1.4 &times; OBP + SLG at 1.4), and TR (total rating) is OR plus defense and stolen bases. "
        "The vR and vL versions add Scoresheet&rsquo;s projected platoon adjustments.")
    sub("<b>L/R, ORvR, and ORvL.</b>", "<b>L/R, ORvR, ORvL, TRvR, and TRvL.</b>")
    sub("Hitters with no MLB plate appearances in 2025&ndash;26 get", "TRvR and TRvL add the same adjustments to TR. Hitters with no MLB plate appearances in 2025&ndash;26 get")
else:   # refresh the as-of date in the shading note
    page = re.sub(r'(depth charts \(as of )[A-Za-z0-9 ,-]+?(; see)', rf'\g<1>{RR_ASOF}\2', page, count=1)
page = page.replace('get their batting side&rsquo;s league-average adjustment.', 'get Scoresheet&rsquo;s rookie rating for their batting side.')
open(f'{SITE}/scoresheet.html', 'w', encoding='utf-8').write(page)
print(f'rows {len(D)}; platoon from projection {n_pl}, league average {n_lg}; RR as of {RR_ASOF}')
print('lines by role', dict(lines), '| hitters by role', dict(cnt))
