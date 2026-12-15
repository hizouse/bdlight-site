"""Mark NAL waiver-draft protections, picks, and closed teams on scoresheet_nal_waivers.html.

Reads the existing board cells, applies roster moves since the board was built,
tags each player Protected / Available / Drafted / Closed, adds protected players
who are outside their team's top 12, and rewrites the board, legend, notes and list.
Usage: python3 tools/nal/update_protections.py scoresheet_nal_waivers.html
"""
import json, re, sys, html, unicodedata

PAGE = sys.argv[1]
t = open(PAGE, encoding='utf-8').read()
if 'Protected<br>outside top 12' in t:
    sys.exit('Page already has protections applied; run this on the pre-protection page (git show 8e8a84e-era version).')

# ---- inputs -------------------------------------------------------------
ROSTER_DATE = 'Dec 10, 2026'
# "#" players on the NAL roster page, by team (Scoresheet "Last,Fi" form)
PROT = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
# roster moves since the board was built (player -> new team)
MOVES = {'Bo Bichette': 11, 'Cody Bellinger': 4}
RANK_FIX = {'Bo Bichette': 5, 'Cody Bellinger': 6, 'Drake Baldwin': 4, 'Pete Alonso': 5}
# picks made so far: (pick, player, team picked from)
PICKS = [(1, 'Braxton Ashcraft', 6)]
# protected players outside their team's top 12 (current Steamer 2027, pulled Dec 15, 2026)
EXTRA = [  # team, type, name, value, playing time
    (1, 'H', 'Kyle Stowers', 0.98, 499), (2, 'P', 'Ryan Weathers', 1.04, 63),
    (2, 'H', 'Lars Nootbaar', 1.37, 477), (3, 'P', 'Dylan Lee', 0.66, 65),
    (4, 'H', 'Brett Baty', 0.92, 372), (5, 'P', 'Corbin Burnes', 1.10, 146),
    (5, 'H', 'Freddie Freeman', 2.01, 589), (5, 'H', 'Endy Rodríguez', 0.55, 151),
    (6, 'H', 'Ian Happ', 1.71, 609), (6, 'H', 'Willi Castro', 0.56, 271),
    (8, 'H', 'Brandon Marsh', 0.88, 418), (8, 'H', 'Heliot Ramos', 1.16, 430),
    (9, 'H', 'Teoscar Hernández', 0.46, 302), (10, 'H', 'Spencer Steer', 0.47, 467),
    (11, 'H', 'Max Muncy', 2.00, 404), (11, 'H', 'Jordan Walker', 1.66, 586),
    (11, 'H', 'Andrew Vaughn', 0.90, 482), (12, 'H', 'Will Smith', 2.48, 394),
    (12, 'H', 'Dane Myers', 0.56, 311), (12, 'H', 'José Tena', 0.27, 128),
]

fold = lambda s: re.sub(r'[^a-z,]', '', re.sub(r'\(.*?\)', '', unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()))

def is_prot(team, name):
    parts = re.sub(r' \((P|RP|P\+H)\)$', '', name)
    parts = re.sub(r' (Jr\.|II|III)$', '', parts).split(' ')
    first, last = fold(parts[0]), fold(''.join(parts[1:]))
    for ss in PROT[str(team)].split(';'):
        ln, fi = fold(ss).split(',')
        ln = re.sub('^ohtani[ph]$', 'ohtani', ln)
        if (last.startswith(ln) or ln.startswith(last[:10])) and first[0] == fi[0]:
            return True
    return False

drafted = {n: (p, tm) for p, n, tm in PICKS}
closed = {tm for _, _, tm in PICKS}

# ---- parse the existing board ------------------------------------------
a = t.index('<div class="wrap"><table class="board">')
b = t.index('</table></div>', a) + len('</table></div>')
board = t[a:b]
rows = re.findall(r'<tr>(.*?)</tr>', board.split('<tbody>')[1], re.S)
sections = []  # list of (label_html, {team: [cell_html,...]})
for r in rows:
    cells = re.findall(r'<td(?: class="([^"]*)")?>(.*?)</td>', r, re.S)
    lbl_cls, lbl = cells[0]
    if not sections or 'gap' in lbl_cls:
        sections.append((lbl, {k: [] for k in range(1, 13)}))
    for k, (cls, inner) in enumerate(cells[1:], start=1):
        if inner:
            sections[-1][1][k].append([cls.replace(' gap', '').strip(), inner])

def cell_name(inner):
    return html.unescape(re.search(r'<span class="nm[^"]*">(.*?)</span>', inner).group(1))

# move traded players, then re-sort hitter section by value
for lbl, cols in sections:
    for k in list(cols):
        for c in list(cols[k]):
            n = re.sub(r' \((P|RP|P\+H)\)$', '', cell_name(c[1]))
            if n in MOVES and MOVES[n] != k:
                cols[k].remove(c); cols[MOVES[n]].append(c)
    val = lambda c: float(re.search(r'<span class="w">([\d.]+)</span>', c[1]).group(1))
    if lbl.startswith('Hitters'):
        for k in cols:
            cols[k].sort(key=lambda c: -val(c))
for lbl, cols in sections:
    for k in cols:
        for c in cols[k]:
            n = cell_name(c[1])
            if n in RANK_FIX:
                c[1] = re.sub(r'· #\d+</span>$', f'· #{RANK_FIX[n]}</span>', c[1])

# protected-outside-top-12 section
xsec = {k: [] for k in range(1, 13)}
for tm, typ, n, v, pt in sorted(EXTRA, key=lambda x: (x[0], x[1] != 'P', -x[3])):
    unit = 'IP' if typ == 'P' else 'PA'
    nm = n + (' (P)' if typ == 'P' else '')
    xsec[tm].append(['x', f'<span class="nm">{html.escape(nm)}</span><span class="meta"><span class="w">{v:.1f}</span> · {pt} {unit} · outside top 12</span>'])
hit_i = next(i for i, s in enumerate(sections) if s[0].startswith('Hitters'))
sections.insert(hit_i + 1, ('Protected<br>outside top 12', xsec))

# ---- status tags --------------------------------------------------------
counts = {k: {'prot': 0, 'avail': 0} for k in range(1, 13)}
for lbl, cols in sections:
    for k, cl in cols.items():
        for c in cl:
            n = re.sub(r' \((P|RP|P\+H)\)$', '', cell_name(c[1]))
            c[1] = c[1].replace('<span class="nm top">', '<span class="nm">')
            if n in drafted:
                st, tag = 'dr', f'Drafted · pick {drafted[n][0]}'
            elif is_prot(k, n):
                st, tag = 'pr', 'Protected'
                counts[k]['prot'] += 1
            elif k in closed:
                st, tag = 'cl', 'Team closed'
            else:
                st, tag = 'av', 'Available'
                counts[k]['avail'] += 1
            if c[0] == 'x':
                c[0] = 'h' if '(P)' not in c[1] else 'p'
            c[0] = (c[0] + ' ' + st).strip()
            c[1] = c[1].replace('<span class="meta">', f'<span class="tag">{tag}</span><span class="meta">', 1)

# ---- rebuild the board ---------------------------------------------------
heads = []
for k in range(1, 13):
    cls = ' class="mine"' if k == 4 else ' class="closed"' if k in closed else ''
    sub = 'closed' if k in closed else f'{counts[k]["avail"]} available'
    heads.append(f'<th{cls}>Team {k}<span class="hsub">{sub}</span></th>')
out = ['<div class="wrap"><table class="board"><thead><tr><th class="lbl">Team</th>' + ''.join(heads) + '</tr></thead><tbody>']
for si, (lbl, cols) in enumerate(sections):
    h = max(len(v) for v in cols.values()) or 0
    for r in range(h):
        gap = ' gap' if r == 0 and si > 0 else ''
        tds = [f'<td class="lbl{gap}">{lbl if r == 0 else ""}</td>']
        for k in range(1, 13):
            if r < len(cols[k]):
                cls, inner = cols[k][r]
                tds.append(f'<td class="{cls}{gap}">{inner}</td>')
            else:
                tds.append(f'<td class="{gap.strip()}"></td>' if gap else '<td></td>')
        out.append('<tr>' + ''.join(tds) + '</tr>')
out.append('</tbody></table></div>')
t = t[:a] + ''.join(out) + t[b:]

# ---- list data -----------------------------------------------------------
m = re.search(r'const D=(\[.*?\]);', t, re.S)
D = json.loads(m.group(1))
for d in D:
    if d[3] in MOVES: d[0] = MOVES[d[3]]
    if d[3] in RANK_FIX: d[1] = RANK_FIX[d[3]]
for tm, typ, n, v, pt in EXTRA:
    D.append([tm, 15, typ, n, v, pt, ''])
for d in D:
    n = d[3]
    st = f'Drafted (pick {drafted[n][0]})' if n in drafted else 'Protected' if is_prot(d[0], n) else 'Closed' if d[0] in closed else 'Available'
    if len(d) == 7: d.append(st)
    else: d[7] = st
t = t[:m.start(1)] + json.dumps(D, ensure_ascii=False) + t[m.end(1):]

# ---- static text, styles, list rendering ---------------------------------
def rep(old, new, count=1):
    global t
    assert old in t, old[:60]
    t = t.replace(old, new, count)

if '.board td.pr' not in t:
    rep('.board th.mine{background:#c00000}', '''.board th.mine{background:#c00000}
.board th .hsub{display:block;font-size:.7rem;font-weight:500;opacity:.85}
.board th.closed{background:#6b7280}
.board .tag{display:inline-block;font-size:.66rem;font-weight:700;letter-spacing:.03em;text-transform:uppercase;border-radius:4px;padding:0 5px;margin:1px 0 1px}
.board td.av .nm{font-weight:700} .board td.av .tag{background:#1a7f4b;color:#fff}
.board td.pr{opacity:.5} .board td.pr .tag{background:var(--muted);color:var(--bg)}
.board td.cl{opacity:.4} .board td.cl .nm{text-decoration:line-through} .board td.cl .tag{border:1px solid var(--muted);color:var(--muted)}
.board td.dr .nm{text-decoration:line-through;font-weight:700} .board td.dr .tag{background:#b42318;color:#fff}
.board td.x{background:rgba(120,120,120,.10)}''')

sub_new = f'<p class="sub">Each team&rsquo;s 12 best non-rookie players by 2027 Steamer projection, plus its best reliever and Steamer600 additions · protections and rosters as of {ROSTER_DATE} · Pick 1: Braxton Ashcraft (from Team 6)</p>'
t = re.sub(r'<p class="sub">.*?</p>', sub_new, t, count=1)

status_note = ('<b>Protections are in.</b> Each player is tagged from the league roster page (' + ROSTER_DATE + '), where &ldquo;#&rdquo; marks a protected player: '
    '<b>Available</b> (bold, green tag) players can be taken; <b>Protected</b> players are greyed out. '
    'Braxton Ashcraft went first overall from Team 6. A team that loses a player can&rsquo;t be picked from again, so Team 6 is now <b>closed</b> and its unprotected players are struck through. '
    'Protected players who aren&rsquo;t in their team&rsquo;s top 12 are added in grey below the hitters (current Steamer, pulled Dec 15). '
    'Since the board was first built, Bo Bichette moved to Team 11 and Cody Bellinger to Team 4; both are protected.<br>')
if '<b>Protections are in.</b>' in t:
    t = re.sub(r'<b>Protections are in\.</b>.*?<br>', status_note, t, count=1, flags=re.S)
else:
    rep('<div class="explain">', '<div class="explain">' + status_note)
rep('Each team protects 10 in the waiver draft, so the <b>bold</b> names are the top 10 by this measure and the two plain names are the likeliest to be exposed.',
    'Each team protects 10 in the waiver draft.')

legend_new = ('<div class="legend"><span style="--c:#1a7f4b">Available</span><span style="--c:var(--muted)">Protected (#)</span>'
    '<span style="--c:#b42318">Drafted</span><span style="--c:#6b7280">Team closed</span>'
    '<span style="--c:rgba(91,155,213,.45)">Pitcher</span><span style="--c:rgba(112,173,71,.45)">Hitter</span>'
    '<span style="--c:rgba(128,100,162,.5)">Top reliever (added)</span><span style="--c:rgba(237,125,49,.45)">Steamer600 top 12 only</span>'
    '<span style="--c:rgba(255,192,0,.5)">Ohtani (P+H combined)</span><span style="--c:rgba(120,120,120,.3)">Protected, outside top 12</span></div>')
t = re.sub(r'<div class="legend">.*?</div>', legend_new, t, count=1, flags=re.S)

# list: status column, filter
if 'data-i="7"' not in t:
    rep('<th data-i="6">Age</th>', '<th data-i="6">Age</th><th data-i="7" class="l">Status</th>')
    rep("x[1]===13?'RP':x[1]===14?'S600':x[1]", "x[1]===13?'RP':x[1]===14?'S600':x[1]===15?'Prot+':x[1]")
    rep('<td>${x[6]}</td></tr>', '<td>${x[6]}</td><td class="l">${x[7]}</td></tr>')
    rep('<span id="count"></span>', '<label>Status <select id="st"><option value="">All</option><option>Available</option><option>Protected</option><option>Closed</option><option>Drafted</option></select></label><span id="count"></span>')
    rep("const r=D.filter(x=>(!s||fold(x[3]).includes(s))&&(!t||String(x[0])===t));",
        "const v=document.getElementById('st').value; const r=D.filter(x=>(!s||fold(x[3]).includes(s))&&(!t||String(x[0])===t)&&(!v||x[7].startsWith(v)));")
    rep("tm.addEventListener('change',draw);", "tm.addEventListener('change',draw); document.getElementById('st').addEventListener('change',draw);")
    rep('S600 = added from Steamer600 (its Proj WAR is the Steamer600 value).',
        'S600 = added from Steamer600 (its Proj WAR is the Steamer600 value); Prot+ = protected but outside the top 12 (Steamer pulled Dec 15, 2026).')

open(PAGE, 'w', encoding='utf-8').write(t)
for k in range(1, 13):
    print(k, counts[k])
