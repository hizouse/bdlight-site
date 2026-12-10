"""Step 1: how reliable are a hitter's swing run values by location (beyond league average for that bin and count)?"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/hplus'); from base import load; import dv as DV
REG = None
def region(q):
    x = np.where(q.stand == 'L', -q.plate_x, q.plate_x) * 12; zp = (q.plate_z - q.sz_bot) / (q.sz_top - q.sz_bot)
    inz = (np.abs(x) <= 10) & (zp >= 0) & (zp <= 1)
    col = np.digitize(x, [-10 / 3, 10 / 3]); row = np.digitize(zp, [1 / 3, 2 / 3])
    r = np.where(inz, row * 3 + col, np.where(zp > 1, 9, np.where(zp < 0, 10, np.where(x < 0, 11, 12))))   # x<0 = inside for RHB after mirroring? (plate_x<0 is 3B side)
    return r
def prep(y):
    d = load(y)[['batter','stand','plate_x','plate_z','sz_top','sz_bot','description','delta_run_exp','balls','strikes','game_date','events','woba_value','woba_denom']]; q = DV.dv2(d, xs=0.25, zs=0.125, x0=-2.0, z0=-1.0, retq=True)
    q['reg'] = region(q); q['res'] = q.delta_run_exp - q.vs; q['half'] = pd.to_datetime(q.game_date).dt.day % 2
    return q[['batter','sw','tk','c','bx','bz','reg','res','half','delta_run_exp','vs','vt','va']]
if __name__ == '__main__':
    for y in (2025, 2026):
        q = prep(y); q.to_pickle(f'/home/claude/hplus/q{y}.pkl'); s = q[q.sw].copy(); import gc; gc.collect()
        sig2 = s.res.var()
        # level: batter's mean swing residual; deviation: region mean minus batter mean
        g = s.groupby(['batter', 'half']).res.agg(['mean', 'size']).unstack('half')
        g = g[(g['size'][0] >= 150) & (g['size'][1] >= 150)]
        cov = np.cov(g['mean'][0], g['mean'][1])[0, 1]; n = g['size'].mean().mean()
        print(f'{y}: per-swing residual SD {np.sqrt(sig2):.3f} runs; LEVEL split-half r = {np.corrcoef(g["mean"][0], g["mean"][1])[0,1]:.3f} (n={len(g)}, ~{n:.0f} swings/half); true SD {np.sqrt(max(cov,0))*100:.2f} runs/100 swings; k = {sig2/cov:.0f} swings')
        s = s.join(s.groupby('batter').res.mean().rename('lvl'), on='batter'); s['dev'] = s.res - s.lvl
        h = s.groupby(['batter', 'reg', 'half']).dev.agg(['mean', 'size']).unstack('half').dropna()
        for mn in (20, 40, 80):
            hh = h[(h['size'][0] >= mn) & (h['size'][1] >= mn)]
            w = np.minimum(hh['size'][0], hh['size'][1])
            a, b = hh['mean'][0], hh['mean'][1]; am, bm = np.average(a, weights=w), np.average(b, weights=w)
            covw = np.average((a - am) * (b - bm), weights=w)
            print(f'   REGION deviation, cells with {mn}+ swings per half: n={len(hh)}, split-half r={np.corrcoef(a, b)[0,1]:.3f}, true SD {np.sqrt(max(covw,0))*100:.2f} runs/100, k={s.dev.var()/covw if covw>0 else float("inf"):.0f} swings')
    # year to year (2025 -> 2026) for region deviation
    out = []
    for y in (2025, 2026):
        q = pd.read_pickle(f'/home/claude/hplus/q{y}.pkl'); s = q[q.sw].copy(); s = s.join(s.groupby('batter').res.mean().rename('lvl'), on='batter'); s['dev'] = s.res - s.lvl
        out.append(s.groupby(['batter', 'reg']).dev.agg(['mean', 'size']).add_suffix(str(y)))
        out.append(s.groupby('batter').res.agg(['mean', 'size']).add_prefix('L').add_suffix(str(y)))
    R = out[0].join(out[2], how='inner'); L = out[1].join(out[3], how='inner')
    for mn in (40, 80, 150):
        rr = R[(R.size2025 >= mn) & (R.size2026 >= mn)]; print(f'2025->2026 REGION deviation, {mn}+ swings each year: n={len(rr)}, r={np.corrcoef(rr.mean2025, rr.mean2026)[0,1]:.3f}')
    ll = L[(L.Lsize2025 >= 300) & (L.Lsize2026 >= 300)]; print(f'2025->2026 LEVEL, 300+ swings each year: n={len(ll)}, r={np.corrcoef(ll.Lmean2025, ll.Lmean2026)[0,1]:.3f}')
