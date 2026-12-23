exec(open('sehir_hiz.py').read().split("days=sorted")[0])
import json
w,mu,sd=fitw(data,'X2')
K2=K+['hiz']
json.dump(dict(K=K2,mu=[round(float(x),5) for x in mu],sd=[round(float(x),5) for x in sd],w=[round(float(x),5) for x in w],kosu=len(data)),open('puan_v2.json','w'),ensure_ascii=False)
print(dict(zip(K2,np.round(w,3))))
