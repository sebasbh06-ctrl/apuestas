"""Cuotas de cierre (DraftKings, vía ESPN) de los partidos de NBA y NHL ya jugados esta temporada -> us/cuotas.json"""
import json,os,usa,time,ncaa
from concurrent.futures import ThreadPoolExecutor
from jugadores_bajar import get,LG as LG0
LG={**LG0,'ncf':'football/college-football','ncb':'basketball/mens-college-basketball'}
F='/home/user/modelo/us/cuotas.json'
def am(v):
    try: v=float(str(v).replace('EVEN','100'));return round(1+(v/100 if v>0 else 100/-v),3)
    except Exception: return None
def nu(v):
    try: return float(str(v).lstrip('ou'))
    except Exception: return None
def una(a):
    l,i=a;d=get(f'{LG[l]}/summary?event={i}')
    if not d: return i,None
    for o in d.get('pickcenter') or []:
        m=o.get('moneyline') or {};g=lambda s,w:am(((m.get(s) or {}).get(w) or {}).get('odds'))
        c=[g('home','close'),g('away','close')]
        if None in c: c=[am((o.get(k+'TeamOdds') or {}).get('moneyLine')) for k in('home','away')]
        if None not in c: return i,dict(c=c,o=[g('home','open'),g('away','open')],sp=nu(o.get('spread')),to=nu(o.get('overUnder')))
    return i,0
def bajar(tope=60):
    C=json.load(open(F)) if os.path.exists(F) else {};t=time.time();q=[]
    for l in('nba','nhl',*usa.NC):
        R=usa.leer(l);S=max(r['s'] for r in R);g={i for i,e in ncaa.leer(l)['e'].items() if ncaa.grande(e)} if l in usa.NC else None;q+=[(l,r['id']) for r in R[::-1] if r['s']==S and r['id'] not in C and (g is None or r['id'] in g)]
    with ThreadPoolExecutor(8) as X:
        for k in range(0,len(q),40):
            if time.time()-t>tope: break
            for i,v in X.map(una,q[k:k+40]):
                if v is not None: C[i]=v
    json.dump(C,open(F,'w'));print('cuotas pasadas',len(C),'con cuota',sum(bool(v) for v in C.values()),'faltan',sum(i not in C for _,i in q));return C
if __name__=='__main__': bajar(100)
