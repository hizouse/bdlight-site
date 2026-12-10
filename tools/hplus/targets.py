import json, pandas as pd
SITE = '/home/claude/bdlight-site'; dec = json.JSONDecoder()
def page(f):
    h = open(f'{SITE}/{f}').read(); i = h.index('const D=') + 8; D, e = dec.raw_decode(h, i); C, e2 = dec.raw_decode(h, e + 3)
    cols = [c['n'] for c in C] + ['pool']; return pd.DataFrame(D, columns=cols)
T = {f: page(f) for f in ('index.html', 'decisions.html', 'contact.html', 'power.html')}
if __name__ == '__main__':
    for f, d in T.items(): print(f, d.shape); print(d.head(2).to_string())
