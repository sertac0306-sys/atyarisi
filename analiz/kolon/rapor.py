import pickle,collections,math,numpy as np
rows=pickle.load(open('rows.pkl','rb'))
def T(lab,S):
    if len(S)<30: return
    n=len(S);w=sum(x['win'] for x in S);ep=sum(x['p'] for x in S);em=sum(x['m'] for x in S)
    print(f"{lab:38s} {n:6d} at  kazanan {w:4d} (%{100*w/n:4.1f})  puana göre beklenen {ep:6.1f} (oran {w/ep:.2f})  ganyana göre {em:6.1f} (oran {w/em:.2f})")
print("== Kolon formu: son 4 koşusunda, sonradan kazanan rakibinin önünde ya da ≤0,6 sn arkasında bitirmiş at ==")
T('Hiç yok',[x for x in rows if x['kol']==0])
T('1 rakip',[x for x in rows if x['kol']==1])
T('2+ rakip',[x for x in rows if x['kol']>=2])
T('  (önünde bitirdiği 1+)',[x for x in rows if x['kol_on']>=1])
print("== Puan sıramıza göre (kolon formu 1+ olanlar / olmayanlar) ==")
for a,b in [(1,1),(2,4),(5,99)]:
    T(f'sıra {a}-{b if b<99 else "+"} kolon var',[x for x in rows if a<=x['rk']<=b and x['kol']>=1])
    T(f'sıra {a}-{b if b<99 else "+"} kolon yok',[x for x in rows if a<=x['rk']<=b and x['kol']==0])
for k,ad in [('c','Şehir'),('surf','Pist'),('breed','Irk'),('tip','Koşu türü')]:
    print('== '+ad+' (kolon 1+) ==')
    for v,_ in collections.Counter(x[k] for x in rows).most_common(): T('  '+str(v),[x for x in rows if x[k]==v and x['kol']>=1])
print('== Mesafe (kolon 1+) ==')
for a,b in [(0,1200),(1201,1800),(1801,9999)]: T(f'  {a}-{b}',[x for x in rows if a<=x['dist']<=b and x['kol']>=1])
# koşullu lojit: puan p + kolon -> LL gelişimi (yarı yarıya)
R=collections.defaultdict(list)
for x in rows: R[x['race']].append(x)
races=list(R.values()); half=len(races)//2
def fit(rs,use,l2=1.0):
    w=np.zeros(len(use)+1)
    for _ in range(40):
        g=-l2*w;H=-l2*np.eye(len(w))
        for L in rs:
            A=np.array([[math.log(x['p'])]+[x[u] if u!='kolb' else float(x['kol']>0) for u in use] for x in L]);y=[i for i,x in enumerate(L) if x['win']][0]
            s=A@w;s-=s.max();p=np.exp(s)/np.exp(s).sum();m=p@A;g+=A[y]-m;H-=(A.T*p)@A-np.outer(m,m)
        st=np.linalg.solve(H,g);w-=st
        if abs(st).max()<1e-8:break
    return w
def ll(rs,use,w):
    t=0
    for L in rs:
        A=np.array([[math.log(x['p'])]+[x[u] if u!='kolb' else float(x['kol']>0) for u in use] for x in L]);y=[i for i,x in enumerate(L) if x['win']][0]
        s=A@w;s-=s.max();t+=s[y]-math.log(np.exp(s).sum())
    return t
for use in ([],['kolb'],['kol']):
    w=fit(races[:half],use); print('LL test (2. yarı)',use or 'yalnız puan',round(ll(races[half:],use,w),1),'katsayı',np.round(w,3))
