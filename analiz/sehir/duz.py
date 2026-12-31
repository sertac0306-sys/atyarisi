import pickle,numpy as np,math,collections,datetime as dt
from scipy.optimize import minimize
D=pickle.load(open('ds7.pkl','rb'))
FN=['derece1','kolon30','buyuk_kucuk','hp2','ara60','derece_z']
def f(x): return [float(x['bt_rk']==1),float(x['kol_30']>0),float(bool(x.get('buyukten_kucuge'))),float((x.get('hp_fark') or 0)>=2),float((x.get('ara') or 0)>60),float(x['bt_z'] or 0)]
G=collections.defaultdict(list)
for x in D: G[x['race']].append(x)
RC={}
for i,L in G.items():
    if sum(x['win'] for x in L)!=1: continue
    RC[i]=dict(c=L[0]['c'],d=L[0]['d'],lp=np.log(np.array([max(x['p3'],1e-5) for x in L])),F=np.array([f(x) for x in L]),y=[x['win'] for x in L].index(1),names=[x['name'] for x in L])
def fit(ids,lam,mask):
    def g(b):
        b=b*mask; ll=0;gr=np.zeros(len(FN))
        for i in ids:
            r=RC[i]; s=r['lp']+r['F']@b; s-=s.max(); e=np.exp(s); q=e/e.sum()
            ll+=s[r['y']]-math.log(e.sum()); gr+=r['F'][r['y']]-q@r['F']
        return -ll+lam*b@b, (-gr+2*lam*b)*mask
    return minimize(g,np.zeros(len(FN)),jac=True,method='L-BFGS-B').x*mask
def q(i,b):
    r=RC[i]; s=r['lp']+r['F']@b; s-=s.max(); e=np.exp(s); return e/e.sum()
if __name__=='__main__':
    OUT={}
    for c in ('izmir','istanbul','antalya'):
        ids=[i for i in RC if RC[i]['c']==c]
        per=sorted({(RC[i]['d'].year,RC[i]['d'].month,RC[i]['d'].day>15) for i in ids})
        base=sum(-RC[i]['lp'][RC[i]['y']] for i in ids)
        print(f"\n=== {c.upper()} {len(ids)} koşu | şu anki log-kayıp {base:.1f}")
        best=None
        for mname,mask in (('derece',np.array([1,0,0,0,0,1.])),('derece+kolon',np.array([1,1,0,0,0,1.])),('hepsi',np.ones(6)),('büyük-küçük',np.array([0,0,1,0,0,0.])),('derece+büyük-küçük+hp',np.array([1,0,1,1,0,1.]))):
            for lam in (2,8):
                ll=0;Q={}
                for p in per:
                    tr=[i for i in ids if (RC[i]['d'].year,RC[i]['d'].month,RC[i]['d'].day>15)!=p]; te=[i for i in ids if i not in set(tr)]
                    b=fit(tr,lam,mask)
                    for i in te: Q[i]=q(i,b); ll-=math.log(Q[i][RC[i]['y']]+1e-12)
                top3=np.mean([int((Q[i]>Q[i][RC[i]['y']]).sum())<3 for i in ids])
                print(f"  {mname:22s} λ={lam} log-kayıp {ll:.1f} (fark {ll-base:+.1f}) ilk3 %{100*top3:.1f}")
                if best is None or ll<best[0]: best=(ll,mname,lam,mask,Q)
        b=fit(ids,best[2],best[3]); print('  EN İYİ',best[1],'λ',best[2],'katsayılar',{k:round(v,2) for k,v in zip(FN,b) if v})
        print('  şu anki ilk3 %',round(100*np.mean([int((np.exp(RC[i]['lp'])>np.exp(RC[i]['lp'][RC[i]['y']])).sum())<3 for i in ids]),1))
        OUT[c]=dict(b=b,mask=best[3],Q=best[4],gain=base-best[0])
    pickle.dump(OUT,open('duz.pkl','wb'))
