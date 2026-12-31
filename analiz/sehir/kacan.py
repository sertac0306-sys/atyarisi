exec(open('fit.py').read().split("CITIES=")[0])
D=pickle.load(open('/home/claude/derece/ds6.pkl','rb'))
G=collections.defaultdict(list)
for x in D: G[x['race']].append(x)
son2=dt.date(2026,10,21)
for c in ('izmir','istanbul','antalya'):
    idx=[i for i,r in enumerate(R) if r['c']==c and r['d']>=son2]
    miss=[];neg=collections.Counter();ext=collections.Counter();n=0
    for i in idx:
        r=R[i]; w=WB[r['b']]; p=soft(r['Xs']@w); y=r['y']; rk=int((p>p[y]).sum())+1
        if rk<4: continue
        n+=1
        contrib=w*(r['Xs'][y]-r['Xs'].mean(0))
        for j in np.argsort(contrib)[:2]:
            if contrib[j]<-0.1: neg[K[j]]+=1
        L=G.get(i,[])
        xw=next((x for x in L if x['win']),None)
        if xw:
            mr=1+sum(1 for x in L if x['m']>xw['m'])
            ext['piyasada ilk 3']+=mr<=3
            ext['piyasa favorisi']+=mr==1
            ext['ganyan 10+']+=xw['ganyan']>=10
            ext['derecede 1.']+=xw['bt_rk']==1
            ext['30 gün kolonu']+=xw['kol_30']>0
            ext['büyükten küçüğe']+=bool(xw.get('buyukten_kucuge'))
            ext['60+ gün ara']+=(xw.get('ara') or 0)>60
            ext['ilk koşu']+=bool(xw['ilk_kosu'])
            ext['hp +2 arttı']+=(xw.get('hp_fark') or 0)>=2
            ext['handikap']+='handikap' in x['tip'] if (x:=xw) else 0
            ext['maiden']+=xw['tip']=='maiden'
    nn=len(idx)
    print(f"\n=== {c.upper()} son 2 ay: {nn} koşu, kazanan puanda 4+ : {n} (%{100*n/nn:.0f})")
    print('  Puanı en çok aşağı çeken özellik (kaçan kazananlarda):',', '.join(f"{k} {v}" for k,v in neg.most_common(8)))
    print('  Kaçan kazananların özellikleri:',', '.join(f"{k} {v}" for k,v in ext.most_common()))
