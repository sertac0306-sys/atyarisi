import pickle,numpy as np,math,collections,datetime as dt
from scipy.optimize import minimize
R=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']
OOF,_=pickle.load(open('/home/claude/seg/oof.pkl','rb')); P=OOF['ırk']
D=pickle.load(open('/home/claude/derece/ds6.pkl','rb'))
K=['hpz','form','maiden','lnp','ara','ara60','last1','last23','win6','top6','g','gmiss','jr','s3','kg','hiz']
# extra features per race horse index
EX=collections.defaultdict(dict)
for x in D:
    j=int(np.argmin(abs(P[x['race']]-x['p'])))
    EX[x['race']][j]=[float(x['bt_rk']==1),(x['bt_z'] or 0.0),float(x['kol_30']>0),float(bool(x.get('buyukten_kucuge'))),float(x['bt_z'] is None)]
EXN=['derece1','derece_z','kolon30','buyuk_kucuk','derece_yok']
def Z(i,mode):
    X=R[i]['X']; n=len(X)
    E=np.array([EX[i].get(j,[0,0,0,0,1]) for j in range(n)])
    if mode=='duz': F=X
    elif mode=='duz+ek': F=np.hstack([X,E])
    elif mode=='duzeltme': F=np.hstack([X,E])
    mu=F.mean(0); return F-mu
def fit(idx,mode,lam):
    F=[Z(i,mode) for i in idx]; y=[R[i]['y'] for i in idx]; L=[np.log(np.maximum(P[i],1e-6)) for i in idx]
    d=F[0].shape[1]
    def f(w):
        ll=0;g=np.zeros(d)
        for Fi,yi,Li in zip(F,y,L):
            s=Fi@w+(Li if mode=='duzeltme' else 0); s-=s.max(); e=np.exp(s); q=e/e.sum()
            ll+=s[yi]-math.log(e.sum()); g+=Fi[yi]-q@Fi
        return -ll+lam*w@w, -g+2*lam*w
    return minimize(f,np.zeros(d),jac=True,method='L-BFGS-B').x
def pred(i,w,mode):
    s=Z(i,mode)@w+(np.log(np.maximum(P[i],1e-6)) if mode=='duzeltme' else 0); s-=s.max(); e=np.exp(s); return e/e.sum()
if __name__=='__main__':
    ist=[i for i,r in enumerate(R) if r['c']=='istanbul']
    print('İstanbul koşu',len(ist))
    months=sorted({R[i]['d'].month for i in ist})
    base=sum(-math.log(P[i][R[i]['y']]+1e-9) for i in ist)
    top1b=sum(np.argmax(P[i])==R[i]['y'] for i in ist)
    print(f"şu anki model: log-kayıp {base:.1f}  puanda 1. kazandı %{100*top1b/len(ist):.1f}")
    for mode in ('duz','duz+ek','duzeltme'):
        for lam in (0.5,3,10):
            ll=0;t1=0;Q={}
            for m in months:
                tr=[i for i in ist if R[i]['d'].month!=m]; te=[i for i in ist if R[i]['d'].month==m]
                w=fit(tr,mode,lam)
                for i in te: q=pred(i,w,mode); Q[i]=q; ll-=math.log(q[R[i]['y']]+1e-9); t1+=np.argmax(q)==R[i]['y']
            print(f"{mode:9s} λ={lam:4} log-kayıp {ll:.1f} (fark {ll-base:+.1f})  puanda 1. kazandı %{100*t1/len(ist):.1f}")
            pickle.dump(Q,open(f'/home/claude/ist/Q_{mode}_{lam}.pkl','wb'))
    w=fit(ist,'duzeltme',3); print('düzeltme ağırlıkları:',{k:round(v,2) for k,v in zip(K+EXN,w)})
