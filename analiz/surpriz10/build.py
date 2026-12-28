import sys,os,re,pickle,math,collections,datetime as dt,numpy as np
sys.path.insert(0,'/home/claude/atyarisi')
from app.tjk import csvparse
def fl(x):
    try: return float(str(x).replace(',','.').split('+')[0])
    except: return None
def sec(t):
    m=re.match(r'(\d+)\.(\d+)\.(\d+)',t or ''); return int(m[1])*60+int(m[2])+int(m[3])/100 if m else None
RACES=[];cur=None;R=None
for ln in open('/home/claude/atyarisi/engine/yil.txt',encoding='utf-8'):
    ln=ln.rstrip('\n')
    if ln.startswith('#'): d,c=ln[1:].split('|'); cur=(dt.date.fromisoformat(d),c); continue
    if ln.startswith('R|'):
        f=ln.split('|'); R=dict(d=cur[0],c=cur[1],k=int(f[1] or 0),typ=f[2],dist=int(f[3] or 0),surf=f[4],h=[]); RACES.append(R); continue
    p=ln.split('|')
    if len(p)<13 or R is None: continue
    R['h'].append(dict(n=csvparse.norm(p[0].strip().upper()),pos=int(p[2]) if p[2].isdigit() else None,age=p[3],kg=fl(p[4]),jk=p[5].strip(),tr=p[6].strip(),t=sec(p[7]),start=fl(p[8]),hp=fl(p[11])))
IDX={(r['d'],r['c'],r['k']):r for r in RACES}
HIST=collections.defaultdict(list)
for r in RACES:
    wt=min([h['t'] for h in r['h'] if h['pos']==1 and h['t']] or [None]) if any(h['pos']==1 for h in r['h']) else None
    r['wt']=wt; r['n']=len(r['h'])
    for h in r['h']: HIST[h['n']].append((r['d'],r,h))
BUYUK={'istanbul','ankara','izmir','bursa','adana','kocaeli'}
def feats(name,r):
    me=next(h for h in r['h'] if h['n']==name)
    past=[(d,rr,hh) for d,rr,hh in HIST[name] if d<r['d']]
    F={}
    F['ilk_kosu']=not past
    if past:
        d0,r0,h0=past[-1]
        F['ara']=(r['d']-d0).days
        F['son_sira']=h0['pos'] or 99
        F['son_sira_oran']=(h0['pos'] or r0['n'])/r0['n']
        F['son_fark_sn']=(h0['t']-r0['wt']) if h0['t'] and r0['wt'] else None
        F['kg_fark']=(me['kg']-h0['kg']) if me['kg'] and h0['kg'] else None
        F['jokey_degisti']=me['jk']!=h0['jk']
        F['hp_fark']=(me['hp']-h0['hp']) if me['hp'] is not None and h0['hp'] is not None else None
        F['mesafe_fark']=r['dist']-r0['dist']
        F['pist_degisti']=r['surf']!=r0['surf']
        F['sehir_degisti']=r['c']!=r0['c']
        F['buyukten_kucuge']=r0['c'] in BUYUK and r['c'] not in BUYUK
        F['kucukten_buyuge']=r0['c'] not in BUYUK and r['c'] in BUYUK
        F['son3_en_iyi']=min([(hh['pos'] or 99) for _,_,hh in past[-3:]])
        F['son60_kosu']=sum(1 for d,_,_ in past if (r['d']-d).days<=60)
        F['kariyer_kosu']=len(past)
        F['kariyer_galibiyet']=sum(1 for _,_,hh in past if hh['pos']==1)
        F['ayni_pist_mesafe_galibiyet']=sum(1 for _,rr,hh in past if hh['pos']==1 and rr['surf']==r['surf'] and abs(rr['dist']-r['dist'])<=100)
        F['ayni_pist_mesafe_ilk3']=sum(1 for _,rr,hh in past if (hh['pos'] or 99)<=3 and rr['surf']==r['surf'] and abs(rr['dist']-r['dist'])<=100)
        F['ayni_sehir_galibiyet']=sum(1 for _,rr,hh in past if hh['pos']==1 and rr['c']==r['c'])
        lw=[d for d,_,hh in past if hh['pos']==1]; F['son_galibiyetten_gun']=(r['d']-lw[-1]).days if lw else None
        F['jokey_bu_atla_kazandi']=any(hh['pos']==1 and hh['jk']==me['jk'] for _,_,hh in past)
        F['jokey_daha_once_bindi']=any(hh['jk']==me['jk'] for _,_,hh in past)
    hps=[h['hp'] for h in r['h'] if h['hp'] is not None]
    F['hp_sira']=(sorted(hps,reverse=True).index(me['hp'])+1) if me['hp'] is not None and hps else None
    F['kg_sira']=(sorted([h['kg'] for h in r['h'] if h['kg']],reverse=True).index(me['kg'])+1) if me['kg'] else None
    F['kulvar']=me['start']; F['alan']=r['n']; F['yas']=int(re.match(r'(\d+)',me['age'] or '0')[1] or 0)
    F['apranti']=bool(re.search(r'\+',str(me.get('kg'))))  # yer tutucu
    return F
