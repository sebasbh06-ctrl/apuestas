"""Champions League: pone en una misma escala a equipos de ligas distintas.
Cada equipo tiene ataque y defensa; cada liga, un nivel que solo se aprende de los partidos europeos (Champions, Europa y Conference)."""
import os;os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import csv,json,glob,sys,datetime as dt,numpy as np
from concurrent.futures import ThreadPoolExecutor
import subprocess,scipy.sparse as sp
from motor import cargar,matriz,res,f,FD
R0='/home/user/modelo/';DD=R0+'datos/';UE=('uefa.champions','uefa.europa','uefa.europa.conf')
DO=['E0','SP1','I1','D1','F1'];EX=['P1','N1','B1','T1','G1','SC0'];SS=['2223','2324','2425','2526','2627']
PAR=(450,4.,1.)   # días en que un partido pierde la mitad de su peso, freno por equipo, freno por liga
# nombre de ESPN -> nombre de football-data, para las ligas que solo se usan aquí
NX={'1. FC Heidenheim 1846':'Heidenheim','West Ham United':'West Ham','AEK Athens':'AEK','Ajax Amsterdam':'Ajax','Braga':'Sp Braga','Cercle Brugge KSV':'Cercle Brugge','FC Porto':'Porto','FC Twente':'Twente','FC Utrecht':'Utrecht','Feyenoord Rotterdam':'Feyenoord','Heart of Midlothian':'Hearts','Istanbul Basaksehir':'Buyuksehyr','KAA Gent':'Gent','NEC Nijmegen':'Nijmegen','Olympiacos':'Olympiakos','Racing Genk':'Genk','Sint-Truidense':'St Truiden','Sporting CP':'Sp Lisbon','Union St.-Gilloise':'St. Gilloise','Vitória de Guimaraes':'Guimaraes'}
def noms():
    import re,ast
    return {**ast.literal_eval(re.search(r"^N=(\{.*\})$",open(R0+'actualizar.py').read(),re.M)[1]),**NX}
def poda(d):
    o=[]
    for e in d.get('events',[]):
        c=e['competitions'][0];o.append(dict(id=e['id'],date=e['date'],season={k:e['season'].get(k) for k in('year','type','slug')},status=e['status'],competitions=[dict(neutralSite=c.get('neutralSite'),odds=c.get('odds'),competitors=[dict(homeAway=t['homeAway'],score=t.get('score'),linescores=[q.get('value') for q in t.get('linescores') or []],team={k:t['team'].get(k) for k in('id','displayName','shortDisplayName','abbreviation','color','logo')}) for t in c['competitors']])]))
    return dict(events=o)
def bajar(hoy):
    from jugadores_bajar import get
    q=[]
    for l in EX:
        for s in SS:
            if s==SS[-1] or not os.path.exists(f'{FD}{s}_{l}.csv'): q.append((f'https://football-data.co.uk/mmz4281/{s}/{l}.csv',f'{FD}{s}_{l}.csv'))
    m=[];y,k=2023,9
    while (y,k)<=((hoy+dt.timedelta(35)).year,(hoy+dt.timedelta(35)).month): m.append(f'{y}{k:02d}');y,k=(y+1,1) if k==12 else (y,k+1)
    viejo=(hoy-dt.timedelta(20)).strftime('%Y%m');u=[(c,x) for c in UE for x in m if x>=viejo or not os.path.exists(f'{DD}uefa_{c}_{x}.json')]
    with ThreadPoolExecutor(8) as X:
        list(X.map(lambda a:subprocess.run(['curl','-sfL','-m','30',a[0],'-o',a[1]]),q))
        for (c,x),d in zip(u,X.map(lambda a:get(f'soccer/{a[0]}/scoreboard?dates={a[1]}&limit=600'),u)):
            if d is not None: json.dump(poda(d),open(f'{DD}uefa_{c}_{x}.json','w'))
    print('europeos: descargas',len(q)+len(u))
def noventa(c):
    """goles en 90 minutos"""
    g=[]
    for s in('home','away'):
        t=next(z for z in c['competitors'] if z['homeAway']==s);g.append((t,int(float(t['score'] or 0)),[v for v in t['linescores'] if v is not None]))
    return g
def europeos(N=None):
    N=N or noms();o=[];T={}
    try: J=json.load(open(R0+'jug/CL.json'))
    except OSError: J={}
    for x in sorted(glob.glob(DD+'uefa_*.json')):
        cl='uefa.champions_' in x
        for e in json.load(open(x))['events']:
            if e['status']['type']['state']!='post' or not e['status']['type'].get('completed'): continue
            c=e['competitions'][0];g=noventa(c);ext=e['status'].get('period',2)>2;v=[int(sum(q[2][:2])) if ext and len(q[2])>2 else q[1] for q in g]
            h,a=[q[0]['team']['displayName'] for q in g];y=e['season']['year'];s=f'{y%100:02d}{y%100+1:02d}'
            r=dict(id=e['id'],_d=dt.date.fromisoformat(e['date'][:10]).toordinal(),_s=s,_l='CL' if cl else 'EU',HomeTeam=h,AwayTeam=a,H=N.get(h,h),A=N.get(a,a),gh=v[0],ga=v[1],sh=np.nan,sa=np.nan,nt=bool(c.get('neutralSite')))
            p=J.get(e['id'])
            if p and p['p'] and not ext: r['sh'],r['sa']=[sum(w[6].get('shotsOnTarget',0) for w in p['p'] if w[0]==t) for t in(h,a)]
            T[e['id']]=r
    return sorted(T.values(),key=lambda r:r['_d'])
def domesticos():
    o=[]
    for l in DO+EX:
        for m in cargar(l,[s for s in SS if os.path.exists(f'{FD}{s}_{l}.csv')]): o.append(dict(_d=m['_d'],_s=m['_s'],_l=l,H=m['HomeTeam'],A=m['AwayTeam'],gh=m['gh'],ga=m['ga'],sh=m['sh'],sa=m['sa'],nt=False))
    return o
def csvs(EU):
    """los partidos de Champions en el mismo formato que las demás ligas"""
    for s in sorted({m['_s'] for m in EU if m['_l']=='CL'}):
        with open(f'{FD}{s}_CL.csv','w',newline='') as g:
            w=csv.writer(g);w.writerow(['Div','Date','HomeTeam','AwayTeam','FTHG','FTAG','HST','AST'])
            for m in EU:
                if m['_l']=='CL' and m['_s']==s: d=dt.date.fromordinal(m['_d']);w.writerow(['CL',d.strftime('%d/%m/%Y'),m['HomeTeam'],m['AwayTeam'],m['gh'],m['ga'],*['' if v!=v else int(v) for v in(m['sh'],m['sa'])]])
class Mod:
    def __init__(s,DOM,EU,hoy,par=PAR):
        hl,rid,rl=par;ms=[m for m in DOM+EU if m['_d']<hoy and hoy-m['_d']<1000]
        s.lg={}
        for m in ms:
            if m['_l'] not in('CL','EU'): s.lg[m['H']]=m['_l'];s.lg[m['A']]=m['_l']
        eq=sorted({m[k] for m in ms for k in 'HA'});s.ix={e:i for i,e in enumerate(eq)};n=len(eq)
        G=DO+EX+['otras'];s.gi={g:i for i,g in enumerate(G)};C=DO+EX+['EU'];ci={c:i for i,c in enumerate(C)};s.n=n;s.nG=len(G);s.nC=len(C);s.ci=ci
        N=len(ms);h=np.array([s.ix[m['H']] for m in ms]);a=np.array([s.ix[m['A']] for m in ms]);co=np.array([ci.get(m['_l'],ci['EU']) for m in ms]);lo=np.array([0. if m['nt'] else 1. for m in ms])
        lh=np.array([s.gi[s.lg.get(m['H'],'otras')] for m in ms]);la=np.array([s.gi[s.lg.get(m['A'],'otras')] for m in ms])
        gh=np.array([m['gh'] for m in ms],float);ga=np.array([m['ga'] for m in ms],float);sh=np.array([m['sh'] for m in ms]);sa=np.array([m['sa'] for m in ms])
        ok=~np.isnan(sh)&~np.isnan(sa);k=(gh[ok].sum()+ga[ok].sum())/max(1,sh[ok].sum()+sa[ok].sum());yh=np.where(ok,.6*gh+.4*k*np.nan_to_num(sh),gh);ya=np.where(ok,.6*ga+.4*k*np.nan_to_num(sa),ga)
        r=np.arange(N);u=np.ones(N);c0=2*n;m0=c0+s.nG;H0=m0+s.nC;P=H0+s.nC
        # nivel de liga: sube por igual ataque y defensa, así que dentro de una liga se cancela
        R=np.r_[r,r,r,r,r,r, r+N,r+N,r+N,r+N,r+N];Cc=np.r_[h,n+a,c0+lh,c0+la,m0+co,H0+co, a,n+h,c0+la,c0+lh,m0+co];V=np.r_[u,-u,u,-u,u,lo, u,-u,u,-u,u]
        X=sp.csr_matrix((V,(R,Cc)),(2*N,P));y=np.r_[yh,ya];w=.5**((hoy-np.array([m['_d'] for m in ms]))/hl);W=np.r_[w,w];D=np.full(P,rid);D[c0:m0]=rl;D[m0:]=.05
        b=np.zeros(P);b[m0:H0]=.2;b[H0:]=.2;p0=b.copy();Xt=X.T.tocsr()
        for _ in range(6):
            mu=np.exp(X@b);g=Xt@(W*(y-mu))-D*(b-p0);Hs=(Xt@X.multiply((W*mu)[:,None]).tocsr()).toarray();Hs[np.diag_indices(P)]+=D;b=b+np.linalg.solve(Hs,g)
        s.b=b;s.c0=c0;s.m0=m0;s.H0=H0
    def fz(s,t):
        i=s.ix.get(t);c=s.b[s.c0+s.gi[s.lg.get(t,'otras')]];return (c,c) if i is None else (s.b[i]+c,s.b[s.n+i]+c)
    def lam(s,h,a,nt=False):
        (ah,dh),(aa,da)=s.fz(h),s.fz(a);e=s.ci['EU'];m=s.b[s.m0+e];return float(np.exp(ah-da+m+(0 if nt else s.b[s.H0+e]))),float(np.exp(aa-dh+m))
def corre(a):
    par,ss=a;D=domesticos();E=europeos();o=[];last=0;F=None
    for m in E:
        if m['_l']!='CL' or m['_s'] not in ss: continue
        if m['_d']-last>=6 or F is None: last=m['_d'];F=Mod(D,E,last,par)
        l=F.lam(m['H'],m['A'],m['nt']);o.append((m,res(matriz(*l)),l))
    return o
if __name__=='__main__':
    from multiprocessing import Pool
    ll=lambda o:-np.mean([np.log(p[0 if m['gh']>m['ga'] else 1 if m['gh']==m['ga'] else 2]) for m,p,_ in o])
    dev,tst=('2324','2425'),('2526','2627');G=[(h,r,l) for h in(200,300,450) for r in(1.,2.,4.) for l in(.2,1.)]
    with Pool(4) as P:
        R=P.map(corre,[(g,dev) for g in G],chunksize=1);v=[ll(o) for o in R];i=int(np.argmin(v));print('ajuste',len(R[0]),[(g,round(x,4)) for g,x in sorted(zip(G,v),key=lambda z:z[1])][:5]);T=corre((G[i],tst))
    b=np.bincount([0 if m['gh']>m['ga'] else 1 if m['gh']==m['ga'] else 2 for m,_,_ in R[0]],minlength=3)/len(R[0])
    print('prueba',G[i],len(T),'modelo',round(ll(T),4),'siempre lo mismo',round(ll([(m,b,0) for m,_,_ in T]),4),'dev base',round(ll([(m,b,0) for m,_,_ in R[0]]),4))
    for nom,A in(('dev',R[i]),('prueba',T)):
        q=np.array([max(p[0],p[2]) for _,p,_ in A]);y=np.array([(m['gh']>m['ga'])==(p[0]>=p[2]) and m['gh']!=m['ga'] for m,p,_ in A]);print(nom,'favorito dice',q.mean().round(3),'gana',y.mean().round(3),[(a,int(k.sum()),q[k].mean().round(2),y[k].mean().round(2)) for a in(.3,.4,.5,.6,.7,.8) if (k:=(q>=a)&(q<a+.1)).sum()])
