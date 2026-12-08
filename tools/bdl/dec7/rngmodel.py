import pandas as pd,numpy as np,statsmodels.formula.api as smf
AVG={'1B':1.85,'2B':4.25,'3B':2.65,'SS':4.75,'OF':2.10}
def coefs():
    R=pd.read_pickle('R2.pkl'); X=R[(R.Inn>=200)&R.r26.notna()&((R.y-R.r26).abs()<0.065)].copy()
    X['runs']=9*(X.DRS+X.FRP)/2/(X.Inn+500); X['err']=9*X.E/(X.Inn+500); out={}
    for p in AVG:
        d=X[X.Pos==p]; out[p]=smf.ols('y ~ runs + err'+(' + cfsh' if p=='OF' else ''),d).fit().params.to_dict()
    return out
CO=coefs()
def proj(p,Inn,DRS,FRP,E,cfsh,r26):
    if not Inn or np.isnan(Inn): raw=AVG[p]
    else:
        c=CO[p]; raw=c['Intercept']+c['runs']*9*(DRS+FRP)/2/(Inn+500)+c['err']*9*E/(Inn+500)+(c.get('cfsh',0)*cfsh)
        if p=='OF': raw=min(max(raw,2.0),2.4)
    if r26 is not None and not np.isnan(r26): raw=min(max(raw,r26-0.07),r26+0.07)
    return round(raw,2)
if __name__=='__main__':
    R=pd.read_pickle('R2.pkl')
    R['p']=[proj(p,i,d,f,e,c,r) for p,i,d,f,e,c,r in zip(R.Pos,R.Inn,R.DRS,R.FRP,R.E,R.cfsh.fillna(0),R.r26)]
    R['e']=R.p-R.y; R['grp']=np.where(R.Inn.isna(),'noinn',np.where(R.Inn<200,'lt200','ge200'))
    print(R.groupby('grp').e.agg(['count','mean','std',lambda s:(s.abs()>0.015).mean()]))
    vs=R.y-R.Pos.map(AVG); vp=R.p-R.Pos.map(AVG)
    print(pd.crosstab(vs>=0.02,vp>=0.02))
    print(R[(vs>=0.02)!=(vp>=0.02)][['name','Pos','Inn','r26','y','p']])
