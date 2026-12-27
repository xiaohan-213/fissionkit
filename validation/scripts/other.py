from run import *
from scipy.ndimage import gaussian_filter,median_filter
from skimage import data
from skimage.restoration import denoise_tv_chambolle
from skimage.transform import resize
from functools import lru_cache
@lru_cache(None)
def img(name):
 return resize(getattr(data,name)(),(128,128),anti_aliasing=True)
def den(args):
 i,b,(name,dose)=args
 seed=900000+1000*i+b
 m=img(name)*dose
 x=np.random.default_rng(seed).poisson(m)
 D={str(s):lambda a,s=s:gaussian_filter(a,s) for s in [.5,1,1.5,2,3,4,6,8]}
 D.update(median=lambda a:median_filter(a,3),tv=lambda a:denoise_tv_chambolle(a,weight=.3*np.sqrt(dose),max_num_iter=15))
 full=np.array([np.mean((f(x.astype(float))-m)**2) for f in D.values()])
 rows=[]
 for eps in [.5,.7,.8,.9]:
  reduced=[]
  def track(f):
   def wrap(a):
    y=f(a);reduced.append(np.mean((y-m)**2));return y
   return wrap
  scores=fk.evaluate_denoisers(x,{k:track(f) for k,f in D.items()},epsilon=eps,n_repeats=10,random_state=seed+10000000)
  red=np.reshape(reduced,(10,-1)).mean(0)
  for j,(k,score) in enumerate(scores.items()):rows.append([i,b,name,dose,eps,k,score,full[j],red[j]])
 return rows
def rank(args):
 i,b,a=args
 seed=700000+b
 rng=np.random.default_rng(seed)
 M=(rng.gamma(2,1,(200,4))*[1,1,1,a])@rng.gamma(2,1,(4,100))
 M*=5/M.mean()
 x=rng.poisson(M); seed+=2000000
 res=fk.select_rank(x,max_rank=8,random_state=seed)
 A,B=np.moveaxis(fk.thin(x,'poisson',epsilon=[.5,.5],random_state=seed),-1,0)
 u,s,v=np.linalg.svd(A.astype(float),full_matrices=False)
 pred=np.cumsum((u[:,:8]*s[:8]).T[:,:,None]*v[:8,None,:],axis=0)
 mse=lambda y:(y*y).mean((1,2))
 assert np.allclose(mse(pred-B),res['errors'])
 loss=mse(2*pred-M)
 j=res['best_rank']-1
 return [[i,b,a,np.linalg.svd(M,compute_uv=False)[3],j+1,loss.argmin()+1,mse(pred-A).argmin()+1,loss[j],loss.min(),loss[3],loss[7]]]
def dep(args):
 i,b,err=args
 rng=np.random.default_rng(3000000+1000*i+b)
 x=[rng.normal(size=500),rng.standard_t(3,500)/np.sqrt(3),rng.standard_t(5,500)*np.sqrt(.6),rng.laplace(size=500)/np.sqrt(2)][i]
 f,g=fk.gaussian_fission(x,sigma2=1,tau=1,random_state=rng)
 # permutation test with random Fourier features for Gaussian kernels
 def feat(y):
  u=y[:,None]*rng.normal(size=12)/np.median(np.abs(y-y[:,None]))
  h=np.c_[np.cos(u),np.sin(u)];return h-h.mean(0)
 F,G=feat(f),feat(g)
 def stat(Y):return np.sum((F.T@Y)**2)
 s=stat(G);d=abs(np.corrcoef(f,g)[0,1]);p=q=1
 for _ in range(199):
  j=rng.permutation(500);p+=int(stat(G[j])>=s);q+=int(abs(np.corrcoef(f,g[j])[0,1])>=d)
 return [[i,b,err,d,q/200,p/200]]
if __name__=='__main__':
 if sys.argv[1]=='rank':run(rank,[.05,.1,.25,.5,1],200,'id rep strength singular4 selected oracle insample mse best true4 max8')
 if sys.argv[1]=='den':run(den,list(product(['cell','camera','coins'],[5,12,50])),50,'id rep image dose eps candidate score full reduced')
 if sys.argv[1]=='dep':run(dep,['N','t3','t5','Lap'],200,'id rep error abs_r p_linear p_kernel')
