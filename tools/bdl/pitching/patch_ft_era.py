"""Write the current BDL ERA (tools/bdl/pitching/bdl_pitcher_era_2027.csv) into the ERA* column of scoresheet_ft_pitchers.html and the
pitcher table of scoresheet_ft.html, without rebuilding those pages (their builders need files outside the repo).
A value is replaced only when the page's current number equals the previous BDL ERA (git HEAD version of the csv), so matches are verified.
usage: python tools/bdl/pitching/patch_ft_era.py SITE_DIR"""
import sys, re, json, csv, io, subprocess, unicodedata
SITE = sys.argv[1]
def norm(s):
    s = unicodedata.normalize('NFKD', re.sub(r'\(.*?\)', '', s)).encode('ascii', 'ignore').decode().lower().replace('.', ' ')
    return ' '.join(t for t in s.split() if len(t) > 1 and t not in ('jr', 'sr', 'ii', 'iii', 'iv'))
new = {}; old = {}
for r in csv.DictReader(open(f'{SITE}/tools/bdl/pitching/bdl_pitcher_era_2027.csv', encoding='utf-8')): new.setdefault(norm(r['Name']), []).append(r)
prev = subprocess.run(['git', '-C', SITE, 'show', 'HEAD:tools/bdl/pitching/bdl_pitcher_era_2027.csv'], capture_output=True, text=True).stdout
for r in csv.DictReader(io.StringIO(prev)): old.setdefault(norm(r['Name']), []).append(r)
def lookup(name, team, v):
    o = old.get(norm(name), []); n = new.get(norm(name), [])
    cand = [(a, b) for a in o for b in n if a['playerid'] == b['playerid'] and abs(float(a['BDL_ERA']) - v) < 0.006]
    if len(cand) > 1: cand = [c for c in cand if c[1]['Team'] == team] or cand
    return float(cand[0][1]['BDL_ERA']) if len(cand) == 1 else None
def patch_rows(C, D, ni, ti, ei, label):
    ch = miss = 0
    for r in D:
        v = r[ei]
        if v is None or v == '': continue
        nv = lookup(r[ni], r[ti] if ti is not None else None, float(v))
        if nv is None: miss += 1; print(f'  {label}: no verified match for {r[ni]} ({v})'); continue
        if abs(nv - float(v)) > 1e-9: r[ei] = nv; ch += 1
    print(f'{label}: {ch} values changed, {miss} unmatched'); return D
# FT Pitchers page
p = f'{SITE}/scoresheet_ft_pitchers.html'; h = open(p, encoding='utf-8').read()
mC = re.search(r'const C=(\[.*?\]);\n', h, re.S); mD = re.search(r'const D=(\[.*?\]);\n', h, re.S)
C = json.loads(mC.group(1)); D = json.loads(mD.group(1)); I = {c['n']: i for i, c in enumerate(C)}
D = patch_rows(C, D, I['Player'], I['Team'], I['ERA*'], 'FT Pitchers')
h = h[:mD.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[mD.end(1):]
open(p, 'w', encoding='utf-8').write(h)
# FT roster page: const T={h:[C,D],o:[C,D],p:[C,D]}
p = f'{SITE}/scoresheet_ft.html'; h = open(p, encoding='utf-8').read()
k = h.index('const T={'); j = h.index('p:[', k) + 2
(Cp, Dp), end = json.JSONDecoder().raw_decode(h, j)[0], json.JSONDecoder().raw_decode(h, j)[1]
I = {c['n']: i for i, c in enumerate(Cp)}
Dp = patch_rows(Cp, Dp, I['Player'], I.get('Team'), I['ERA*'], 'FT roster (pitchers)')
h = h[:j] + json.dumps([Cp, Dp], ensure_ascii=False, separators=(',', ':')) + h[end:]
open(p, 'w', encoding='utf-8').write(h)
