import pickle,collections,math,numpy as np
BUYUK={"istanbul","ankara","izmir","bursa","adana","kocaeli"}
rows=pickle.load(open('rows2.pkl','rb'))
def T(lab,S,minn=30):
    if len(S)<minn: return f"{lab:34s} (az: {len(S)})"
    n=len(S);w=sum(x['win'] for x in S);ep=sum(x['p'] for x in S);em=sum(x['m'] for x in S)
    return f"{lab:34s} {n:6d} at  kazanan {w:4d} (%{100*w/n:4.1f})  puana göre {w/ep:.2f} kat  ganyana göre {w/em:.2f} kat"
B={'kol':'Tümü','kol_buyuk':'Rakip sonra BÜYÜK hipodromda kazanmış','kol_kucuk':'Rakip sonra yalnız DOĞU/küçükte kazanmış',
   'kol_formayni':'Form koşusu bugünkü şehirde','kol_formfarkli':'Form koşusu başka şehirde','kol_kazbugun':'Rakip sonra BUGÜNKÜ şehirde kazanmış',
   'kol_formbuyuk':'Form koşusu büyük hipodromda','kol_formkucuk':'Form koşusu doğu/küçükte'}
for b in (30,120):
    print(f"\n######## PENCERE {b} GÜN ########")
    print(T('Kolonu yok',[x for x in rows if x[f'kol_{b}']==0]))
    for k,ad in B.items():
        print(T(ad,[x for x in rows if x[f'{k}_{b}']>0]))
    print('-- puanda 5. sıra ve gerisi --')
    print(T('Kolonu yok',[x for x in rows if x['rk']>=5 and x[f'kol_{b}']==0]))
    for k,ad in B.items(): print(T(ad,[x for x in rows if x['rk']>=5 and x[f'{k}_{b}']>0]))
print("\n######## ŞEHİR ŞEHİR (30 gün; kolonlu at / puanda 5+ kolonlu) ########")
for c,_ in collections.Counter(x['c'] for x in rows).most_common():
    S=[x for x in rows if x['c']==c]
    print(c.upper()); print('  '+T('kolon var',[x for x in S if x['kol_30']>0])); print('  '+T('kolon yok',[x for x in S if x['kol_30']==0]))
    print('  '+T('5+ sıra kolon var',[x for x in S if x['rk']>=5 and x['kol_30']>0],20))
    print('  '+T('form koşusu başka şehirde',[x for x in S if x['kol_formfarkli_30']>0],20))
    print('  '+T('form koşusu aynı şehirde',[x for x in S if x['kol_formayni_30']>0],20))
print("\n######## FORM KOŞUSU ŞEHRİ → BUGÜNKÜ ŞEHİR (120 gün; büyük=İst/Ank/İzm/Bur/Ada/Koc) ########")
for ad,f in [('büyük → büyük',lambda x:x['c'] in BUYUK and x['kol_formbuyuk_120']>0),('doğu/küçük → büyük',lambda x:x['c'] in BUYUK and x['kol_formkucuk_120']>0),
             ('büyük → doğu/küçük',lambda x:x['c'] not in BUYUK and x['kol_formbuyuk_120']>0),('doğu/küçük → doğu/küçük',lambda x:x['c'] not in BUYUK and x['kol_formkucuk_120']>0)]:
    print(T(ad,[x for x in rows if f(x)]))
