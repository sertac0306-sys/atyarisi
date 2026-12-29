import pickle,collections,numpy as np,math,datetime as dt
D=pickle.load(open('ds5.pkl','rb'))
POP=[x for x in D if 4.5<=x['ganyan']<12]; half=dt.date(2026,10,9)
def sc(x):
    a=[];e=[]
    if x['rk']==1: a.append('puanda 1.')
    if x['kol_30']>0: a.append('kolon 30 gün')
    if x.get('buyukten_kucuge'): a.append('büyükten küçük hipodroma')
    if x['X_hiz']>=0.183: a.append('hızı yüksek')
    if x.get('hp_fark') is not None and x['hp_fark']>=2: e.append('handikap puanı arttı')
    if x.get('ara') is not None and x['ara']>60: e.append('60+ gün ara')
    if x['ilk_kosu']: e.append('ilk koşu')
    return a,e
for x in POP: x['oA'],x['oE']=sc(x); x['onet']=len(x['oA'])-len(x['oE'])
for lab,g in [('1.yarı',lambda x:x['d']<half),('2.yarı',lambda x:x['d']>=half),('tümü',lambda x:True)]:
    A=[x for x in POP if g(x)]; b=sum(x['win'] for x in A)/sum(x['m'] for x in A); nr=len({x['race'] for x in A})
    print(f"== {lab}: {len(A)} at")
    for k in (-1,0,1,2,3):
        S=[x for x in A if (x['onet']==k if k<3 else x['onet']>=3) and (k>-1 or x['onet']<=-1)] if k!=-1 else [x for x in A if x['onet']<=-1]
        if not S: continue
        w=sum(x['win'] for x in S); em=sum(x['m'] for x in S)
        print(f"   net {k:+d}{'+' if k==3 else ''}{' ve altı' if k==-1 else ''}: {len(S):5d} at ({len(S)/nr:.2f}/koşu) kaz {w:4d} (%{100*w/len(S):4.1f}) piyasaya göre {(w/em)/b:4.2f}  1 TL getiri {sum(x['ganyan'] for x in S if x['win'])/len(S):4.2f}")
S=[x for x in POP if x['onet']>=2]
C=collections.defaultdict(list)
for x in S: C[x['c']].append(x)
b=sum(x['win'] for x in POP)/sum(x['m'] for x in POP)
print('net +2 ve üstü, şehir:', '; '.join(f"{c} {len(v)}/{sum(x['win'] for x in v)} ({(sum(x['win'] for x in v)/sum(x['m'] for x in v))/b:.2f})" for c,v in sorted(C.items(),key=lambda z:-len(z[1]))))
for k,ad in [('surf','pist'),('tip','tür'),('breed','ırk')]:
    C=collections.defaultdict(list)
    for x in S: C[x[k]].append(x)
    print(f'net +2 ve üstü, {ad}:', '; '.join(f"{c} {len(v)}/{sum(x['win'] for x in v)} ({(sum(x['win'] for x in v)/sum(x['m'] for x in v))/b:.2f})" for c,v in sorted(C.items(),key=lambda z:-len(z[1]))))
