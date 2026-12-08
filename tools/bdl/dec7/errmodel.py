import pandas as pd,numpy as np,itertools
F=pd.read_pickle('fld.pkl'); F['P']=F.Pos.replace({'LF':'OF','CF':'OF','RF':'OF'})
F['Ch']=F.PO.fillna(0)+F.A.fillna(0)+F.E.fillna(0)
L=F[F.y.isin([2024,2025,2026])]
lg=L.groupby('P').agg(E=('E','sum'),Ch=('Ch','sum'),Inn=('Inn','sum')); lg['rate']=lg.E/lg.Ch; lg['chpg']=9*lg.Ch/lg.Inn
G=L.groupby(['mlbam','P','y']).agg(E=('E','sum'),Ch=('Ch','sum')).reset_index()
def err_adj(m,p,W,K):
    g=G[(G.mlbam==m)&(G.P==p)]
    we=sum(W[y]*e for y,e in zip(g.y,g.E)); wc=sum(W[y]*c for y,c in zip(g.y,g.Ch))
    r=(we+K*lg.rate[p])/(wc+K)
    return -0.7*(r-lg.rate[p])*lg.chpg[p]
if __name__=='__main__':
    R=pd.read_pickle('rank.pkl'); R=R[R.Pos.isin(['1B','2B','3B','SS','OF'])]
    print(lg)
    best=None
    for w,K in itertools.product([(3,4,5),(1,2,3),(2,3,5),(1,1,1),(0,1,2)],[100,200,300,400,600,800,1200]):
        W=dict(zip((2024,2025,2026),w))
        p=np.array([err_adj(m,q,W,K) for m,q in zip(R.mlbam,R.Pos)]); e=p-R['Err adj'].values
        s=np.sqrt(np.mean(e**2))
        if best is None or s<best[0]: best=(s,w,K)
        print(w,K,round(s,4),round(np.corrcoef(p,R['Err adj'])[0,1],3))
    print(best)
