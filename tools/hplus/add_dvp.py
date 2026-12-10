"""Add DV' (decision value + 1,000-swing blend of the hitter's prior-3-season swing advantage by location) to the Decisions pages."""
import sys, json, re, subprocess, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/hplus'); from pers3 import prior, score; from base import norm
SITE = sys.argv[1]; dec = json.JSONDecoder()
for f, Y in (('decisions.html', 2026), ('decisions_2025.html', 2025)):
    s = score(Y, prior(Y), 1000, 'cap'); bonus = (s.skill - s.L)
    S = pd.read_pickle(f'/home/claude/hplus/S{Y}.pkl')[['name', 'pitches']]; S['k'] = S.name.map(norm); S['bonus'] = bonus.reindex(S.index).fillna(0)
    key = {(k, p): b for k, p, b in zip(S.k, S.pitches, S.bonus)}
    h = open(f'{SITE}/{f}').read(); i = h.index('const D=') + 8; D, e = dec.raw_decode(h, i); C, e2 = dec.raw_decode(h, e + 3)
    assert C[3]['n'] == 'Decision value' and C[4]['n'] != "DV′"
    miss = 0
    for r in D:
        b = key.get((norm(r[1]), r[2]))
        if b is None: miss += 1; b = 0.0
        r.insert(4, round(r[3] + b, 2))
    C.insert(4, {"n": "DV′", "f": C[3]['f'], "g": 0, "t": "Decision value plus a hitting-skill bonus: each swing also earns the hitter's own swing advantage at that location (13 regions) over the prior three seasons, versus league swings at the same location and count, blended with league average as his swings ÷ 1,000 (league average fills the rest). Reference only; not used in the Decisions index or H+.", "d": "", "u": ""})
    t = h[:i] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ',C=' + json.dumps(C, ensure_ascii=False) + h[e2:]
    assert t.count('let key=15,dir=-1;') == 1; t = t.replace('let key=15,dir=-1;', 'let key=16,dir=-1;')
    yrs = f'{Y-3}&ndash;{str(Y-1)[2:]}'
    a = '<br>Reference only: heart/chase'; assert t.count(a) == 1
    t = t.replace(a, f' <b>DV&prime;</b> adds a hitting-skill bonus to decision value: each swing also earns the hitter&rsquo;s own swing advantage at that spot from {yrs} (his swing run value versus league swings at the same location and count, in 13 location regions), blended with league average as his swings &divide; 1,000. It rewards good hitters for swinging and is for reference only; it doesn&rsquo;t feed the Decisions index or H+, and in 2024&ndash;26 tests it predicted the next season no better than decision value once a hitter&rsquo;s recent wRC+ was known.' + a)
    open(f'{SITE}/{f}', 'w').write(t)
    open('/tmp/chk.js', 'w').write('\n'.join(re.findall(r'<script>(.*?)</script>', t, re.S))); rc = subprocess.run(['node', '--check', '/tmp/chk.js'], capture_output=True, text=True)
    P = [r for r in D if r[-1]]; top = sorted(P, key=lambda r: -r[4])[:6]
    print(f, 'unmatched', miss, 'js', 'ok' if not rc.returncode else rc.stderr[:200], '| top DV′:', [(r[1], r[3], r[4]) for r in top])
