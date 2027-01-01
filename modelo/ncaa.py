"""NCAA (fútbol americano y básquetbol de hombres): calendario y resultados de ESPN -> us/nc_*.json"""
import json,os,sys,datetime as dt
from concurrent.futures import ThreadPoolExecutor
from jugadores_bajar import get
U='/home/user/modelo/us/';NC=('ncf','ncb');GRA={'2','4','7','8','23'}   # ACC, Big East, Big Ten, Big 12 y SEC
RU={'ncf':'football/college-football/scoreboard?groups=80&limit=300','ncb':'basketball/mens-college-basketball/scoreboard?groups=50&limit=400'}
def corto(e):
    """solo lo que usa el modelo: la respuesta completa pesa muchísimo"""
    c=e['competitions'][0];T=lambda t:{k:t['team'].get(k) for k in('id','displayName','shortDisplayName','abbreviation','color','logo','conferenceId')}
    return dict(id=e['id'],date=e['date'],season=e['season'],status=e['status'],competitions=[dict(neutralSite=c.get('neutralSite'),timeValid=c.get('timeValid'),notes=[n.get('headline','') for n in c.get('notes') or []],odds=(c.get('odds') or [])[:1],competitors=[dict(homeAway=t['homeAway'],score=t.get('score','0'),rk=(t.get('curatedRank') or {}).get('current',99),team=T(t)) for t in c['competitors']])])
def leer(l): 
    f=f'{U}nc_{l}.json';return json.load(open(f)) if os.path.exists(f) else dict(d={},e={})
def bajar(hoy,atras=0):
    """por día en básquetbol y por semana en americano; lo terminado no se vuelve a pedir"""
    for l in NC:
        D=leer(l);q=[];H=hoy.isoformat()
        if l=='ncb':
            for s in((hoy.year if hoy.month>6 else hoy.year-1)-1,hoy.year if hoy.month>6 else hoy.year-1):
                a=dt.date(s,11,1)
                while a<=min(dt.date(s+1,4,12),hoy+dt.timedelta(8)):
                    if D['d'].get(a.isoformat(),'')<=(a+dt.timedelta(2)).isoformat(): q.append((a.isoformat(),f'{RU[l]}&dates={a:%Y%m%d}'))
                    a+=dt.timedelta(1)
        else:
            s0=hoy.year if hoy.month>6 else hoy.year-1
            for s in range(s0-3,s0+1):
                for t,w in[(2,w) for w in range(1,17)]+[(3,1)]:
                    k=f'{s}-{t}-{w}';ya=D['d'].get(k,'')
                    if not ya or s==s0 and not(D.get('f',{}).get(k)): q.append((k,f'{RU[l]}&dates={s}&seasontype={t}&week={w}'))
        with ThreadPoolExecutor(8) as X:
            for (k,_),r in zip(q,X.map(lambda z:get(z[1]),q)):
                if r is None: continue
                E=[corto(e) for e in r.get('events',[])]
                for e in E: D['e'][e['id']]=e
                D['d'][k]=H
                if l=='ncf': D.setdefault('f',{})[k]=int(bool(E) and all(e['status']['type']['state']=='post' for e in E))
        json.dump(D,open(f'{U}nc_{l}.json','w'),ensure_ascii=False,separators=(',',':'));print(l,'pedidos',len(q),'partidos',len(D['e']),flush=True)
def grande(e):
    """Top 25 o una de las cinco conferencias grandes; en los tazones, todos"""
    return any(1<=(t['rk'] if 'rk' in t else (t.get('curatedRank') or {}).get('current',99))<=25 or t['team'].get('conferenceId') in GRA for t in e['competitions'][0]['competitors'])
if __name__=='__main__': bajar(dt.datetime.now(dt.timezone.utc).date())
