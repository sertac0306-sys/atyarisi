import json,re,collections,unicodedata, numpy as np
exec(open('bt.py').read().split("by=collections")[0])
v=json.load(open('/tmp/claude-tool-results/9aaad6f2-f046-5768-820e-7921ea05243a/toolu_01LjT2Nb591yh2KHiRRxGdqE-2f2f3a63.txt'))['values']
def slug(s): s=s.replace('İ','I').replace('ı','i'); return ''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c)).lower().strip()
def tl(s): return float(s.replace('.','').replace(',','.'))
A={}
for r in v[1:]:
    r=r+['']*17
    if not re.match(r'\d{4}-',r[0]) or "5'li" in r[2] or 'li' in r[2] and 'altı' not in r[2].lower(): continue
    m=re.search(r"([\d.]+,\d\d) TL öde",r[13]) or (re.match(r"\s*([\d.]+,\d\d)\s*$",r[13]))
    st=re.search(r"\bR(\d+)\b",r[12]) or re.search(r"\bR(\d+)\b",r[16])
    legs=[(int(st.group(1))+i,None) for i in range(6)] if st else []
    key=(r[0],slug(r[1]),r[2].lower())
    a=A.setdefault(key,dict(pay=None,legs=None,tuttu=False))
    if m: a['pay']=tl(m.group(1))
    if len(legs)==6: a['legs']=[(int(k),n) for k,n in legs]
    if 'Tuttu' in r[11]: a['tuttu']=True
by=collections.defaultdict(dict)
for d in data: by[(d['city'],str(d['date']))][d['k']]=d
out=[];bad=0
for (day,c,bet),a in A.items():
    if not a['legs'] or a['pay'] is None: continue
    ks=by.get((c,day),{}); 
    if not all(k in ks for k,_ in a['legs']): continue
    rs=[ks[k] for k,_ in a['legs']]
    h={}
    for m in ('cl','new'):
        cp=coupon([P[m][id(d)] for d in rs]); h[m]=sum(d['y'] in cp[i] for i,d in enumerate(rs))
    out.append((day,c,bet,a['pay'],a['tuttu'],h['cl'],h['new']))
print('altılı',len(out),'uyuşmayan',bad)
for m,i in (('Benim puanım',5),('Yeni formül',6)):
    won=[o for o in out if o[i]==6]; print(m,'6/6',len(won),'ikramiye',round(sum(o[3] for o in won),2),'maliyet',len(out)*360,'5/6',sum(o[i]==5 for o in out))
won=[o for o in out if o[4]]; print('sheet (oynanan)',len(won),round(sum(o[3] for o in won),2))
for o in sorted(out):
    if o[5]==6 or o[6]==6 or o[4]: print(o)
