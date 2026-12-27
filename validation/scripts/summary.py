import numpy as np,pandas as pd
from pathlib import Path
def stats(x):
 x=np.asarray(x);m=x.mean();se=x.std(ddof=1)/len(x)**.5
 return dict(mean=m,mcse=se,lo=m-1.96*se,hi=m+1.96*se)
def summarize(name,keys,fn):
 if not Path(name+'.csv').exists() or not Path(name+'.csv').stat().st_size:return
 d=pd.read_csv(name+'.csv',on_bad_lines='skip')
 out=[]
 for k,g in d.groupby(keys.split(),sort=False):
  if not isinstance(k,tuple):k=(k,)
  out.append(dict(zip(keys.split(),k))|dict(B=len(g))|fn(g))
 pd.DataFrame(out).to_csv(name+'_results.csv',index=False,float_format='%.7f')
def reg(g):
 m=g['size'];p=g.proj.sum()/m.sum()
 se=(g.proj-p*m).std()/np.sqrt(len(g))/m.mean()
 return dict(intervals=m.sum(),proj=p,mcse=se,lo=p-1.96*se,hi=p+1.96*se,original=g.original.sum()/m.sum(),length=g.length.sum()/m.sum(),avg_size=m.mean(),empty=(m==0).mean(),run_avg=(g.proj/m).mean(),diagnostic_gt4=(g.diag[m>0].abs()>4).mean() if g.diag.notna().any() else np.nan)
summarize('reg','id n rho signal error tau mode',reg)
summarize('nb','id n theta eps mode',lambda g:stats(g.rate)|dict(invalid=g.invalid.mean(),fallback=g.fallback.mean()))
summarize('rank','strength',lambda g:stats(g.selected)|dict(s4=g.singular4.mean(),oracle=g.oracle.mean(),rank4=(g.selected==4).mean(),match=(g.selected==g.oracle).mean(),insample=g.insample.mean(),mse=g.mse.mean(),oracle_mse=g.best.mean(),true_mse=g.true4.mean(),max_mse=g.max8.mean()))
summarize('dep','error',lambda g:dict(pearson=(g.p_linear<=.05).mean(),kernel=(g.p_kernel<=.05).mean()))
if Path('den.csv').exists() and Path('den.csv').stat().st_size:
 d=pd.read_csv('den.csv')
 data=[]
 for k,g in d.groupby(['image','dose','eps','rep']):
  if len(g)!=10:continue
  for fam,w in [('all',g),('gaussian',g[~g.candidate.isin(['median','tv'])])]:
   j=w.score.idxmin()
   data.append([*k,fam,int(j==w.full.idxmin()),int(j==w.reduced.idxmin()),w.score.rank().corr(w.full.rank()),100*(w.full[j]/w.full.min()-1)])
 a=pd.DataFrame(data,columns='image dose eps rep family match reduced spearman excess'.split())
 a.to_csv('den_choice.csv',index=False)
 a.groupby(['family','image','dose','eps'])[['match','reduced','spearman','excess']].mean().to_csv('den_results.csv')
 a.groupby(['family','eps'])[['match','reduced','spearman','excess']].mean().to_csv('den_pool.csv')
if Path('original.csv').exists():
 pd.read_csv('original.csv').groupby('eps').agg(B=('rep','size'),match=('match','mean'),excess=('excess','mean')).to_csv('original_results.csv')
