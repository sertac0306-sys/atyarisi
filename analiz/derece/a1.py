import pickle,collections,numpy as np,datetime as dt
D=pickle.load(open('ds6.pkl','rb')); half=dt.date(2026,10,9)
def row(lab,P):
    n=len(P)
    if n<20: return print(f"  {lab:34s} {n:5d} az")
    w=sum(x['win'] for x in P); e=sum(x['p'] for x in P); m=sum(x['m'] for x in P)
    a=[x for x in P if x['d']<half]; b=[x for x in P if x['d']>=half]
    r=lambda Q:(sum(x['win'] for x in Q)/max(sum(x['p'] for x in Q),1e-9))
    roi=sum(x['ganyan'] for x in P if x['win'])/n
    print(f"  {lab:34s} {n:5d} at kaz %{100*w/n:4.1f} | bizim beklenti ×{w/e:4.2f} (1.yarı {r(a):.2f} / 2.yarı {r(b):.2f}) | piyasa ×{w/m:4.2f} | ganyan {roi:.2f}")
print("=== Alandaki en iyi derece sırası (aynı mesafe+pist, en az 3 atın derecesi var) ===")
for k in (1,2,3):
    row(f"derece sırası {k}",[x for x in D if x['bt_rk']==k])
row("derece sırası 4+",[x for x in D if x['bt_rk'] and x['bt_rk']>=4])
row("derecesi yok",[x for x in D if x['bt_rk'] is None])
print("=== Derecede 1. ama puanda kaçıncı ===")
for lo,hi,lab in ((1,1,'puanda 1.'),(2,3,'puanda 2-3.'),(4,99,'puanda 4+ (Şafak Bey tipi)')):
    row("derece 1. & "+lab,[x for x in D if x['bt_rk']==1 and lo<=x['rk']<=hi])
print("=== Derece z (alana göre ne kadar hızlı) ===")
for lo,hi in ((1.0,9),(0.5,1.0),(0,0.5),(-0.5,0),(-9,-0.5)):
    row(f"z {lo}..{hi}",[x for x in D if x['bt_z'] is not None and lo<=x['bt_z']<hi])
print("=== Kilo: alan ortalamasına göre ===")
for lo,hi in ((-99,-2),(-2,-0.5),(-0.5,0.5),(0.5,2),(2,99)):
    row(f"kg_ort_fark {lo}..{hi}",[x for x in D if lo<=x['kg_ort_fark']<hi])
print("=== Derece 1. + kilo hafif (≤-1) ===")
row("derece 1-2 & kilo ≤ -1",[x for x in D if x['bt_rk'] and x['bt_rk']<=2 and x['kg_ort_fark']<=-1])
row("derece 1-2 & kilo ≤ -1 & puan 4+",[x for x in D if x['bt_rk'] and x['bt_rk']<=2 and x['kg_ort_fark']<=-1 and x['rk']>=4])
print("=== Aynı şehirde derece sırası 1 ===")
row("şehir derecesi 1.",[x for x in D if x['bt_c_rk']==1])
