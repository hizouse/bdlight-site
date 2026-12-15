"""Rebuild the FT poach board's hitter values, position ranks, and bands from the current FT Hitters page (blend rankings).
Pitchers, protections, names, and anyone already listed stay as they are; hitters who newly qualify are added."""
import sys, re, json, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boardlib import *
SITE = sys.argv[1]; DAY = sys.argv[2] if len(sys.argv) > 2 else 'Nov 16'; b = open(f'{SITE}/scoresheet_ft_poach.html').read(); rows, recs = parse_board(b)
L, ix, D = lines_by_pin(open(f'{SITE}/scoresheet_ft_hitters.html').read()); pr = posranks(D, ix)
SSC = ('#6B8E23', '#D4E79E', '#F4C64E', '#E8D5BE')
moved = []
for i, r in enumerate(recs):
    r['ord'] = i; r['ss'] = any(c in r['style'] for c in SSC); r['raw'] = r['val']
    if r['pin'] in L: r['team'] = L[r['pin']][0][ix['FT']]   # follow trades recorded on the FT Hitters page
    if r['kind'] == 'v' and r['pin'] in L:
        val, lab, best = hitter_value(L[r['pin']], ix, pr); tail = r['rest'][r['rest'].index(','):] if ',' in r['rest'] else ''
        moved.append((r['nm'], r['val'], round(val, 1))); r['raw'] = val; r['val'] = round(val, 1); r['rest'] = ' ' + lab + tail
        if r['prot'] and any(x[ix['Pos']] == 'SS' for x in L[r['pin']]): r['ss'] = False   # shade unused for protected cells
# pitchers: starters (r) = average of Steamer and Steamer600 RA9-WAR, relievers (p) = Steamer600 RA9-WAR, from the FT Pitchers page
QH = open(f'{SITE}/scoresheet_ft_pitchers.html').read(); QC, QD, qix = cd(QH); QP = json.loads(re.search(r'const PIN=(\[.*?\]);', QH, re.S).group(1))
PV = {pin: x for pin, x in zip(QP, QD)}; pmoved = 0
for r in recs:
    x = PV.get(r['pin'])
    if x is None or r['kind'] not in ('r', 'p'): continue
    nv = x[qix['Avg RA9-WAR']] if r['kind'] == 'r' else x[qix['S600 RA9-WAR']]
    if nv is None: continue
    if round(nv, 1) != r['val']: pmoved += 1
    r['val'] = round(nv, 1); r['raw'] = nv
    r['rest'] = re.sub(r', IP \d+', '', r['rest'])
    if r['kind'] == 'r' and x[qix['IP']] is not None and x[qix['IP']] < 100: r['rest'] += f", IP {x[qix['IP']]}"
print('pitcher values changed', pmoved)
# newly qualifying hitters (2.6+ or top 12 at a fielding position), with board name, 2026 fWAR if 2.0+, age on Nov 1 2026
ADD = {'Casey Schmitt': ('', 27), 'Vinnie Pasquantino': ('', 29), 'Kody Clemens': (", '26 2.5", 30), 'Ryan Jeffers': (", '26 2.6", 29), 'Luke Adams': ('', 22), 'Michael Massey': (", '26 2.3", 28)}
onboard = {r['pin'] for r in recs}
for pin, ls in L.items():
    if pin in onboard: continue
    val, lab, best = hitter_value(ls, ix, pr); nm = best[ix['Player']].split(' ', 1)[1]
    if best[ix['Pos']] == 'DH' and len(ls) == 1: continue
    if round(val, 1) >= 2.6 or any(pr[id(x)] <= 12 and x[ix['Pos']] != 'DH' for x in ls):
        if nm not in ADD: print('NEW QUALIFIER needs board name / fWAR / age in ADD:', nm, round(val, 1), lab); continue
        war, age = ADD[nm]
        recs.append(dict(team=best[ix['FT']], pin=pin, prot=False, style='', nm=nm, kind='v', val=round(val, 1), raw=val, rest=f' {lab}{war}, age {age}', ord=10000 + pin, ss=False)); print('added', nm, 'Team', best[ix['FT']], round(val, 1), lab)
# top prospects from the FT Prospects page: tag every one with his combined rank; add rostered ones not yet on the board
PH = open(f'{SITE}/scoresheet_ft_prospects.html').read(); PC, PD, pix = cd(PH); PP = json.loads(re.search(r'const PIN=(\[.*?\]);', PH, re.S).group(1))
PROS = {pin: r for pin, r in zip(PP, PD) if pin}
for r in recs:
    r['rest'] = re.sub(r', Comb [\d.]+', '', r['rest'])
    if r['pin'] in PROS: r['rest'] += f", Comb {PROS[r['pin']][pix['Combined']]:.1f}"
onboard = {r['pin'] for r in recs}; newp = 0
for pin, x in PROS.items():
    if pin in onboard: continue
    tags = ''.join(f', {k}#{x[pix[k]]}' for k in ('BA', 'FG') if x[pix[k]])
    recs.append(dict(team=x[pix['FT']], pin=pin, prot=False, style='', nm=x[pix['Player']] + (' <i>(P)</i>' if x[pix['Pos']] == 'P' else ''), kind='', val=None, raw=None,
                     rest=f" {x[pix['Pos']]}, age {x[pix['Age']] - 1}{tags}, Comb {x[pix['Combined']]:.1f}", ord=20000 + pin, ss=False)); newp += 1
print('prospects tagged', sum(1 for r in recs if 'Comb ' in r['rest']), 'added', newp)
def age(r):
    m = re.search(r'age (\d+)', r['rest']); return int(m.group(1)) if m else None
def band(r):
    v = r['val']
    if v is not None and v >= 3.6: return 1
    if v is not None and v >= 2.6: return 2
    return 4 if ('BA#' in r['rest'] or 'Comb ' in r['rest'] or ', IP ' in r['rest'] or v is None) else 3
def style(r):
    if r['prot']: return ''
    bd = band(r); a = age(r); ss = r['ss']
    if bd == 1: return 'background:#6B8E23;color:#fff' if ss else 'background:#2E8B57;color:#fff'
    if bd == 2:
        if a is not None and a <= 27: return 'background:#D4E79E;color:#000' if ss else 'background:#A9DFBF;color:#000'
        return 'background:#F4C64E;color:#000' if ss else 'background:#FFE699;color:#000'
    if bd == 3: return 'background:#E8D5BE;color:#000' if ss else 'background:#D9D9D9;color:#000'
    return 'background:#FBE5D6;color:#7F3F00' if ', IP ' in r['rest'] else 'background:#F8CBAD;color:#000'
def key(r):
    if band(r) == 4:
        if 'Comb ' in r['rest']: return (0, float(re.search(r'Comb ([\d.]+)', r['rest']).group(1)), 0)
        if 'BA#' in r['rest'] and ', IP ' not in r['rest']: return (0, 50 + int(re.search(r'BA#(\d+)', r['rest']).group(1)), 0)
        return (1, -(r['val'] if r['val'] is not None else -9), r['ord'])
    return (-r['val'], -r['raw'] if r['kind'] == 'v' else 0, r['ord'])
LAB = {1: {0: '3.6+', 1: 'VORP .070+'}, 2: {0: '2.6–3.5', 1: '&lt; age 28', 4: 'Age 28+'}, 3: {0: 'Others', 1: 'Top 12 at pos', 2: 'or already', 3: 'listed'}, 4: {0: 'Prospects,', 1: 'by combined', 2: 'rank; then SP', 3: 'under 100 IP'}}
def cell(r, gap):
    w = f"<span class=w>{r['kind']}{r['val']:.1f}</span>" if r['kind'] else ''
    cls = 'c' + (' gap' if gap else '') + (' prot' if r['prot'] else ''); st = style(r)
    return f'<td class="{cls}" data-pin="{r["pin"]}"' + (f' style="{st}"' if st else '') + f'><span class="nm">{r["nm"]}</span><span class="meta">{w}{r["rest"]}</span></td>'
out = []; nrows = {}
for bd in (1, 2, 3, 4):
    cols = {t: sorted([r for r in recs if r['team'] == t and band(r) == bd], key=key) for t in range(1, 25)}; n = max(len(c) for c in cols.values()); nrows[bd] = n
    for i in range(n):
        gap = i == 0; tds = [f'<td class="lbl{" gap" if gap else ""}">{LAB[bd].get(i, "")}</td>']
        for t in range(1, 25): tds.append(cell(cols[t][i], gap) if i < len(cols[t]) else f'<td class="empty{" gap" if gap else ""}"></td>')
        out.append('<tr>' + ''.join(tds) + '</tr>')
cnt = ''.join(f'<td class="gap cnt">Protected {sum(r["prot"] for r in recs if r["team"] == t)}<br>Unprotected 2.6+: {sum((not r["prot"]) and band(r) <= 2 for r in recs if r["team"] == t)}</td>' for t in range(1, 25))
out.append('<tr><td class="lbl gap">Counts</td>' + cnt + '</tr>')
t0 = b.index('<table'); body = b.index('<tbody>', t0) + 7; poached = b.index('<tr class="poached">', t0)
assert b[body:poached].count('<tr') > 0
old_n = b[body:poached].count('data-pin')
b = b[:body] + ''.join(out) + b[poached:]
m = re.search(r'(\d+) players\. Built (?:Nov|Dec) \d+, 2026', b); assert m and int(m.group(1)) == old_n, (m and m.group(0), old_n)
b = b.replace(m.group(0), f'{len(recs)} players. Built {DAY}, 2026')
old_txt = 'bdlight.net Scoresheet 2027 VORP 20 (current rankings) on the WAR scale'   # first-run text swap; no-op once done
b = b.replace('<span style="--c:#F8CBAD">BA Top 50 prospect</span>', '<span style="--c:#F8CBAD">Top prospect (FT Prospects page)</span>')
b = b.replace('BA Top 50 prospects by rank, then starters Steamer projects for under 100 MLB IP.', 'top prospects (everyone on the <a href="scoresheet_ft_prospects.html">FT Prospects</a> page: BA top 50, or top 30 for FanGraphs or any BDL Prospect Ranks list), ordered by that page&rsquo;s combined rank and tagged Comb, then starters Steamer projects for under 100 MLB IP.')
b = b.replace(old_txt, 'bdlight.net Scoresheet 2027 VORP 20 (current rankings, which use the Steamer600/BDL blend from the <a href="projections_h.html">BDL H Projections</a> page) on the WAR scale')
open(f'{SITE}/scoresheet_ft_poach.html', 'w').write(b)
print('cells', old_n, '->', len(recs), 'rows per band', nrows, '| hitters revalued', len(moved), 'changed', sum(a != c for _, a, c in moved))
