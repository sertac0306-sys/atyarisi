import os, re, sys, numpy as np, pickle
sys.path.insert(0,'.')
from app.tjk import csvparse
X=[];Y=[]
for fn in os.listdir('/home/claude/fit/csv'):
    t=open('/home/claude/fit/csv/'+fn,encoding='utf-8',errors='replace').read()
    try: cd=csvparse.parse(t,'results')
    except Exception: continue
    races={rc.no:rc for rc in cd.races}
    # 6'lı satırlarını koşu bloklarına göre bul
    for m in re.finditer(r"6'LI GANYAN\(([\d/,]+)\)\s*:([\d.]+,\d\d) TL",t):
        legs=m.group(1).split('/'); pay=float(m.group(2).replace('.','').replace(',','.'))
        # bu satırın hangi koşuda olduğunu bul: satırdan önceki son koşu başlığı
        pre=t[:m.start()]; hs=re.findall(r"^(\d+)\. Kosu",pre,re.M)
        if not hs: continue
        last=int(hs[-1]); ks=list(range(last-5,last+1))
        if not all(k in races for k in ks): continue
        lq=0; ok=True
        for k in ks:
            g=[a.ganyan for a in races[k].runners if a.ganyan]
            w=[a.ganyan for a in races[k].runners if a.pos==1 and a.ganyan] if hasattr(races[k].runners[0],'pos') else []
            if not g: ok=False; break
            q=1/np.array(g); q/=q.sum()
            gw=races[k].runners[0].ganyan  # sonuç CSV'si bitiş sırasına göre: ilk satır kazanan
            if not gw: ok=False; break
            lq+=np.log((1/gw)/(1/np.array(g)).sum())
        if ok: X.append(-lq); Y.append(np.log(pay))
X=np.array(X);Y=np.array(Y); b,a=np.polyfit(X,Y,1); r=np.corrcoef(X,Y)[0,1]
print('altılı',len(X),'log(ikramiye) = %.2f + %.3f × log(1/Πq)   korelasyon %.3f' % (a,b,r))
res=Y-(a+b*X); print('tahmin hatası: ikramiyenin %%50si tahminin %.1f katı içinde' % np.exp(np.quantile(abs(res),.5)))
pickle.dump((a,b),open('/tmp/ikr_ab.pkl','wb'))
for v in [3e3,1e4,3e4,1e5]: print(f'Πq ile tahmin {v:,.0f} TL çıkan altılılarda...')
