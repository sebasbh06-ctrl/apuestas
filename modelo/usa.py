"""Modelos NFL / NBA / NHL: ataque y defensa por equipo, peso temporal, descanso."""
import os;os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import json,glob,csv,datetime as dt,numpy as np
from math import erf,sqrt
U='/home/user/modelo/us/'
OFF=.3;US=('nfl','nba','nhl','mlb');NC=('ncf','ncb');TU=US+NC   # NC: NCAA, sin jugadores
Phi=lambda x:.5*(1+erf(x/sqrt(2)))
def leer(l):
    R={};
    if l=='nfl':
        for r in csv.DictReader(open(U+'nfl_games.csv')):
            if r['home_score']=='' or int(r['season'])<2012: continue
            v=lambda k:float(r[k]) if r[k] not in('','NA') else np.nan
            R[r['game_id']]=dict(d=dt.date.fromisoformat(r['gameday']).toordinal(),s=int(r['season']),h=r['home_team'],a=r['away_team'],gh=int(r['home_score']),ga=int(r['away_score']),n=r['location']!='Home',ot=0,ml=[v('home_moneyline'),v('away_moneyline')],sp=v('spread_line'),so=[v('home_spread_odds'),v('away_spread_odds')],tl=v('total_line'),to=[v('over_odds'),v('under_odds')])
    elif l in NC:
        import ncaa
        for e in ncaa.leer(l)['e'].values():
            s=e['status']['type']
            if s['state']!='post' or not s.get('completed') or s['name'] in('STATUS_CANCELED','STATUS_POSTPONED'): continue
            c=e['competitions'][0];x={t['homeAway']:t for t in c['competitors']};d=dt.datetime.fromisoformat(e['date'].replace('Z','+00:00'))-dt.timedelta(hours=8)
            R[e['id']]=dict(d=d.date().toordinal(),s=e['season']['year'],h=x['home']['team']['displayName'],a=x['away']['team']['displayName'],gh=int(x['home']['score']),ga=int(x['away']['score']),n=bool(c.get('neutralSite')),ot=int(e['status'].get('period',0)>(4 if l=='ncf' else 2)))
        R={i:r for i,r in R.items() if r['gh']!=r['ga']}
    else:
        for f in glob.glob(f'{U}dia/{l}_*'):
            for e in json.load(open(f)).get('events',[]):
                if e['status']['type']['state']!='post' or e['season']['type'] in(1,) or not e['status']['type'].get('completed'): continue
                c=e['competitions'][0];x={t['homeAway']:t for t in c['competitors']}
                d=dt.datetime.fromisoformat(e['date'].replace('Z','+00:00'))-dt.timedelta(hours=8)
                R[e['id']]=dict(d=d.date().toordinal(),s=e['season']['year'],h=x['home']['team']['displayName'],a=x['away']['team']['displayName'],gh=int(x['home']['score']),ga=int(x['away']['score']),n=bool(c.get('neutralSite')),ot=int(e['status'].get('period',0)>{'nhl':3,'mlb':9}.get(l,4)))
        from collections import Counter
        k=Counter(t for r in R.values() for t in(r['h'],r['a']));R={i:r for i,r in R.items() if k[r['h']]>50 and k[r['a']]>50}
    for i,r in R.items(): r['id']=i
    R=sorted(R.values(),key=lambda r:r['d']);last={}
    for r in R:
        r['bh'],r['ba']=[int(r['d']-last.get(t,0)==1) for t in(r['h'],r['a'])];last[r['h']]=last[r['a']]=r['d']
        if l in('mlb','ncf'): r['bh']=r['ba']=0   # juegan casi a diario: no aporta
        r['yh'],r['ya']=r['gh'],r['ga']
        if l=='nhl' and r['ot']:   # goles en tiempo reglamentario
            m=min(r['gh'],r['ga']);r['yh']=r['ya']=m
    return R
class Mod:
    def __init__(s,l,R,hl,rid):
        s.l=l;s.T=sorted({r['h'] for r in R}|{r['a'] for r in R});s.ix={t:i for i,t in enumerate(s.T)};n=s.n=len(s.T);s.hl=hl;s.rid=rid
        s.R=R;s.D=np.array([r['d'] for r in R]);N=len(R);X=np.zeros((2*N,2*n+3));h=[s.ix[r['h']] for r in R];a=[s.ix[r['a']] for r in R];i=np.arange(N)
        nn=np.array([.5*(not r['n']) for r in R]);bh=np.array([r['bh'] for r in R]);ba=np.array([r['ba'] for r in R])
        X[i,h]=1;X[i,n+np.array(a)]=1;X[N+i,a]=1;X[N+i,n+np.array(h)]=1;X[:,2*n]=1;X[i,2*n+1]=nn;X[N+i,2*n+1]=-nn
        X[i,2*n+2]=(ba-bh)*.5;X[N+i,2*n+2]=(bh-ba)*.5;s.X=X;s.y=np.array([r['yh'] for r in R]+[r['ya'] for r in R],float);s.N=N
    def fit(s,hoy):
        k=(s.D<hoy)&(s.D>hoy-900);i=np.r_[k,k];w=np.tile(.5**((hoy-s.D[k])/s.hl),2);X=s.X[i];P=np.full(X.shape[1],float(s.rid));P[-3]=1e-6;P[-2:]=1
        s.b=np.linalg.solve((X.T*w)@X+np.diag(P),X.T@(w*s.y[i]))
        if s.l=='mlb': s.b[-2]+=OFF   # el local no batea la novena si va ganando: gana más de lo que dice su ventaja en carreras
        return s
    def row(s,h,a,n=0,bh=0,ba=0):
        g=lambda p,q:s.b[s.ix[p]]+s.b[s.n+s.ix[q]]+s.b[-3];e=.5*(not n)*s.b[-2]+.5*(ba-bh)*s.b[-1]
        return g(h,a)+e,g(a,h)-e
class ModN(Mod):
    """el mismo cálculo para cientos de equipos: solo suma las casillas que no son cero. Los que casi no juegan contra la primera división van juntos."""
    def __init__(s,l,R,hl,rid):
        from collections import Counter,defaultdict
        k=Counter(t for r in R for t in(r['h'],r['a']));s.l=l;s.T=['*']+sorted(t for t,c in k.items() if c>=(8 if l=='ncf' else 15));s.ix=defaultdict(int);s.ix.update({t:i for i,t in enumerate(s.T)});n=s.n=len(s.T);s.hl=hl;s.rid=rid
        s.R=R;s.D=np.array([r['d'] for r in R]);s.N=len(R);h=np.array([s.ix[r['h']] for r in R]);a=np.array([s.ix[r['a']] for r in R]);u=np.ones(s.N)
        nn=np.array([.5*(not r['n']) for r in R]);b=np.array([(r['ba']-r['bh'])*.5 for r in R]);z=2*n
        J=lambda p,q:np.stack([p,n+q,np.full(s.N,z),np.full(s.N,z+1),np.full(s.N,z+2)],1);s.J=np.r_[J(h,a),J(a,h)];s.V=np.r_[np.stack([u,u,u,nn,b],1),np.stack([u,u,u,-nn,-b],1)];s.y=np.array([r['yh'] for r in R]+[r['ya'] for r in R],float)
    def fit(s,hoy):
        k=(s.D<hoy)&(s.D>hoy-900);i=np.r_[k,k];w=np.tile(.5**((hoy-s.D[k])/s.hl),2);J,V=s.J[i],s.V[i];m=2*s.n+3
        G=np.bincount((J[:,:,None]*m+J[:,None,:]).ravel(),weights=(V[:,:,None]*V[:,None,:]*w[:,None,None]).ravel(),minlength=m*m).reshape(m,m);g=np.bincount(J.ravel(),weights=(V*(w*s.y[i])[:,None]).ravel(),minlength=m)
        P=np.full(m,float(s.rid));P[-3]=1e-6;P[-2:]=1;s.b=np.linalg.solve(G+np.diag(P),g);return s
_AB=None
def abridores():
    """Lanzador abridor de MLB: ponches, bases por bola y jonrones por entrada con lo anterior a cada partido.
    Devuelve {partido:(carreras de más que permite el abridor local, y el visitante)} y una función para los próximos."""
    global _AB
    if _AB: return _AB
    J=json.load(open('/home/user/modelo/jug/mlb.json'));H={};L=[1e-6,0.];A={}
    ip=lambda s:(lambda a:int(a[0])+int(a[1] if len(a)>1 else 0)/3)(str(s).split('.'))
    def val(i):
        h=H.get(i)
        if L[0]<50 or not h: return 0.
        lf=L[1]/L[0];return .1*((h[1]+70*lf)/(h[0]+70)-lf)*min(6.5,(h[0]+10)/(h[2]+2))
    for g in sorted(J.values(),key=lambda g:g['t']):
        V=[(p[0],p[1],p[4],ip(p[6]['fullInnings.partInnings']),13*float(p[6]['homeRuns'])+3*float(p[6]['walks'])-2*float(p[6]['strikeouts'])) for p in g['p'] if 'ERA' in p[6]]
        st={t:i for t,i,ti,_,_ in V if ti};A[g['id']]=tuple(val(st.get(g['eq'][k])) for k in('home','away'))
        for t,i,ti,a,b in V:
            L[0]+=a;L[1]+=b
            if ti: h=H.setdefault(i,[0,0,0]);h[0]+=a;h[1]+=b;h[2]+=1
    _AB=(A,val);return _AB
def corre(a):
    l,hl,rid,ss=a;R=leer(l);m=(ModN if l in NC else Mod)(l,R,hl,rid);o=[];last=0
    for r in R:
        if r['s'] not in ss: continue
        if r['d']-last>=(4 if l not in('nfl','ncf') else 5) or not last: last=r['d'];m.fit(last)
        x,y=m.row(r['h'],r['a'],r['n'],r['bh'],r['ba'])
        if l=='mlb': u=abridores()[0].get(r['id'],(0,0));x+=u[1];y+=u[0]
        o.append((r,x,y))
    return o,m.b[-2:]
