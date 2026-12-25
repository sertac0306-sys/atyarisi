import pickle,numpy as np,math,collections
R=pickle.load(open('R.pkl','rb'))
def feats(L,extra):
    A=[];
    for x in L:
        f=[math.log(x['p']),math.log(x['agf']/100)]
        for e in extra:
            if e=='dagf': f.append(x['dagf']/10)
            if e=='dik': f.append((x['dik'] or 0)/10)
            if e=='fark': f.append(((x['ik'] or x['agf'])-x['agf'])/10)
        A.append(f)
    return np.array(A)
def fit(races,extra,l2=0.5):
    D=[(feats(L,extra),[i for i,x in enumerate(L) if x['win']][0]) for L in races]
    w=np.zeros(D[0][0].shape[1])
    for _ in range(60):
        g=-l2*w; H=-l2*np.eye(len(w)); ll=-0.5*l2*w@w
        for A,y in D:
            s=A@w; s-=s.max(); e=np.exp(s); p=e/e.sum(); ll+=math.log(p[y])
            m=p@A; g+=A[y]-m; H-=(A.T*p)@A-np.outer(m,m)
        st=np.linalg.solve(H,g); w-=st
        if abs(st).max()<1e-9: break
    return w,ll
def cv(races,extra):  # bir koşuyu dışarıda bırakarak tahmin LL
    t=0
    for i in range(len(races)):
        w,_=fit(races[:i]+races[i+1:],extra); A=feats(races[i],extra); s=A@w; s-=s.max(); p=np.exp(s)/np.exp(s).sum()
        t+=math.log(p[[j for j,x in enumerate(races[i]) if x['win']][0]])
    return t
al=list(R.values()); ik=[L for L in al if all(x['dik'] is not None for x in L)]
for ad,races,ex in [('42 koşu: puan + son AGF',al,[]),('42 koşu: + AGF değişimi',al,['dagf']),
                    ('16 koşu: puan + son AGF',ik,[]),('16 koşu: + ikili değişimi',ik,['dik']),('16 koşu: + ikili−AGF farkı',ik,['fark']),('16 koşu: + ikili değişimi + fark',ik,['dik','fark'])]:
    w,ll=fit(races,ex); print(f"{ad:34s} katsayılar {np.round(w,2)}  çapraz LL {cv(races,ex):.2f}")
