"""Corrige las probabilidades de jugadores con los fallos anteriores, solo donde mejora en partidos no vistos."""
import json,numpy as np,jugadores as jg
from multiprocessing import Pool
R0='/home/user/modelo/';LO=lambda p:np.log(p/(1-p));S=lambda z:1/(1+np.exp(-z))
def disp(a,yd): return np.quantile(a[:,1]/a[:,0],np.linspace(0,1,41)) if yd else max(1e-3,((a[:,1]-a[:,0])**2-a[:,0]).sum()/(a[:,0]**2).sum())
def casos(X,d,yd):
    P=[];Y=[];K=[]
    for mu,y,k in X:
        for L in sorted({max(.5,np.floor(mu*c)+.5) for c in(.5,.7,.9,1.1,1.3)}):
            if yd: p=1-float(np.interp(L/mu,d,np.linspace(0,1,41)))
            else: z=jg.nb(mu,d);p=1-sum(z(i) for i in range(int(L)+1))
            P.append(p);Y.append(y>L);K.append(k)
    return np.clip(np.array(P),.02,.98),np.array(Y,float),np.array(K)
def aj(P,Y,n):
    x=np.c_[np.ones(len(P)),LO(P)];t0=np.array([0,1.]);t=t0.copy();w=1/3;D=np.diag([20.,20.])   # varias líneas del mismo jugador valen como una y media
    for _ in range(12): p=S(x@t);t=t+np.linalg.solve((x.T*(w*p*(1-p)))@x+D,x.T@(w*(Y-p))-D@(t-t0))
    return t
def uno(f):
    J=json.load(open(R0+'prueba_jug.json'))[f];o=jg.recorre(jg.LS[f],f,J['par']);R={}
    for st in jg.ST[f]:
        yd=st in jg.YD;X=[(x[1],(max(x[2],.02),x[3],x[6])) for x in o if x[0]==st]
        if len(X)<300: continue
        A=[];B=[];Y=[];K=[]
        for c in np.arange(.5,1,.1):
            a=[x for g,x in X if g<=c];b=[x for g,x in X if c<g<=c+.1]
            if len(a)<150 or not b: continue
            d=disp(np.array([z[:2] for z in a]),yd);t=aj(*casos(a,d,yd)[:2],len(a));p,y,k=casos(b,d,yd);A.append(p);B.append(S(t[0]+t[1]*LO(p)));Y.append(y);K.append(k)
        A,B,Y,K=map(np.concatenate,(A,B,Y,K));l=lambda p:-np.where(Y>0,np.log(p),np.log(1-p));D=l(A)-l(B);u,ix=np.unique(K,return_inverse=True);s=np.bincount(ix,D);n=np.bincount(ix);g=np.random.default_rng(1);bs=[]
        for _ in range(1000): i=g.integers(0,len(u),len(u));bs.append(s[i].sum()/n[i].sum())
        d=np.array(J['st'][st]['dist']) if yd else J['st'][st]['dist'];t=aj(*casos([x for _,x in X],d,yd)[:2],len(X));z=(A>.6)&(A<.85);lo=float(np.quantile(bs,.05))
        R[st]=dict(n=len(X),antes=round(float(l(A).mean()),4),desp=round(float(l(B).mean()),4),lo=round(lo,5),t=[round(float(v),3) for v in t],usa=lo>0,nz=int(z.sum()))
    return f,R
if __name__=='__main__':
    with Pool(4) as P: R=dict(P.map(uno,['nfl','nba','nhl','mlb','fut'],chunksize=1))
    json.dump(R,open(R0+'ajuste_jug.json','w'))
    print('jugadores: corrige',[(f,s) for f in R for s,v in R[f].items() if v['usa']])
