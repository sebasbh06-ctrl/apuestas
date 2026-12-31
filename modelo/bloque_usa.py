"""Prepara los próximos partidos de NFL/NBA/NHL para la página."""
from usa import *;import subprocess
E={'nfl':'football/nfl','nba':'basketball/nba','nhl':'hockey/nhl','mlb':'baseball/mlb'};B='https://site.api.espn.com/apis/site/v2/sports/'
AB={'WSH':'WAS','LAR':'LA'}
def dec(s):
    try: v=float(s);return round(1+(v/100 if v>0 else 100/-v),3)
    except: return None
def num(s):
    try: return float(str(s).lstrip('ou'))
    except: return None
def bajar(hoy):
    j=[('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv',U+'nfl_games.csv')]
    for l,e in E.items():
        j.append((B+e+'/injuries',f'{U}inj_{l}.json'))
        for i in range(-4,13 if l=='nfl' else 6) if l!='mlb' else ():
            d=(hoy+dt.timedelta(i)).strftime('%Y%m%d');j.append((f'{B}{e}/scoreboard?dates={d}&limit=100',f'{U}dia/{l}_{d}.json'))
        if l in('nba','nhl'):   # días que faltan o que se guardaron antes de jugarse
            for i in range(-150,-4):
                d=(hoy+dt.timedelta(i)).strftime('%Y%m%d');f=f'{U}dia/{l}_{d}.json'
                if d>='20261001' and (not os.path.exists(f) or any(e['status']['type']['state']!='post' and e['status']['type'].get('name') not in('STATUS_POSTPONED','STATUS_CANCELED') for e in json.load(open(f)).get('events',[]))): j.append((f'{B}{e}/scoreboard?dates={d}&limit=100',f))
    subprocess.run(['xargs','-P','8','-L1','sh','-c','curl -sfL --compressed -m 25 "$0" -o "$1"'],input='\n'.join(f'"{a}" "{b}"' for a,b in j),text=True)
def usa(hoy):
    lejos=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(14)).strftime('%Y-%m-%dT%H:%MZ')
    J=json.load(open('/home/user/modelo/prueba_usa.json'));P=[]
    ES={'Out':'baja','Injured Reserve':'lesión larga','Doubtful':'muy dudoso','Questionable':'duda','Day-To-Day':'duda'};OR=list(ES)
    for l in E:
        R=leer(l);m=Mod(l,R,*J[l]['hp']).fit(hoy.toordinal()+1);S=max(r['s'] for r in R);inj={}
        for t in json.load(open(f'{U}inj_{l}.json')).get('injuries',[]):
            v=[(OR.index(i['status']),i['athlete'].get('position',{}).get('abbreviation','')!='QB',i['athlete']['displayName'],i['athlete'].get('position',{}).get('abbreviation','')) for i in t['injuries'] if i['status'] in ES]
            v.sort(key=lambda x:(x[1],[0,3,1,2,2][x[0]]));inj[t['displayName']]=dict(n=len(v),v=[f'{n} ({p+", " if p else ""}{ES[OR[k]]})' for k,_,n,p in v[:6]])
        def forma(t):
            g=[r for r in R if r['s']==S and t in(r['h'],r['a'])];w=[(r['gh']>r['ga'])==(r['h']==t) if r['gh']!=r['ga'] else None for r in g]
            return dict(r=''.join('E' if x is None else 'G' if x else 'P' for x in w[-5:]),w=sum(x is True for x in w),l=sum(x is False for x in w))
        evs={}
        for f in glob.glob(f'{U}dia/{l}_*'):
            if f[-13:-5]<(hoy-dt.timedelta(4)).strftime('%Y%m%d'): continue
            for e in json.load(open(f)).get('events',[]): evs[e['id']]=e
        if l=='mlb' and not any(e['status']['type']['state']=='pre' and e['season']['type'] in(2,3) for e in evs.values()): evs.update({e['id']:e for e in json.load(open(U+'mlb_ini.json'))['events']})
        dia=lambda e:(dt.datetime.fromisoformat(e['date'].replace('Z','+00:00'))-dt.timedelta(hours=8)).date().toordinal()
        jug={(t['team']['id'],dia(e)) for e in evs.values() for t in e['competitions'][0]['competitors']}
        for e in evs.values():
            if e['status']['type']['state']!='pre' or e['season']['type'] not in(2,3,5): continue
            c=e['competitions'][0];x={t['homeAway']:t for t in c['competitors']};T=[x[s]['team'] for s in('home','away')];n=[t['displayName'] for t in T]
            K=[AB.get(t['abbreviation'],t['abbreviation']) for t in T] if l=='nfl' else n
            if any(k not in m.ix for k in K): print('sin equipo',l,K);continue
            b=[int(l not in('nfl','mlb') and (t['id'],dia(e)-1) in jug) for t in T];a,z=m.row(*K,bool(c.get('neutralSite')),*b)
            ab=None
            if l=='mlb':   # abridores anunciados
                ab=[next(((q['id'],q['n']) for q in x[s].get('probables') or []),('','')) for s in('home','away')];va=abridores()[1];a+=va(ab[1][0]);z+=va(ab[0][0])
            o=(c.get('odds') or [None])[0] or {};g=lambda k,s,w:((o.get(k) or {}).get(s) or {}).get(w) or {}
            cl=[dec(g('moneyline',s,'close').get('odds')) for s in('home','away')];op=[dec(g('moneyline',s,'open').get('odds')) for s in('home','away')]
            C=[['DraftKings',cl,None]] if None not in cl else [];p=dict(id=e['id'],l=l,t=e['date'],h=n[0],a=n[1],m=[round(float(a),2),round(float(z),2)],c=C,b=b,inj=[inj.get(k,dict(n=0,v=[])) for k in n],f=[forma(k) for k in K],mov=op if C and None not in op and op!=cl else None)
            if l=='mlb': p['ab']=ab
            if e['date']>lejos: p['lej']=1
            if c.get('timeValid') is False: p['sh']=1;p['t']=e['date'][:10]+'T18:00Z'
            for k,q,s in(('sp','pointSpread',('home','away')),('to','total',('over','under'))):
                li=num(g(q,s[0],'close').get('line'));od=[dec(g(q,y,'close').get('odds')) for y in s];l0=num(g(q,s[0],'open').get('line'))
                if li is not None and None not in od: p[k]=[li,od,l0]
            if p.get('sh') and any(z.get('sh') and z['h']==p['h'] and z['a']==p['a'] for z in P): continue   # ESPN repite el mismo partido sin fecha fija
            P.append(p)
    return P,J
