"""Qué dijo el modelo antes de cada partido y qué pasó. Las predicciones de los próximos partidos se guardan en registro.json
(conviene traerlo de la página publicada si el contenedor es nuevo); las anteriores se reconstruyen solo con datos previos al partido."""
import json,os,glob,datetime as dt,numpy as np,usa,aprende,jugadores as jg
from motor import *
from collections import defaultdict
R0='/home/user/modelo/';REG=R0+'registro.json';FM=lambda l:l if l in usa.TU else 'fut'
JS={'mlb':[('po',1),('hi',1),('ci',1)],'nba':[('pt',1),('rb',1),('as',1)],'nfl':[('pa',1),('ca',1),('re',1)],'nhl':[('ti',2)],'fut':[('ti',2)],'ncf':[],'ncb':[]}
def final(fa,p,q,A):
    k=A[fa]['con' if q else 'sin'];b=q or p
    return [round(float(x),4) for x in (aprende.aplica(k['t'],p,q) if k['usa'] else b)]
def coher(fa,q,T):
    """goles esperados con ese total que dan la misma ventaja que la probabilidad"""
    if fa=='mlb':
        from statistics import NormalDist
        s=4.556*NormalDist().inv_cdf(min(.95,max(.05,q[0])));return [(T+s)/2,(T-s)/2]
    d=q[0]-q[-1];lo,hi=-T*.92,T*.92
    for _ in range(22):
        s=(lo+hi)/2;a,b=(T+s)/2,(T-s)/2;x=2*aprende.nhl(a,b)-1 if fa=='nhl' else (lambda r:r[0]-r[2])(res(matriz(a,b)))
        if x<d: lo=s
        else: hi=s
    return [(T+s)/2,(T-s)/2]
def historial(P,RE,N,A):
    O=json.load(open(R0+'repaso.json'));U=json.load(open(R0+'prueba_usa.json'));inv={v:k for k,v in N.items()};ab={}
    for x in glob.glob(R0+'us/dia/nfl_*'):
        for e in json.load(open(x)).get('events',[]):
            for c in e['competitions'][0]['competitors']: t=c['team'];ab[{'WSH':'WAS','LAR':'LA'}.get(t['abbreviation'],t['abbreviation'])]=t['displayName']
    nm=lambda z,t:ab.get(t,t) if z['l']=='nfl' else inv.get(t,t)
    I={z['id']:z for z in O if z['l'] in('nba','nhl','mlb','ncf','ncb')};K=defaultdict(list)
    for z in O:
        if z['l'] not in('nba','nhl','mlb','ncf','ncb') : K[z['l'],nm(z,z['h']),nm(z,z['a'])].append(z)
    def ent(z):
        q=final(z['f'],z['p'],z['q'],A);e=[(z['li'][1]+z['li'][0])/2,(z['li'][1]-z['li'][0])/2] if z.get('li') and z['l'] not in('nhl','mlb') else coher(z['f'],q,z['li'][1] if z.get('li') else sum(z['lam'])) if z['f'] in('nhl','mlb','fut') else z['lam'];return dict(q=q,e=[round(float(x),2) for x in e],c=int(bool(z['q'])),r=1)
    G=json.load(open(REG)) if os.path.exists(REG) else {};pr={};falta=[]
    for r in RE:
        if r['id'] in G: pr[r['id']]=G[r['id']];continue
        z=I.get(r['id']);d=dt.date.fromisoformat(r['t'][:10]).toordinal()
        if not z: z=next((x for x in K[r['l'],r['h'],r['a']] if abs(x['d']-d)<=1),None)
        if z: pr[r['id']]=ent(z)
        else: falta.append(r)
    for r in list(falta):   # el fichero de fútbol va un par de días por detrás
        if r['l'] not in L or r['st']!='post': continue
        ms=cargar(r['l']);d=dt.date.fromisoformat(r['t'][:10]).toordinal();S=[m for m in ms if m['_s']=='2627'];eq={m[k] for m in S for k in('HomeTeam','AwayTeam')};pv={m['HomeTeam'] for m in ms if m['_s']=='2526'};h,a=N.get(r['h'],r['h']),N.get(r['a'],r['a'])
        if h in eq and a in eq: x=lam(ajustar(ms,d,sorted(eq|pv),pv,200,.6,2),h,a);pr[r['id']]=ent(dict(l=r['l'],f='fut',p=[float(v) for v in res(matriz(*x))],q=None,lam=x));falta.remove(r)
    # jugadores: proyección con los partidos anteriores y lo que hicieron
    J=json.load(open(R0+'prueba_jug.json'));W=defaultdict(list)
    for r in RE:
        if r['st']=='post': W[r['l'],r['h'],r['a']].append((r['t'],r['id']))
    for l in {r['l'] for r in RE}-set(usa.NC):
        fa=FM(l);E=jg.Est(fa,*J[fa]['par'])
        for g in jg.historia(l):
            if g['l']!=l: E.ver(g);continue
            i=jg.junto(g['t'],W.get((l,g['h'],g['a']),[]))
            if i in pr:
                X={r['i']:r for r in g['J']};yn={r['n']:r for r in g['J']};real=lambda r,st:int(round(r['s'][st])) if r else None
                if pr[i].get('j'): pr[i]['j']=[x[:4]+[real(yn.get(x[0]),x[2])] for x in pr[i]['j']]
                else:
                    o=[]
                    for ti,(t,rv) in enumerate(((g['h'],g['a']),(g['a'],g['h']))):
                        u=E.TG.get(t) or [];ac=set().union(*u[-3:]) if u else set()
                        for st,n in JS[fa]:
                            c=[]
                            for k in ac:
                                h=E.H[k]
                                if fa=='mlb' and ((st=='po')!=bool(h[-1].get('qb')) or st=='po' and k not in X or st!='po' and h[-1].get('pit')): continue
                                if h[-1]['t']!=t or len(h)<5 or (st=='pa' and not h[-1].get('qb')): continue
                                b=E.base(k,st)
                                if b: c.append((b*E.riv(rv,st),k,h[-1]['n']))
                            o+=[[n_,ti,st,round(float(v),1),real(X.get(k),st)] for v,k,n_ in sorted(c,reverse=True)[:n]]
                    if o: pr[i]['j']=o
                pr[i]['k']=1
            E.ver(g)
    # guardar lo que decimos hoy de los próximos partidos (se sobrescribe hasta que empiezan)
    ah=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ');lim=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(15)).strftime('%Y-%m-%dT%H:%MZ');Y={}
    for x in json.load(open(R0+'jugadores.json')): Y[x['id']]=x['j']
    for p in P:
        if not ah<p['t']<lim: continue
        l,fa=p['l'],FM(p['l']);m=p['m'];q=[float(v) for v in limpiar(np.mean([c[1] for c in p['c']],0))] if p['c'] else [p['qs'],1-p['qs']] if p.get('qs') else None
        pm=[float(v) for v in res(matriz(*m))] if fa=='fut' else [w:=aprende.nhl(*m) if l=='nhl' else usa.Phi((m[0]-m[1])/U[l]['sd']),1-w]
        e=list(m)
        if l in('nfl','nba','ncf','ncb') and p.get('sp') and p.get('to'): T,mu=p['to'][0],-p['sp'][0];e=[(T+mu)/2,(T-mu)/2]
        elif fa in('nhl','mlb','fut'): e=coher(fa,final(fa,pm,q,A),p['to'][0] if p.get('to') else sum(m))
        j=[]
        for ti in(0,1):
            for st,n in JS[fa]: j+=[[x[0],ti,st,round(x[4][st][0],1),None] for x in sorted((x for x in Y.get(p['id'],[]) if x[1]==ti and st in x[4]),key=lambda x:-x[4][st][0])[:n]]
        G[p['id']]=dict(q=final(fa,pm,q,A),e=[round(float(x),2) for x in e],c=int(bool(q)),g=ah,t=p['t'],h=p['h'],a=p['a'],l=l,j=j)
    json.dump(G,open(REG,'w'),ensure_ascii=False,separators=(',',':'))
    pr.update({p['id']:G[p['id']] for p in P if p['id'] in G and p['id'] not in pr})
    # temporada completa
    TR={}
    for l in(*LX,*usa.TU):
        o=[z for z in O if z['l']==l and z['s']==(max(z['s'] for z in O if z['l']==l) if FM(l)==l else '2627')]
        if not o: continue
        v=[(final(z['f'],z['p'],z['q'],A),z) for z in o];ok=[int(np.argmax(q))==aprende.clase(z) for q,z in v];M=defaultdict(lambda:[0,0,0.])
        dm=[abs((lambda e:e[0]-e[1])(ent(z)['e'])-(z['g'][0]-z['g'][1])) for _,z in v]
        for k,(q,z) in zip(ok,v): x=M[dt.date.fromordinal(z['d']).strftime('%Y-%m')];x[0]+=1;x[1]+=k;x[2]+=max(q)
        TR[l]=dict(n=len(o),ok=int(sum(ok)),esp=round(float(np.mean([max(q) for q,_ in v])),3),dif=round(float(np.mean(dm)),1),mes=[[k,a,b,round(c/a,3)] for k,(a,b,c) in sorted(M.items())],c=sum(bool(z['q']) for z in o))
    AJ=json.load(open(R0+'ajuste_jug.json'))
    print('predicciones',len(pr),'de',len(RE),'guardadas',len(G),'sin',[(r['l'],r['h'],r['t'][:10],r['st']) for r in falta][:6])
    return pr,TR,AJ
