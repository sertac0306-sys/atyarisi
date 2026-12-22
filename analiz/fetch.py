import re,time,requests,os,sys,datetime as dt
sys.path.insert(0,'/home/claude/atyarisi'); from app.tjk.cities import BY_SLUG
days=set(re.findall(r'^#(\d{4}-\d\d-\d\d)\|(\w+)',open('/home/claude/atyarisi/engine/yil.txt',encoding='utf-8').read(),re.M))
days|={(d.isoformat(),c) for d in [dt.date(2026,12,17)+dt.timedelta(i) for i in range(5)] for c in BY_SLUG}
days=sorted(x for x in days if x[0]>='2026-06-15')
ok=0
for d,c in days:
    fn=f'csv/{d}_{c}.csv'
    if os.path.exists(fn): continue
    y,m,dd=d.split('-'); n=BY_SLUG[c].name
    u=f"https://medya-cdn.tjk.org/raporftp/TJKPDF/{y}/{d}/CSV/GunlukYarisSonuclari/{dd}.{m}.{y}-{n}-GunlukYarisSonuclari-TR.csv"
    try:
        r=requests.get(u,timeout=30)
        if r.status_code==200 and len(r.content)>500: open(fn,'wb').write(r.content); ok+=1
    except Exception as e: print(e)
    time.sleep(0.7)
print('indirilen',ok,'gün',len(days))
