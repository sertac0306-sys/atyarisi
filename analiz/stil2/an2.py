exec(open('an.py').read().split('print(f"20 Ekim')[0])
SIG=lambda x: x['tek_kacak'] or (x['tempo']=='yavas' and x['st_on'] is not None and x['st_on']>=0.5)
S=[x for x in D if SIG(x)]
print("ÖNDE AVANTAJI (tek kaçak veya yavaş tempoda önde koşan):"); row("hepsi",S)
def seg(nm,key,order=None):
    C=collections.defaultdict(list)
    for x in S: C[key(x)].append(x)
    print(nm+':')
    for k in (order or sorted(C,key=lambda k:-len(C[k]))): 
        if k in C: row(str(k),C[k],4)
seg('Şehir',lambda x:x['c'])
seg('Koşu türü',lambda x:x['tip'])
seg('Mesafe',lambda x:'≤1200' if x['dist']<=1200 else ('1300-1800' if x['dist']<=1800 else '1900+'),['≤1200','1300-1800','1900+'])
seg('Pist',lambda x:x['surf']); seg('Irk',lambda x:x['breed']); seg('Cinsiyet',lambda x:x.get('cins'))
seg('Puan sırası',lambda x:'1.' if x['rk']==1 else ('2-3.' if x['rk']<=3 else '4+'),['1.','2-3.','4+'])
