exec(open('dislama2.py').read().split('print("\\n=== sabit')[0])
K=['hpz','form','maiden','lnp','ara','ara60','last1','last23','win6','top6','g','gmiss','jr','s3','kg','hiz']
def rk_model(j):
    # j. sıradaki atın kazanmama riski: koşu özellikleri (AGF'siz) + o atın kendi özelliklerinin alana göre farkı + p'si
    cols=[c for c,k in enumerate(names) if k not in MARKET]
    A=[];y=[]
    for i,r in enumerate(R):
        p=OOF['ırk'][i]; o=list(np.argsort(-p)); h=o[min(j,len(o))-1]; X=r['X']
        A.append(np.r_[F[i,cols], X[h]-X.mean(0), math.log(p[h]/(1-p[h])), p[o[0]]-p[h]]); y.append(float(r['y']!=h) if len(o)>=j else 1.0)
    A=np.array(A); y=np.array(y); mu=A[TR].mean(0); sd=A[TR].std(0)+1e-9; Z=(A-mu)/sd
    w=logit(Z[TR],y[TR],l2=3.0); return 1/(1+np.exp(-(np.column_stack([np.ones(len(Z)),Z])@w))), y
te=~TR
RISK={}
for j in (1,2,3,4,5):
    r,y=rk_model(j); RISK[j]=r
    print(f"{j}. at gelmez: taban (her koşu) %{100*y[te].mean():.1f}  "+"  ".join(f"risk≥{t}: koşu %{100*np.mean(r[te]>=t):.0f} doğru %{100*y[te][r[te]>=t].mean():.1f}" for t in (0.9,0.93,0.95,0.97,0.98) if (r[te]>=t).any()))
def legp(i,th):
    p=OOF['ırk'][i].copy(); o=list(np.argsort(-p)); ex=[]
    for j in (1,2,3,4,5):
        if j<=len(o) and th.get(j) and RISK[j][i]>=th[j]: ex.append(o[j-1])
    for h in ex:
        rr=RISK[o.index(h)+1][i]; p[h]=0
    if ex:
        keep=[h for h in range(len(p)) if h not in ex]; tot=OOF['ırk'][i][ex].sum()
        # dışlanan atların payını risk tahminine göre küçült, kalanlara dağıt
        p[keep]=p[keep]/p[keep].sum()
    return p,ex
def kup(th):
    n=cost=pay=0;H=collections.Counter();W=[];E=collections.Counter();Eok=collections.Counter()
    for (d,c,last),py in PAY.items():
        if d<half: continue
        ks=[(d,c,k) for k in range(last-5,last+1)]
        if not all(k in IX for k in ks) or c=='izmir': continue
        ps=[]
        for k in ks:
            i=IX[k]; q,ex=legp(i,th); ps.append(q)
            for h in ex: j=list(np.argsort(-OOF['ırk'][i])).index(h)+1; E[j]+=1; Eok[j]+=R[i]['y']!=h
        cp,kb=opt(ps,144,1,1); h=sum(R[IX[k]]['y'] in cp[jj] for jj,k in enumerate(ks)); H[h]+=1;n+=1;cost+=kb*1.25
        if h==6: pay+=py; W.append(round(py))
    return f"altılı {n} 5/6 {H[5]} 6/6 {H[6]} ikramiye {pay:,.0f} net {pay-cost:+,.0f} {sorted(W)} dışlanan { {k:f'{Eok[k]}/{E[k]}' for k in E} }"
print('ŞU ANKİ (1. at, 0.8)        ', kup({1:0.8}))
for t in (0.95,0.97,0.98):
    print(f'+ 4. at ≥{t}             ', kup({1:0.8,4:t}))
    print(f'+ 5. at ≥{t}             ', kup({1:0.8,5:t}))
    print(f'+ 4. ve 5. at ≥{t}       ', kup({1:0.8,4:t,5:t}))
