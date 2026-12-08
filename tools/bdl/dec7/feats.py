import json,pandas as pd,numpy as np
RAW='/home/claude/pit/raw'
F=[]
for y in (2023,2024,2025,2026):
    try: d=json.load(open(f'{RAW}/fg_fld_{y}.json'))
    except: continue
    d=pd.DataFrame(d['data'] if isinstance(d,dict) else d); d=d[d.xMLBAMID.notna()]; d['y']=y; F.append(d)
F=pd.concat(F); F['mlbam']=F.xMLBAMID.astype(int)
F=F[F.Pos.isin(['1B','2B','3B','SS','LF','CF','RF','C'])]
F['Inn']=F.Inn.astype(float).apply(lambda x:int(x)+(x-int(x))*10/3)
F.to_pickle('fld.pkl'); print(F.groupby('y').size())
