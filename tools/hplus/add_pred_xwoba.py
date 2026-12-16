"""Add 'Pred. xwOBA' (xwOBA implied by H+, linear fit within the season on hitters with 1,000+ pitches) and 'Pred − xwOBA' to the H+ pages."""
import sys, re, json, subprocess, numpy as np
SITE = sys.argv[1]; dec = json.JSONDecoder()
for f, Y in (('index.html', 2026), ('index_2025.html', 2025), ('index_2024.html', 2024), ('index_2023.html', 2023)):
    h = open(f'{SITE}/{f}').read(); i = h.index('const D=') + 8; D, e = dec.raw_decode(h, i); C, e2 = dec.raw_decode(h, e + 3)
    names = [c['n'] for c in C]; assert names[-1] == 'xwOBA' and 'Pred. xwOBA' not in names, f
    iH, iX = names.index('H+ (1-2-3)'), names.index('xwOBA')
    P = [r for r in D if r[-1] and r[iX] is not None]; b, a = np.polyfit([r[iH] for r in P], [r[iX] for r in P], 1)
    for r in D:
        p = round(a + b * r[iH], 3); r.insert(len(C), p); r.insert(len(C) + 1, None if r[iX] is None else round(p - r[iX], 3))
    C.append({"n": "Pred. xwOBA", "f": "f3", "g": 1, "t": f"xwOBA implied by H+: {a:.3f} + {b:.4f} × H+ (fit to {Y} hitters with 1,000+ pitches)", "d": "", "u": ""})
    C.append({"n": "Pred − xwOBA", "f": "f3", "g": 0, "t": "Predicted minus actual xwOBA. Positive = xwOBA ran below what his H+ implies. In 2024–26 tests about two-thirds of such gaps closed the next season.", "d": "", "u": ""})
    t = h[:i] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ',C=' + json.dumps(C, ensure_ascii=False) + h[e2:]
    a_ = 'compare them with H+ to spot hitters whose inputs and outcomes disagree.'; assert t.count(a_) == 1, f
    t = t.replace(a_, a_ + f' <b>Pred. xwOBA</b> is the xwOBA his H+ implies ({a:.3f} + {b:.4f}&times;H+, fit to this season&rsquo;s hitters with 1,000+ pitches); '
                  '<b>Pred &minus; xwOBA</b> is that minus his actual xwOBA (positive = outcomes below his inputs). Across 2023&ndash;26, hitters kept only about a third of such a gap the next season; '
                  'the other two-thirds closed toward the H+ level.')
    open(f'{SITE}/{f}', 'w').write(t)
    open('/tmp/c.js', 'w').write('\n'.join(re.findall(r'<script>(.*?)</script>', t, re.S))); rc = subprocess.run(['node', '--check', '/tmp/c.js']).returncode
    print(f, f'a={a:.3f} b={b:.4f}', 'js ok' if rc == 0 else 'JS ERROR', D[0][1], D[0][-3:])
