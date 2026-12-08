import pandas as pd,numpy as np,json
from rngmodel import proj, AVG
R=pd.read_pickle('rank.pkl')
s6=pd.DataFrame(json.load(open('/tmp/s600.json'))).dropna(subset=['xMLBAMID']); s6['mlbam']=s6.xMLBAMID.astype(int); s6=s6.drop_duplicates('mlbam').set_index('mlbam')
V=pd.read_csv('/home/claude/bdlight-site/tools/bdl/bdl_site_values.csv').drop_duplicates('mlbam').set_index('mlbam')
U=s6[(s6.positionDB!='P')].join(V[['OBP','SLG']],rsuffix='_b',how='inner')
U['bOBP']=((U.OBP+U.OBP_b)/2).round(3); U['bSLG']=((U.SLG+U.SLG_b)/2).round(3); U['bOPS']=U.bOBP+U.bSLG
chk=R.drop_duplicates('mlbam').set_index('mlbam').join(U[['bOBP','bSLG']],how='inner')
print('existing check', len(chk), ((chk.OBP-chk.bOBP).abs()>0.0015).sum(), ((chk.SLG-chk.bSLG).abs()>0.0015).sum())
print(chk[((chk.OBP-chk.bOBP).abs()>0.0015)|((chk.SLG-chk.bSLG).abs()>0.0015)][['name','OBP','bOBP','SLG','bSLG']].head(20))
have=set(R.mlbam)
U=U[~U.index.isin(have)]
print('universe new', len(U), 'OPS>.700', (U.bOPS>0.7005).sum())
U.to_pickle('U.pkl')
