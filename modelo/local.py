"""Récord en casa y de visita esta temporada, y si el partido es en campo neutral."""
import glob,json,usa,ncaa
from motor import cargar
from collections import defaultdict
def poner(P):
    n={e['id'] for f in glob.glob('/home/user/modelo/us/dia/*')+glob.glob('/home/user/modelo/datos/espn_*_2*.json')+glob.glob('/home/user/modelo/datos/uefa_uefa.champions_*.json') for e in json.load(open(f)).get('events',[]) if e['competitions'][0].get('neutralSite')}|{i for l in usa.NC for i,e in ncaa.leer(l)['e'].items() if e['competitions'][0].get('neutralSite')}
    R=defaultdict(lambda:[0,0,0]);AB={'WSH':'WAS','LAR':'LA'};ab={}
    for l in {p['l'] for p in P}:
        g=usa.leer(l) if l in usa.TU else cargar(l,['2627'])
        S=max((r['s'] for r in g),default=0) if 's' in g[0] else None
        for r in g:
            if S and (r['s']!=S or r['n']): continue
            h,a=(r['h'],r['a']) if S else (r['HomeTeam'],r['AwayTeam']);k=0 if r['gh']>r['ga'] else 1 if r['gh']==r['ga'] else 2
            R[l,h,0][k]+=1;R[l,a,1][2-k]+=1
    for f in glob.glob('/home/user/modelo/us/dia/nfl_*'):
        for e in json.load(open(f)).get('events',[]):
            for c in e['competitions'][0]['competitors']: t=c['team'];ab[t['displayName']]=AB.get(t['abbreviation'],t['abbreviation'])
    for p in P:
        k=lambda n,F:ab.get(n,n) if p['l']=='nfl' else p.get(F,n).removeprefix('CL:')
        p['lr']=[R[p['l'],k(p['h'],'H'),0],R[p['l'],k(p['a'],'A'),1]]
        if p['id'] in n: p['nt']=1
