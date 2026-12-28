import pickle,numpy as np,collections
D=pickle.load(open('ds3.pkl','rb'))
P=[r for r in pickle.load(open('/home/claude/seg/races.pkl','rb')) if r['tip']!='diger']; OOF,_=pickle.load(open('/home/claude/seg/oof.pkl','rb'))
K=['hpz','form','maiden','lnp','ara','ara60','last1','last23','win6','top6','g','gmiss','jr','s3','kg','hiz']
ok=0
for x in D:
    p=OOF['ırk'][x['race']]; j=int(np.argmin(abs(p-x['p'])))
    if abs(p[j]-x['p'])<1e-9:
        X=P[x['race']]['X']; ok+=1
        for t,k in enumerate(K): x['X_'+k]=X[j,t]; x['Xr_'+k]=X[j,t]-X[:,t].mean()
pickle.dump(D,open('ds4.pkl','wb')); print(ok,len(D))
