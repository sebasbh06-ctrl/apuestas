"""Ataque y defensa de cada equipo con su puesto en la liga, últimos resultados, historial entre los dos, bajas y ausencias."""
import lesiones,json,glob,os,subprocess,datetime as dt,numpy as np,usa,jugadores,premier
from motor import cargar,f
from collections import defaultdict
B='https://site.api.espn.com/apis/site/v2/sports/';H='/home/user/modelo/h2h/';R0='/home/user/modelo/'
E={'E0':'eng.1','SP1':'esp.1','I1':'ita.1','D1':'ger.1','F1':'fra.1','MX':'mex.1','CL':'uefa.champions'}
AB={'WSH':'WAS','LAR':'LA'};OK=['Out','Injured Reserve','Doubtful','Questionable','Day-To-Day','Suspension']
NM={'ncf':[['pt','puntos']],'ncb':[['pt','puntos']],'mlb':[['pt','carreras'],['hi','hits'],['hr','jonrones']],'nfl':[['pt','puntos'],['ca','yardas por tierra'],['re','yardas por aire']],'nba':[['pt','puntos'],['rb','rebotes'],['as','asistencias'],['tr','triples']],'nhl':[['go','goles'],['ti','tiros a puerta']],'fut':[['go','goles'],['xg','goles esperados'],['ti','tiros a puerta'],['co','córners']]}
def bajar(P):
    os.makedirs(H,exist_ok=True)
    j=[f'"{B}soccer/{E[p["l"]]}/summary?event={p["id"]}" "{H}{p["id"]}.json"' for p in P if p['l'] in E and not os.path.exists(f'{H}{p["id"]}.json')]
    if j: subprocess.run(['xargs','-P','8','-L1','sh','-c','curl -sfL --compressed -m 25 "$0" -o "$1"'],input='\n'.join(j),text=True)
def poner(P,N,bj):
    if bj: bajar(P);premier.bajar()
    inv={v:k for k,v in N.items()};inv.update({p['H']:p['h'] for p in P if 'H' in p});ab={}
    for x in glob.glob(R0+'us/dia/nfl_*'):
        for e in json.load(open(x)).get('events',[]):
            for c in e['competitions'][0]['competitors']: t=c['team'];ab[AB.get(t['abbreviation'],t['abbreviation'])]=t['displayName']
    NT={};fe=lambda d:dt.date.fromordinal(d).isoformat();T={};IM={};HH=defaultdict(list);FA={}
    for l in sorted({p['l'] for p in P}):
        us=l not in E;fam=l if us else 'fut';ks=[k for k,_ in NM[fam]];A=defaultdict(lambda:defaultdict(list));De=defaultdict(lambda:defaultdict(list));U=defaultdict(list)
        if us:
            R=usa.leer(l);S=max(r['s'] for r in R);nm=lambda t:ab.get(t,t);ini=fe(min(r['d'] for r in R if r['s']==S)-1)
            G=[(r['d'],nm(r['h']),nm(r['a']),r['gh'],r['ga'],r['s']==S,None,r['n']) for r in R]
        else: G=[(m['_d'],inv.get(m['HomeTeam'],m['HomeTeam']),inv.get(m['AwayTeam'],m['AwayTeam']),m['gh'],m['ga'],m['_s']=='2627',m,0) for m in cargar(l)]
        def suma(h,a,k,x,y):
            for t,v,w in((h,x,y),(a,y,x)):
                if v==v and w==w: A[t][k].append(v);De[t][k].append(w)
        for d,h,a,x,y,act,m,n in G:
            HH[l,frozenset((h,a))].append([fe(d),h,x,y,int(bool(n))])
            if not act: continue
            suma(h,a,ks[0],x,y)
            for t,o,g,c,ca in((h,a,x,y,1),(a,h,y,x,0)): U[t].append([fe(d),o,ca,g,c])
            if m:
                for k,p,q in(('xg','HxG','AxG'),('ti','HST','AST'),('co','HC','AC')): suma(h,a,k,f(m.get(p)),f(m.get(q)))
        J=[] if l in usa.NC else jugadores.partidos(l)
        if us and l not in usa.NC:
            J=[g for g in J if g['t'][:10]>=ini];pj=defaultdict(lambda:defaultdict(list))
            for g in J:
                if g['h'] not in U or g['a'] not in U: continue
                s={t:{k:sum(r['s'][k] for r in g['J'] if r['t']==t) for k in ks[1:]} for t in(g['h'],g['a'])}
                for k in ks[1:]: suma(g['h'],g['a'],k,s[g['h']][k],s[g['a']][k])
                for r in g['J']:
                    for k,v in r['s'].items(): pj[r['n']][k].append(v)
            q={'nfl':[('pa',150,'yardas de pase'),('re',45,'yardas de recepción'),('ca',40,'yardas de carrera')],'nba':[('pt',13,'puntos')],'nhl':[('pu',.6,'goles o asistencias')],'mlb':[('po',5,'ponches por partido como abridor'),('hi',.95,'hits')]}[l]
            IM[l]={n:next(f'promedia {v:.{int(l in("nhl","mlb"))}f} {w}' for v,w in c) for n,s in pj.items() if (c:=[(float(np.mean(s[k])),w) for k,m0,w in q if len(s.get(k,[]))>=3 and np.mean(s[k])>=m0])}
        elif not us:
            por=defaultdict(list)   # titulares habituales que llevan 2 o más partidos sin jugar
            for g in json.load(open(jugadores.C+l+'.json')).values():
                for t in g['eq'].values(): por[t].append((g['t'],{r[2]:r[4] for r in g['p'] if r[0]==t and (r[4] or r[3]!='')}))
            for t,g in por.items():
                g=[x for _,x in sorted(g,key=lambda z:z[0]) if len(x)>=11];o=[]
                for n in {n for x in g for n in x}:
                    c=0
                    while c<len(g) and n not in g[-1-c]: c+=1
                    prev=g[:len(g)-c];ti=sum(x.get(n) is True for x in prev)
                    if 2<=c<=12 and ti>=5 and sum(x.get(n) is True for x in prev[-8:])>=5: o.append([n,c,ti])
                FA[l,t]=sorted(o,key=lambda z:-z[2])[:6]
        eq=[t for t in U if len(U[t])>=3];pues=lambda X,t,k,s:1+sum(s*np.mean(X[o][k])>s*np.mean(X[t][k])+1e-9 for o in eq if X[o][k])
        T[l]={t:dict(n=len(U[t]),a=[[round(float(np.mean(A[t][k])),2),int(pues(A,t,k,1))] if A[t][k] else None for k in ks],d=[[round(float(np.mean(De[t][k])),2),int(pues(De,t,k,-1))] if De[t][k] else None for k in ks],u=U[t][-5:][::-1]) for t in eq}
        if l in usa.NC: w={p[k] for p in P if p['l']==l for k in'ha'};NT[l]=len(eq);T[l]={t:v for t,v in T[l].items() if t in w}   # son cientos: solo los que juegan pronto
    LE={}
    for l in usa.US:
        for t in json.load(open(f'{R0}us/inj_{l}.json')).get('injuries',[]):
            LE[l,t['displayName']]=[[i['athlete']['displayName'],(i['athlete'].get('position') or {}).get('abbreviation',''),i['status'],(i.get('details') or {}).get('type',''),(i.get('details') or {}).get('returnDate',''),i] for i in t['injuries'] if i['status'] in OK]
    PL,IM['E0']=premier.leer(dt.date.today());LE.update({('E0',t):v for t,v in PL.items()})
    for p in P:
        v=[[d,int(h==p['h']),*((x,y) if h==p['h'] else (y,x)),n] for d,h,x,y,n in HH[p['l'],frozenset((p['h'],p['a']))]]
        if p['l'] in E:
            try: ss=json.load(open(f'{H}{p["id"]}.json')).get('seasonseries',[])
            except Exception: ss=[]
            for e in(e for s in ss for e in s.get('events',[]) if e.get('status')=='post'):
                c={t['homeAway']:t for t in e['competitors']};d=dt.date.fromisoformat(e['date'][:10]);lo=c['home']['team']['displayName']==p['h']
                if {c[k]['team']['displayName'] for k in c}!={p['h'],p['a']} or any(abs((dt.date.fromisoformat(w[0])-d).days)<3 for w in v): continue
                s=[int(c[k]['score']) for k in(('home','away') if lo else ('away','home'))];v.append([d.isoformat(),int(lo),*s,int(bool(e.get('neutralSite')))])
            if p['l']!='E0' or not PL: p['fa']=[next((v for (a,t),v in FA.items() if t==p[k] and a!='CL'),FA.get(('CL',p[k]),[])) if p['l']=='CL' else FA.get((p['l'],p[k]),[]) for k in'ha']
        if p['l'] not in E and p['l'] not in usa.NC or p['l']=='E0' and PL: p['inj']=[[x if p['l']=='E0' else [*x[:2],lesiones.estado(x[5],p['t']),*x[3:5]] for x in LE.get((p['l'],p[k]),[])] for k in'ha']
        p['hh']=sorted(v,reverse=True)[:6]
    return dict(n=NT,nm=NM,e=T,im=IM,h2h=json.load(open(R0+'prueba_h2h.json')))
