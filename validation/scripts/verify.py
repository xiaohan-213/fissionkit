import numpy as np
import fissionkit as fk
from scipy.ndimage import gaussian_filter
from skimage import data
r=np.random.default_rng(3)
M=r.gamma(2,1,(300,4))@r.gamma(2,1,(4,80))/4+.5
print('Original uncentred intensity rank',np.linalg.matrix_rank(M),'singular values',np.linalg.svd(M,compute_uv=False)[:6])
x=r.poisson(M)
print('seed 3 prediction',fk.select_rank(x,max_rank=15,random_state=r)['best_rank'])
r=np.random.default_rng(20260822)
x=r.negative_binomial(10,10/15,size=(500,150))
for fn,kw in [(fk.naive_de,{}),(fk.count_split_de,dict(size=10))]:
 print(fn.__name__,np.mean(fn(x,family='negative_binomial',random_state=r,**kw)['pvalues']<.05))
r=np.random.default_rng(20260822);m=data.cell()/255*12
x=r.poisson(m)
D={s:(lambda a,s=s:gaussian_filter(a,s)) for s in (.5,1,1.5,2,3,4,6,8)}
score=fk.evaluate_denoisers(x,D,epsilon=.8,n_repeats=10,random_state=r)
print('Full size cell chosen and oracle',min(score,key=score.get),min(D,key=lambda s:np.mean((D[s](x.astype(float))-m)**2)))
