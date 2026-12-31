"""Motor: Dixon-Coles con goles + tiros a puerta, peso temporal, y mezcla con el mercado."""
import csv, os, datetime as dt, numpy as np
from math import factorial
L={'E0':'Premier League','SP1':'LaLiga','I1':'Serie A','D1':'Bundesliga','F1':'Ligue 1','MX':'Liga MX'}   # ligas con su propio modelo; la Champions va aparte (champions.py)
LX={**L,'CL':'Champions League'}
T=['2122','2223','2324','2425','2526','2627']
FD='/home/user/modelo/fd/'
def f(x):
    try: v=float(x); return v if v==v else np.nan
    except: return np.nan
def cargar(liga,temps=T):
    out=[]
    for s in temps:
        if liga=='CL' and not os.path.exists(f'{FD}{s}_CL.csv'): continue
        for r in csv.DictReader(open(f'{FD}{s}_{liga}.csv',encoding='utf-8-sig',errors='replace')):
            if not r.get('HomeTeam') or r['FTHG']=='' : continue
            d=r['Date'].split('/'); y=int(d[2]); y+=2000 if y<100 else 0
            out.append(dict(r,_d=dt.date(y,int(d[1]),int(d[0])).toordinal(),_s=s,_l=liga,gh=int(r['FTHG']),ga=int(r['FTAG']),sh=f(r.get('HST')),sa=f(r.get('AST'))))
    return sorted(out,key=lambda r:r['_d'])
def ajustar(ms,hoy,equipos,prev,hl,w,rid):
    """Poisson ponderado con penalización. ms: partidos anteriores a hoy. prev: equipos de la temporada previa"""
    ix={e:i for i,e in enumerate(equipos)}; n=len(equipos)
    ms=[m for m in ms if m['_d']<hoy and hoy-m['_d']<900 and m['HomeTeam'] in ix and m['AwayTeam'] in ix]
    h=np.array([ix[m['HomeTeam']] for m in ms]);a=np.array([ix[m['AwayTeam']] for m in ms])
    gh=np.array([m['gh'] for m in ms],float);ga=np.array([m['ga'] for m in ms],float)
    sh=np.array([m['sh'] for m in ms]);sa=np.array([m['sa'] for m in ms])
    k=(gh.sum()+ga.sum())/max(1,np.nansum(sh)+np.nansum(sa))   # Liga MX no trae tiros: solo goles
    yh=np.where(np.isnan(sh),gh,w*gh+(1-w)*k*sh);ya=np.where(np.isnan(sa),ga,w*ga+(1-w)*k*sa)
    pw=.5**((hoy-np.array([m['_d'] for m in ms]))/hl); N=len(ms)
    X=np.zeros((2*N,2*n+2));r=np.arange(N)
    X[r,h]=1;X[r,n+a]=-1;X[r,2*n]=1;X[r,2*n+1]=1
    X[N+r,a]=1;X[N+r,n+h]=-1;X[N+r,2*n]=1
    y=np.r_[yh,ya];W=np.r_[pw,pw]
    pr=np.zeros(2*n+2);R=np.full(2*n+2,rid);R[2*n:]=1e-3
    for e,i in ix.items():
        if prev and e not in prev: pr[i]=pr[n+i]=-.18
    b=pr.copy();b[2*n]=np.log(1.25);b[2*n+1]=.2
    for _ in range(6):
        mu=np.exp(X@b);g=X.T@(W*(y-mu))-R*(b-pr);H=(X.T*(W*mu))@X+np.diag(R);b=b+np.linalg.solve(H,g)
    return ix,b,n
FA=np.array([factorial(i) for i in range(11)],float);K=np.arange(11)
def matriz(lh,la,rho=-.06):
    M=np.outer(np.exp(-lh)*lh**K/FA,np.exp(-la)*la**K/FA)
    M[0,0]*=1-lh*la*rho;M[0,1]*=1+lh*rho;M[1,0]*=1+la*rho;M[1,1]*=1-rho
    return M/M.sum()
def lam(fit,H,A):
    ix,b,n=fit;h,a=ix[H],ix[A]
    return float(np.exp(b[h]-b[n+a]+b[2*n]+b[2*n+1])),float(np.exp(b[a]-b[n+h]+b[2*n]))
def res(M): return np.array([np.tril(M,-1).sum(),np.trace(M),np.triu(M,1).sum()])
def over(M,l=2.5): return float(M[np.add.outer(K,K)>l].sum())
def limpiar(o):
    """quita el margen de la casa (método de potencia)"""
    q=1/np.array(o,float);lo,hi=.5,2.
    for _ in range(40):
        m=(lo+hi)/2
        if (q**m).sum()>1: lo=m
        else: hi=m
    q=q**lo;return q/q.sum()
def mezclar(p,q,a):
    z=np.asarray(p)**a*np.asarray(q)**(1-a);return z/z.sum()
