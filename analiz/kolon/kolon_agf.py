import pickle,collections,numpy as np
rows=pickle.load(open('rows2.pkl','rb'))
def T(lab,S):
    if len(S)<25: return print(f"  {lab:46s} (az: {len(S)})")
    n=len(S);w=sum(x['win'] for x in S);ep=sum(x['p'] for x in S);em=sum(x['m'] for x in S)
    print(f"  {lab:46s} {n:5d} at  kazanan {w:4d} (%{100*w/n:4.1f})  puana göre {w/ep:.2f} kat  ganyana göre {w/em:.2f} kat")
print("A) KOLON × PİYASA UYUMU (son ganyan payı / bizim puan payı), Ağu–21 Ara, 30 gün kolon")
for lab,f in [('Kolonlu, piyasa bizden çok seviyor (m > 1,3·p)',lambda x:x['m']>1.3*x['p']),
              ('Kolonlu, piyasa bizimle uyumlu',lambda x:0.77*x['p']<=x['m']<=1.3*x['p']),
              ('Kolonlu, piyasa bizden az seviyor (m < 0,77·p)',lambda x:x['m']<0.77*x['p'])]:
    T(lab,[x for x in rows if x['kol_30']>0 and f(x)])
    T('  (kolonsuz karşılığı)',[x for x in rows if x['kol_30']==0 and f(x)])
print("\nB) Aynısı yalnız puanda 5. sıra ve gerisi")
for lab,f in [('Kolonlu, piyasa bizden çok seviyor',lambda x:x['m']>1.3*x['p']),('Kolonlu, uyumlu',lambda x:0.77*x['p']<=x['m']<=1.3*x['p']),('Kolonlu, piyasa az seviyor',lambda x:x['m']<0.77*x['p'])]:
    T(lab,[x for x in rows if x['rk']>=5 and x['kol_30']>0 and f(x)])
    T('  (kolonsuz karşılığı)',[x for x in rows if x['rk']>=5 and x['kol_30']==0 and f(x)])
print("\nC) Şehir şehir: kolonlu + piyasa bizden çok seviyor")
for c,_ in collections.Counter(x['c'] for x in rows).most_common():
    T(c,[x for x in rows if x['c']==c and x['kol_30']>0 and x['m']>1.3*x['p']])
