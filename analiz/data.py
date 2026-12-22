import json, re, collections, datetime as dt, pickle, math
V=json.load(open('/tmp/claude-tool-results/9aaad6f2-f046-5768-820e-7921ea05243a/toolu_01Y53q6yPnz8VSmbhJbuV6A3-41307bff.txt'))['values'][1:]
SL={'Adana':'adana','İzmir':'izmir','İstanbul':'istanbul','Bursa':'bursa','Ankara':'ankara','Şanlıurfa':'sanliurfa','Elazığ':'elazig','Diyarbakır':'diyarbakir','Kocaeli':'kocaeli','Antalya':'antalya'}
def f(x):
    try: return float(str(x).replace(',','.'))
    except: return None
# yil.txt: results with hp, kg, pos
Y={}; J=collections.defaultdict(list); H=collections.defaultdict(list); cur=None; R=None
for l in open('/home/claude/atyarisi/engine/yil.txt',encoding='utf-8'):
    l=l.rstrip('\n')
    if l.startswith('#'): d,c=l[1:].split('|'); cur=(dt.date.fromisoformat(d),c); continue
    if l.startswith('R|'):
        _,k,ty,dist,surf,irk=l.split('|'); R=dict(k=int(k),type=ty,dist=int(dist or 0),surf=surf,irk=irk,n=0); continue
    p=l.split('|')
    if len(p)<13: continue
    nm,no,pos,age,kg,jok,trn,der,st,fark,gc,hp,hid=p
    pos=int(pos) if pos.isdigit() else None
    Y[(cur[0],cur[1],R['k'],nm)]=dict(jok=jok.split(' AP')[0].strip(),hp=f(hp),kg=f(kg.split('+')[0]),pos=pos,no=no,type=R['type'],dist=R['dist'],surf=R['surf'],irk=R['irk'])
    H[nm].append((cur[0],pos,cur[1],R['dist'],R['surf']))
    J[jok.split(' AP')[0].strip()].append((cur[0],pos==1))
for v in H.values(): v.sort(key=lambda x:x[0])
# group AP rows into races
races=collections.defaultdict(list)
for r in V:
    r=r+['']*11
    if not r[0] or r[1] not in SL: continue
    try: d=dt.date.fromisoformat(r[0])
    except: continue
    races[(d,SL[r[1]],int(r[2]))].append(dict(no=r[3],nm=r[4].strip().upper(),puan=f(r[5]),galop=f(r[8]),fin=r[10].strip()))
out=[]
for key,rs in races.items():
    d,c,k=key
    wins=[x for x in rs if x['fin']=='1']
    if len(wins)!=1 or len(rs)<3: continue
    rows=[]
    for x in rs:
        if x['fin'].lower().startswith('ko') or x['puan'] is None: continue
        y=Y.get((d,c,k,x['nm']))
        hist=[h for h in H.get(x['nm'],[]) if h[0]<d]
        jk=y['jok'] if y else ''
        jl=[w for (dd,w) in J.get(jk,[]) if 0<(d-dd).days<=90]
        rows.append(dict(x, jrate=(sum(jl)+0.09*10)/(len(jl)+10), surf=y['surf'] if y else '', hp=y['hp'] if y else None, kg=y['kg'] if y else None, hist=hist, inyil=y is not None,
                         type=y['type'] if y else '', dist=y['dist'] if y else 0))
    if len(rows)>=3 and sum(r['fin']=='1' for r in rows)==1:
        out.append(dict(date=d,city=c,k=k,rows=rows))
pickle.dump(out,open('races.pkl','wb'))
print(len(out),'koşu', sum(len(r['rows']) for r in out),'at', 'yil eşleşen', sum(x['inyil'] for r in out for x in r['rows']))
print(min(r['date'] for r in out), max(r['date'] for r in out))
