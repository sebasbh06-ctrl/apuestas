"""Equipos de los próximos partidos: nombre corto, color y posición en logos.webp"""
import json,glob,os,subprocess,ncaa
from concurrent.futures import ThreadPoolExecutor
R='/home/user/modelo/';CO=14
def equipos(P):
    q={p['h'] for p in P}|{p['a'] for p in P};T={}
    for f in glob.glob(R+'datos/espn_*_2*.json')+glob.glob(R+'datos/uefa_uefa.champions_*.json')+glob.glob(R+'us/dia/*')+glob.glob(R+'us/mlb_ini.json'):
        for e in json.load(open(f)).get('events',[]):
            for c in e['competitions'][0]['competitors']:
                t=c['team']
                if t['displayName'] in q: T[t['displayName']]=[t.get('shortDisplayName') or t['displayName'],t.get('abbreviation') or '',t.get('color') or '555555',t.get('logo')]
    for l in('ncf','ncb'):
        for e in ncaa.leer(l)['e'].values():
            for c in e['competitions'][0]['competitors']:
                t=c['team']
                if t['displayName'] in q and (t['displayName'] not in T or t.get('logo')): T[t['displayName']]=[t.get('shortDisplayName') or t['displayName'],t.get('abbreviation') or '',t.get('color') or '555555',t.get('logo')]
    os.makedirs(R+'logo',exist_ok=True)
    def baja(k):
        u=T[k][3]
        if not u: return k,None
        s=u.split('.com')[1];d=R+'logo/'+s.strip('/').replace('/','_')
        if not os.path.exists(d): subprocess.run(['curl','-sf','-m','20',f'https://a.espncdn.com/combiner/i?img={s}&w=144&h=144','-o',d])
        return k,d if os.path.exists(d) else None
    with ThreadPoolExecutor(8) as X: L=dict(X.map(baja,sorted(T)))
    from PIL import Image
    ks=[k for k in sorted(T) if L[k]];Z=96;im=Image.new('RGBA',(CO*Z,-(-len(ks)//CO)*Z),(0,0,0,0));E={}
    for i,k in enumerate(ks):
        try: g=Image.open(L[k]).convert('RGBA')
        except Exception: print('logo malo',k);T[k][3]=None;continue
        b=g.getbbox();g=g.crop(b) if b else g;g.thumbnail((Z-8,Z-8),Image.LANCZOS);im.paste(g,(i%CO*Z+(Z-g.width)//2,i//CO*Z+(Z-g.height)//2),g)
    im.save(R+'logos.webp',quality=86,method=6)
    for k,v in T.items(): E[k]=[v[0],v[1],v[2],ks.index(k) if k in ks and v[3] else None]
    print('logos',len(ks),'de',len(T),os.path.getsize(R+'logos.webp')//1000,'KB');return E,[CO,-(-len(ks)//CO)]
