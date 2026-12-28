import pickle,collections,numpy as np,math,datetime as dt
D=pickle.load(open('ds4.pkl','rb'))
HZ=sorted(x['X_hiz'] for x in D if x['ganyan']>=8); hz_hi=HZ[int(.8*len(HZ))]; hz_lo=HZ[int(.2*len(HZ))]
def sig2(x):
    a=list(x['S'])
    if x['X_hiz']>=hz_hi: a.append('hızı yüksek')
    e=[]
    if x.get('ara') is not None and x['ara']>60: e.append('60+ gün ara')
    if x['yas']>=6: e.append('6+ yaş')
    if (x.get('son60_kosu') or 0)<=1 and not x['ilk_kosu']: e.append('60 günde ≤1 koşu')
    if x['jokey90']<0.05: e.append('zayıf jokey')
    if x['X_hiz']<=hz_lo: e.append('hızı düşük')
    pass  # galop yok: verinin %71'inde galop kaydı yok, işaret değil
    if x.get('hp_maxa_fark') is not None and x['hp_maxa_fark']>=26: e.append('handikapta çok geride')
    return a,e
for x in D: x['A2'],x['E2']=sig2(x); x['net']=len(x['A2'])-len(x['E2'])
half=dt.date(2026,10,9)
def table(lab,POP,key):
    base=sum(x['win'] for x in POP)/sum(x['m'] for x in POP); nr=len({x['race'] for x in POP})
    print(f"\n== {lab}: {len(POP)} at, {sum(x['win'] for x in POP)} kazanan")
    for k in sorted(set(min(max(key(x),-2),4) for x in POP)):
        S=[x for x in POP if min(max(key(x),-2),4)==k]; w=sum(x['win'] for x in S); em=sum(x['m'] for x in S)
        roi=sum(x['ganyan'] for x in S if x['win'])/len(S)
        print(f"   {k:+d}{'+' if k==4 else ''}: {len(S):5d} at ({len(S)/nr:.2f}/koşu) kaz {w:3d} (%{100*w/len(S):4.1f}) piyasaya göre {(w/em)/base:4.2f}  1 TL ganyan getirisi {roi:4.2f}")
for lab,f in [('Ağu–8 Eki',lambda x:x['d']<half),('9 Eki–21 Ara',lambda x:x['d']>=half)]:
    POP=[x for x in D if x['ganyan']>=8 and f(x)]
    table(lab+' · eski 5 işaret',POP,lambda x:len(x['S']))
    table(lab+' · YENİ: artı − eksi (6 artı, 7 eksi)',POP,lambda x:x['net'])
pickle.dump(D,open('ds5.pkl','wb'))
