import sys,json;sys.path.insert(0,'/home/user/modelo')
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from motor import *
from multiprocessing import Pool
def corre(a):
    liga,hl,w,rid,ts=a;ms=cargar(liga);out=[]
    for s in ts:
        S=[m for m in ms if m['_s']==s];eq=sorted({m['HomeTeam'] for m in S}|{m['AwayTeam'] for m in S})
        ant=T[T.index(s)-1];prev={m['HomeTeam'] for m in ms if m['_s']==ant}
        todos=sorted(set(eq)|prev);fit=None;last=0
        for m in S:
            if m['_d']-last>=7 or fit is None:
                last=m['_d'];fit=ajustar(ms,last,todos,prev if s!='2122' else None,hl,w,rid)
            lh,la=lam(fit,m['HomeTeam'],m['AwayTeam']);m['_lam']=[round(lh,2),round(la,2)];M=matriz(lh,la);out.append((m,res(M),over(M)))
    return out
def ll(P,Y): return -np.mean(np.log(P[np.arange(len(Y)),Y]))
def arr(o): 
    Y=np.array([0 if m['gh']>m['ga'] else 1 if m['gh']==m['ga'] else 2 for m,_,_ in o]);return np.array([p for _,p,_ in o]),Y
def od(o,cs): return np.array([[f(m.get(c)) for c in cs] for m,_,_ in o])
if __name__=='__main__':
    dev=['2223','2324'];test=['2425','2526','2627']
    with Pool(4) as P:
        grid=[(h,w,r) for h in(120,200,300,450) for w in(.2,.4,.6) for r in(.3,.8,2)]
        jobs=[(l,)+g+(dev,) for g in grid for l in L]
        R=P.map(corre,jobs,chunksize=2);best=None
        for i,g in enumerate(grid):
            o=sum(R[i*5:i*5+5],[]);v=ll(*arr(o))
            if best is None or v<best[0]: best=(v,g,o)
        print('mejor',best[:2]);D=best[2]
        TT=sum(P.map(corre,[(l,)+best[1]+(test,) for l in L]),[])
    A=['AvgH','AvgD','AvgA'];MX=['MaxH','MaxD','MaxA'];C=['AvgCH','AvgCD','AvgCA'];B=['B365H','B365D','B365A']
    def limp(o,cs):
        x=od(o,cs);return np.array([limpiar(r) if not np.isnan(r).any() else [np.nan]*3 for r in x])
    def filt(o): x=np.c_[od(o,A),od(o,MX),od(o,C),od(o,B)];ok=~np.isnan(x).any(1)&(x>1).all(1);return [m for m,k in zip(o,ok) if k]
    D,TT=filt(D),filt(TT)
    p,Y=arr(D);q=limp(D,A);al=min(np.arange(0,1.01,.05),key=lambda a:ll(np.array([mezclar(x,y,a) for x,y in zip(p,q)]),Y))
    po=np.array([z for _,_,z in D]);OU=['Avg>2.5','Avg<2.5']
    qo=np.array([limpiar(r)[0] for r in od(D,OU)]);yo=np.array([m['gh']+m['ga']>2.5 for m,_,_ in D])
    bl=lambda p,q,a:np.array([mezclar([x,1-x],[y,1-y],a)[0] for x,y in zip(p,q)])
    lb=lambda p,y:-np.mean(np.log(np.where(y,p,1-p)))
    ao=min(np.arange(0,1.01,.05),key=lambda a:lb(bl(po,qo,a),yo))
    print('dev n',len(D),'peso modelo 1x2',al,'goles',ao)
    p,Y=arr(TT);q=limp(TT,A);c=limp(TT,C);b=np.array([mezclar(x,y,al) for x,y in zip(p,q)])
    freq=np.bincount(Y)/len(Y)
    J={'hp':best[1],'peso':float(al),'peso_goles':float(ao),'n':len(TT),'n_dev':len(D)}
    J['logloss']={'base':ll(np.tile(freq,(len(Y),1)),Y),'modelo':ll(p,Y),'mezcla':ll(b,Y),'mercado':ll(q,Y),'cierre':ll(c,Y)}
    J['acierto']={k:float((v.argmax(1)==Y).mean()) for k,v in dict(modelo=p,mercado=q,mezcla=b).items()}
    qoT=np.array([limpiar(r)[0] if not np.isnan(r).any() else np.nan for r in od(TT,OU)]);ok=~np.isnan(qoT)
    poT=np.array([z for _,_,z in TT])[ok];yT=np.array([m['gh']+m['ga']>2.5 for m,_,_ in TT])[ok]
    J['ll_goles']={'modelo':lb(poT,yT),'mercado':lb(qoT[ok],yT),'mezcla':lb(bl(poT,qoT[ok],ao),yT)}
    rng=np.random.default_rng(1);best_=od(TT,MX);b3=od(TT,B);av=od(TT,A);W=np.eye(3)[Y]
    def sim(mask,o):
        g=(W*o-1)[mask];n=len(g)
        if not n:return dict(n=0)
        bs=[g[rng.integers(0,n,n)].mean() for _ in range(2000)]
        return dict(n=n,roi=g.mean(),lo=np.percentile(bs,2.5),hi=np.percentile(bs,97.5),clv=float((o*c-1)[mask].mean()),cuota=float(o[mask].mean()))
    E=lambda P,o,t:(P*o-1)>t
    J['estr']={'todo_media':sim(np.ones_like(av,bool),av),'todo_max':sim(np.ones_like(av,bool),best_),
     'fav_b365':sim(np.eye(3,dtype=bool)[q.argmax(1)],b3)}
    for t in(.02,.05):
        J['estr'][f'modelo_b365_{t}']=sim(E(p,b3,t),b3);J['estr'][f'modelo_max_{t}']=sim(E(p,best_,t),best_)
        J['estr'][f'mezcla_max_{t}']=sim(E(b,best_,t),best_);J['estr'][f'consenso_max_{t}']=sim(E(q,best_,t),best_);J['estr'][f'consenso_b365_{t}']=sim(E(q,b3,t),b3)
    ba=[(1,1.5),(1.5,2),(2,3),(3,5),(5,8),(8,100)]
    J['bandas']=[dict(de=x,a=y,**sim((av>=x)&(av<y),av)) for x,y in ba]
    J['calib']=[]
    for x in np.arange(0,.9,.1):
        k=(p>=x)&(p<x+.1);J['calib'].append((float(p[k].mean()),float(W[k].mean()),int(k.sum())))
    J['margen']={}
    for n,pre in dict(Bet365='B365',Bwin='BW',Betfair_casa='BFD',BetVictor='BV',Pinnacle='PS',WilliamHill='WH',PaddyPower='PP',Skybet='SKB',Media='Avg',Mejor='Max').items():
        x=od(TT,[pre+z for z in 'HDA']);x=x[~np.isnan(x).any(1)&(np.nan_to_num(x)>1).all(1)]
        if len(x): J['margen'][n]=(float((1/x).sum(1).mean()-1),len(x))
    json.dump(J,open('/home/user/modelo/prueba.json','w'),indent=1,default=float);print(json.dumps(J,default=lambda v:round(float(v),4)))
