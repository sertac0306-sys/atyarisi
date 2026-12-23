import csv, collections, math, sys, numpy as np
# yil.txt: koşular, atlar
R = {}
day = city = None; cur = None
for l in open('engine/yil.txt', encoding='utf-8'):
    l = l.rstrip('\n')
    if l.startswith('#'):
        day, city = l[1:].split('|'); continue
    p = l.split('|')
    if p[0] == 'R':
        cur = (day, city, p[1]); R[cur] = {'dist': p[3], 'surf': p[4], 'tip': p[2], 'at': {}}
    elif cur and len(p) > 11:
        try: pos = int(p[2])
        except: continue
        kg = p[4].replace(',', '.'); base = float(kg.split('+')[0]); 
        try: hp = float(p[11])
        except: hp = None
        R[cur]['at'][p[1]] = dict(pos=pos, kg=base, hp=hp, ad=p[0])
G = collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1], encoding='utf-8')):
    G[(r['tarih'], r['sehir'], r['kosu'], r['no'])].append(r)
def f(x):
    try: return float(x.replace(',', '.'))
    except: return None
def t2s(x):
    if not x: return None
    p = x.replace(',', '.').split('.')
    try:
        return int(p[0])*60+float(p[1]+'.'+p[2]) if len(p) == 3 else float(x)
    except: return None
races = []
for k, rc in R.items():
    ats = rc['at']
    if len(ats) < 5 or sum(1 for a in ats.values() if a['pos'] == 1) != 1: continue
    rows = []
    for no, a in ats.items():
        gl = sorted(G.get(k + (no,), []), key=lambda r: r['g_tarih'], reverse=True)
        gl = [g for g in gl if t2s(g['s400']) and 20 < t2s(g['s400']) < 32]
        g = gl[0] if gl else None
        rows.append(dict(a, s4=t2s(g['s400']) if g else None, gkg=f(g['kg']) if g else None,
                         cal=g['calisma'] if g else '', best=min((t2s(x['s400']) for x in gl), default=None)))
    if sum(1 for r in rows if r['s4']) < len(rows) * 0.6: continue
    races.append((k, rows))
print('koşu', len(races), 'at', sum(len(r) for _, r in races))
allkg = [r['gkg'] for _, rs in races for r in rs if r['gkg']]
print('galop kg dağılımı: ort %.1f sd %.1f, değer sayısı %d' % (np.mean(allkg), np.std(allkg), len(set(allkg))))
def feats(rows, which):
    n = len(rows)
    hp = np.array([r['hp'] if r['hp'] is not None else np.nan for r in rows]); hpz = np.nan_to_num((hp - np.nanmean(hp)) / (np.nanstd(hp) + 1e-6)) if np.isfinite(hp).sum() > 1 else np.zeros(n)
    kg = np.array([r['kg'] for r in rows]); kgr = kg - kg.mean()
    s4 = np.array([r['s4'] if r['s4'] else np.nan for r in rows]); has = np.isfinite(s4)
    gkg = np.array([r['gkg'] if r['gkg'] else np.nan for r in rows]); hk = np.isfinite(gkg)
    m4 = np.nanmean(s4); gz = np.where(has, m4 - s4, 0.0)
    mk = np.nanmean(gkg) if hk.any() else 55
    gkr = np.where(hk & has, gkg - mk, 0.0)
    fark = np.where(hk & has, (kg - gkg) - np.nanmean(np.where(hk, kg - gkg, np.nan)), 0.0)
    cal = np.array([1.0 if r['cal'] in ('ÇR', 'R') else 0.0 for r in rows])
    X = [hpz, kgr, gz, (~has).astype(float)]
    if which >= 1: X.append(gkr)          # galop kilosu (aynı süre, ağır binici = daha değerli galop?)
    if which >= 2: X.append(fark)         # yarış kilosu - galop kilosu farkı
    return np.array(X).T
def fit(D, which, it=300):
    k = D[0][0].shape[1]; w = np.zeros(k)
    for _ in range(it):  # Newton
        g = np.zeros(k); H = np.zeros((k, k))
        for X, y in D:
            s = X @ w; p = np.exp(s - s.max()); p /= p.sum()
            g += X[y] - p @ X; H -= (X.T * p) @ X - np.outer(p @ X, p @ X)
        H -= 1e-3 * np.eye(k)
        st = np.linalg.solve(H, g); w -= st
        if np.abs(st).max() < 1e-6: break
    return w
def ev(D, w):
    ll = 0; top1 = top3 = 0
    for X, y in D:
        s = X @ w; p = np.exp(s - s.max()); p /= p.sum(); ll += math.log(p[y])
        o = np.argsort(-s); top1 += o[0] == y; top3 += y in o[:3]
    return ll / len(D), top1 / len(D), top3 / len(D)
for which, ad in [(0, 'temel (HP, yarış kilosu, galop son400)'), (1, '+ galop binici kilosu'), (2, '+ yarış kilosu − galop kilosu')]:
    D = [(feats(rs, which), [i for i, r in enumerate(rs) if r['pos'] == 1][0]) for _, rs in races]
    # 5 katlı çapraz doğrulama (tarih sırasına göre)
    idx = np.argsort([k[0] for k, _ in races]); folds = np.array_split(idx, 5); res = []
    for fo in folds:
        tr = [D[i] for i in idx if i not in set(fo)]; te = [D[i] for i in fo]
        w = fit(tr, which); res.append(ev(te, w))
    w = fit(D, which)
    print('%-40s LL %.4f  fav %.3f  ilk3 %.3f  ağırlıklar %s' % (ad, *np.mean(res, axis=0), np.round(w, 3)))
print('--- alt gruplar (galop kilosu ekleyince LL farkı, + iyi) ---')
def grup(ad, sec):
    sub = [x for x in races if sec(x)]
    out = []
    for which in (0, 1):
        D = [(feats(rs, which), [i for i, r in enumerate(rs) if r['pos'] == 1][0]) for _, rs in sub]
        idx = np.argsort([k[0] for k, _ in sub]); folds = np.array_split(idx, 5); res = []
        for fo in folds:
            s = set(fo); tr = [D[i] for i in idx if i not in s]; te = [D[i] for i in fo]
            res.append(ev(te, fit(tr, which)))
        out.append(np.mean(res, axis=0))
    w = fit([(feats(rs, 1), [i for i, r in enumerate(rs) if r['pos'] == 1][0]) for _, rs in sub], 1)
    print('%-28s koşu %4d  LL farkı %+.4f  ilk3 %.3f→%.3f  kilo ağırlığı %+.3f' % (ad, len(sub), out[1][0]-out[0][0], out[0][2], out[1][2], w[4]))
m4 = lambda rs: np.nanmean([r['s4'] or np.nan for r in rs])
grup('Arap (galop ort ≥26,3 sn)', lambda x: m4(x[1]) >= 26.3)
grup('İngiliz (galop ort <26,3 sn)', lambda x: m4(x[1]) < 26.3)
grup('kısa ≤1200 m', lambda x: int(R[x[0]]['dist']) <= 1200)
grup('orta 1300-1800 m', lambda x: 1200 < int(R[x[0]]['dist']) <= 1800)
grup('uzun ≥1900 m', lambda x: int(R[x[0]]['dist']) > 1800)
grup('handikap', lambda x: 'Handikap' in R[x[0]]['tip'])
grup('şartlı/maiden', lambda x: 'Handikap' not in R[x[0]]['tip'])
