"""MLB: resultados desde 2025 y próximos partidos. Guarda solo lo necesario de cada día (los archivos originales pesan mucho)."""
import datetime as dt,json,os,glob
from concurrent.futures import ThreadPoolExecutor
from jugadores_bajar import get
U='/home/user/modelo/us/'
def poda(d):
    o=[]
    for e in d.get('events',[]):
        c=e['competitions'][0];o.append(dict(id=e['id'],date=e['date'],name=e.get('name'),season=e['season'],status=e['status'],links=[z for z in e.get('links',[]) if 'summary' in z.get('rel',[])][:1],competitions=[dict(neutralSite=c.get('neutralSite'),timeValid=c.get('timeValid'),odds=c.get('odds'),competitors=[dict(homeAway=t['homeAway'],score=t.get('score'),linescores=[{'displayValue':q.get('displayValue')} for q in t.get('linescores') or []],team={k:t['team'].get(k) for k in('id','displayName','shortDisplayName','abbreviation','color','logo')},probables=[dict(id=q['athlete']['id'],n=q['athlete']['displayName']) for q in t.get('probables') or [] if q.get('athlete')]) for t in c['competitors']])]))
    return dict(events=o)
def bajar(hoy):
    for f in glob.glob(U+'dia/mlb_*'):
        if os.path.getsize(f)>1000 and '"playByPlayAvailable"' in open(f).read(3000): d=poda(json.load(open(f)));json.dump(d,open(f,'w'))
    q=[]
    for a,b in((dt.date(2025,3,18),dt.date(2025,11,2)),(dt.date(2026,3,24),dt.date(2026,11,6)),(dt.date(2027,3,24),hoy+dt.timedelta(5))):
        while a<=b:
            d=a.strftime('%Y%m%d')
            if a>=hoy-dt.timedelta(4) or not os.path.exists(f'{U}dia/mlb_{d}.json'): q.append(d)
            a+=dt.timedelta(1)
    with ThreadPoolExecutor(8) as X:
        for d,r in zip(q,X.map(lambda d:get(f'baseball/mlb/scoreboard?dates={d}&limit=100'),q)):
            if r: json.dump(poda(r),open(f'{U}dia/mlb_{d}.json','w'))
    # si está en pausa, los dos primeros días de la temporada que viene
    I=[];y,m=hoy.year,hoy.month
    if hoy.month in(11,12,1,2,3):
        for _ in range(6):
            r=poda(get(f'baseball/mlb/scoreboard?dates={y}{m:02d}&limit=600') or {});I=[e for e in r['events'] if e['season']['type']==2 and e['status']['type']['state']=='pre']
            if I: ds=sorted({e['date'][:10] for e in I})[:2];I=[e for e in I if e['date'][:10] in ds];break
            y,m=(y+1,1) if m==12 else (y,m+1)
    json.dump(dict(events=I),open(U+'mlb_ini.json','w'));print('mlb días',len(q),'inicio',len(I))
if __name__=='__main__': bajar(dt.datetime.now(dt.timezone.utc).date())
