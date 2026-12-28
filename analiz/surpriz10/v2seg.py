import pickle,collections,numpy as np,math
D=pickle.load(open('ds5.pkl','rb'))
POP=[x for x in D if x['ganyan']>=8]; base=sum(x['win'] for x in POP)/sum(x['m'] for x in POP)
F=lambda x:x['net']>=3
def seg(ad,key):
    C=collections.defaultdict(list)
    for x in POP:
        if F(x): C[key(x)].append(x)
    print(ad+':')
    for v,S in sorted(C.items(),key=lambda z:-len(z[1])):
        w=sum(x['win'] for x in S); em=sum(x['m'] for x in S)
        print(f"   {str(v):14s} {len(S):4d} at kaz {w:3d} (%{100*w/len(S):4.1f}) piyasaya göre {(w/em)/base:4.2f}  getiri {sum(x['ganyan'] for x in S if x['win'])/len(S):4.2f}")
seg('Şehir',lambda x:x['c']); seg('Koşu türü',lambda x:x['tip']); seg('Pist',lambda x:x['surf']); seg('Irk',lambda x:x['breed'])
seg('Mesafe',lambda x:'≤1200' if x['dist']<=1200 else ('1300-1800' if x['dist']<=1800 else '1900+')); seg('Cinsiyet',lambda x:x['cins'])
B=[x for x in D if x['win'] and x['ganyan']>=10]
print(f"\n10+ ganyan kazanan {len(B)} at: eski kural (3+ işaret) yakalar {sum(len(x['S'])>=3 for x in B)}, net ≥2 yakalar {sum(x['net']>=2 for x in B)}, net ≥3 yakalar {sum(x['net']>=3 for x in B)}")
print('Yeni kuralın yakalayamadığı 10+ kazananlarda en sık eksi işaretler:',collections.Counter(e for x in B if x['net']<2 for e in x['E2']).most_common(7))
print('… ve hiç artısı olmayanlar:',sum(1 for x in B if not x['A2']))
