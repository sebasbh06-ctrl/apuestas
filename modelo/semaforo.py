"""Acierto histórico por deporte, tipo de apuesta y qué tan segura parecía -> semaforo.json
Ganador: favorito con 50 % o más (probabilidad dicha antes del partido). Jugador: la línea alternativa que la página sugiere
(la más alta que aún saldría al menos el 65 %), calculada con partidos anteriores; se cuenta en el último 35 % de cada temporada."""
import os;os.environ['OPENBLAS_NUM_THREADS']='1'
import json,numpy as np,jugadores as jg,aprende,aprende_jug as aj,usa
from multiprocessing import Pool
R0='/home/user/modelo/';B=[.5,.6,.7,.8,1.01];MIN={'pt':9.5,'rb':3.5,'as':2.5,'ti':1.5,'re':24.5,'ca':24.5,'rc':2.5,'hi':.5,'po':2.5}
NIV={'m':(.5,.6),'a':(.22,.35)}   # NFL: apuesta intermedia y arriesgada, la línea más baja que cae en ese rango
def banda(p): return max(0,sum(p>=b for b in B)-1)
def jugador(f):
    J=json.load(open(R0+'prueba_jug.json'))[f];AJ=json.load(open(R0+'ajuste_jug.json'))[f];o=jg.recorre(jg.LS[f],f,J['par']);R={}
    for st in jg.ST[f]:
        una=st in('go','td','hr') and not(f!='fut' and f!='nhl' and st=='go')
        if st not in MIN and not una: continue
        yd=st in jg.YD;X=[(x[1],max(x[2],.02),x[3],x[6]) for x in o if x[0]==st];a=[x[1:] for x in X if x[0]<=.65];b=[x[1:] for x in X if x[0]>.65]
        if len(a)<150 or not b: continue
        d=aj.disp(np.array([z[:2] for z in a]),yd);t=aj.aj(*aj.casos(a,d,yd)[:2],len(a)) if AJ.get(st,{}).get('usa') else None;Z=[]
        def mas(mu,L):
            if yd: p=1-float(np.interp(L/mu,d,np.linspace(0,1,41)))
            else: z=jg.nb(mu,d);p=1-sum(z(k) for k in range(int(L)+1))
            return p if t is None or p<=.02 or p>=.98 else float(aj.S(t[0]+t[1]*aj.LO(p)))
        if f=='nfl' and st!='pa':
            for k,(lo,hi) in NIV.items():
                V=[]
                for mu,y,_ in b:
                    L=.5 if una else MIN[st]
                    while (p:=mas(mu,L))>hi and not una: L+=5 if yd else 1
                    if lo<=p<=hi: V.append((p,y>L))
                if V: R[st+'|'+k]=V
        for mu,y,_ in b:
            if una:
                p=mas(mu,.5)
                if p>=.2: Z.append((p,y>.5))
                continue
            L=MIN[st];s=None
            while L<mu*1.2+1:
                p=mas(mu,L)
                if p<.65: break
                s=(p,y>L);L+=5 if yd else 1
            if s: Z.append(s)
        if Z: R[st]=Z
    return f,R
def cel(Z):
    Z=np.array(Z,float);return [len(Z),round(float(Z[:,0].mean()),3),round(float(Z[:,1].mean()),3)]
def tabla(Z):
    return dict(t=cel(Z),b=[cel(z) if (z:=[x for x in Z if banda(x[0])==i]) else None for i in range(4)])
def semaforo():
    O=json.load(open(R0+'repaso.json'));A=json.load(open(R0+'ajuste.json'));S={}
    from collections import defaultdict
    W=defaultdict(list);N3={}
    for z in O:
        if z['l']=='CL':   # no hay cuotas pasadas: se mide el modelo solo
            i=int(np.argmax(z['p']))
            if z['p'][i]>=.5: W['CL'].append((z['p'][i],aprende.clase(z)==i))
            continue
        if not z['q'] or (z['f']!='fut' and z['g'][0]==z['g'][1]): continue
        k=A[z['f']]['con'];q=aprende.aplica(k['t'],z['p'],z['q']) if k['usa'] else z['q'];i=int(np.argmax(q))
        if q[i]>=.5: W[z['l']].append((q[i],aprende.clase(z)==i))
    for l,Z in W.items(): S[l+'|g']=tabla(Z)
    with Pool(4) as P:
        for f,R in P.map(jugador,['mlb','nhl','nba','nfl','fut'],chunksize=1):
            for st,Z in R.items():
                if '|' in st: N3[st]=cel(Z)
                else: S[f+'|'+st]=tabla(Z)
    json.dump(N3,open(R0+'niveles.json','w'));json.dump(S,open(R0+'semaforo.json','w'));return S
if __name__=='__main__':
    for k,v in semaforo().items(): print(k,v['t'],v['b'])
