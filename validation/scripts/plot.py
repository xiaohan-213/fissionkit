import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
mpl.rcParams.update({'axes.spines.right':False,'axes.spines.top':False,'font.size':10,'pdf.fonttype':42,'axes.edgecolor':'#a3b1ba','text.color':'#14354b','axes.labelcolor':'#14354b','axes.titlelocation':'left','axes.titleweight':'bold','axes.titlepad':14})
fig,axs=plt.subplots(2,2,figsize=(12,8.4))
C=['#14766d','#3765a2','#b44f30','#774782']
for ax in axs.flat:
 ax.set_axisbelow(True);ax.grid(axis='y',color='#e5ebed');ax.tick_params(length=0,pad=7)
def dots(ax,x,d,lab,c):
 ax.errorbar(x,d['mean']*100,yerr=d.mcse*196,color=c,fmt='o',capsize=3,ms=5,label=lab)
a,b,c,d=axs.flat
g=pd.read_csv('reg_results.csv')
for j,(m,lab) in enumerate(zip(['known','est','naive'],['Known','Estimated','Naive'])):
 t=g[(g['mode']==m)&g.id.isin([0,8,9,10])].sort_values('id')
 dots(a,np.arange(4)+(j-1)*.19,t.rename(columns={'proj':'mean'}),lab,C[j])
a.set_xticks(range(4),['Normal','t(3)','t(5)','Laplace']);a.axhline(90,color='#667985',ls='--');a.set_ylabel('Projection coverage (%)')
a.set_title('A    Post-lasso intervals at 90%');a.legend(frameon=False,ncol=3,fontsize=9,loc='lower left');a.set_ylim(bottom=a.get_ylim()[0]-2.8)
h=pd.read_csv('nb_results.csv')
for j,(m,lab) in enumerate(zip(['known','est','half','double'],['Known','Estimated','Half','Double'])):
 t=h[(h['mode']==m)&(h.n==500)&(h.eps==.5)]
 dots(b,np.arange(3)+(j-1.5)*.15,t,lab,C[j])
b.set_xticks(range(3),['Size 2','Size 10','Size 50']);b.axhline(5,color='#667985',ls='--');b.set_ylabel('Rejections (%)')
b.set_title('B    Null count matrices at 5%');b.legend(frameon=False,ncol=2,fontsize=9);b.set_ylim(bottom=4)
t=pd.read_csv('den_pool.csv').query('family=="all"')
for j,(col,l) in enumerate([('match','Full dose'),('reduced','Reduced dose')]):
 c.plot(t.eps,t[col]*100,'o-',color=C[j],label=l)
c.set_xticks(t.eps);c.set_xlabel('Training allocation');c.set_ylabel('Oracle agreement (%)');c.set_title('C    Denoiser choice across 450 acquisitions');c.legend(frameon=False)
t=pd.read_csv('rank_results.csv')
for j,(col,l) in enumerate([('match','Predictive oracle'),('rank4','True rank 4')]):
 d.plot(range(5),t[col]*100,'o-',color=C[j],label=l)
d.set_xticks(range(5),t.strength);d.set_xlabel('Fourth component weight');d.set_ylabel('Agreement (%)');d.set_title('D    Prediction and rank recovery');d.legend(frameon=False,loc='center left')
fig.subplots_adjust(left=.08,right=.98,top=.92,bottom=.13,hspace=.51,wspace=.28)
fig.text(.08,.025,'A–B   Bars show 95% Monte Carlo intervals. A uses n = 100, ρ = 0.5, signal = 0.2 and τ = 1. B uses 500 cells and ε = 0.5.',fontsize=9)
fig.savefig('validation.png',dpi=220);fig.savefig('validation.pdf')
