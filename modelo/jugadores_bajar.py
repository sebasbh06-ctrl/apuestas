"""Descarga y resume la ficha de jugadores de cada partido terminado (con caché)."""
import json,os,sys,subprocess,datetime as dt
from concurrent.futures import ThreadPoolExecutor
B='https://site.api.espn.com/apis/site/v2/sports/';C='/home/user/modelo/jug/'
LG={'nfl':'football/nfl','nba':'basketball/nba','nhl':'hockey/nhl','mlb':'baseball/mlb','MX':'soccer/mex.1','E0':'soccer/eng.1','SP1':'soccer/esp.1','I1':'soccer/ita.1','D1':'soccer/ger.1','F1':'soccer/fra.1','CL':'soccer/uefa.champions'}
US=('nfl','nba','nhl','mlb')
def am(v):
    try: v=float(str(v).replace('EVEN','100'));return round(1+(v/100 if v>0 else 100/-v),3)
    except Exception: return None
def get(u):
    for _ in range(3):
        r=subprocess.run(['curl','-sf','--compressed','-m','25',B+u],capture_output=True)
        if r.returncode==0:
            try: return json.loads(r.stdout)
            except ValueError: pass
    return None
def ficha(a):
    l,i=a;d=get(f'{LG[l]}/summary?event={i}')
    if not d: return i,None
    c=d['header']['competitions'][0];o=dict(id=i,t=c['date'],eq={x['homeAway']:x['team']['displayName'] for x in c['competitors']},p=[])
    if l in US:
        for t in d.get('boxscore',{}).get('players') or []:
            for g in t['statistics']:
                K=g.get('keys') or g.get('names') or []
                for x in g['athletes']:
                    if x.get('stats'): o['p'].append([t['team']['displayName'],x['athlete']['id'],x['athlete']['displayName'],(x['athlete'].get('position') or {}).get('abbreviation',''),bool(x.get('starter')),g.get('name') or g.get('type') or '',dict(zip(K,x['stats']))])
        if l=='mlb':   # cuotas de cierre del mismo partido
            for q in d.get('pickcenter') or []:
                c=[am((q.get(k+'TeamOdds') or {}).get('moneyLine')) for k in('home','away')]
                if None not in c: o['c']=dict(c=c,sp=q.get('spread'),to=q.get('overUnder'));break
    else:
        for t in d.get('rosters') or []:
            for x in t.get('roster') or []:
                s={q['name']:q.get('value') for q in x.get('stats',[])}
                if s.get('appearances'): o['p'].append([t['team']['displayName'],x['athlete']['id'],x['athlete']['displayName'],(x.get('position') or {}).get('abbreviation',''),bool(x.get('starter')),'',{k:s.get(k) or 0 for k in('totalGoals','goalAssists','totalShots','shotsOnTarget')}])
    return i,o
def bajar(hoy=None,solo=None):
    hoy=hoy or dt.date.today();M={'nfl':[(2026,m) for m in(9,10,11,12)]}
    ms=[(y,m) for y,m in((2026,8),(2026,9),(2026,10),(2026,11),(2026,12),*[(2027,k) for k in range(1,7)]) if (y,m)<=(hoy.year,hoy.month)]
    mm=[(y,m) for y in(2026,2027) for m in range(3,12) if (y,m)<=(hoy.year,hoy.month)]
    cl=[(y,m) for y in range(2024,2028) for m in range(1,13) if (2024,9)<=(y,m)<=(hoy.year,hoy.month)]
    with ThreadPoolExecutor(10) as X:
        q=[(l,f'{LG[l]}/scoreboard?dates={y}{m:02d}&limit=600') for l in LG if not solo or l in solo for y,m in(mm if l=='mlb' else cl if l=='CL' else [(2026,7)]+ms if l=='MX' else ms)]
        for l in LG:
            if solo and l not in solo: continue
            f=C+l+'.json';D=json.load(open(f)) if os.path.exists(f) else {};ids=[]
            for d in X.map(get,[u for k,u in q if k==l]):
                for e in (d or {}).get('events',[]):
                    if e['status']['type']['state']=='post' and e['status']['type'].get('completed') and not(l in US and e['season']['type']==1): ids.append(e['id'])
            n=[i for i in dict.fromkeys(ids) if i not in D]
            for i,o in X.map(ficha,[(l,i) for i in n]):
                if o: D[i]=o
            json.dump(D,open(f,'w'),ensure_ascii=False);print(l,len(ids),'nuevos',len(n),'total',len(D),flush=True)
if __name__=='__main__': bajar(solo=sys.argv[1:])
