import pickle,numpy as np,collections,sys
sys.path.insert(0,'/home/claude/atyarisi')
exec(open('an.py').read().split("print(f\"{len(OUT)}")[0])
# rank by puan
for o in OUT:
    H=sorted(o['H'],key=lambda h:-h['p'])
    for i,h in enumerate(H,1): h['rk']=i
print("== Puanda 2–5. sıradaki atlar: para çıkıyorsa gelmez mi? ==")
B=[x for x in A if 2<=x[1]['rk']<=5]
row("puanda 2–5 hepsi",B)
row("  ikili ve AGF ikisi de düştü (−1+)",[x for x in B if x[1]['dm']<=-1 and x[1]['da']<=-1])
row("  ikili 3+ puan düştü",[x for x in B if x[1]['dm']<=-3])
row("  AGF'si %5'in altında",[x for x in B if (x[1]['agf1'] or 0)<5])
row("  AGF'si %5 altı ve düşüyor",[x for x in B if (x[1]['agf1'] or 0)<5 and x[1]['da']<0])
print("== İkili − AGF farkı, şehre göre (fark ≥ +2: ikilide fazla oynanan) ==")
for c in sorted({o['city'] for o in OUT}):
    row(c,[x for x in A if x[0]['city']==c and x[1]['gap']>=2])
print("== Fark ≥ +2, koşu türüne göre ==")
def tur(t):
    u=(t or '').upper()
    for k,v in (('MAIDEN','maiden'),('ŞARTLI','şartlı'),('SATIŞ','satış'),('HANDİKAP','handikap'),('HANDIKAP','handikap')):
        if k in u: return v
    return 'diğer'
for t in ('maiden','şartlı','handikap','satış','diğer'): row(t,[x for x in A if tur(x[0]['type'])==t and x[1]['gap']>=2])
print("== Fark ≥ +2, mesafe / pist ==")
for lab,f in (('≤1200',lambda d:d<=1200),('1300-1800',lambda d:1300<=d<=1800),('1900+',lambda d:d>=1900)): row(lab,[x for x in A if f(x[0]['dist'] or 0) and x[1]['gap']>=2])
for s in ('Kum','Çim','Sentetik'): row(s,[x for x in A if (x[0]['surface'] or '').startswith(s[:3]) and x[1]['gap']>=2])
# dışlama gölge
print("\n== Dışlama: kupon vs dışlamasız hali ==")
n=0
for g in G:
    sh=(g['detail'] or {}).get('dislama_golge')
    if sh: n+=1; print(' ',g['date'],g['city'],g['bet'],'kupon',g['status'],g['hits'],'| gölge',{k:v for k,v in sh.items() if k in('hits','tuttu','status','cost','fark','legs')} if isinstance(sh,dict) else sh)
print('  dışlamalı kupon sayısı',n)
