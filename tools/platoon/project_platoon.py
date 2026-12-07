"""Replicate and project Scoresheet L/R platoon adjustments from Savant PA data.

Method (matches the published BL_Players_YYYY.tsv ratings; file Y uses seasons Y-2 and Y-1):
  - Pool the hitter's PA by pitcher hand over the two seasons.
  - Add 1,500 pseudo-PA of league-average hitting for his batting side (L/R/B), split between
    vs-RHP and vs-LHP by the side's actual PA mix, each at that side's league rate vs that hand.
  - Rating = (blended stat vs hand) - (blended stat overall), in thousandths, for BA, OBP, SLG.
  - OBP = (H+BB)/(AB+BB) (no HBP, no SF); BB includes IBB; AB = PA-BB-HBP-SF-SH-CI.
Inputs: savant/pa_all.csv (PA-ending pitches), out/ss_platoon_adjustments.csv (published), raw/BL_Players_2026.tsv.
Usage: python3 project_platoon.py backtest | project
"""
import sys, pandas as pd, numpy as np
K=1500; C=['PA','AB','H','TB','OBN','OBD']; ST=['BA','OB','SL']
def load_counts():
    D=pd.read_csv('savant/pa_all.csv'); ev=D.events
    D['PA']=1
    D['BB']=ev.isin(['walk','intent_walk']).astype(int); D['HBP']=(ev=='hit_by_pitch').astype(int)
    D['SF']=ev.isin(['sac_fly','sac_fly_double_play']).astype(int); D['SH']=ev.isin(['sac_bunt','sac_bunt_double_play']).astype(int)
    D['CI']=(ev=='catcher_interf').astype(int)
    D['S']=(ev=='single').astype(int); D['D']=(ev=='double').astype(int); D['T']=(ev=='triple').astype(int); D['HR']=(ev=='home_run').astype(int)
    D['H']=D.S+D.D+D['T']+D.HR; D['AB']=D.PA-D.BB-D.HBP-D.SF-D.SH-D.CI
    D['TB']=D.S+2*D.D+3*D['T']+4*D.HR; D['OBN']=D.H+D.BB; D['OBD']=D.AB+D.BB
    G=D.groupby(['batter','game_year','p_throws'])[C].sum().reset_index()
    names=D.groupby('batter').player_name.last()
    st=D.groupby('batter').stand.apply(lambda s:(s=='L').mean())
    return G,names,st
def sd(d,s):
    return d['H']/d['AB'] if s=='BA' else d['OBN']/d['OBD'] if s=='OB' else d['TB']/d['AB']
def rate(G,ids,seasons):
    g=G[G.game_year.isin(seasons)&G.batter.isin(ids)]
    P=g.pivot_table(index='batter',columns='p_throws',values=C,aggfunc='sum').fillna(0)
    P.columns=[f'{a}_{b}' for a,b in P.columns]
    return P
def compute(P,side,lg_ids):
    """P: counts per batter; side: Series batter->L/R/B; lg_ids: batters defining league averages."""
    Lg={}
    for h in 'LRB':
        m=P.index.isin(lg_ids)&(side.reindex(P.index)==h).values
        Lg[h]={hd:{c:P.loc[m,f'{c}_{hd}'].sum() for c in C} for hd in 'LR'}
    rows={}
    for b,r in P.iterrows():
        h=side[b]; l=Lg[h]; wR=l['R']['PA']/(l['R']['PA']+l['L']['PA']); w={'R':wR,'L':1-wR}
        bl={hd:{c:r[f'{c}_{hd}']+l[hd][c]/l[hd]['PA']*K*w[hd] for c in C} for hd in 'LR'}
        al={c:bl['L'][c]+bl['R'][c] for c in C}
        rows[b]={s+'v'+hd:1000*(sd(bl[hd],s)-sd(al,s)) for s in ST for hd in 'RL'}
    return pd.DataFrame(rows).T
TG=['BAvR','OBvR','SLvR','BAvL','OBvL','SLvL']
if __name__=='__main__':
    mode=sys.argv[1]; G,names,stl=load_counts()
    A=pd.read_csv('out/ss_platoon_adjustments.csv')
    if mode=='backtest':
        for fy in [2026,2025]:
            f=A[A.file_year==fy].dropna(subset=['MLBAM']).drop_duplicates('MLBAM',keep=False); f=f.assign(b=f.MLBAM.astype(int)).set_index('b')
            P=rate(G,f.index,[fy-2,fy-1]); P=P.join(f[['h']],how='inner'); side=P.h
            pr=compute(P.drop(columns='h'),side,P.index)[TG]; pub=f.loc[P.index,TG]
            e=pr.round()-pub
            print(fy,'n',len(P),'RMSE',np.round(np.sqrt(((pr-pub)**2).mean()).values,2),'MAE(rounded)',np.round(e.abs().mean().values,2),
                  'share exact',np.round((e==0).mean().values,2),'within1',np.round((e.abs()<=1).mean().values,2))
    else:
        raw=pd.read_csv('raw/BL_Players_2026.tsv',sep='\t')
        f=raw[raw[TG].notna().all(axis=1)&raw.MLBAM.notna()].drop_duplicates('MLBAM',keep=False); f=f.assign(b=f.MLBAM.astype(int)).set_index('b')
        P=rate(G,G.batter.unique(),[2025,2026])
        side=pd.Series('R',index=P.index); 
        side[stl.reindex(P.index)>0.9]='L'; side[(stl.reindex(P.index)>=0.1)&(stl.reindex(P.index)<=0.9)]='B'
        known=f.h.reindex(P.index); side[known.notna()]=known[known.notna()]
        lg=P.index.intersection(f.index)
        pr=compute(P,side,lg)[TG]
        out=pr.round().astype(int); out.insert(0,'bats',side); out.insert(0,'PA_2025_26',(P.PA_L+P.PA_R).astype(int))
        out.insert(0,'name',names.reindex(out.index)); out.index.name='MLBAM'
        out['in_2026_file']=out.index.isin(f.index)
        out=out.sort_values('PA_2025_26',ascending=False)
        out.to_csv('out/ss_platoon_projection_2027.csv'); print(len(out),out.in_2026_file.sum()); print(out.head(10))
        # rating of a hitter with no MLB data = his batting side's league-average adjustment (what Scoresheet's formula gives at 0 PA)
        Z=pd.DataFrame(0.0,index=['L','R','B'],columns=P.columns)   # zero-PA rows: only the 1,500 pseudo-PA of league average
        L={}
        for h in 'LRB':
            Pq=pd.concat([P.loc[lg],Z.loc[[h]]]); sq=pd.concat([side.loc[lg],pd.Series([h],index=[h])])
            L[h]=compute(Pq,sq,lg).loc[h][TG].round().astype(int)
        pd.DataFrame(L).T.rename_axis('bats').to_csv('out/ss_platoon_league_avg_2027.csv'); print(pd.DataFrame(L).T)
        print(out[out.in_2026_file].groupby('bats')[TG].mean().round(1))
