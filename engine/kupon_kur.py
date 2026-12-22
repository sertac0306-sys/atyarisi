# Kupon kurucu (sabah kuralları: 156/178 tek, yasaklar, 164 şekil, 107 eküri, 151 tek kaçak, 130/177 start riski)
import json,pickle,sys,os,datetime as dt,re
DAY=dt.date.fromisoformat(os.environ['KUPON_DAY']) if os.environ.get('KUPON_DAY') else dt.date.today()
R=pickle.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'races.pkl'),'rb'))
HIST={}
for r in R:
    for h in r['h']: HIST.setdefault(h['id'],[]).append((r['date'],r['dist'],h['gc'],h['pos']))
def boy(s):
    s=(s or '').lower().replace(',','.')
    m=re.search(r'([\d.]+)\s*boy',s)
    if m: return float(m.group(1))
    m=re.search(r'([\d.]+)\s*metre',s)
    return float(m.group(1))/2.5 if m else 0
def start_risk(hid,dist):
    L=[x for x in HIST.get(hid,[]) if x[0]<DAY][-3:]
    mx=max([boy(x[2]) for x in L],default=0)
    thr=3 if dist<=1300 else (2 if dist<=1700 else 3.0001)
    return mx>=thr, mx
def last_gap(hid):
    L=[x for x in HIST.get(hid,[]) if x[0]<DAY and x[3] is not None]
    return (DAY-L[-1][0]).days if L else None
# MA 204 (14.12): sürpriz kurgusu – 4 atlı ayak = modelin ilk 2 atı + 2 sürpriz, 3 atlı = ilk 2 + 1 sürpriz (tek = favori)
KURGU={}  # MA 204 KALDIRILDI (Sertaç 14.12 19:57: kupon kurgusunda düne dönüş)
# MA 164 + MA 205: şehir kupon şekli (tek hariç ayak genişlikleri)
SHAPES={'antalya':[3,3,3,3,3],'izmir':[4,4,4,3,3],'kocaeli':[4,4,4,3,3],'sanliurfa':[4,3,3,2,2],'elazig':[4,3,3,2,2],'diyarbakir':[4,3,3,2,2]}  # MA 164 (13.12 hali); MA 205/207 KALDIRILDI 14.12 19:57
def shape_for(city): return SHAPES.get(city,[4,4,3,3,2])
def surpriz_sec(ordr,A,W,how):
    if W<=2 or not how: return None
    base=ordr[:2]; rest=ordr[2:]; d={a['no']:(a.get('derece') if a.get('derece') is not None else -9) for a in A}; s={a['no']:(a.get('sinif') or 0) for a in A}
    if how=='3. at + derece': cand=rest[:1]+sorted(rest[1:],key=lambda n:-d.get(n,-9))
    elif how=='en iyi derece': cand=sorted(rest,key=lambda n:-d.get(n,-9))
    elif how=='sınıftan inen': cand=sorted(rest,key=lambda n:(-float(s.get(n,0)>0),rest.index(n)))
    else: return None
    return base+cand[:W-2]
def build(out,prog,ap,bilgi,legs,shape,use_payak=False,pmap=None,erk=None,label='',city=None):
    K=out['kosular']; EK=bilgi.get('ekuri',{}); KM=set(bilgi.get('kosmaz',[]))
    PR={};k=None
    for line in open(prog):
        x=line.rstrip('\n').split('|')
        if x[0]=='R': k=x[1]; PR[k]={'type':x[2],'dist':int(x[3] or 0),'h':{}}; continue
        PR[k]['h'][x[1]]={'nm':x[0],'id':x[8],'age':x[2]}
    info={};cand=[];A_all={}
    for k in legs:
        k=str(k); A=[a for a in K[k]['atlar'] if f"{k}-{a['no']}" not in KM]; A_all[k]=A
        P={a['no']:(pmap[k][a['no']] if pmap else a['p']) for a in A}
        order=sorted(P,key=lambda n:-P[n]); f=order[0]; gap=P[f]-P[order[1]]
        st={n:(ap.get(k,{}).get(n) or {}).get('stil') for n in P}; nk=sum(1 for s in st.values() if s=='Önde')
        typ=PR[k]['type'].upper().replace('İ','I'); dist=PR[k]['dist']; hid=PR[k]['h'][f]['id']
        ban=[]
        if P[f]<0.25: ban.append('178 favori şansı <%25')
        if gap<0.02: ban.append('156 fark <2 puan')
        if last_gap(hid) is None: ban.append('163 ilk koşu')
        if 'HANDIKAP' in typ and re.search(r'HANDIKAP 1[5-7]',typ): ban.append('167 Handikap 15-17')
        if 'HANDIKAP' in typ and 'DIŞI' in PR[k]['type'].upper(): ban.append('167 dişi handikap')
        if 'SATIŞ' in PR[k]['type'].upper() or 'SATIS' in typ: ban.append('satış')
        g=last_gap(hid)
        if g is not None and g>=60: ban.append(f'142/166 {g} gün ara')
        if nk>=3 and st.get(f)=='Önde': ban.append('75/b 3+ kaçak, favori kaçak')
        if nk==1 and st.get(f)=='Geride': ban.append('149 tek kaçak, favori geriden')
        sr,mx=start_risk(hid,dist)
        if sr: ban.append(f'130/177 start riski ({mx:g} boy)')
        if out.get('tek_yasak') and str(k) in [str(x) for x in out['tek_yasak']]: ban.append('188/189')
        lone=[n for n in P if st.get(n)=='Önde'] if nk==1 else []
        info[k]=dict(P=P,order=order,fav=f,gap=gap,ban=ban,lone=lone[0] if lone else None,
                     pay={a['no']:(P[a['no']]*(a.get('p_ayak') or a['p'])/a['p'] if a['p'] else P[a['no']]) for a in A})
    ok=[k for k in info if not info[k]['ban']]
    # MA 229 (18.12, Kural 1, yalnız Antalya): tek ancak model favorisi ≥%40 VE aynı atın AGF'si ≥%30 ise.
    # Uyan ayak yoksa yasaksız ayaklardan model favorisinin AGF'si en yüksek olan ayak tek olur (at yine model favorisi).
    if (city or '').lower()=='antalya' and ok and '229' not in os.environ.get('CANLI_OFF',''):
      if True:
        AG={k:{a['no']:(a.get('agf') or 0) for a in A_all[k]} for k in ok}
      if all(sum(AG[k].values())>0 for k in ok):  # AGF yoksa kural uygulanmaz
          def _af(k):
              t=sum(AG[k].values()) or 1; return AG[k].get(info[k]['fav'],0)/t*100
          el=[k for k in ok if info[k]['P'][info[k]['fav']]>=0.40 and _af(k)>=30]
          for k in ok:
              if k not in el: info[k].setdefault('k229',f"229 şart dışı (model %{info[k]['P'][info[k]['fav']]*100:.0f}, AGF %{_af(k):.0f})")
          ok=el or [max(ok,key=_af)]
    if ok: tek=max(ok,key=lambda k:(info[k]['P'][info[k]['fav']],info[k]['gap'])); zayif=False
    else: tek=max(info,key=lambda k:info[k]['gap']); zayif=True
    rest=sorted([k for k in info if k!=tek],key=lambda k:info[k]['P'][info[k]['fav']])
    W=dict(zip(rest,sorted(shape,reverse=True)))
    legsout={};notes={}
    for k in info:
        I=info[k]
        if k==tek: legsout[k]=[I['fav']]; continue
        ordr=sorted(I['P'],key=lambda n:-(I['pay'][n] if use_payak else I['P'][n]))
        sel=[];eks=[set(v) for v in EK.get(k,[])] if isinstance(EK.get(k),list) and EK.get(k) and isinstance(EK[k][0],list) else ([set(EK[k])] if EK.get(k) else [])
        sp_=surpriz_sec(ordr,A_all[k],W[k],KURGU.get(city)) if city else None
        if sp_: ordr=sp_+[n for n in ordr if n not in sp_]
        for n in ordr:
            if len(sel)>=W[k]: break
            if any(n in e and any(s in e for s in sel) for e in eks): continue
            sel.append(n)
        if I['lone'] and I['lone'] not in sel:
            notes[k]=f"151 tek kaçak {I['lone']} son atın ({sel[-1]}) yerine"; sel[-1]=I['lone']
        legsout[k]=sel
    cov=1.0
    for k in info: cov*=sum(info[k]['P'][n] for n in legsout[k])
    dikkat={k:[(a['no'],a['ad'],a['dikkat']) for a in K[k]['atlar'] if a.get('dikkat') and a['no'] not in legsout[k]] for k in info}
    return dict(dikkat={k:v for k,v in dikkat.items() if v},label=label,tek=tek,zayif=zayif,legs={k:legsout[k] for k in [str(x) for x in legs]},info=info,notes=notes,cov=cov,W=W)

# ---- MA 211 (15.12, Sertaç): İZMİR = 19.11 (208.073 TL) motoruna dönüş ----
# p = puan^1,3 (At Puanları puanı; MA kuralları yok), favori tavanı %30 (su doldurma), 288 kombinasyon / 360 TL,
# tam 1 tek, diğer ayaklar en az 2 at; ayak genişlikleri kapsama çarpımını en yükseğe çıkaracak şekilde seçilir.
SU_CITIES={'izmir':dict(budget=288,cap=0.30,a=1.3,maxw=8,min13=4)}
def build_su(out,ap,legs,bilgi=None,budget=288,cap=0.30,a=1.3,maxw=8,min13=4):
    import itertools,math
    K_=out['kosular']; KM=set((bilgi or {}).get('kosmaz',[]))
    L=[str(k) for k in legs]; P={}
    for k in L:
        nos=[x['no'] for x in K_[k]['atlar'] if f"{k}-{x['no']}" not in KM]
        q={n:max(((ap.get(k,{}) or {}).get(n) or {}).get('puan') or 0,0.5)**a for n in nos}; s=sum(q.values())
        order=sorted(nos,key=lambda n:-q[n]); ps=[q[n]/s for n in order]
        if cap: ps=[min(p,cap) for p in ps]; t=sum(ps); ps=[p/t for p in ps]
        P[k]=(order,ps)
    best=None
    for t in L:
        rest=[k for k in L if k!=t]
        rng=[range(max(2,min13 if (min13 and len(P[k][0])>=13) else 2),min(len(P[k][0]),maxw)+1) for k in rest]
        for ws in itertools.product(*rng):
            if math.prod(ws)>budget: continue
            cov=P[t][1][0]*math.prod(sum(P[k][1][:w]) for k,w in zip(rest,ws))
            if best is None or cov>best[0]: best=(cov,t,dict(zip(rest,ws)))
    cov,t,W=best; lg={t:P[t][0][:1]}; lg.update({k:P[k][0][:w] for k,w in W.items()})
    info={k:dict(order=P[k][0],P=dict(zip(*P[k]))) for k in L}
    return dict(tek=t,legs={k:lg[k] for k in L},cov=cov,info=info,komb=math.prod(len(v) for v in lg.values()),motor="MA 211 su doldurma (19.11)")

# ---- MA 212 (Sertaç 15.12 12:45): İzmir puan çarpanları ----
IZM_CARPAN=dict(ara60=0.6,izmir_ilk=0.7,pist_degisti=0.7,derece1=1.1)  # derece1: MA 213 (Sertaç 15.12 12:52)
def izm_carpan(day,prog_path,races_path=None):
    """{(koşu,no): çarpan}. day 'YYYY-MM-DD'; prog_path tjk_program.js çıktısı (R|k|tür|mesafe|pist|ırk satırları)."""
    import pickle,datetime,os,re
    d=datetime.date.fromisoformat(day)
    RA=pickle.load(open(races_path or os.path.join(os.path.dirname(os.path.abspath(__file__)),'races.pkl'),'rb'))
    last={}; izm=set()
    for r in sorted(RA,key=lambda r:(r['date'],r['k'])):
        if r['date']>=d: continue
        for h in r['h']:
            last[h['id']]=(r['date'],r['surf'],h.get('pos'))
            if r['city']=='izmir': izm.add(h['id'])
    # MA 213: aynı mesafe (±100 m) + pistteki son 4 koşunun en iyi derece z'si koşuda 1. olan at ×1,1
    import statistics as _st, collections as _co
    T=_co.defaultdict(list); runs=_co.defaultdict(list)
    for r in RA:
        if r['date']>=d: continue
        for h in r['h']:
            if h.get('t') and h['t']>20: T[(r['city'],r['dist'],r['surf'],r.get('irk'))].append(h['t'])
    SD={k:(_st.mean(v),_st.pstdev(v) or 1) for k,v in T.items() if len(v)>=30}
    for r in sorted(RA,key=lambda r:(r['date'],r['k'])):
        if r['date']>=d: continue
        s_=SD.get((r['city'],r['dist'],r['surf'],r.get('irk')))
        for h in r['h']:
            if s_ and h.get('t') and h['t']>20: runs[h['id']].append((r['dist'],r['surf'],(s_[0]-h['t'])/s_[1]))
    Z={}; cur=None
    for ln in open(prog_path,encoding='utf-8'):
        f=ln.rstrip('\n').split('|')
        if f[0]=='R': cur=f[1]; dist=int(f[3]); sf=f[4]; continue
        if cur is None or len(f)<9: continue
        zs=[z for (dd,ss,z) in runs.get(f[8],[]) if abs(dd-dist)<=100 and ss==sf][-4:]
        if zs: Z.setdefault(cur,{})[f[1]]=max(zs)
    BEST={k:max(v,key=v.get) for k,v in Z.items() if v}
    M={}; cur=None; surf=None
    for ln in open(prog_path,encoding='utf-8'):
        f=ln.rstrip('\n').split('|')
        if f[0]=='R': cur=f[1]; surf=f[4]; continue
        if cur is None or len(f)<9: continue
        hid=f[8]; m=1.0; why=[]
        if BEST.get(cur)==f[1]: m*=IZM_CARPAN['derece1']; why.append('aynı mesafe/pist derecesi koşuda 1.')
        if hid in last:
            ld,ls,lpos=last[hid]
            if lpos==1: m*=0.85; why.append('MA 226 son koşuyu kazandı')
            elif isinstance(lpos,int) and 2<=lpos<=6: m*=1.10; why.append('MA 226 son koşuda %d.'%lpos)
            if (d-ld).days>=60: m*=IZM_CARPAN['ara60']; why.append('ara 60+')
            if hid not in izm: m*=IZM_CARPAN['izmir_ilk']; why.append('İzmir ilk koşu')
            if ls!=surf: m*=IZM_CARPAN['pist_degisti']; why.append('pist değişti')
        if m!=1.0: M[(cur,f[1])]=(m,why)
    return M
_build_su_211=build_su
def build_su(out,ap,legs,bilgi=None,carpan=None,**kw):
    """MA 212: carpan={(k,no):(m,neden)} puan^a'ya çarpılır (İzmir). carpan yoksa MA 211 ile aynı."""
    if carpan:
        import copy
        ap=copy.deepcopy(ap); a=kw.get('a',1.3)
        for (k,n),(m,_) in carpan.items():
            d=ap.setdefault(k,{}).setdefault(n,{})
            p=max(d.get('puan') or 0,0.5)
            d['puan']=p*(m**(1/a))   # puan^a × m
    r=_build_su_211(out,ap,legs,bilgi,**kw)
    if carpan: r['motor']="MA 213 su doldurma (19.11) + İzmir çarpanları (212+213)"; r['carpan']={f"{k}-{n}":v for (k,n),v in carpan.items() if k in r['legs']}
    return r
