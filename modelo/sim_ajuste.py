"""¿Cuánto se mueve cada jugador con los puntos de su equipo? Se estima con partidos ya jugados (primer 65 %)
y solo se usa si en los partidos siguientes acierta mejor que suponer que no tienen relación -> sim.json"""
import os;os.environ['OPENBLAS_NUM_THREADS']='1'
import json,re,ast,glob,datetime as dt,numpy as np,jugadores as jg
from multiprocessing import Pool
from scipy.stats import norm,poisson
from scipy.optimize import minimize
R0='/home/user/modelo/'
def juegos(f):
    """{clave del partido de jugadores: (marcador, esperado local, esperado visita, prob. de ganar local)}"""
    O=[z for z in json.load(open(R0+'repaso.json')) if z['f']==f and z['l']!='CL' and z['lam']];S={}
    N=ast.literal_eval(re.search(r"^N=(\{.*\})$",open(R0+'actualizar.py').read(),re.M)[1])
    AB={}
    if f=='nfl':   # siglas de la NFL -> nombre completo
        for l in glob.glob(R0+'us/dia/*')+glob.glob(R0+'us/*.json'):
            if 'nfl' not in l: continue
            for t,b in re.findall(r'"abbreviation":\s*"([A-Z]{2,3})",\s*"displayName":\s*"([^"]+)"',open(l,errors='ignore').read()): AB[{'WSH':'WAS','LAR':'LA'}.get(t,t)]=b
    byid={z.get('id'):z for z in O};bn={}
    for z in O: bn.setdefault((AB.get(z['h'],z['h']),AB.get(z['a'],z['a'])),[]).append(z)
    tot=0
    for l in jg.LS[f]:
        for g in json.load(open(jg.C+l+'.json')).values():
            h,a=g['eq']['home'],g['eq']['away'];z=byid.get(g['id']);tot+=1
            if not z:
                d=dt.date.fromisoformat(g['t'][:10]).toordinal();c=[x for x in bn.get((N.get(h,h),N.get(a,a)) if f=='fut' else (h,a),[]) if abs(x['d']-d)<=2]
                z=c[0] if c else None
            if not z: continue
            x,y=z['lam'];T,s=x+y,x-y
            if z.get('li'): T=z['li'][1];s=z['li'][0] if f in('nfl','nba') else s
            p=(z['q'] or z['p'])[0];S[l+g['t']+h]=(z['g'],max((T+s)/2,.2),max((T-s)/2,.2),p,z['q'] or z['p'])
    print(f,'partidos con jugadores',tot,'unidos',len(S),flush=True);return S
def lims(st,yd,d,mu,y):
    if yd: F=lambda v:np.interp(v/mu,d,np.linspace(0,1,41));return F(y-.5),F(y+.5)
    z=jg.nb(mu,d);c=np.cumsum([z(k) for k in range(int(y)+1)]);return (c[-2] if y>0 else 0),c[-1]
def uno(f):
    J=json.load(open(R0+'prueba_jug.json'))[f];S=juegos(f);o=jg.recorre(jg.LS[f],f,J['par']);R={};rng=np.random.default_rng(3);alto=f in('nfl','nba')
    G=list(S.values());sd=np.std([g[0][i]-g[1+i] for g in G for i in(0,1)])
    def zt(m,v): 
        if alto: return norm.ppf(np.clip((norm.cdf((v+.5-m)/sd)+norm.cdf((v-.5-m)/sd))/2,.001,.999))
        return norm.ppf(np.clip(poisson.cdf(v,m)-poisson.pmf(v,m)/2,.001,.999))
    # simulación de cada partido para la prueba
    K=4000;sim={}
    for k,(g,x,y,p,q) in S.items():
        if alto: a=np.round(rng.normal(x,sd,K));b=np.round(rng.normal(y,sd,K))
        else: a=rng.poisson(x,K);b=rng.poisson(y,K)
        w=(a>b)+(a==b)*(.5 if f!='fut' else 0.);pw=np.clip(w.mean(),.02,.98);sim[k]=(zt(x,a),zt(y,b),np.where(w==1,p/pw,np.where(w==0,(1-p)/(1-pw),1))/K,w)
    for st in jg.ST[f]:
        yd=st in jg.YD;X=[(x[1],max(x[2],.02),x[3],x[6],x[8]) for x in o if x[0]==st and x[6] in S];A=[x for x in X if x[0]<=.65];B=[x for x in X if x[0]>.65]
        if len(A)<150 or len(B)<80: R[st]=dict(n=len(X),b=[0,0],usa=False);print(f,st,len(A),len(B),'pocos datos');continue
        a=np.array([x[1:3] for x in A]);d=np.quantile(a[:,1]/a[:,0],np.linspace(0,1,41)) if yd else max(1e-3,((a[:,1]-a[:,0])**2-a[:,0]).sum()/(a[:,0]**2).sum())
        def prep(L):
            o=[]
            for _,mu,y,k,i in L:
                g=S[k];lo,hi=lims(st,yd,d,mu,y);o.append((norm.ppf(np.clip(lo,1e-6,1-1e-6)),norm.ppf(np.clip(hi,1e-6,1-1e-6)),zt(g[1+i],g[0][i]),zt(g[2-i],g[0][1-i])))
            return np.array(o)
        Z=prep(A)
        def nll(b):
            s=np.sqrt(max(.1,1-b@b));m=Z[:,2:]@b;return -np.log(np.maximum(norm.cdf((Z[:,1]-m)/s)-norm.cdf((Z[:,0]-m)/s),1e-9)).sum()+20*b@b
        b=minimize(nll,np.zeros(2),method='Nelder-Mead').x
        # prueba: jugador supera su línea y su equipo gana, los dos juntos
        D={};s=np.sqrt(1-b@b)
        for _,mu,y,k,i in B:
            L=max(.5,np.floor(mu)+.5);p=1-(np.interp(L/mu,d,np.linspace(0,1,41)) if yd else sum(jg.nb(mu,d)(j) for j in range(int(L)+1)));p=float(np.clip(p,.01,.99))
            z=sim[k];zi=z[i];zo=z[1-i];w=z[3] if i==0 else 1-z[3]
            if f=='fut': w=(z[3]==1) if i==0 else (z[3]==0)
            q=S[k][4];pw=q[0] if i==0 else q[-1]
            c=norm.sf((norm.ppf(1-p)-b[0]*zi-b[1]*zo)/s);wt=z[2]
            pj=float((c*w*wt).sum()/max(1e-9,(w*wt).sum())*pw);pj=min(pj,p-.002,pw-.002);pj=max(pj,p+pw-.998,.002)
            g=S[k][0];won=(g[i]>g[1-i]);ov=y>L
            f4=lambda j:[j,p-j,pw-j,1-p-pw+j];ix=0 if ov and won else 1 if ov else 2 if won else 3
            D.setdefault(k,[]).append((-np.log(max(1e-3,f4(p*pw)[ix])),-np.log(max(1e-3,f4(pj)[ix])),p*pw,pj,ov and won))
        E=np.array([[sum(v[0]-v[1] for v in q),len(q)] for q in D.values()]);g_=np.random.default_rng(1);bs=[(lambda e:e[0]/e[1])(E[g_.integers(0,len(E),len(E))].sum(0)) for _ in range(1500)];V=np.array([v for q in D.values() for v in q],float)
        lo=float(np.quantile(bs,.05));R[st]=dict(n=len(X),np=len(V),b=[round(float(x),3) for x in b],lo=round(lo,5),mej=round(float(E[:,0].sum()/E[:,1].sum()),5),juntos=[round(float(V[:,j].mean()),3) for j in(2,3,4)],usa=lo>0)
        print(f,st,R[st],flush=True)
    return f,R
if __name__=='__main__':
    import sys;FF=sys.argv[1:] or ['mlb','nhl','fut','nfl','nba']
    with Pool(4) as P: R=dict(P.map(uno,FF,chunksize=1))
    if sys.argv[1:]: R={**json.load(open(R0+'sim.json')),**R}
    json.dump(R,open(R0+'sim.json','w'))
