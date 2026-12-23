import pickle, numpy as np, math, collections
R=[r for r in pickle.load(open('races.pkl','rb')) if r['tip']!='diger']
OOF,_=pickle.load(open('oof.pkl','rb'))
# eski: sheet şansı
for i,r in enumerate(R):
    o=r['old']
    if all(x is not None for x in o):
        p=np.maximum(np.array(o,float),0.2); OOF.setdefault('eski',{})[i]=p/p.sum()
L=lambda nm,i: math.log(OOF[nm][i][R[i]['y']])
cells={'şehir×pist':lambda r:r['c']+'|'+r['surf'],'şehir×pist×tür':lambda r:r['c']+'|'+r['surf']+'|'+r['tip'],'ırk×tür':lambda r:r['breed']+'|'+r['tip']}
days=sorted({r['d'] for r in R}); half=days[len(days)//2]
for cn,cf in cells.items():
    for cands in (['genel','ırk','tür','pist','şehir','şehir×pist','ırk×tür','şehir×pist×tür'],):
        A=collections.defaultdict(lambda:collections.defaultdict(list))
        for i,r in enumerate(R):
            if r['d']<half:
                for nm in cands: A[cf(r)][nm].append(L(nm,i))
        choice={c:max(v,key=lambda nm:np.mean(v[nm])) for c,v in A.items() if len(v['genel'])>=20}
        g=s=n=0
        for i,r in enumerate(R):
            if r['d']>=half:
                nm=choice.get(cf(r),'genel'); s+=L(nm,i); g+=L('genel',i); n+=1
        print(f"hücre={cn:16s}: ilk yarıda hücre başına en iyi formülü seçip ikinci yarıda uygulayınca LL {s/n:.4f}  vs hep genel {g/n:.4f}  fark {(s-g)/n:+.4f}")
# eski ile karşılaştırma (yalnız eski şansı olan koşular)
E=[i for i in OOF['eski']]
for nm in ('eski','genel','ırk'):
    print(nm,'(eski verisi olan',len(E),'koşu) LL %.4f ilk3 %%%.1f'%(np.mean([L(nm,i) for i in E]),100*np.mean([R[i]['y'] in np.argsort(-OOF[nm][i])[:3] for i in E])))
