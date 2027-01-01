"""Resultados de los últimos días y marcadores del momento -> resultados.json"""
import json,datetime as dt,ncaa
from concurrent.futures import ThreadPoolExecutor
from jugadores_bajar import get,LG,US as US0
US=(*US0,*ncaa.NC)
def ev(e,l):
    c=e['competitions'][0];x={t['homeAway']:t for t in c['competitors']};s=e['status'];id={x[k]['team']['id']:i for i,k in enumerate(('home','away'))}
    r=dict(id=e['id'],l=l,t=e['date'],st=s['type']['state'],n=s['type']['name'],d=s['type'].get('shortDetail',''),c=s.get('displayClock',''),p=s.get('period',0),h=x['home']['team']['displayName'],a=x['away']['team']['displayName'],s=[x[k].get('score','') for k in('home','away')])
    ln=[[str(q.get('displayValue','')) for q in x[k].get('linescores') or []] for k in('home','away')]
    if any(ln) and l in US: r['ln']=ln
    g=[[id.get((d.get('team') or {}).get('id'),0),d.get('clock',{}).get('displayValue',''),(d.get('athletesInvolved') or [{}])[0].get('displayName',''),'p.p.' if d.get('ownGoal') else 'pen.' if d.get('penaltyKick') else ''] for d in c.get('details') or [] if d.get('scoringPlay') and not d.get('shootout')]
    if g: r['g']=g
    j=[[i,q.get('name',''),q['leaders'][0]['athlete']['displayName'],q['leaders'][0].get('displayValue','')] for i,k in enumerate(('home','away')) for q in x[k].get('leaders') or [] if q.get('leaders') and l in US and l!='mlb' and q.get('name')!='rating']
    if j: r['j']=j
    u=next((z['href'] for z in e.get('links',[]) if 'summary' in z.get('rel',[])),None) or next((z['href'] for z in e.get('links',[])),'')
    if u.startswith('https://'): r['u']=u
    return r
def resultados(dias=10):
    ah=dt.datetime.now(dt.timezone.utc);ini=ah-dt.timedelta(dias);ms=sorted({ini.strftime('%Y%m'),ah.strftime('%Y%m')});R={}
    q=[(l,f'{LG[l]}/scoreboard?dates={m}&limit=600') for l in LG for m in ms]+[(l,f'{LG[l]}/scoreboard') for l in LG]
    with ThreadPoolExecutor(8) as X:
        for (l,_),d in zip(q,X.map(lambda z:get(z[1]),q)):
            for e in (d or {}).get('events',[]):
                if e['season'].get('type')!=1 or l not in US:
                    if e['status']['type']['state']!='pre' and e['date']>=ini.strftime('%Y-%m-%dT%H:%MZ'): R[e['id']]=ev(e,l)
    # NCAA: por día, solo Top 25 y conferencias grandes (en americano, todo)
    q=[('ncb',ncaa.RU['ncb']+f'&dates={ah-dt.timedelta(i):%Y%m%d}') for i in range(dias+1)]+[('ncf',ncaa.RU['ncf']+f'&dates={ah-dt.timedelta(i):%Y%m%d}') for i in range(dias+1)]
    with ThreadPoolExecutor(8) as X:
        for (l,_),d in zip(q,X.map(lambda z:get(z[1]),q)):
            for e in (d or {}).get('events',[]):
                if e['status']['type']['state']!='pre' and e['date']>=ini.strftime('%Y-%m-%dT%H:%MZ') and (l=='ncf' or ncaa.grande(e)): R[e['id']]=ev(e,l)
    for l in ncaa.NC:
        if not any(r['l']==l and r['st']=='post' for r in R.values()):
            for e in sorted((e for e in ncaa.leer(l)['e'].values() if e['status']['type'].get('completed') and (l=='ncf' or ncaa.grande(e))),key=lambda e:e['date'])[-10:]: R[e['id']]=ev(e,l)
    for l in LG:   # liga en pausa: los últimos partidos que se jugaron
        if any(r['l']==l and r['st']=='post' for r in R.values()): continue
        v=[];y,m=ah.year,ah.month
        for _ in range(4):
            v+=[e for e in (get(f'{LG[l]}/scoreboard?dates={y}{m:02d}&limit=600') or {}).get('events',[]) if e['status']['type'].get('completed') and not(l in US and e['season'].get('type')==1)]
            if len(v)>=10: break
            y,m=(y-1,12) if m==1 else (y,m-1)
        for e in sorted(v,key=lambda e:e['date'])[-10:]: R[e['id']]=ev(e,l)
    try: J=json.load(open('/home/user/modelo/jug/nfl.json'))
    except OSError: J={}
    for r in R.values():   # la NFL no trae destacados en el calendario: salen de la ficha
        if r['l']=='nfl' and r['id'] in J:
            j=[]
            for i,t in enumerate((r['h'],r['a'])):
                for cat,k in(('passing','passingYards'),('rushing','rushingYards'),('receiving','receivingYards')):
                    q=[(float(p[6].get(k) or 0),p[2]) for p in J[r['id']]['p'] if p[0]==t and p[5]==cat]
                    if q: v,n=max(q);j.append([i,k,n,str(int(v))])
            if j: r['j']=j
    try: J=json.load(open('/home/user/modelo/jug/mlb.json'))
    except OSError: J={}
    for r in R.values():
        if r['l']=='mlb' and r['id'] in J:
            j=[]
            for i,t in enumerate((r['h'],r['a'])):
                B=[p for p in J[r['id']]['p'] if p[0]==t];nu=lambda p,k:int(float(p[6].get(k) or 0))
                for c,k,pit in(('po','strikeouts',1),('hi','hits',0),('ci','RBIs',0),('hr','homeRuns',0)):
                    q=[(nu(p,k),p[2]) for p in B if ('ERA' in p[6])==bool(pit)]
                    if q and max(q)[0]>0: v,n=max(q,key=lambda z:z[0]);j.append([i,c,n,str(v)])
            if j: r['j']=j
    o=sorted(R.values(),key=lambda r:r['t']);s=dict(gen=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),r=o)
    t='{"gen":"%s","r":[\n'%s['gen']+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in o)+'\n]}'
    open('/home/user/modelo/resultados.json','w').write(t);print('resultados',len(o),'en juego',sum(r['st']=='in' for r in o),len(t)//1000,'KB');return o
if __name__=='__main__': resultados()
