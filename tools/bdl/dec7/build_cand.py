import pandas as pd,numpy as np
from pos import positions
from rng import rng, erradj, AVG
U=pd.read_pickle('U.pkl')
rows=[]
for m,u in U.iterrows():
    ps=positions(m); vs={p:round(rng(m,p)-AVG[p],2) for p in ps if p in AVG}
    ops=u.bOPS>0.7005; rq=any(v>=0.02 for v in vs.values())
    if ops or rq: rows.append(dict(mlbam=m,name=u.PlayerName,team=u.Team,pos='/'.join(ps),vs=vs,OBP=u.bOBP,SLG=u.bSLG,OPS=round(u.bOPS,3),why=('OPS' if ops else '')+('+RNG' if rq else ''),PA26=None,WAR=round(u.WAR,2)))
C=pd.DataFrame(rows); pd.set_option('display.width',250); pd.set_option('display.max_rows',500)
print(len(C), C.why.value_counts().to_dict()); print(C.sort_values('OPS',ascending=False).to_string())
C.to_pickle('cand.pkl')
