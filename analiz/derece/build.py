import pickle,collections,datetime as dt,re,numpy as np
def t2s(t):
    m=re.match(r"^(\d+)[.:](\d\d)[.,](\d\d)$",(t or '').strip()); return int(m[1])*60+int(m[2])+int(m[3])/100 if m else None
H=collections.defaultdict(list); cur=R=None
for ln in open('/home/claude/atyarisi/engine/yil.txt',encoding='utf-8'):
    ln=ln.rstrip('\n')
    if ln.startswith('#'): d,c=ln[1:].split('|'); cur=(dt.date.fromisoformat(d),c); continue
    if ln.startswith('R|'): f=ln.split('|'); R=(int(f[3] or 0),f[4]); continue
    p=ln.split('|')
    if len(p)<13 or not cur or not R: continue
    t=t2s(p[7])
    if t: H[p[0].strip().upper()].append((cur[0],cur[1],R[0],R[1],t))
D=pickle.load(open('/home/claude/surp/ds5.pkl','rb'))
for x in D:
    h=[e for e in H.get(x['name'].strip().upper(),[]) if e[0]<x['d'] and e[2]==x['dist'] and e[3]==x['surf']]
    x['bt']=min(e[4] for e in h) if h else None
    x['bt_c']=min((e[4] for e in h if e[1]==x['c']),default=None)
    x['bt_n']=len(h)
G=collections.defaultdict(list)
for x in D: G[x['race']].append(x)
for L in G.values():
    for key in ('bt','bt_c'):
        v=[x[key] for x in L if x[key] is not None]
        for x in L:
            if len(v)>=3 and x[key] is not None:
                sd=np.std(v) or 1; x[key+'_z']=(np.median(v)-x[key])/sd
                x[key+'_rk']=1+sum(1 for y in v if y<x[key])
            else: x[key+'_z']=None; x[key+'_rk']=None
    kgs=[float(str(x.get('kg_ort_fark') or 0)) for x in L]
pickle.dump(D,open('ds6.pkl','wb'))
print(len(D),'bt var',sum(x['bt'] is not None for x in D),'bt_z var',sum(x['bt_z'] is not None for x in D))
print({k:D[0].get(k) for k in ('kg_fark','kg_ort_fark','kg_sira')})
