"""Aprende de los errores: repasa cada partido ya jugado con lo que se sabía antes, y prueba si corregir mejora de verdad en partidos no vistos."""
import os;os.environ['OPENBLAS_NUM_THREADS']='1'
import json,numpy as np,usa,prueba,champions
from motor import *
from multiprocessing import Pool
R0='/home/user/modelo/';AM=lambda v:1+(v/100 if v>0 else 100/-v)
def nhl(a,b):   # igual que en la página: prórroga y portería vacía
    a,b=max(a,1),max(b,1);k=np.arange(13);F=np.array([factorial(i) for i in k],float);M=np.outer(np.exp(-a)*a**k/F,np.exp(-b)*b**k/F);t=np.trace(M)*1.6;w=np.tril(M,-1).sum()+t/2;return w/(np.tril(M,-1).sum()+np.triu(M,1).sum()+t)
def repasa():
    G=json.load(open(R0+'jug/mlb.json'));H=json.load(open(R0+'prueba.json'))['hp'];U=json.load(open(R0+'prueba_usa.json'));C=json.load(open(R0+'us/cuotas.json'));O=[]
    C.update({i:g['c'] for i,g in G.items() if g.get('c')})
    with Pool(4) as P:
        A=P.map_async(prueba.corre,[(l,*H,('2425','2526','2627')) for l in L],chunksize=1)
        K=P.apply_async(champions.corre,[(champions.PAR,('2425','2526','2627'))]);B=P.map(usa.corre,[(l,*U[l]['hp'],{2023,2024,2025,2026} if l=='nfl' else {2026,2027} if l=='mlb' else {2025,2026} if l=='ncf' else {2027}) for l in usa.TU],chunksize=1);A=A.get();K=K.get()
    casas=['B365','BFD','BV','BW','PP','SKB'];lam_={}
    for l,o in zip(L,A):
        for m,p,_ in o:
            od=[[f(m.get(c+z)) for z in 'HDA'] for c in casas];od=[x for x in od if not np.isnan(x).any()] or [x for x in [[f(m.get('Avg'+z)) for z in 'HDA']] if not np.isnan(x).any()]
            O.append(dict(l=l,f='fut',d=m['_d'],s=m['_s'],h=m['HomeTeam'],a=m['AwayTeam'],g=[m['gh'],m['ga']],p=[float(x) for x in p],q=[float(x) for x in limpiar(np.mean(od,0))] if od else None,lam=m.get('_lam')))
    for m,p,x in K: O.append(dict(l='CL',f='fut',d=m['_d'],s=m['_s'],id=m['id'],h=m['HomeTeam'],a=m['AwayTeam'],g=[m['gh'],m['ga']],p=[float(v) for v in p],q=None,lam=[round(v,2) for v in x]))
    for l,(o,_) in zip(usa.TU,B):
        for r,x,y in o:
            p=nhl(x,y) if l=='nhl' else usa.Phi((x-y)/U[l]['sd']);z=dict(l=l,f=l,d=r['d'],s=r['s'],id=r['id'],h=r['h'],a=r['a'],g=[r['gh'],r['ga']],p=[float(p),float(1-p)],q=None,lam=[round(float(x),2),round(float(y),2)])
            if l=='nfl':
                if not np.isnan(r['ml']).any(): z['q']=[float(v) for v in limpiar([AM(v) for v in r['ml']])]
                if r['sp']==r['sp'] and r['tl']==r['tl']: z['li']=[r['sp'],r['tl']]
            elif C.get(r['id']):
                c=C[r['id']];z['q']=[float(v) for v in limpiar(c['c'])]
                if c.get('sp') is not None and c.get('to'): z['li']=[-c['sp'],c['to']]
            O.append(z)
    return sorted(O,key=lambda z:z['d'])
def clase(z): g=z['g'];return (0 if g[0]>g[1] else 1 if g[0]==g[1] else 2) if len(z['p'])==3 else (0 if g[0]>g[1] else 1)
def aplica(t,p,q=None):
    p=np.asarray(p);z=t[0]*np.log(p)+t[2]*np.eye(p.shape[-1])[0]+(t[1]*np.log(np.asarray(q)) if q is not None else 0);e=np.exp(z-z.max(-1,keepdims=True));return e/e.sum(-1,keepdims=True)
def ajusta(P,Q,Y,t0,k=30.):
    """logística multinomial con freno hacia lo que ya se hacía (t0): con pocos datos casi no se mueve"""
    n,c=P.shape;X=np.stack([np.log(P),np.log(Q) if Q is not None else np.zeros_like(P),np.tile(np.eye(c)[0],(n,1))],-1);t=np.array(t0,float);D=np.diag([k*.6,k*.6 if Q is not None else 1e9,k*4])
    for _ in range(12):
        z=X@t;e=np.exp(z-z.max(1,keepdims=True));e/=e.sum(1,keepdims=True);m=np.einsum('nc,nck->nk',e,X);g=(X[np.arange(n),Y]-m).sum(0)-D@(t-t0);Hs=np.einsum('nc,nck,ncj->kj',e,X,X)-m.T@m+D;t=t+np.linalg.solve(Hs,g)
    return t
def prueba_f(O,merc):
    O=[z for z in O if z['q'] or not merc];P=np.array([z['p'] for z in O]);Q=np.array([z['q'] for z in O]) if merc else None;Y=np.array([clase(z) for z in O]);D=np.array([z['d'] for z in O]);t0=np.array([0,1,0] if merc else [1,0,0],float)
    if len(O)<250: return dict(n=len(O),antes=0,desp=0,lo=0,hi=0,ac0=0,ac1=0,t=[float(x) for x in t0],usa=False)   # muy pocos para corregir nada
    ini=max(150,int(len(O)*.25));B=Q if merc else P;N=B.copy();i=ini;ns=np.arange(len(O))
    while i<len(O):
        j=int(np.searchsorted(D,D[i]+7));j=max(j,i+1);k=int(np.searchsorted(D,D[i]));t=ajusta(P[:k],Q[:k] if merc else None,Y[:k],t0);N[i:j]=aplica(t,P[i:j],Q[i:j] if merc else None);i=j
    s=slice(ini,None);a=-np.log(B[ns,Y])[s];b=-np.log(N[ns,Y])[s];d=a-b;g=np.random.default_rng(1);bs=[d[g.integers(0,len(d),len(d))].mean() for _ in range(1500)];t=ajusta(P,Q,Y,t0)
    return dict(n=len(d),antes=round(float(a.mean()),4),desp=round(float(b.mean()),4),lo=round(float(np.quantile(bs,.05)),4),hi=round(float(np.quantile(bs,.95)),4),ac0=round(float((B.argmax(1)==Y)[s].mean()),4),ac1=round(float((N.argmax(1)==Y)[s].mean()),4),t=[round(float(x),3) for x in t],usa=bool(np.quantile(bs,.05)>0))
def aprende(O):
    A={}
    for fa in('fut',*usa.TU):
        o=[z for z in O if z['f']==fa and z['l']!='CL' and not(fa!='fut' and z['g'][0]==z['g'][1])];A[fa]=dict(con=prueba_f(o,True),sin=prueba_f(o,False))
    json.dump(A,open(R0+'ajuste.json','w'));return A
if __name__=='__main__':
    O=repasa();json.dump(O,open(R0+'repaso.json','w'));A=aprende(O)
    for k,v in A.items():
        for c in v: print(k,c,v[c])
    for fa in A:
        o=[z for z in O if z['f']==fa and z['q']];q=np.array([max(z['q']) for z in o]);y=np.array([int(np.argmax(z['q'])==clase(z)) for z in o]);print(fa,len(o),'favorito dicho',q.mean().round(3),'real',y.mean().round(3),[(round(float(q[(q>=a)&(q<a+.1)].mean()),2),round(float(y[(q>=a)&(q<a+.1)].mean()),2),int(((q>=a)&(q<a+.1)).sum())) for a in(.5,.6,.7,.8,.9) if ((q>=a)&(q<a+.1)).sum()>5])
