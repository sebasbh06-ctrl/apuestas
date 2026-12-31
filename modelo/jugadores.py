"""Proyección por jugador: media reciente ponderada, encogida, ajustada por lo que concede el rival."""
import os;os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import json,numpy as np
from math import lgamma,log,exp
from collections import defaultdict
C='/home/user/modelo/jug/'
# stat: (nombre, mínimo proyectado para listarlo, variable de apoyo o None)
ST={'nfl':{'td':('Touchdowns',.08,'yt'),'pa':('Yardas de pase',100,None),'ca':('Yardas de carrera',12,None),'re':('Yardas de recepción',12,None),'rc':('Recepciones',1.2,None)},
'nba':{'pt':('Puntos',6,None),'rb':('Rebotes',2.5,None),'as':('Asistencias',1.5,None),'tr':('Triples',.7,None)},
'nhl':{'go':('Goles',.08,'ti'),'ti':('Tiros a puerta',1,None),'pu':('Puntos (gol o asistencia)',.2,'ti')},
'mlb':{'hi':('Hits',.3,None),'hr':('Jonrones',.04,None),'ci':('Carreras impulsadas',.2,None),'po':('Ponches del abridor',2,None)},
'fut':{'go':('Goles',.05,'ap'),'ti':('Tiros',.6,None),'ap':('Tiros a puerta',.25,None),'gi':('Gol o asistencia',.1,'ap')}}
YD={'pa','ca','re'};QB={'pa','po'}
def n(x):
    try: return float(x)
    except: return 0.
def junto(t,L):
    """el partido de la lista [(hora, x)] que empezó a menos de 6 horas de t: dos equipos pueden jugar dos veces la misma fecha UTC"""
    import datetime as dt
    f=lambda z:dt.datetime.fromisoformat(z.replace('Z','+00:00')).timestamp();c=[(abs(f(t)-f(a)),i) for i,(a,_) in enumerate(L)]
    return L[min(c)[1]][1] if c and min(c)[0]<6*3600 else None
def partidos(l):
    fam='fut' if l not in ST else l;out=[]
    for g in json.load(open(C+l+'.json')).values():
        J={}
        for t,i,nom,pos,tit,cat,s in g['p']:
            if t not in g['eq'].values(): continue
            r=J.setdefault(i,dict(i=i,n=nom,t=t,p=pos,x=1.,s=defaultdict(float)));v=r['s']
            if fam=='nfl':
                if cat=='passing':
                    if n(s['completions/passingAttempts'].split('/')[1])>=10: v['pa']=n(s['passingYards']);r['qb']=1
                elif cat=='rushing': v['ca']+=n(s['rushingYards']);v['td']+=n(s['rushingTouchdowns']);v['yt']+=max(0,n(s['rushingYards']));r['of']=1
                elif cat=='receiving': v['re']+=n(s['receivingYards']);v['rc']+=n(s['receptions']);v['td']+=n(s['receivingTouchdowns']);v['yt']+=max(0,n(s['receivingYards']));r['of']=1
            elif fam=='nba':
                if n(s['minutes'])<=0: J.pop(i);continue
                v['pt']=n(s['points']);v['rb']=n(s['rebounds']);v['as']=n(s['assists']);v['tr']=n(s['threePointFieldGoalsMade-threePointFieldGoalsAttempted'].split('-')[0]);r['m']=n(s['minutes'])
            elif fam=='mlb':
                if 'ERA' in s:
                    if tit: v['po']=n(s['strikeouts']);r['qb']=1
                    if 'bat' not in r: r['pit']=1
                elif n(s['atBats'])+n(s['walks'])>0: r['bat']=1;r.pop('pit',None);v['hi']=n(s['hits']);v['hr']=n(s['homeRuns']);v['ci']=n(s['RBIs'])
            elif fam=='nhl':
                if cat=='goalies': J.pop(i);continue
                v['go']=n(s['goals']);v['ti']=n(s['shotsTotal']);v['pu']=v['go']+n(s['assists'])
            else:
                if pos=='G': J.pop(i);continue
                r['x']=1. if tit else .3;v['go']=n(s['totalGoals']);v['ti']=n(s['totalShots']);v['ap']=n(s['shotsOnTarget']);v['gi']=v['go']+n(s['goalAssists'])
        J=[r for r in J.values() if fam!='nfl' or r.get('qb') or r.get('of')]
        if fam=='mlb': J=[r for r in J if r.get('bat') or r.get('qb')]
        if J: out.append(dict(t=g['t'],h=g['eq']['home'],a=g['eq']['away'],J=J,l=l))
    return sorted(out,key=lambda g:g['t'])
def historia(l):
    """partidos con los que se conoce a cada jugador: en Champions cuentan también los de su liga"""
    if l!='CL': return partidos(l)
    return sorted((g for x in('CL','E0','SP1','I1','D1','F1') if os.path.exists(C+x+'.json') for g in partidos(x)),key=lambda g:g['t'])
class Est:
    def __init__(s,fam,hl,k,op): s.f=fam;s.hl=hl;s.k=k;s.op=op;s.H=defaultdict(list);s.R=defaultdict(lambda:defaultdict(list));s.S=defaultdict(float);s.N=0;s.TG=defaultdict(list);s.pj=defaultdict(float)
    def ver(s,g):
        for t,o in((g['h'],g['a']),(g['a'],g['h'])):
            q=[r for r in g['J'] if r['t']==t];s.TG[t].append({r['i'] for r in q})
            for st in ST[s.f]: s.R[o][st].append(sum(r['s'][st] for r in q))
            for r in q:
                s.H[r['i']].append(r);s.N+=r['x']*(not r.get('pit'))
                for k,v in r['s'].items():
                    s.S[k]+=v
                if r.get('qb'): s.pj['pa']+=1
    def med(s,st): return s.S[st]/max(1,s.pj['pa'] if st in QB else s.N)
    def base(s,i,st):
        h=s.H[i]
        if st in QB: h=[r for r in h if r.get('qb')]
        elif s.f=='mlb': h=[r for r in h if not r.get('pit')]
        if not h: return None
        w=.5**(np.arange(len(h))[::-1]/s.hl);x=w@[r['x'] for r in h];m=lambda c:(w@[r['s'][c] for r in h]+s.k*s.med(c))/(x+s.k)
        v=m(st);ap=ST[s.f][st][2]
        if ap: v=.35*v+.65*m(ap)*s.S[st]/max(1,s.S[ap])
        return v
    def riv(s,o,st):
        a=[np.mean(v[st]) for v in s.R.values() if v[st]];L=np.mean(a) if a else 0;v=s.R[o][st] if o in s.R else []
        return 1. if not v or not L else 1+s.op*len(v)/(len(v)+6)*(np.mean(v)/L-1)
    def media(s,i,st):
        h=[r for r in s.H[i] if (st not in QB or r.get('qb')) and not(s.f=='mlb' and st!='po' and r.get('pit'))];return sum(r['s'][st] for r in h)/max(.3,sum(r['x'] for r in h))
def nb(mu,d):
    """binomial negativa: probabilidades 0..; var=mu+d mu²"""
    r=1/max(d,1e-4);return lambda k:exp(lgamma(k+r)-lgamma(r)-lgamma(k+1)+r*log(r/(r+mu))+k*log(mu/(r+mu)))
def recorre(ls,fam,par):
    o=[]
    for l in ls:
        E=Est(fam,*par);G=partidos(l);nG=len(G)
        for gi,g in enumerate(G):
            f=gi/nG
            if f>.3:
                for r in g['J']:
                    if len(E.H[r['i']])<3 or (fam=='fut' and r['x']<1): continue
                    for st,(_,mi,_) in ST[fam].items():
                        if st in QB and not r.get('qb') or st!='po' and r.get('pit'): continue
                        b=E.base(r['i'],st)
                        if b is None: continue
                        rv=E.riv(g['a'] if r['t']==g['h'] else g['h'],st)
                        if b*rv>=mi: o.append((st,f,b*rv,r['s'][st],E.media(r['i'],st),rv,l+g['t']+g['h'],b,int(r['t']==g['a'])))
            E.ver(g)
    return o
LS={'nfl':['nfl'],'nba':['nba'],'nhl':['nhl'],'fut':['E0','SP1','I1','D1','F1','MX'],'mlb':['mlb']}
def tarea(a): return recorre(LS[a[0]],a[0],a[1:])
