import sys, os, re, pickle, math, collections, datetime as dt, numpy as np
sys.path.insert(0,'/home/claude/atyarisi')
from app.tjk import csvparse
# 1) yıllık sonuçlar (yil.txt): koşu -> atlar (ad, sıra, derece sn)
def sec(t):
    m=re.match(r'(\d+)\.(\d+)\.(\d+)',t or '')
    return int(m[1])*60+int(m[2])+int(m[3])/100 if m else None
RACES=[]; cur=None; R=None
for ln in open('/home/claude/atyarisi/engine/yil.txt',encoding='utf-8'):
    ln=ln.rstrip('\n')
    if ln.startswith('#'): d,c=ln[1:].split('|'); cur=(dt.date.fromisoformat(d),c); continue
    if ln.startswith('R|'):
        f=ln.split('|'); R=dict(d=cur[0],c=cur[1],k=int(f[1]),typ=f[2],dist=int(f[3] or 0),surf=f[4],h=[]); RACES.append(R); continue
    p=ln.split('|')
    if len(p)<13 or R is None: continue
    R['h'].append(dict(n=csvparse.norm(p[0].strip().upper()),pos=int(p[2]) if p[2].isdigit() else None,t=sec(p[7]),age=p[3]))
WINS=collections.defaultdict(list); HIST=collections.defaultdict(list)
for i,r in enumerate(RACES):
    wt=[h['t'] for h in r['h'] if h['pos']==1]
    r['wt']=wt[0] if wt else None
    for h in r['h']:
        HIST[h['n']].append((r['d'],i))
        if h['pos']==1: WINS[h['n']].append(r['d'])
def kolon(name,day,back=120,last=4):
    """Atın son koşularında, o koşudan SONRA (bugünden önce) kazanan rakiplerinin önünde ya da 0,6 sn içinde bitirmesi."""
    out=[]
    past=[(d,i) for d,i in HIST.get(name,[]) if d<day and (day-d).days<=back][-last:]
    for d,i in past:
        r=RACES[i]; me=[h for h in r['h'] if h['n']==name]
        if not me or me[0]['pos'] is None: continue
        me=me[0]
        for h in r['h']:
            if h['n']==name or h['pos'] is None: continue
            later=[w for w in WINS.get(h['n'],[]) if d<w<day]
            if not later: continue
            if me['pos']<h['pos']: rel='önünde'
            elif me['t'] and h['t'] and me['t']-h['t']<=0.6: rel=f"{me['t']-h['t']:.1f} sn arkasında"
            else: continue
            out.append(dict(d=d,c=r['c'],k=r['k'],rakip=h['n'],rel=rel,sonra=later[0],mypos=me['pos'],rpos=h['pos']))
    return out
pickle.dump((RACES,WINS,HIST),open('yil.pkl','wb'))
