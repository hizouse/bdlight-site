import pandas as pd,numpy as np,json,statsmodels.formula.api as smf
bl=pd.read_csv('BL_Players_2026.tsv',sep='\t').dropna(subset=['MLBAM']); bl['MLBAM']=bl.MLBAM.astype(int); B=bl.drop_duplicates('MLBAM').set_index('MLBAM')
s6=pd.DataFrame(json.load(open('/tmp/s600.json'))).dropna(subset=['xMLBAMID']); s6['mlbam']=s6.xMLBAMID.astype(int); S=s6.drop_duplicates('mlbam').set_index('mlbam')
F=pd.read_pickle('fld.pkl'); cc=F[(F.Pos=='C')&F.y.isin([2025,2026])].groupby('mlbam').agg(cInn=('Inn','sum'),cSB=('SB','sum'),cCS=('CS','sum'),crSB=('rSB','sum'),cE=('E','sum'))
def feats(K):
    K=K.copy(); K['lg']=K.mlbam.map(S.League)
    K['osb']=[B.loc[m,'osbAL' if l=='AL' else 'osbNL'] if m in B.index else np.nan for m,l in zip(K.mlbam,K.lg)]
    K['ocs']=[B.loc[m,'ocsAL' if l=='AL' else 'ocsNL'] if m in B.index else np.nan for m,l in zip(K.mlbam,K.lg)]
    K=K.join(cc,on='mlbam'); return K
if __name__=='__main__':
    R=pd.read_pickle('rank.pkl'); K=feats(R[R.Pos=='C'])
    K['sbr']=9*K.cSB/K.cInn; K['csr']=K.cCS/(K.cSB+K.cCS)
    print(K[['C SB','osb','C CS','ocs','cInn','sbr','csr']].corr().round(2))
    X=K[K.cInn>=300]
    for y in ['C SB','C CS']:
        m=smf.ols(f'Q("{y}") ~ osb + ocs + sbr + csr + C(lg)',X).fit(); print(y,m.params.round(3).to_dict(),round(m.rsquared,3),round(np.sqrt(m.scale),3))
    pd.set_option('display.width',200)
    print(K[K.name.isin(['Gabriel Moreno','Will Smith','Alejandro Kirk','Ryan Jeffers'])][['name','lg','C SB','C CS','osb','ocs','cInn','cSB','cCS']])
    print(K[K.cInn.isna()|(K.cInn<300)][['name','lg','C SB','C CS','osb','ocs','cInn']].to_string())
