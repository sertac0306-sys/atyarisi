import pickle,collections,numpy as np,math,datetime as dt
D=pickle.load(open('ds.pkl','rb'))
def sig(x):
    s=[]
    if x['rk']<=4: s.append('puan ilk 4')
    if x.get('son3_en_iyi')==1: s.append('son 3 koşudan birini kazanmış')
    if x.get('jokey_bu_atla_kazandi'): s.append('jokey bu atla kazanmış')
    if x.get('mesafe_fark') is not None and -299<=x['mesafe_fark']<=-100: s.append('mesafe 100–300 m kısalıyor')
    if (x.get('son60_kosu') or 0)>=4: s.append('son 60 günde 4+ koşu')
    return s
for x in D: x['S']=sig(x)
half=dt.date(2026,10,9)
for lab,f in [('Tüm dönem',lambda x:True),('Ağu–8 Eki',lambda x:x['d']<half),('9 Eki–21 Ara',lambda x:x['d']>=half)]:
    POP=[x for x in D if x['ganyan']>=8 and f(x)]; base=sum(x['win'] for x in POP)/sum(x['m'] for x in POP)
    print(f"\n== {lab}: ganyanı 8+ {len(POP)} at, {sum(x['win'] for x in POP)} kazanan")
    for k in range(0,5):
        S=[x for x in POP if len(x['S'])==k] if k<4 else [x for x in POP if len(x['S'])>=4]
        if not S: continue
        w=sum(x['win'] for x in S); em=sum(x['m'] for x in S)
        print(f"   {k}{'+' if k==4 else ''} işaret: {len(S):5d} at ({len(S)/ (len({x['race'] for x in POP})):.2f}/koşu) kazanan {w:3d} (%{100*w/len(S):4.1f})  piyasaya göre {(w/em)/base:4.2f} kat  ort. ganyan kazananlarda {np.mean([x['ganyan'] for x in S if x['win']]) if w else 0:.1f}")
# 10+ ganyan kazananların kaçında kaç işaret vardı
B=[x for x in D if x['win'] and x['ganyan']>=10]
print(f"\n10+ ganyanla kazanan {len(B)} at: işaret sayısı dağılımı",collections.Counter(min(len(x['S']),4) for x in B))
pickle.dump(D,open('ds2.pkl','wb'))
