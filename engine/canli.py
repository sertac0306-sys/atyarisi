# -*- coding: utf-8 -*-
"""Canlı olasılık motoru (Model Ayarları 202, 201, 170, 171, 174, 182, 184, 185, 188, 189, 190, 191, 199).
Kullanım (paket klasöründe):
  python3 canli.py --date 2026-12-12 --city istanbul --prog prog.txt --ap ap.json [--agf agf.json] [--pist Normal] [--out out.json]
prog.txt: 'R|koşu|tür|mesafe|pist(Kum/Çim/Sentetik)|irk(A/I)' satırı, ardından her at 'ad|no|yaş(4y d e)|kilo|jokey|antrenör|kulvar|HP|AtId|K(koşmaz ise)'.
ap.json : {"koşu": {"no": {"puan": 112, "galop": 64, "stil": "Önde|Takip|Geride|null"}}}  (At Puanları F, I ve H'deki stil kalıbı)
agf.json: {"koşu": {"no": 23.87}}  (tjk.org AGF yüzdesi; eküri ortağı aynı değeri alabilir)
Çıktı: her koşu için atların son olasılığı p (kupon ayakları için) ve q_tek (MA 182, tek seçimi için), uygulanan çarpanlar ve tek yasağı bayrakları.
"""
import argparse, json, math, re, os, sys, pickle, collections, statistics, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
ap_ = argparse.ArgumentParser()
ap_.add_argument('--date', required=True); ap_.add_argument('--city', required=True)
ap_.add_argument('--prog', required=True); ap_.add_argument('--ap', required=True)
ap_.add_argument('--agf'); ap_.add_argument('--bilgi'); ap_.add_argument('--galop'); ap_.add_argument('--pist', default='Normal'); ap_.add_argument('--out')
A = ap_.parse_args()
DAY = dt.date.fromisoformat(A.date); CITY = A.city.lower()
# MA 215 (Sertaç 15.12 13:35): şartlı + 1800 m ve üstü, galop son 400 koşuda ilk 2 → ×1,20. Şehirler: C215
C215 = {'adana'}; G215_M = 1.20; G215_TOP = {}
C216 = {'adana'}  # MA 216 yalnız Adana
C217 = {'antalya'}  # MA 217 Antalya: derece 1. ×1,20 + kilo +2 ×1,10 (Sertaç 15.12 14:23)
if '217' in os.environ.get('CANLI_ON', '').split(','): C217.add(CITY)
if '217' in os.environ.get('CANLI_OFF', '').split(','): C217.discard(CITY)
P217 = set(os.environ.get('CANLI_217', 'd,k').split(','))  # test: hangi parçalar
C218 = {'istanbul'}  # MA 218 İstanbul (Sertaç 15.12 19:09 canlı)
if '218' in os.environ.get('CANLI_ON', '').split(','): C218.add(CITY)
if '218' in os.environ.get('CANLI_OFF', '').split(','): C218.discard(CITY)
P218 = {x.split('=')[0]: float(x.split('=')[1]) for x in os.environ.get('CANLI_218', 'dA=1.25,dI=1.1,hag=0.85,Hm2=1.15').split(',') if '=' in x}  # test: parça=çarpan
if '215' in os.environ.get('CANLI_ON', '').split(','): C215.add(CITY)  # test anahtarı
# MA 221 (Sertaç 17.12 'hepsine evet'): handikap + İngiliz + aynı mesafe/pist derecesi koşuda 1. → ×1,30 (İstanbul, Kocaeli).
# İstanbul'da bu atlara MA 218 İngiliz derece ×1,10 YERİNE uygulanır (toplam ×1,30, üst üste binmez).
C221 = {'istanbul', 'kocaeli'}; M221 = 1.30
# MA 222 (Sertaç 17.12): şartlı + Arap + galop son 400 koşuda 1. → ×1,50 (yalnız Ankara; --galop dosyası gerekir)
C222 = {'ankara'}; M222 = 1.50
# MA 226 (Sertaç 18.12 15:20 'kesin düzeltelim'): son koşu formu – son koşuyu kazanan ×0,85, son koşuda 2-6. ×1,10 (tüm şehirler; İzmir'de kupon_kur.izm_carpan)
M226_KAZ = 0.85; M226_PLASE = 1.10
C226_OFF = '226' in os.environ.get('CANLI_OFF', '').split(',')
for _x, _c in (('221', C221), ('222', C222)):
    if _x in os.environ.get('CANLI_OFF', '').split(','): _c.discard(CITY)
    if _x in os.environ.get('CANLI_ON', '').split(','): _c.add(CITY)
GAL = json.load(open(A.galop)) if getattr(A, 'galop', None) and os.path.exists(A.galop) else {}
GSTD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'galop_std.json'))) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'galop_std.json')) else {}

# ---------------- şehir modeli (MA 170) ----------------
src = open('feat.py').read().replace("pickle.dump((data,FN),open('data.pkl','wb')); print(len(data))", "")
with open(os.devnull, 'w') as dn:
    _o = sys.stdout; sys.stdout = dn
    try: exec(src)
    finally: sys.stdout = _o
bG, res = pickle.load(open('models.pkl', 'rb'))
TB = pickle.load(open('tempo_tables.pkl', 'rb'))
TABLES = pickle.load(open('tables.pkl', 'rb')); CH = pickle.load(open('ch.pkl', 'rb'))

def capn(d, cap=0.6):
    s = sum(d.values()) or 1; d = {h: v / s for h, v in d.items()}
    for _ in range(6):
        m = max(d, key=d.get)
        if d[m] <= cap + 1e-9: break
        ex = d[m] - cap; rest = 1 - d[m]; d = {h: (cap if h == m else v + ex * v / rest) for h, v in d.items()}
    return d

def load_prog(fn):
    R = []; cur = None
    for line in open(fn, encoding='utf-8'):
        f = line.rstrip('\n').split('|')
        if not f or not f[0]: continue
        if f[0] == 'R':
            cur = dict(k=int(f[1]), type=f[2], dist=int(f[3]), surf=f[4], irk=f[5] if len(f) > 5 else '', city=CITY, h=[]); R.append(cur); continue
        f += [''] * (10 - len(f))
        nm, no, age, kg, jok, trn, st, hp, hid, ko = f[:10]
        if ko.strip().upper().startswith('K'): continue
        kg = kg.replace('Fazla Kilo', '')
        kgv = float(kg.split('+')[0].replace(',', '.')) + (float(kg.split('+')[1]) if '+' in kg and kg.split('+')[1] else 0)
        st = (re.match(r'\d+', st) or [''])[0]; hp = (re.match(r'\d+', hp) or [''])[0]
        cur['h'].append(dict(nm=nm, no=no, age=age, kg=kgv, jok=jok.replace(' APApranti', ' AP').replace(' AP', ' APApranti'), trn=trn,
                             st=float(st) if st else None, hp=float(hp) if hp else None, id=hid))
    return R

GENEL_MODEL = {'adana'}
def model(R, coef=None):
    bc = bG if CITY in GENEL_MODEL else res.get(CITY, (bG, 0))[0]; out = {}
    if coef is not None: bc = coef
    for r in R:
        n = len(r['h']); c = cls(r['type'])
        hps = [h['hp'] for h in r['h'] if h['hp']]; hm = np.mean(hps) if hps else 0
        hs = np.std(hps) if len(hps) > 1 and np.std(hps) > 0 else 1
        kgs = np.mean([h['kg'] for h in r['h']]); X = []
        for h in r['h']:
            H = [e for e in hist[h['id']] if e['date'] < DAY]; np_ = len(H); last = H[-1] if H else None
            ara = (DAY - last['date']).days if last else 0
            sp = [e['spd'] for e in H[-3:] if e['spd'] is not None]
            same = [e for e in H if e['city'] == r['city'] and e['surf'] == r['surf'] and abs(e['dist'] - r['dist']) <= 100]
            top3 = (sum(1 for e in same if e['pos'] and e['pos'] <= 3) + 0.3 * 2) / (len(same) + 2)
            wins = sum(1 for e in H if e['pos'] == 1)
            ag = re.match(r'(\d+)', h['age']); ag = int(ag.group(1)) if ag else 4
            X.append([math.log1p(np_), np_ == 0, math.log1p(ara) / 5 if last else 0, ara >= 60,
                      (last['pos'] / last['n']) if last and last['pos'] else 0.5,
                      np.mean([e['pos'] / e['n'] for e in H[-3:] if e['pos']]) if H and any(e['pos'] for e in H[-3:]) else 0.5,
                      (wins + 0.1) / (np_ + 1), (last['fark'] if last else 5) / 5,
                      max(sp) if sp else 0, not sp, ((h['hp'] - hm) / hs) if h['hp'] else 0, (h['kg'] - kgs) / 2,
                      (h['st'] or n / 2) / n, rate(jk[h['jok']], DAY), rate(tr[h['trn']], DAY), top3,
                      (c - last['cls']) if last else 0, (ag - 4) / 2])
        X = np.array(X, dtype=float)
        if coef is not None and len(coef) == 20:  # MA 228: handikapta HP z ve kilo farkı ayrı katsayı
            _h = 1.0 if 'HANDIKAP' in r['type'].upper().replace('İ', 'I') else 0.0
            X = np.column_stack([X, X[:, 10] * _h, X[:, 11] * _h])
        if coef is not None: X = (X - MU227) / SD227
        u = X @ bc; u -= u.max(); p = np.exp(u); p /= p.sum()
        out[r['k']] = {h['no']: float(q) for h, q in zip(r['h'], p)}
    return out

# ---------------- MA 174 özellikleri (ft.py'den) ----------------
ALL = sorted(races, key=lambda r: (r['date'], r['city'], r['k']))
def jn(s): return (s or '').split(' AP')[0].strip()
win_t = collections.defaultdict(list)
for r in ALL:
    for h in r['h']:
        if h['pos'] == 1 and h.get('t'): win_t[(r['city'], r['surf'], r['dist'])].append(h['t'])
STD = {k: statistics.median(v) for k, v in win_t.items() if len(v) >= 8}
dayv = collections.defaultdict(list)
for r in ALL:
    k = (r['city'], r['surf'], r['dist']); w = [h for h in r['h'] if h['pos'] == 1 and h.get('t')]
    if k in STD and w: dayv[(r['date'], r['city'], r['surf'])].append((STD[k] - w[0]['t']) / r['dist'] * 1000)
DV = {k: statistics.median(v) for k, v in dayv.items() if len(v) >= 3}
HIST = collections.defaultdict(list); JOK = collections.defaultdict(list); TRN = collections.defaultdict(list)
LASTKG = {}; LASTDATE = {}; TRACK = collections.defaultdict(list)
for r in ALL:
    k = (r['city'], r['surf'], r['dist']); n = len(r['h'])
    for h in r['h']:
        fig = None
        if k in STD and h.get('t'): fig = (STD[k] - h['t']) / r['dist'] * 1000 - DV.get((r['date'], r['city'], r['surf']), 0)
        HIST[h['id']].append((r['date'], fig, h['pos'], n, {x['id']: x['pos'] for x in r['h'] if x['id'] != h['id']}))
        JOK[jn(h['jok'])].append((r['date'], h['pos'] == 1)); TRN[h['trn']].append((r['date'], h['pos'] == 1))
        if r['date'] < DAY:
            LASTKG[h['id']] = h['kg']; LASTDATE[h['id']] = r['date']
            TRACK[h['id']].append((r['city'], r['surf'], r['dist'], h['pos']))
Z217 = collections.defaultdict(list)
if CITY in C217 or CITY in C218 or CITY in C221:
    _tt = collections.defaultdict(list)
    for _r in ALL:
        if _r['date'] < DAY:
            for _h in _r['h']:
                if _h.get('t') and _h['t'] > 20: _tt[(_r['city'], _r['dist'], _r['surf'], _r.get('irk'))].append(_h['t'])
    _sd = {k_: (statistics.mean(v_), statistics.pstdev(v_) or 1) for k_, v_ in _tt.items() if len(v_) >= 30}
    for _r in ALL:
        if _r['date'] >= DAY: continue
        _s = _sd.get((_r['city'], _r['dist'], _r['surf'], _r.get('irk')))
        for _h in _r['h']:
            if _s and _h.get('t') and _h['t'] > 20: Z217[_h['id']].append((_r['dist'], _r['surf'], (_s[0] - _h['t']) / _s[1]))
def form(L, d, days=60):
    a = [w for x, w in L if d - dt.timedelta(days=days) <= x < d]; return len(a), sum(a)
def featr(r):
    F = {}; ids = {h['no']: h['id'] for h in r['h']}
    for h in r['h']:
        past = [x for x in HIST[h['id']] if x[0] < DAY]
        figs = [x[1] for x in past[-3:] if x[1] is not None and x[0] >= DAY - dt.timedelta(days=180)]
        sp = statistics.mean(sorted(figs, reverse=True)[:2]) if figs else None
        jn_, jw = form(JOK[jn(h['jok'])], DAY); tn, tw = form(TRN[h['trn']], DAY)
        riv = set(ids.values()) - {h['id']}; b = wn = 0
        for x in past:
            if x[0] < DAY - dt.timedelta(days=365): continue
            for rid, rp in x[4].items():
                if rid in riv and rp and x[2]: wn += x[2] < rp; b += 1
        F[h['no']] = dict(sp=sp, jn=jn_, jw=jw, tn=tn, tw=tw, h2h=(wn / b if b >= 2 else None))
    return F
def cat_speed(F, STY, h):
    vals = sorted([v['sp'] for v in F.values() if v['sp'] is not None], reverse=True); s = F.get(h, {}).get('sp')
    if s is None or len(vals) < 4: return 'yok'
    rk = vals.index(s) + 1
    return '1' if rk == 1 else '2' if rk == 2 else '3' if rk == 3 else '4-6' if rk <= 6 else '7+'
def cat_jok(F, STY, h):
    f = F.get(h)
    if not f or f['jn'] < 10: return 'az'
    q = f['jw'] / f['jn']; return '<5' if q < .05 else '5-10' if q < .10 else '10-15' if q < .15 else '15-20' if q < .20 else '20+'
def cat_trn(F, STY, h):
    f = F.get(h)
    if not f or f['tn'] < 8: return 'az'
    q = f['tw'] / f['tn']; return '<5' if q < .05 else '5-10' if q < .10 else '10-15' if q < .15 else '15-20' if q < .20 else '20+'
def cat_h2h(F, STY, h):
    f = F.get(h)
    if not f or f['h2h'] is None: return 'yok'
    v = f['h2h']; return '<0.3' if v < .3 else '0.3-0.5' if v < .5 else '0.5-0.7' if v < .7 else '0.7+'
PISTC = A.pist.split(':')[-1].strip().split()[0] if A.pist.strip() else 'Normal'
def cat_pist(F, STY, h):
    s = STY.get(h)
    if PISTC not in ('Islak', 'Çamurlu') or s not in ('Önde', 'Takip', 'Geride'): return 'yok'
    return PISTC + '-' + s
CATS = {'hız': cat_speed, 'jokey': cat_jok, 'antrenör': cat_trn, 'rakip': cat_h2h, 'pist×stil': cat_pist}

# ---------------- girdiler ----------------
R = load_prog(A.prog)
AP = {int(k): v for k, v in json.load(open(A.ap, encoding='utf-8')).items()}
AGF = {int(k): {n: float(x) for n, x in v.items()} for k, v in json.load(open(A.agf, encoding='utf-8')).items()} if A.agf else {}
EKURI = json.load(open(A.bilgi, encoding='utf-8')).get('ekuri', {}) if A.bilgi else {}
CRULE = {'izmir': {'out': (7, .90, '192'), 'in': (1.15, '193')},
         'adana': {'apH': (.85, '194')},
         'ankara': {'ek': (.85, '195'), 'in': (1.15, '195')},
         'elazig': {'out': (10, .85, '196'), 'apH': (.85, '196')},
         'antalya': {'sw': (1.20, '198'), 'hf': (1.15, '198'), 'ks': (.85, '198')}}
LIVE = {'istanbul': ('sehir', 0.2, 'yok'), 'bursa': ('sehir', 0.0, 'yok'), 'sanliurfa': ('sehir', 0.0, 'pace'),
        'ankara': ('puan', 1.0, 'pace'), 'kocaeli': ('puan', 1.0, 'city+pace'), 'adana': ('sehir', 0.6, 'yok')}
mode, w, tw = LIVE.get(CITY, ('puan', 1.0, 'yok'))
if os.environ.get('CANLI_MODE'): _m = os.environ['CANLI_MODE'].split(':'); mode, w, tw = _m[0], float(_m[1]), _m[2]  # test anahtarı
M = model(R) if mode == 'sehir' else {}
# MA 227 (Sertaç 18.12 15:30 'bugünden itibaren alsana'): puan/şehir motoru olasılığı × istatistik model (12.10 öncesiyle eğitilmiş, 18 özellik) %50-%50 – İstanbul, Bursa, Adana, Antalya
C227 = {'istanbul', 'bursa', 'adana', 'antalya'}
if '227' in os.environ.get('CANLI_OFF', '').split(','): C227 = set()
if '227' in os.environ.get('CANLI_ON', '').split(','): C227.add(CITY)
M227 = {}
if CITY in C227:
    _j = json.load(open('ma227_model.json')); MU227 = np.array(_j['mu']); SD227 = np.array(_j['sd'])
    M227 = model(R, coef=np.array(_j['b']))
K184 = {'adana': 'hu', 'istanbul': 'hus', 'sanliurfa': 'hus', 'kocaeli': 'hus', 'antalya': 's'}
F190 = {'istanbul': .80, 'antalya': .80, 'kocaeli': .80, 'sanliurfa': .80, 'bursa': .85, 'adana': .90}
C191 = {'adana', 'ankara', 'antalya', 'bursa', 'elazig', 'istanbul', 'kocaeli'}
AGF182 = {'istanbul', 'bursa', 'sanliurfa', 'ankara', 'kocaeli'}
M201 = {'istanbul', 'bursa', 'sanliurfa'}  # 14.12 21:10 Adana çıkarıldı (10.11 Adana 2. altılı)  # MA 201; Elazığ, Diyarbakır, Kocaeli gölgede (puan motoru)
def sex(a): t = (a or '').split(); return None if len(t) < 3 else ('F' if t[-1] in ('d', 'k') else 'M')
def isH(t): T = t.upper().replace('İ', 'I'); return 'HANDIKAP' in T and 'KISA VADE' not in T
def isS(t): T = t.upper(); return T.startswith('ŞARTLI') or T.startswith('SARTLI')

# ---- MA 202 (14.12): derece (mesafe ±200 m, aynı zemin, kilo düzeltmeli), kilo değişimi, 174 hız kaldırma – şehir × tür × ırk × cinsiyet kapılı
OFF202 = {'derece' if x == '202d' else 'kilo' if x == '202k' else '174 kaldır' if x == '174k' else 'sınıf' if x == '203' else x for x in os.environ.get('CANLI_OFF', '').split(',') if x}  # test anahtarı
ON202 = {'derece' if x == '202d' else 'kilo' if x == '202k' else 'sınıf' if x == '203' else x for x in os.environ.get('CANLI_ON', '').split(',') if x}
_M2 = pickle.load(open('ma202.pkl', 'rb')); W202d = _M2['w1']; W202k = _M2['w2']; RES202 = _M2['RES']
_S2 = collections.defaultdict(list)
for _r in races:
    if _r['date'] >= DAY: continue
    for _h in _r['h']:
        if _h['t']: _S2[(_r['city'], _r['surf'], _r['dist'], _r['irk'])].append(_h['t'])
ST202 = {k: (float(np.median(v)), max(float(np.std(v)), 0.5)) for k, v in _S2.items() if len(v) >= 20}
DH202 = collections.defaultdict(list)
def _kg2(x):
    try: return float(str(x).replace(',', '.').split('+')[0])
    except Exception: return None
for _r in races:
    if _r['date'] >= DAY: continue
    _st = ST202.get((_r['city'], _r['surf'], _r['dist'], _r['irk']))
    for _h in _r['h']:
        if _h['t'] and _st and _h['t'] < _st[0] + 4 * _st[1]:
            DH202[_h['id']].append((_r['date'], _r['dist'], _r['surf'], _r['city'], _h['t'], _st, _kg2(_h['kg'])))
# ---- MA 203 (14.12): daha yüksek sınıfta ilk 3 yapıp inen at (kapılı çarpan + her zaman DİKKAT notu)
W203 = _M2.get('ws', [0.0])[0]
CH203 = collections.defaultdict(list)
for _r in races:
    if _r['date'] >= DAY: continue
    _c = cls(_r['type'])
    for _h in _r['h']: CH203[_h['id']].append((_c, _h['pos'], _r['date'], _r['type']))
def drop203(hid, r):
    c = cls(r['type']); L = [e for e in CH203[hid][-6:] if (DAY - e[2]).days <= 300]
    g = [e for e in L if e[1] and e[1] <= 3 and e[0] > c]
    return (max(e[0] for e in g) - c, g) if g else (0, [])
def tur202(t):
    w = re.split(r'[ /\-0-9]', t.upper().replace('İ', 'I'))[0]
    return {'HANDIKAP': 'Handikap', 'ŞARTLI': 'Şartlı', 'MAIDEN': 'Maiden', 'KV': 'KV/Grup', 'G': 'KV/Grup', 'KISA': 'KV/Grup', 'SATIŞ': 'Satış'}.get(w, 'Diğer')
def gate202(name, r, h):
    if name in OFF202: return False
    if name in ON202: return True
    base = RES202.get((name, CITY, 'tümü', ''))
    if base is None: return False
    t_ = RES202.get((name, CITY, 'tür', tur202(r['type'])), base); i_ = RES202.get((name, CITY, 'ırk', r.get('irk', '')), base)
    s_ = RES202.get((name, CITY, 'cinsiyet', 'dişi' if sex(h['age']) == 'F' else 'erkek'), base)
    return bool(t_ and i_ and s_)
def z202(hid, r, kgnow, same):
    L = [e for e in DH202[hid][-10:] if abs(e[1] - r['dist']) <= 200 and e[2] == r['surf'] and (not same or e[3] == CITY) and (DAY - e[0]).days <= 450]
    z = [(e[5][0] - (e[4] - 0.2 * ((e[6] or kgnow) - kgnow) * e[1] / 1000)) / e[5][1] for e in L]
    return max(z) if z else None
def rel202(vals):
    have = [v for v in vals.values() if v is not None]
    if not have: return {n: (0.0, 1.0, 0.0) for n in vals}
    mx = max(have); mn = min(have)
    return {n: ((v - mx) if v is not None else (mn - mx - 0.5), float(v is None), float(v is not None and v == mx and len(have) >= 3)) for n, v in vals.items()}

OUT = {'date': A.date, 'city': CITY, 'pist': PISTC, 'yontem': f'{mode} (puan ağırlığı {w}), tempo {tw}', 'kosular': {}}
for r in R:
    k = r['k']; ap = AP.get(k, {})
    nos = [h['no'] for h in r['h'] if h['no'] in ap or mode == 'sehir']
    H = {h['no']: h for h in r['h'] if h['no'] in nos}
    if not H: continue
    STY = {n: (ap.get(n) or {}).get('stil') for n in H}
    D217 = None
    if CITY in C217:
        _zz = {}
        for n_ in H:
            _l = [z_ for (d_, s_, z_) in Z217.get(H[n_]['id'], []) if abs(d_ - r['dist']) <= 100 and s_ == r['surf']][-4:]
            if _l: _zz[n_] = max(_l)
        D217 = max(_zz, key=_zz.get) if _zz else None
    D218 = J218 = None
    if CITY in C218:
        _zz = {}
        for n_ in H:
            _l = [z_ for (d_, s_, z_) in Z217.get(H[n_]['id'], []) if abs(d_ - r['dist']) <= 100 and s_ == r['surf']][-4:]
            if _l: _zz[n_] = max(_l)
        D218 = max(_zz, key=_zz.get) if _zz else None
        _jr = {}
        for n_ in H:
            _a, _b = form(JOK[jn(H[n_]['jok'])], DAY, 365); _jr[n_] = (_b + 1) / (_a + 10)
        J218 = sorted(_jr, key=lambda x: -_jr[x])[:2]
    if CITY in C215 and '215' not in OFF202 and isS(r['type']) and r['dist'] >= 1800 and GAL.get(str(k)):
        zz = {}
        for n_ in H:
            g_ = GAL[str(k)].get(str(n_)) or {}
            try: s4 = float(str(g_.get('s400')).replace(',', '.'))
            except Exception: s4 = None
            sd_ = GSTD.get(f"{g_.get('hip')}|{g_.get('irk')}")
            if s4 and 20 < s4 < 40 and sd_: zz[n_] = (sd_[0] - s4) / sd_[1]
        G215_TOP[k] = set(sorted(zz, key=lambda x: -zz[x])[:2])
    G218_1 = None  # test: koşunun galop son 400 1. atı (yalnız CANLI_218 SgA/HgA/SgI/HgI ile kullanılır)
    if CITY in C218 and any(x in P218 for x in ('SgA', 'HgA', 'SgI', 'HgI')) and GAL.get(str(k)):
        zz = {}
        for n_ in H:
            g_ = GAL[str(k)].get(str(n_)) or {}
            try: s4 = float(str(g_.get('s400')).replace(',', '.'))
            except Exception: s4 = None
            sd_ = GSTD.get(f"{g_.get('hip')}|{g_.get('irk')}")
            if s4 and 20 < s4 < 40 and sd_: zz[n_] = (sd_[0] - s4) / sd_[1]
        G218_1 = max(zz, key=zz.get) if zz else None
    D221 = G222 = None
    if CITY in C221 and isH(r['type']) and r.get('irk') == 'I':
        _zz = {}
        for n_ in H:
            _l = [z_ for (d_, s_, z_) in Z217.get(H[n_]['id'], []) if abs(d_ - r['dist']) <= 100 and s_ == r['surf']][-4:]
            if _l: _zz[n_] = max(_l)
        D221 = max(_zz, key=_zz.get) if _zz else None
    if CITY in C222 and isS(r['type']) and r.get('irk') == 'A' and GAL.get(str(k)):
        zz = {}
        for n_ in H:
            g_ = GAL[str(k)].get(str(n_)) or {}
            try: s4 = float(str(g_.get('s400')).replace(',', '.'))
            except Exception: s4 = None
            sd_ = GSTD.get(f"{g_.get('hip')}|{g_.get('irk')}")
            if s4 and 20 < s4 < 40 and sd_: zz[n_] = (sd_[0] - s4) / sd_[1]
        G222 = max(zz, key=zz.get) if zz else None
    nk = sum(1 for s in STY.values() if s == 'Önde')
    NOTE = collections.defaultdict(list); DIKKAT = collections.defaultdict(list); EXT = collections.defaultdict(dict)
    pp = capn({n: max(float((ap.get(n) or {}).get('puan') or 1), 1) ** 1.3 for n in H}) if ap else None
    if mode == 'sehir' and k in M:
        mp = {n: M[k][n] for n in H if n in M[k]}
        if w > 0 and pp: p = {n: math.exp(w * math.log(pp.get(n, 1e-6) + 1e-9) + (1 - w) * math.log(mp[n] + 1e-9)) for n in mp}
        else: p = dict(mp)
        p = capn(p)
    else:
        p = dict(pp)
    # 171 tempo
    if tw != 'yok':
        mA, mB = (TB['model_city'], TB['model_pace']) if mode == 'sehir' else (TB['puan_city'], TB['puan_pace'])
        pace = 'Y' if nk <= 1 else ('O' if nk == 2 else 'H'); dk = 'K' if r['dist'] <= 1400 else 'U'
        q = {}
        for n, x in p.items():
            s = STY.get(n); m = 1.0
            if s in ('Önde', 'Takip', 'Geride'):
                if 'city' in tw: m *= mA.get((CITY, s), 1.0)
                if 'pace' in tw: m *= mB.get((pace, dk, s), 1.0)
            m = min(1.6, max(0.6, m)); q[n] = x * m
            if abs(m - 1) > .005: NOTE[n].append(f'171 tempo ×{m:.2f}')
        p = capn(q)
    # 174
    if CH.get(CITY) and CH[CITY] in TABLES:
        F = featr(dict(h=list(H.values())))
        for nm_, Mt in TABLES[CH[CITY]]:
            q = {}
            for n, x in p.items():
                c = CATS[nm_](F, STY, n); m = min(1.6, max(0.6, Mt.get(c, 1.0)))
                if nm_ == 'hız' and gate202('174 kaldır', r, H[n]): m = 1.0
                if nm_ == 'rakip' and 'r174' in OFF202: m = 1.0  # test anahtarı
                if nm_ == 'rakip' and 'r174y' in OFF202: m = max(m, .92)  # test anahtarı
                q[n] = x * m
                if abs(m - 1) > .005: NOTE[n].append(f'174 {nm_} {c} ×{m:.2f}')
            p = capn(q)
    # 184, 190, 191
    kgs = [h['kg'] for h in H.values()]; mu = sum(kgs) / len(kgs)
    sexes = {n: sex(H[n]['age']) for n in H}
    mixed = ('DİŞİ' not in r['type'].upper() and 'Dişi' not in r['type']) and 'F' in sexes.values() and 'M' in sexes.values()
    q = {}
    for n, x in p.items():
        h = H[n]; m = 1.0; mod = K184.get(CITY, '')
        if 'h' in mod and isH(r['type']) and r['dist'] >= 1500 and h['kg'] >= 58.5: m *= .85; NOTE[n].append(f'184 kilo {h["kg"]:g} ≥58,5 ×0,85')
        d = (h['kg'] - LASTKG[h['id']]) if h['id'] in LASTKG else None
        if 'u' in mod and isH(r['type']) and r['dist'] >= 1500 and d is not None and d >= 3: m *= .85; NOTE[n].append(f'184 son koşuya göre +{d:g} kg ×0,85')
        if 's' in mod and isS(r['type']) and h['kg'] - mu >= 2: m *= 1.15; NOTE[n].append('184 şartlıda ağır ×1,15')
        if mixed and sexes[n] == 'F' and CITY in F190: m *= F190[CITY]; NOTE[n].append(f'190 karma koşuda dişi ×{F190[CITY]:.2f}')
        if CITY == 'adana' and sexes[n] == 'F' and '214' not in OFF202: m *= .90; NOTE[n].append('214 Adana dişi ×0,90')  # Sertaç 15.12 13:08
        if n in G215_TOP.get(k, ()): m *= G215_M; NOTE[n].append('215 şartlı uzun: galop son 400 koşuda ilk 2 ×1,20')
        if CITY in C217:  # MA 217 Antalya birleşimi
            d217 = (h['kg'] - LASTKG[h['id']]) if h['id'] in LASTKG else None
            g217 = (DAY - LASTDATE[h['id']]).days if h['id'] in LASTDATE else None
            if 'd' in P217 and n == D217: m *= 1.20; NOTE[n].append('217 aynı mesafe/pist derecesi koşuda 1. ×1,20')
            if 'k' in P217 and d217 is not None and d217 >= 2 and not isH(r['type']): m *= 1.10; NOTE[n].append(f'217 son koşuya göre +{d217:g} kg ×1,10')
            if 'i' in P217 and TRACK[h['id']] and not any(t_[0] == CITY for t_ in TRACK[h['id']]): m *= 1.10; NOTE[n].append('217 bu hipodromda ilk koşu ×1,10')
            if 'o' in P217 and h.get('st') and len(H) and float(h['st']) > 0.75 * len(H): m *= 1.15; NOTE[n].append('217 dış kulvar ×1,15')
            if 'a' in P217 and g217 is not None and g217 >= 60: m *= 0.60; NOTE[n].append(f'217 {g217} gün ara ×0,60')
        if CITY in C218:  # MA 218 İstanbul test parçaları
            d218 = (h['kg'] - LASTKG[h['id']]) if h['id'] in LASTKG else None
            P_ = P218; hc_ = isH(r['type']); jk_ = 'APApranti' in (h['jok'] or '')
            if 'd' in P_ and n == D218: m *= P_['d']; NOTE[n].append(f"218 aynı mesafe/pist derecesi 1. ×{P_['d']:g}")
            if 'j1' in P_ and J218 and n == J218[0]: m *= P_['j1']; NOTE[n].append(f"218 koşunun en başarılı jokeyi ×{P_['j1']:g}")
            if 'j2' in P_ and J218 and n in J218: m *= P_['j2']; NOTE[n].append(f"218 jokey ilk 2 ×{P_['j2']:g}")
            if 'ap' in P_ and jk_: m *= P_['ap']; NOTE[n].append(f"218 apranti ×{P_['ap']:g}")
            if 'k2' in P_ and d218 is not None and d218 >= 2: m *= P_['k2']; NOTE[n].append(f"218 +{d218:g} kg ×{P_['k2']:g}")
            if 'hk2' in P_ and hc_ and d218 is not None and d218 >= 2: m *= P_['hk2']; NOTE[n].append(f"218 handikap +{d218:g} kg ×{P_['hk2']:g}")
            if 'hm2' in P_ and hc_ and d218 is not None and d218 <= -2: m *= P_['hm2']; NOTE[n].append(f"218 handikap {d218:g} kg ×{P_['hm2']:g}")
            if 'hag' in P_ and hc_ and h['kg'] - mu >= 1.5: m *= P_['hag']; NOTE[n].append(f"218 handikap ağır ×{P_['hag']:g}")
            if 'hhf' in P_ and hc_ and h['kg'] - mu <= -1.5: m *= P_['hhf']; NOTE[n].append(f"218 handikap hafif ×{P_['hhf']:g}")
            if 'il' in P_ and r.get('irk') == 'I' and TRACK[h['id']] and not any(t_[0] == CITY for t_ in TRACK[h['id']]): m *= P_['il']; NOTE[n].append(f"218 İngiliz, İstanbul'da ilk koşu ×{P_['il']:g}")
            irk_ = r.get('irk'); T_ = r['type'].upper(); ms_ = ('MAIDEN' in T_) or isS(r['type']); h14 = hc_ and r['dist'] >= 1400
            if 'dA' in P_ and irk_ == 'A' and n == D218: m *= P_['dA']; NOTE[n].append(f"218 Arap: aynı mesafe/pist derecesi 1. ×{P_['dA']:g}")
            if 'dI' in P_ and irk_ == 'I' and n == D218 and n != D221: m *= P_['dI']; NOTE[n].append(f"218 İngiliz: aynı mesafe/pist derecesi 1. ×{P_['dI']:g}")
            if 'Hag' in P_ and h14 and h['kg'] - mu >= 1.5: m *= P_['Hag']; NOTE[n].append(f"218 handikap 1400+ ağır ×{P_['Hag']:g}")
            if 'Hhf' in P_ and h14 and h['kg'] - mu <= -1.5: m *= P_['Hhf']; NOTE[n].append(f"218 handikap 1400+ hafif ×{P_['Hhf']:g}")
            if 'Hk2' in P_ and h14 and d218 is not None and d218 >= 2: m *= P_['Hk2']; NOTE[n].append(f"218 handikap 1400+ +{d218:g} kg ×{P_['Hk2']:g}")
            if 'Hm2' in P_ and h14 and d218 is not None and d218 <= -2: m *= P_['Hm2']; NOTE[n].append(f"218 handikap 1400+ {d218:g} kg ×{P_['Hm2']:g}")
            if 'Sag' in P_ and ms_ and h['kg'] - mu >= 1.5: m *= P_['Sag']; NOTE[n].append(f"218 maiden/şartlı ağır ×{P_['Sag']:g}")
            if 'SagA' in P_ and ms_ and irk_ == 'A' and h['kg'] - mu >= 1.5: m *= P_['SagA']; NOTE[n].append(f"218 Arap maiden/şartlı ağır ×{P_['SagA']:g}")
            if 'Shf' in P_ and ms_ and h['kg'] - mu <= -1.5: m *= P_['Shf']; NOTE[n].append(f"218 maiden/şartlı hafif ×{P_['Shf']:g}")
            if 'ds' in P_ and sexes[n] == 'F': m *= P_['ds']; NOTE[n].append(f"218 dişi ×{P_['ds']:g}")
            if 'SgA' in P_ and isS(r['type']) and irk_ == 'A' and n == G218_1: m *= P_['SgA']; NOTE[n].append(f"218 şartlı Arap galop son 400 1. ×{P_['SgA']:g}")
            if 'HgA' in P_ and hc_ and irk_ == 'A' and n == G218_1: m *= P_['HgA']; NOTE[n].append(f"218 handikap Arap galop son 400 1. ×{P_['HgA']:g}")
            if 'SgI' in P_ and isS(r['type']) and irk_ == 'I' and n == G218_1: m *= P_['SgI']; NOTE[n].append(f"218 şartlı İngiliz galop son 400 1. ×{P_['SgI']:g}")
            if 'HgI' in P_ and hc_ and irk_ == 'I' and n == G218_1: m *= P_['HgI']; NOTE[n].append(f"218 handikap İngiliz galop son 400 1. ×{P_['HgI']:g}")
            if 'HdI' in P_ and hc_ and irk_ == 'I' and n == D218: m *= P_['HdI']; NOTE[n].append(f"218 handikap İngiliz derece 1. ×{P_['HdI']:g}")
        if CITY in C216 and '216' not in OFF202 and isH(r['type']) and r['dist'] >= 1400:  # MA 216 (Sertaç 15.12 13:44) yalnız Adana
            d216 = (h['kg'] - LASTKG[h['id']]) if h['id'] in LASTKG else None
            if d216 is not None and d216 >= 2: m *= .85; NOTE[n].append(f'216 handikap 1400+ son koşuya göre +{d216:g} kg ×0,85')
            if 'APApranti' in (h['jok'] or ''): m *= .85; NOTE[n].append('216 handikap 1400+ apranti ×0,85')
            if h['kg'] - mu <= -1.5: m *= 1.15; NOTE[n].append('216 handikap 1400+ hafif (ortalamadan 1,5+ kg) ×1,15')
        if not C226_OFF and TRACK.get(h['id']):
            _lp = TRACK[h['id']][-1][3]
            if _lp == 1: m *= M226_KAZ; NOTE[n].append('226 son koşuyu kazandı ×0,85')
            elif isinstance(_lp, int) and 2 <= _lp <= 6: m *= M226_PLASE; NOTE[n].append('226 son koşuda %d. ×1,10' % _lp)
        if n == D221: m *= M221; NOTE[n].append('221 handikap İngiliz: aynı mesafe/pist derecesi koşuda 1. ×1,30')
        if n == G222: m *= M222; NOTE[n].append('222 şartlı Arap: galop son 400 koşuda 1. ×1,50')
        g = (DAY - LASTDATE[h['id']]).days if h['id'] in LASTDATE else None
        if CITY in C191 and g is not None and g >= 60: m *= .80; NOTE[n].append(f'191 uzun ara {g} gün ×0,80')
        m = max(m, .70) if m < 1 else m; q[n] = x * m
    p = capn(q)
    # 201 kilo modeli (14.12; yalnız şehir modeli kullanan şehirler)
    if CITY in M201 and '201' not in OFF202:
        mn_ = min(kgs); hc_ = isH(r['type']); q = {}
        for n, x in p.items():
            h = H[n]; rel = (h['kg'] - mu) / 2; ap_ = 'APApranti' in (h['jok'] or '')
            tr = TRACK[h['id']]; good = bool(tr and tr[-1][3] and tr[-1][3] <= 3)
            z = 0.0; t = []
            mod_ = K184.get(CITY, ''); d_ = (h['kg'] - LASTKG[h['id']]) if h['id'] in LASTKG else None
            hit184 = isH(r['type']) and r['dist'] >= 1500 and (('h' in mod_ and h['kg'] >= 58.5) or ('u' in mod_ and d_ is not None and d_ >= 3))
            if hc_ and not hit184: z += -0.10 * rel
            elif 's' not in K184.get(CITY, ''): z += 0.07 * rel
            if ap_ and not (hc_ and 'apH' in CRULE.get(CITY, {})) and not (hc_ and CITY == 'istanbul'): z += -0.32; t.append('apranti')  # İstanbul handikapta yok (14.12, 5.12 İstanbul kuponu)
            if hc_ and h['kg'] <= mn_ + 1 and good: z += 0.22; t.append('handikapta dip kilo + son koşu ilk 3')
            m = math.exp(z); q[n] = x * m
            if abs(m - 1) > .01: NOTE[n].append(f"201 kilo ({h['kg']:g} kg{', ' + ', '.join(t) if t else ''}) ×{m:.2f}")
    p = capn(q)
    # 202 derece + kilo değişimi (14.12; şehir × tür × ırk × cinsiyet kapılı)
    vA = {n: z202(H[n]['id'], r, H[n]['kg'], False) for n in p}; vB = {n: z202(H[n]['id'], r, H[n]['kg'], True) for n in p}
    RA = rel202(vA); RB = rel202(vB); q = {}
    for n, x in p.items():
        h = H[n]; z = 0.0; t = []
        if gate202('derece', r, h):
            d_ = float(np.dot(W202d, list(RA[n]) + list(RB[n]))); z += d_
            if vA[n] is not None: t.append(f"derece puanı {vA[n]:+.2f} (rakiplerin en iyisine {RA[n][0]:+.2f})")
            else: t.append('bu mesafe/zeminde derecesi yok')
        if gate202('kilo', r, h) and h['id'] in LASTKG and LASTKG[h['id']]:
            A_ = LASTKG[h['id']] - h['kg']; d_ = W202k[0] * max(-4.0, min(A_, 0.0)) / 2 + W202k[1] * (A_ >= 8); z += d_
            if abs(d_) > .01: t.append(f"son koşuya göre {'+' if A_ < 0 else '-'}{abs(A_):g} kg")
        dg, gl = drop203(h['id'], r)
        EXT[n]['derece'] = (round(vA[n], 3) if vA[n] is not None else None); EXT[n]['sinif'] = dg
        kvg = lambda t_: bool(re.match(r'(KV|G \d|Kısa Vade|KISA VADE)', t_.strip()))
        gk = [e for e in gl if kvg(e[3])]
        if gk and not kvg(r['type']):
            DIKKAT[n].append("SINIFTAN İNİYOR: son 10 ayda KV/Grup koşusunda ilk 3 (" + ', '.join(f"{e[3].split('/')[0].strip()} {e[1]}." for e in gk[-3:]) + ") – bugün daha alt koşuda")
        if dg > 0:
            if gate202('sınıf', r, h): z += W203 * min(dg, 2) / 2; t.append(f"sınıftan iniyor (+{dg} sınıf)")
        m = math.exp(z); q[n] = x * m
        if abs(m - 1) > .01: NOTE[n].append(f"202/203 {'; '.join(t)} ×{m:.2f}")
    p = capn(q)
    # 192-196: şehre özel kulvar / apranti / eküri kuralları
    pay = None
    R = CRULE.get(CITY)
    if R:
        short_kum = r['dist'] <= 1400 and r['surf'] == 'Kum'
        ekset = set(EKURI.get(str(k), []))
        q = {}; fav0 = max(p, key=p.get)
        for n, x in p.items():
            h = H[n]; m = 1.0; s_ = h['st']; tr = TRACK[h['id']]
            if 'sw' in R and r['surf'] == 'Sentetik' and any(e[1] == 'Sentetik' and e[3] == 1 for e in tr):
                m *= R['sw'][0]; NOTE[n].append(f"{R['sw'][1]} sentetikte galibiyeti var ×{R['sw'][0]:.2f}")
            if 'hf' in R and n == fav0 and isH(r['type']):
                m *= R['hf'][0]; NOTE[n].append(f"{R['hf'][1]} handikap favorisi ×{R['hf'][0]:.2f}")
            if 'ks' in R and tr and r['dist'] - tr[-1][2] <= -200:
                m *= R['ks'][0]; NOTE[n].append(f"{R['ks'][1]} mesafe {tr[-1][2]}→{r['dist']} kısalıyor ×{R['ks'][0]:.2f}")
            if 'out' in R and short_kum and s_ and s_ >= R['out'][0]:
                m *= R['out'][1]; NOTE[n].append(f"{R['out'][2]} dış kulvar {s_:g} ×{R['out'][1]:.2f}")
            if 'apH' in R and isH(r['type']) and 'APApranti' in h['jok']:
                m *= R['apH'][0]; NOTE[n].append(f"{R['apH'][1]} handikapta apranti ×{R['apH'][0]:.2f}")
            if 'ek' in R and n in ekset:
                m *= R['ek'][0]; NOTE[n].append(f"{R['ek'][1]} eküri ×{R['ek'][0]:.2f}")
            q[n] = x * m
        p = capn(q)
        if 'in' in R and short_kum:
            pay = {}
            for n, x in p.items():
                s_ = H[n]['st']
                if s_ and s_ <= 3: pay[n] = x * R['in'][0]; NOTE[n].append(f"{R['in'][1]} iç kulvar {s_:g} ×{R['in'][0]:.2f} (yalnız tek dışı ayak sıralaması)")
                else: pay[n] = x
            pay = capn(pay)
    # MA 227 karışımı
    if CITY in C227 and M227.get(k):
        _pm = M227[k]
        p = capn({n: math.exp(.5 * math.log(max(x, 1e-6)) + .5 * math.log(max(_pm.get(n, 1e-3), 1e-6))) for n, x in p.items()})
        for n in p: NOTE[n].append('227 istatistik model %%%.1f' % (100 * _pm.get(n, 0)))
    # 185 (yalnız İstanbul)
    if CITY == 'istanbul':
        p = capn({n: x ** (1.225 / 1.30) for n, x in p.items()})
    # 182 tek karışımı
    qt = None; agf = AGF.get(k, {})
    if CITY in AGF182 and agf and sum(agf.values()) >= 80:
        qt = capn({n: math.exp(.5 * math.log(x + 1e-9) + .5 * math.log(max(agf.get(n, .3), .3) / 100)) for n, x in p.items()})
    # 188 / 189 bayrakları
    fav = max((qt or p), key=(qt or p).get)
    lone = [n for n, s in STY.items() if s == 'Önde']; lone = lone[0] if len(lone) == 1 else None
    def isaretli(n):
        g = (ap.get(n) or {}).get('galop')
        top2 = any(e[0] == CITY and e[1] == r['surf'] and abs(e[2] - r['dist']) <= 100 and e[3] and e[3] <= 2 for e in TRACK[H[n]['id']])
        return (g is not None and float(g) >= 65) or top2 or n == lone
    riv = [n for n in H if n != fav and isaretli(n)]
    flags = {}
    if CITY in ('istanbul', 'bursa') and nk >= 3 and STY.get(fav) == 'Önde': flags['188'] = f'3+ kaçaklı ({nk}) koşuda kaçak favori {fav}: tek olamaz'
    if CITY in ('ankara', 'kocaeli', 'sanliurfa') and len(riv) >= 2: flags['189'] = f'favori {fav} dışında 2+ işaretli rakip ({",".join(riv)}): tek olamaz'
    srt = sorted(p, key=lambda n: -p[n])
    OUT['kosular'][str(k)] = dict(tur=r['type'], mesafe=r['dist'], kacak_sayisi=nk, tek_kacak=lone,
        atlar=[dict(no=n, ad=H[n]['nm'], p=round(p[n], 4), p_ayak=(round(pay[n], 4) if pay else None), q_tek=(round(qt[n], 4) if qt else None), agf=agf.get(n), notlar=NOTE[n], dikkat=DIKKAT[n], derece=EXT[n].get('derece'), sinif=EXT[n].get('sinif', 0)) for n in srt],
        tek_yasak=flags)
s = json.dumps(OUT, ensure_ascii=False, indent=1)
if A.out: open(A.out, 'w', encoding='utf-8').write(s)
print(s)
