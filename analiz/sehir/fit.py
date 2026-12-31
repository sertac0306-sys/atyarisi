import pickle,json,numpy as np,math,collections,datetime as dt
from scipy.optimize import minimize
R=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']
M=json.load(open('/home/claude/atyarisi/config/puan_v3.json')); K=M['K']
mu,sd=np.array(M['mu']),np.array(M['sd'])
WB={b:np.array(M['w'][b]) for b in ('A','I')}
for r in R: r['Xs']=(r['X']-mu)/sd; r['b']='A' if r['breed']=='A' else 'I'
def soft(s): s=s-s.max(); e=np.exp(s); return e/e.sum()
def p_cur(r): return soft(r['Xs']@WB[r['b']])
def fitD(idx,lam):
    d=len(K)
    def f(D):
        ll=0; g=np.zeros(d)
        for i in idx:
            r=R[i]; X=r['Xs']; q=soft(X@(WB[r['b']]+D)); y=r['y']
            ll+=math.log(q[y]+1e-12); g+=X[y]-q@X
        return -ll+lam*D@D, -g+2*lam*D
    return minimize(f,np.zeros(d),jac=True,method='L-BFGS-B').x
def p_city(r,D): return soft(r['Xs']@(WB[r['b']]+D))
CITIES=('izmir','istanbul','antalya')
if __name__=='__main__':
    son2=dt.date(2026,10,21)
    res={}
    for c in CITIES:
        idx=[i for i,r in enumerate(R) if r['c']==c]
        months=sorted({(R[i]['d'].year,R[i]['d'].month) for i in idx})
        def stats(P,sub):
            ll=sum(-math.log(P[i][R[i]['y']]+1e-12) for i in sub)
            rk=[int((P[i]>P[i][R[i]['y']]).sum())+1 for i in sub]
            return ll,100*np.mean([x==1 for x in rk]),100*np.mean([x<=3 for x in rk])
        Pc={i:p_cur(R[i]) for i in idx}
        best=None
        for lam in (1,3,10,30):
            Pq={}
            for m in months:
                tr=[i for i in idx if (R[i]['d'].year,R[i]['d'].month)!=m]; te=[i for i in idx if (R[i]['d'].year,R[i]['d'].month)==m]
                D=fitD(tr,lam)
                for i in te: Pq[i]=p_city(R[i],D)
            a=stats(Pq,idx); s2=[i for i in idx if R[i]['d']>=son2]; b=stats(Pq,s2)
            print(f"{c:9s} λ={lam:3d} tüm {len(idx)} koşu: log-kayıp {a[0]:.1f} 1.%{a[1]:.1f} ilk3 %{a[2]:.1f} | son 2 ay {len(s2)}: {b[0]:.1f} 1.%{b[1]:.1f} ilk3 %{b[2]:.1f}")
            if best is None or a[0]<best[1]: best=(lam,a[0],Pq)
        a=stats(Pc,idx); s2=[i for i in idx if R[i]['d']>=son2]; b=stats(Pc,s2)
        print(f"{c:9s} ŞU ANKİ  tüm: log-kayıp {a[0]:.1f} 1.%{a[1]:.1f} ilk3 %{a[2]:.1f} | son 2 ay: {b[0]:.1f} 1.%{b[1]:.1f} ilk3 %{b[2]:.1f}")
        Dall=fitD(idx,best[0])
        print('   en iyi λ',best[0],'düzeltme:',{k:round(v,2) for k,v in zip(K,Dall) if abs(v)>=0.05})
        res[c]=dict(lam=best[0],D=Dall.tolist(),Pq=best[2])
    pickle.dump(res,open('/home/claude/sehir/res.pkl','wb'))
