"""Prueba de NCAA: elige con temporadas anteriores y mide en las siguientes, también contra las cuotas de cierre que guarda ESPN. -> prueba_usa.json"""
import json,sys,numpy as np;from usa import *;from prueba_usa import ll,roi;from motor import limpiar;from multiprocessing import Pool
R0='/home/user/modelo/'
def equipo(l,hp,A,B):
    C=json.load(open(U+'cuotas.json'));df=lambda o:np.array([r['gh']-r['ga'] for r,_,_ in o]);mu=lambda o:np.array([x-y for _,x,y in o])
    sd=float(np.std(df(A)-mu(A)));st=float(np.std([r['gh']+r['ga']-x-y for r,x,y in A]));p=np.array([Phi(v/sd) for v in mu(B)]);y=df(B)>0
    k=[i for i,(r,_,_) in enumerate(B) if C.get(r['id'])];od=np.array([C[B[i][0]['id']]['c'] for i in k]);q=np.array([limpiar(c)[0] for c in od]);z=y[k];pk=p[k];w=np.c_[z,~z];g=w*od-1;i=np.arange(len(k));fv=od.argmin(1)
    li=[(df([B[i]])[0]+C[B[i][0]['id']]['sp'],B[i][0]['gh']+B[i][0]['ga']-C[B[i][0]['id']]['to'],-C[B[i][0]['id']]['sp'],df([B[i]])[0]) for i in k if C[B[i][0]['id']].get('sp') is not None and C[B[i][0]['id']].get('to')];li=np.array(li)
    al=A+B;n=61;F=np.zeros(n);Q=np.zeros(n)
    for d,m in zip(df(al),mu(al)):
        F[min(n-1,abs(d))]+=1
        for j in range(-n+1,n): Q[abs(j)]+=Phi((j+.5-m)/sd)-Phi((j-.5-m)/sd)
    cf=B_CF[l]
    return dict(hp=list(hp),sd=sd,sdt=st,n=len(B),acierto=float(((p>.5)==y).mean()),local=float(y.mean()),ll=ll(p,y),ll0=ll(np.full(len(y),y.mean()),y),campo=float(cf[0]),seguido=float(cf[1]),ll_mercado=ll(q,z),ll_modelo=ll(pk,z),ac_mercado=float(((q>.5)==z).mean()),ac_modelo=float(((pk>.5)==z).mean()),n_cuotas=len(k),
     estr=dict(fav=roi(g[i,fv]),nofav=roi(g[i,1-fv]),modelo=roi(g[np.c_[pk,1-pk]*od-1>.02])),margen=float((1/od).sum(1).mean()-1),w=[0.]+[round(float((c+10)/(e+10)),3) if m<(29 if l=='ncf' else 1) else 1 for m,(c,e) in enumerate(zip(F,Q)) if m],sd_linea=float(li[:,0].std()),sdt_linea=float(li[:,1].std()),n_li=len(li),sesgo=[float(li[:,0].mean()),float(li[:,1].mean())],frec=[float(c/len(al)) for c in F[:15]],nH=len(al),
     calib=[(float(p[c].mean()),float(y[c].mean()),int(c.sum())) for a in np.arange(0,1,.1) for c in[(p>=a)&(p<a+.1)] if c.sum()>10])
B_CF={}
if __name__=='__main__':
    G={'ncf':[(h,r) for h in(150,300,600) for r in(.1,.3,1)],'ncb':[(h,r) for h in(60,100,160) for r in(.1,.3,1)]};dv={'ncf':[2025],'ncb':[2026]};ts={'ncf':[2026],'ncb':[2027]};J=json.load(open(R0+'prueba_usa.json'))
    jobs=[(l,h,r,dv[l]) for l in G for h,r in G[l]]
    with Pool(4) as P:
        O=P.map(corre,jobs,chunksize=1);M={}
        for j,(o,_) in zip(jobs,O):
            if j[0]=='ncb': o=o[1500:]   # al principio de la primera temporada no hay con qué comparar
            e=float(np.mean([(r['yh']-r['ya']-x+y)**2 for r,x,y in o]));print(j,round(e**.5,3))
            M.setdefault(j[0],[]).append((e,j,o))
        for l in M: m=min(x[0] for x in M[l]);M[l]=max((x for x in M[l] if x[0]<=m*1.01),key=lambda x:(x[1][2],-x[0]))   # casi empatados: el más prudente
        T=P.map(corre,[(l,*M[l][1][1:3],ts[l]) for l in G])
    for l,(o,cf) in zip(G,T): B_CF[l]=cf;J[l]=equipo(l,M[l][1][1:3],M[l][2],o);print(l,json.dumps({k:v for k,v in J[l].items() if k!='w'},default=float));print('  w',J[l]['w'][:25])
    json.dump(J,open(R0+'prueba_usa.json','w'),default=float)
