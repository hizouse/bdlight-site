import pandas as pd,numpy as np
R=pd.read_pickle('rank.pkl'); F=pd.read_pickle('fld.pkl')
bl=pd.read_csv('BL_Players_2026.tsv',sep='\t').dropna(subset=['MLBAM']); bl['MLBAM']=bl.MLBAM.astype(int); B=bl.drop_duplicates('MLBAM').set_index('MLBAM')
F['P']=F.Pos.replace({'LF':'OF','CF':'OF','RF':'OF'})
F['FRP']=F.FRP.fillna(0); F['DRS']=F.DRS.fillna(0)
w=F[F.y.isin([2025,2026])]
g=w.groupby(['mlbam','P']).agg(Inn=('Inn','sum'),DRS=('DRS','sum'),FRP=('FRP','sum'),E=('E','sum'),PO=('PO','sum'),A=('A','sum')).reset_index()
cf=w[w.Pos=='CF'].groupby('mlbam').Inn.sum()
g['cfsh']=[cf.get(m,0)/i if p=='OF' and i>0 else 0 for m,p,i in zip(g.mlbam,g.P,g.Inn)]
R=R[R.Pos.isin(['1B','2B','3B','SS','OF'])].merge(g,left_on=['mlbam','Pos'],right_on=['mlbam','P'],how='left')
R['r26']=[B.loc[m,p] if m in B.index else np.nan for m,p in zip(R.mlbam,R.Pos)]
R['y']=R['Proj Rng']
R.to_pickle('R2.pkl')
import statsmodels.formula.api as smf
X=R[(R.Inn>=200)&R.r26.notna()&((R.y-R.r26).abs()<0.065)].copy()
X['runs']=9*(X.DRS+X.FRP)/2/(X.Inn+500); X['err']=9*X.E/(X.Inn+500)
for p in ['1B','2B','3B','SS','OF']:
    d=X[X.Pos==p]
    f='y ~ runs + err' + (' + cfsh' if p=='OF' else '')
    m=smf.ols(f,d).fit(); print(p,len(d),m.params.round(3).to_dict(),'R2 %.3f resid sd %.4f'%(m.rsquared,np.sqrt(m.scale)))
