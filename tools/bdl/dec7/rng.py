import pandas as pd,numpy as np
from rngmodel import CO, AVG
from errmodel import G as EG, lg as ELG
F=pd.read_pickle('fld.pkl'); F['P']=F.Pos.replace({'LF':'OF','CF':'OF','RF':'OF'}); F['FRP']=F.FRP.fillna(0); F['DRS']=F.DRS.fillna(0)
w=F[F.y.isin([2025,2026])]
g=w.groupby(['mlbam','P']).agg(Inn=('Inn','sum'),DRS=('DRS','sum'),FRP=('FRP','sum'),E=('E','sum'))
cf=w[w.Pos=='CF'].groupby('mlbam').Inn.sum()
bl=pd.read_csv('/home/claude/rk/BL_Players_2026.tsv',sep='\t').dropna(subset=['MLBAM']); bl['MLBAM']=bl.MLBAM.astype(int); B=bl.drop_duplicates('MLBAM').set_index('MLBAM')
V2=dict(dr=0.245222,runs=0.848676,err=0.346796)
KE={'1B':4000,'2B':2000,'3B':1300,'SS':800,'OF':1600}; WE={2024:1,2025:2,2026:3}
def r26(m,p):
    v=B.loc[m,p] if m in B.index else np.nan
    return None if pd.isna(v) else float(v)
def rng(m,p):
    rr=r26(m,p)
    if (m,p) not in g.index or g.loc[(m,p),'Inn']<=0: raw=AVG[p]
    else:
        x=g.loc[(m,p)]; Inn=x.Inn; runs=9*(x.DRS+x.FRP)/2/(Inn+500); err=9*x.E/(Inn+500)
        if Inn<200 and p!='OF':
            raw=AVG[p]+V2['dr']*((rr if rr is not None else AVG[p])-AVG[p])+V2['runs']*runs+V2['err']*err
        else:
            c=CO[p]; raw=c['Intercept']+c['runs']*runs+c['err']*err+(c.get('cfsh',0)*cf.get(m,0)/Inn if p=='OF' else 0)
    if rr is not None: raw=min(max(raw,rr-0.07),rr+0.07)
    return round(raw,2)
def erradj(m,p):
    s=EG[(EG.mlbam==m)&(EG.P==p)]
    we=sum(WE.get(y,0)*e for y,e in zip(s.y,s.E)); wc=sum(WE.get(y,0)*c for y,c in zip(s.y,s.Ch))
    r=(we+KE[p]*ELG.rate[p])/(wc+KE[p])
    return round(-0.7*(r-ELG.rate[p])*ELG.chpg[p],3)
if __name__=='__main__':
    R=pd.read_pickle('rank.pkl'); R=R[R.Pos.isin(AVG)]
    p=np.array([rng(m,q) for m,q in zip(R.mlbam,R.Pos)]); e=np.array([erradj(m,q) for m,q in zip(R.mlbam,R.Pos)])
    print('range err sd %.4f, |err|>.015: %d of %d'%(np.std(p-R['Proj Rng']),(abs(p-R['Proj Rng'])>0.015).sum(),len(R)))
    print('erradj rmse %.4f'%np.sqrt(np.mean((e-R['Err adj'])**2)))
    D=(R['Proj Rng']-R.Pos.map(AVG)+R['Err adj'])*0.54-R['Def adj']; print('def adj formula resid', D.abs().max())
