import pickle,numpy as np,collections,datetime as dt
D=[x for x in pickle.load(open('ds8.pkl','rb')) if x['d']>=dt.date(2026,10,20)]
mid=dt.date(2026,11,20)
def row(lab,L,ind=2):
    if len(L)<30: print(' '*ind+f"{lab:44s} {len(L):5d} az"); return
    w=sum(x['win'] for x in L); e=sum(x['p3'] for x in L); m=sum(x['m'] for x in L)
    a=[x for x in L if x['d']<mid]; b=[x for x in L if x['d']>=mid]
    r=lambda Q: sum(x['win'] for x in Q)/max(sum(x['p3'] for x in Q),1e-9)
    print(' '*ind+f"{lab:44s} {len(L):5d} at kaz {w:4d} %{100*w/len(L):4.1f} | puan beklentisi ×{w/e:4.2f} ({r(a):.2f}/{r(b):.2f}) | piyasa ×{w/m:4.2f}")
print(f"20 Ekim–21 Aralık, {len(D)} at. Oran >1: puanımız bu atları küçümsüyor. Parantez: 20.11 öncesi / sonrası")
print("== Stil (son 3 koşu) ==")
row("önde koşan (son 3'ün yarısı+ önde)",[x for x in D if x['st_on'] is not None and x['st_on']>=0.5])
row("takip",[x for x in D if x['st_on'] is not None and x['st_on']<0.5 and x['st_ger']<0.5])
row("geride koşan",[x for x in D if x['st_ger'] is not None and x['st_ger']>=0.5])
row("stil bilgisi yok",[x for x in D if x['st_on'] is None])
print("== Tempo × stil ==")
for t in ('yavas','orta','hizli'):
    T=[x for x in D if x['tempo']==t]
    row(f"tempo {t}: önde",[x for x in T if x['st_on'] is not None and x['st_on']>=0.5])
    row(f"tempo {t}: geride",[x for x in T if x['st_ger'] is not None and x['st_ger']>=0.5])
row("TEK KAÇAK (alanda tek önde koşan)",[x for x in D if x['tek_kacak']])
print("== Son düzlükte geçtiği at sayısı (son koşu) ==")
for lo,hi in ((3,99),(1,3),(0,1),(-99,0)): row(f"diri {lo}..{hi}",[x for x in D if x['diri'] is not None and lo<=x['diri']<hi])
print("== Galop gidişatı (son galop bir öncekine göre, 600 m eşdeğeri sn) ==")
for lo,hi in ((1.5,99),(0.5,1.5),(-0.5,0.5),(-1.5,-0.5),(-99,-1.5)): row(f"galop {lo}..{hi} sn hızlandı",[x for x in D if x['gal_trend'] is not None and lo<=x['gal_trend']<hi])
for n in (0,1,2,3): row(f"son 14 günde {n}{'+' if n==3 else ''} galop",[x for x in D if (x['gal_n14']>=3 if n==3 else x['gal_n14']==n)])
