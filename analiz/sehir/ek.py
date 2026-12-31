exec(open('fit.py').read().split("CITIES=")[0])
D=pickle.load(open('/home/claude/derece/ds6.pkl','rb'))
P3={}
for i,r in enumerate(R): P3[i]=soft(r['Xs']@WB[r['b']])
for x in D:
    j=int(np.argmin(abs(P3[x['race']]-x['p']))) if x['race'] in P3 else None
    # p from OOF vs v3: use v3 by matching race index & order: ds horses order equals race X order? use nearest OOF match then v3 value
    x['p3']=None
OOF,_=pickle.load(open('/home/claude/seg/oof.pkl','rb'))
for x in D:
    i=x['race']; j=int(np.argmin(abs(OOF['ırk'][i]-x['p']))); x['p3']=P3[i][j]
pickle.dump(D,open('ds7.pkl','wb'))
FE={'büyükten küçüğe':lambda x:bool(x.get('buyukten_kucuge')),'30 gün kolonu':lambda x:x['kol_30']>0,'derecede 1.':lambda x:x['bt_rk']==1,
    'hp +2 arttı':lambda x:(x.get('hp_fark') or 0)>=2,'ilk koşu':lambda x:bool(x['ilk_kosu']),'60+ gün ara':lambda x:(x.get('ara') or 0)>60}
mid=dt.date(2026,11,20); son2=dt.date(2026,10,21)
for c in ('izmir','istanbul','antalya'):
    print(f"\n=== {c.upper()} (bizim beklentiye oran: >1 = model bu atları küçümsüyor)")
    for nm,f in FE.items():
        for lab,lo in (('tüm dönem',None),('son 2 ay',son2)):
            L=[x for x in D if x['c']==c and f(x) and (lo is None or x['d']>=lo)]
            if len(L)<25: continue
            a=[x for x in L if x['d']<mid]; b=[x for x in L if x['d']>=mid]
            r=lambda Q: sum(x['win'] for x in Q)/max(sum(x['p3'] for x in Q),1e-9)
            print(f"  {nm:16s} {lab:9s} {len(L):4d} at kaz {sum(x['win'] for x in L):3d} ×{r(L):.2f} (20.11 öncesi ×{r(a):.2f} / sonrası ×{r(b):.2f})")
