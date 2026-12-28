import pickle,collections,numpy as np,math
D=pickle.load(open('ds4.pkl','rb'))
POP=[x for x in D if x['ganyan']>=8]
base=sum(x['win'] for x in POP)/sum(x['m'] for x in POP)
def T(lab,f,minn=150):
    S=[x for x in POP if f(x)]
    if len(S)<minn: return
    w=sum(x['win'] for x in S); em=sum(x['m'] for x in S)
    lift=(w/em)/base; z=(w-em*base)/math.sqrt(max(em*base,1e-9))
    print(f"  {lab:46s} {len(S):5d} at  kaz {w:3d} (%{100*w/len(S):4.1f})  piyasaya göre {lift:4.2f} {'★' if lift>=1.25 and z>=2 else ' '} (z {z:+.1f})")
def q(k):
    v=sorted(x[k] for x in POP if x.get(k) is not None); return [v[int(len(v)*t)] for t in (0.2,0.4,0.6,0.8)]
print("YENİ ADAYLAR (ganyanı 8+ atlar)")
for k,ad in [('jokey90','jokeyin son 90 gün kazanma oranı'),('antr45','antrenörün son 45 gün kazanma oranı'),('hp_maxa_fark','handikap puanı alandaki en yükseğe uzaklık'),('kg_ort_fark','kilo – alan ortalaması'),
             ('X_hiz','hız (puan bileşeni)'),('Xr_hiz','hız, alana göre'),('X_g','galop puanı'),('Xr_form','form, alana göre'),('Xr_jr','jokey puanı, alana göre'),('Xr_hpz','handikap, alana göre'),('Xr_s3','son 3 koşu, alana göre')]:
    qs=q(k); print(f" {ad}: dilimler {['%.3g'%v for v in qs]}")
    edges=[-1e9]+qs+[1e9]
    for a,b in zip(edges,edges[1:]): T(f'{a:.3g}..{b:.3g}',lambda x,a=a,b=b,k=k:x.get(k) is not None and a<=x[k]<b)
for k,ad in [('ilk_mesafe','ilk kez bu mesafede'),('ilk_pist','ilk kez bu pistte'),('antr_degisti','antrenör değişti')]:
    T(ad,lambda x,k=k:x.get(k) is True); T(ad+' – hayır',lambda x,k=k:x.get(k) is False)
print(' sınıf (aynı tür içinde sayı farkı, bugün − önceki):')
for a,b in [(-99,-1),(0,0),(1,99)]: T(f'  {a}..{b}',lambda x,a=a,b=b:x.get('sinif_dustu') is not None and a<=x['sinif_dustu']<=b)
print(' cinsiyet:'); T('  dişi',lambda x:x['cins']=='Dişi'); T('  erkek',lambda x:x['cins']=='Erkek')
