exec(open('/home/claude/surp/build.py').read())
import pickle
D=pickle.load(open('ds5.pkl','rb'))
P=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']
# antrenörün ilk koşucu karnesi (yalnız geçmiş)
FIRST=collections.defaultdict(list)
seen=set()
for r in RACES:
    for h in r['h']:
        if h['n'] not in seen:
            FIRST[h['tr']].append((r['d'],h['pos']==1,h['pos'] is not None and h['pos']<=3)); seen.add(h['n'])
by=collections.defaultdict(list)
for x in D: by[x['race']].append(x)
IL=[]
for i,L in by.items():
    for x in L:
        if not x['ilk_kosu']: continue
        r=IDX[(x['d'],x['c'],P[i]['k'])]; me=next(h for h in r['h'] if h['n']==x['name'])
        f=[(w,t3) for d,w,t3 in FIRST[me['tr']] if d<x['d']]
        x['tr_ilk_n']=len(f); x['tr_ilk_w']=sum(w for w,_ in f); x['tr_ilk_t3']=sum(t for _,t in f)
        gs=[y['X_g'] for y in L if y['X_gmiss']<0.5]
        x['galop_var']=x['X_gmiss']<0.5
        x['galop_sira']=(sorted(gs,reverse=True).index(x['X_g'])+1) if x['galop_var'] else None
        x['alan_ilk']=sum(1 for y in L if y['ilk_kosu'])
        IL.append(x)
print(len(IL),'ilk koşucu,',sum(x['win'] for x in IL),'kazanan')
base=sum(x['win'] for x in IL)/sum(x['m'] for x in IL)
def T(lab,f,minn=60):
    S=[x for x in IL if f(x)]
    if len(S)<minn: return print(f"  {lab:46s} (az: {len(S)})")
    w=sum(x['win'] for x in S); em=sum(x['m'] for x in S); ep=sum(x['p'] for x in S)
    print(f"  {lab:46s} {len(S):4d} at kaz {w:3d} (%{100*w/len(S):4.1f}) piyasaya göre {(w/em)/base:4.2f} puana göre {w/ep:4.2f} ort.gny kazananda {np.mean([x['ganyan'] for x in S if x['win']]) if w else 0:.1f}")
print(f"  (piyasa bu grupta {base:.2f} kat isabetli)")
T('galop kaydı var',lambda x:x['galop_var']); T('galop kaydı yok',lambda x:not x['galop_var'])
for a,b in [(1,1),(2,3),(4,99)]: T(f'galop sırası alanda {a}-{b}',lambda x,a=a,b=b:x['galop_sira'] is not None and a<=x['galop_sira']<=b)
for a,b in [(0,0),(1,2),(3,99)]: T(f'antrenörün ilk koşucu galibiyeti {a}-{b}',lambda x,a=a,b=b:a<=x['tr_ilk_w']<=b)
T('antrenör ilk koşucu oranı ≥%10 (5+ deneme)',lambda x:x['tr_ilk_n']>=5 and x['tr_ilk_w']/x['tr_ilk_n']>=0.10)
T('antrenör ilk koşucu ilk3 oranı ≥%35 (5+)',lambda x:x['tr_ilk_n']>=5 and x['tr_ilk_t3']/x['tr_ilk_n']>=0.35)
for a,b in [(0,0.05),(0.05,0.09),(0.09,1)]: T(f'jokey 90 gün oranı {a}-{b}',lambda x,a=a,b=b:a<=x['jokey90']<b)
for a,b in [(1,3),(4,6),(7,99)]: T(f'puan sırası {a}-{b}',lambda x,a=a,b=b:a<=x['rk']<=b)
for a,b in [(1,2),(3,5),(6,99)]: T(f'alandaki ilk koşucu sayısı {a}-{b}',lambda x,a=a,b=b:a<=x['alan_ilk']<=b)
T('İngiliz',lambda x:x['breed']=='I'); T('Arap',lambda x:x['breed']=='A')
for a,b in [(1,4),(5,8),(9,99)]: T(f'kulvar {a}-{b}',lambda x,a=a,b=b:x.get('kulvar') and a<=x['kulvar']<=b)
for a,b in [(2,2),(3,99)]: T(f'yaş {a}-{b}',lambda x,a=a,b=b:a<=x['yas']<=b)
pickle.dump(IL,open('ilk.pkl','wb'))
