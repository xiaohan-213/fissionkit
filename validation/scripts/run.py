import sys, warnings, multiprocessing as mp, csv
import numpy as np
import fissionkit as fk
from sklearn.linear_model import LassoCV
from scipy import stats
from itertools import product
warnings.filterwarnings('ignore',message='the fission copies.*')
def reg(args):
 i,b,cond=args
 n,r,a,err,t,v=cond
 seed=100000+i*10000+b
 rng=np.random.default_rng(seed)
 X=rng.multivariate_normal(np.zeros(10),r**np.abs(np.subtract.outer(np.arange(10),np.arange(10))),(n,))
 X-=X.mean(0)
 beta=np.r_[np.full(3,a),np.zeros(7)]
 mu=X@beta
 e={'N':rng.normal(size=n),'t3':rng.standard_t(3,n)/np.sqrt(3),'t5':rng.standard_t(5,n)*np.sqrt(.6),'Lap':rng.laplace(size=n)/np.sqrt(2)}[err]
 y=mu+e-e.mean()
 rows=[]
 for mode in (['naive','known','est','half','double','low','high'] if i==0 else ['known','est'] if t!=1 else ['naive','known','est']):
  z=np.nan
  if mode=='naive':
   s=np.flatnonzero(LassoCV(cv=5).fit(X,y).coef_)
   A=X[:,s]; inv=np.linalg.pinv(A.T@A); h=inv@A.T@y
   d=1.6448536269514722*np.sqrt(inv.diagonal()); lo,hi=h-d,h+d
  else:
   res=fk.fission_lasso_inference(X,y,sigma2=dict(known=1,est=None,half=.5,double=2,low=.8,high=1.2)[mode],tau=t,random_state=seed+10000000)
   s=res['support'];lo,hi=res['ci'].T;z=res['diagnostic']
  p=np.linalg.lstsq(X[:,s],mu,rcond=None)[0]
  rows.append([i,b,n,r,a,err,t,mode,len(s),sum((lo<=p)&(p<=hi)),sum((lo<=beta[s])&(beta[s]<=hi)),sum(hi-lo),z])
 return rows
def nb(args):
 i,b,(n,k,eps)=args
 seed=500000+i*10000+b
 X=np.random.default_rng(seed).negative_binomial(k,k/(k+5),(n,150))
 rows=[]
 for m,size in [('naive',0),('known',k),('est',None),('half',k/2),('double',2*k)]:
  kw=dict(family='negative_binomial',random_state=seed+10000000)
  p=(fk.naive_de(X,**kw) if m=='naive' else fk.count_split_de(X,epsilon=eps,size=size,**kw))['pvalues']
  rows.append([i,b,n,k,eps,m,np.mean(p<.05),np.mean(~np.isfinite(p)),np.mean(X.var(0,ddof=1)<=X.mean(0))])
 return rows
def run(fn,conds,B,header):
 with open(fn.__name__+'.csv','w') as f,mp.Pool(int(sys.argv[2])) as pool:
  w=csv.writer(f);w.writerow(header.split())
  for j,rows in enumerate(pool.imap(fn,((i,b,c) for b in range(B) for i,c in enumerate(conds)),chunksize=5)):
   w.writerows(rows)
   if j%100==0:f.flush()
if __name__=='__main__':
 if sys.argv[1]=='reg':
  base=[100,.5,.2,'N',1,1]; conds=[base]
  for j,vs in enumerate([[50,200,500],[0,.8],[0,1],['t3','t5','Lap'],[.5,2]]):
   for val in vs:
    c=base.copy();c[j]=val;conds.append(c)
  conds.extend([[200,.5,.2,e,1,1] for e in ['t3','t5','Lap']])
  run(reg,conds,1000,'id rep n rho signal error tau mode size proj original length diag')
 if sys.argv[1]=='nb':run(nb,list(product([100,500,1000],[2,10,50],[.5]))+[(500,10,.3),(500,10,.8)],500,'id rep n theta eps mode rate invalid fallback')
