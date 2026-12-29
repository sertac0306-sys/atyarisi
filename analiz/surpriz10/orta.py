import pickle,collections,numpy as np,math,datetime as dt
D=pickle.load(open('ds5.pkl','rb'))
POP=[x for x in D if 4.5<=x['ganyan']<12]
half=dt.date(2026,10,9)
base=sum(x['win'] for x in POP)/sum(x['m'] for x in POP)
print(f"Ganyanı 4,5–12 arası: {len(POP)} at, {sum(x['win'] for x in POP)} kazanan (5–10 ganyanla kazanan {sum(1 for x in POP if x['win'] and 5<=x['ganyan']<=10)}); piyasa {base:.2f} kat\n")
def T(lab,f,minn=200):
    S=[x for x in POP if f(x)]
    if len(S)<minn: return
    r=[]
    for g in (lambda x:x['d']<half, lambda x:x['d']>=half):
        A=[x for x in POP if g(x)]; b=sum(x['win'] for x in A)/sum(x['m'] for x in A); B=[x for x in S if g(x)]
        r.append((sum(x['win'] for x in B)/max(sum(x['m'] for x in B),1e-9))/b)
    w=sum(x['win'] for x in S); em=sum(x['m'] for x in S); z=(w-em*base)/math.sqrt(em*base)
    star='★' if min(r)>=1.15 and z>=2 else ('✗' if max(r)<=0.85 and z<=-2 else ' ')
    print(f"  {lab:44s} {len(S):5d} at kaz {w:4d} (%{100*w/len(S):4.1f}) piyasaya göre {(w/em)/base:4.2f} [1.yarı {r[0]:.2f} · 2.yarı {r[1]:.2f}] {star}")
def q(k):
    v=sorted(x[k] for x in POP if x.get(k) is not None); return [v[int(len(v)*t)] for t in (0.2,0.4,0.6,0.8)]
for k,ad in [('X_hiz','hız'),('Xr_hiz','hız alana göre'),('Xr_form','form alana göre'),('Xr_hpz','handikap alana göre'),('Xr_jr','jokey puanı alana göre'),('Xr_s3','son 3 koşu alana göre'),('jokey90','jokey 90 gün oranı'),('antr45','antrenör 45 gün oranı'),('hp_maxa_fark','handikap en yükseğe uzaklık'),('kg_ort_fark','kilo − alan ort.')]:
    qs=q(k); e=[-1e9]+qs+[1e9]; print(ad)
    for a,b in zip(e,e[1:]): T(f'  {a:.3g}..{b:.3g}',lambda x,a=a,b=b,k=k:x.get(k) is not None and a<=x[k]<b)
print('diğer')
T('puanda ilk 4',lambda x:x['rk']<=4); T('puanda 1.',lambda x:x['rk']==1); T('puanda 2-3',lambda x:2<=x['rk']<=3); T('puanda 5+',lambda x:x['rk']>=5)
T('son 3 koşudan birini kazanmış',lambda x:x.get('son3_en_iyi')==1); T('son koşusunu kazanmış',lambda x:x.get('son_sira')==1)
T('son koşu 2-3.',lambda x:x.get('son_sira') in (2,3)); T('son koşu farkı <1 sn',lambda x:x.get('son_fark_sn') is not None and x['son_fark_sn']<1)
T('jokey bu atla kazanmış',lambda x:x.get('jokey_bu_atla_kazandi')); T('jokey değişti',lambda x:x.get('jokey_degisti') is True)
T('mesafe 100–300 kısalıyor',lambda x:x.get('mesafe_fark') is not None and -299<=x['mesafe_fark']<=-100)
T('mesafe 100–300 uzuyor',lambda x:x.get('mesafe_fark') is not None and 100<=x['mesafe_fark']<=299)
T('son 60 günde 4+ koşu',lambda x:(x.get('son60_kosu') or 0)>=4); T('ara 15–30 gün',lambda x:x.get('ara') is not None and 15<=x['ara']<=30)
T('ara 60+',lambda x:x.get('ara') is not None and x['ara']>60); T('aynı pist+mesafede galibiyet',lambda x:(x.get('ayni_pist_mesafe_galibiyet') or 0)>0)
T('bu şehirde galibiyet',lambda x:(x.get('ayni_sehir_galibiyet') or 0)>0); T('kolon 30',lambda x:x['kol_30']>0); T('kolon 120',lambda x:x['kol_120']>0)
T('handikap puanı düştü (≤−2)',lambda x:x.get('hp_fark') is not None and x['hp_fark']<=-2); T('handikap puanı arttı (≥+2)',lambda x:x.get('hp_fark') is not None and x['hp_fark']>=2)
T('büyükten küçüğe',lambda x:x.get('buyukten_kucuge')); T('küçükten büyüğe',lambda x:x.get('kucukten_buyuge'))
T('kulvar 1-3',lambda x:x.get('kulvar') and x['kulvar']<=3); T('6+ yaş',lambda x:x['yas']>=6); T('ilk koşu',lambda x:x['ilk_kosu'])
T('v2 net ≥3',lambda x:x['net']>=3); T('v2 net 2',lambda x:x['net']==2); T('v2 net ≤0',lambda x:x['net']<=0)
