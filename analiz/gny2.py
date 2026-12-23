import sys, os, pickle, numpy as np
sys.path.insert(0,'/home/claude/atyarisi'); from app.tjk import csvparse
R=pickle.load(open('races.pkl','rb')); R=[r for r in R if sum(x['inyil'] for x in r['rows'])>=0.9*len(r['rows'])]
O=pickle.load(open('oof.pkl','rb'))
GN={}
for fn in os.listdir('csv'):
    day,c=fn[:-4].split('_'); t=open('csv/'+fn,encoding='utf-8',errors='replace').read()
    try: cd=csvparse.parse(t,'results')
    except Exception: continue
    for rc in cd.races:
        GN[(day,c,rc.no)]={csvparse.norm(csvparse.split_name(a.name)[0]):a.ganyan for a in rc.runners}
rows=[];miss=0
for d,r in zip(O,R):
    m=GN.get((d['date'].isoformat(),d['city'],d['k']))
    if not m: miss+=1; continue
    g=[m.get(csvparse.norm(x['nm'])) for x in r['rows']]
    if g[d['y']] is None or sum(x is None for x in g)>1: miss+=1; continue
    g=[x if x else 99 for x in g]
    rk=list(np.argsort(-d['p'])).index(d['y']); mr=list(np.argsort(g)).index(d['y'])
    rows.append((g[d['y']],rk,mr,len(g)))
print('ganyanı bilinen koşu',len(rows),'eşleşmeyen',miss)
pickle.dump(rows,open('gnyrows.pkl','wb'))
bands=[(0,3),(3,5),(5,8),(8,12),(12,20),(20,999)]
print('kazananın ganyanı | koşu | bizim 1. | ilk 2 | ilk 3 | ilk 4 | ilk 5 || ganyan sırası ilk 3 | ilk 4')
for lo,hi in bands:
    s=[x for x in rows if lo<=x[0]<hi]
    if not s: continue
    f=lambda k,i=1:100*sum(1 for x in s if x[i]<k)/len(s)
    print(f'{lo:>4}-{hi if hi<999 else "+":<4} | {len(s):4d} | %{f(1):4.0f} | %{f(2):4.0f} | %{f(3):4.0f} | %{f(4):4.0f} | %{f(5):4.0f} || %{f(3,2):4.0f} | %{f(4,2):4.0f}')
