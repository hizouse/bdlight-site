import pandas as pd,numpy as np,json
F=pd.read_pickle('fld.pkl'); F['P']=F.Pos.replace({'LF':'OF','CF':'OF','RF':'OF'})
G26=F[F.y==2026].groupby(['mlbam','P']).G.sum()
bl=pd.read_csv('BL_Players_2026.tsv',sep='\t').dropna(subset=['MLBAM']); bl['MLBAM']=bl.MLBAM.astype(int); B=bl.drop_duplicates('MLBAM').set_index('MLBAM')
s6=pd.DataFrame(json.load(open('/tmp/s600.json'))).dropna(subset=['xMLBAMID']); s6['mlbam']=s6.xMLBAMID.astype(int); S6=s6.drop_duplicates('mlbam').set_index('mlbam')
ORDER=['C','1B','2B','3B','SS','OF']
def positions(m):
    if m in G26.index.get_level_values(0):
        g=G26.loc[m]; p20=[p for p in ORDER if g.get(p,0)>=20]
        if p20: return p20
        if g.max()>=10: return [g.idxmax()]
        if m in B.index and B.loc[m,'pos'] in ORDER: return [B.loc[m,'pos']]
        return [g.idxmax()]
    if m in B.index and B.loc[m,'pos'] in ORDER: return [B.loc[m,'pos']]
    for sp in (str(S6.loc[m,'minpos']).split('/') if m in S6.index else []):
        sp={'LF':'OF','CF':'OF','RF':'OF'}.get(sp,sp)
        if sp in ORDER: return [sp]
    return ['DH']
if __name__=='__main__':
    R=pd.read_pickle('rank.pkl'); ex=R.groupby('mlbam').Pos.apply(lambda s:sorted(s))
    bad=[(m,ex[m],sorted(positions(m))) for m in ex.index if sorted(positions(m))!=ex[m]]
    print(len(ex),len(bad)); 
    for b in bad[:30]: print(b, R[R.mlbam==b[0]].name.iloc[0])
