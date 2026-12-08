import sys,json,re,unicodedata,pandas as pd,numpy as np
sys.path.insert(0,'/home/claude/bdlight-site/tools/bdl')
from boardlib import cd
norm=lambda s: re.sub(r'[^a-z]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
RC,RD,rix=cd(open('/home/claude/bdlight-site/scoresheet.html').read())
s6=pd.DataFrame(json.load(open('/tmp/s600.json'))).dropna(subset=['xMLBAMID']); s6['mlbam']=s6.xMLBAMID.astype(int); s6=s6.drop_duplicates('mlbam')
s6['k']=s6.PlayerName.map(norm)
bl=pd.read_csv('BL_Players_2026.tsv',sep='\t'); bl['k']=(bl.firstName.fillna('')+bl.lastName.fillna('')).map(norm)
vals=pd.read_csv('/home/claude/bdlight-site/tools/bdl/bdl_site_values.csv')
rows=[]
for r in RD:
    nm=r[rix['Player']].split(' ',1)[1]; k=norm(nm)
    c=s6[s6.k==k]
    if len(c)>1: c=c[c.Team.fillna('')==(r[rix['Team']] or '')] if (c.Team.fillna('')==(r[rix['Team']] or '')).any() else c
    if len(c)>1:
        v=vals[vals.mlbam.isin(c.mlbam)]
        if len(v)==1: c=c[c.mlbam==v.mlbam.iloc[0]]
    m=int(c.mlbam.iloc[0]) if len(c)==1 else None
    rows.append(dict(name=nm,mlbam=m,**{n:r[i] for n,i in rix.items() if n not in('Player',)}))
R=pd.DataFrame(rows); print(R.mlbam.isna().sum(),'unmatched', R[R.mlbam.isna()].name.tolist())
R.to_pickle('rank.pkl')
