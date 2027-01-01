"""python3 actualizar.py [--sin-bajar]  -> descarga cuotas y partidos, recalcula y genera pagina.html"""
import sys,json,subprocess,datetime as dt,glob,os
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.path.insert(0,'/home/user/modelo')
from motor import *
import ncaa,champions,parlays,mlb_bajar,mx,aprende,aprende_jug,cuotas_usa,historial,equipos,local,resultados,logos,bloque_usa,bloque_jug,jugadores_bajar
E=dict(zip(['E0','SP1','I1','D1','F1','MX'],['eng.1','esp.1','ita.1','ger.1','fra.1','mex.1']))
hoy=dt.datetime.now(dt.timezone.utc).date();DD='/home/user/modelo/datos/'
if '--sin-bajar' not in sys.argv:
    for x in glob.glob(DD+'espn_*'): os.remove(x)
    j=[(f'https://football-data.co.uk/mmz4281/2627/{l}.csv',f'{FD}2627_{l}.csv') for l in L if l!='MX']+[('https://football-data.co.uk/fixtures.csv',FD+'fixtures.csv')]
    for l,e in E.items():
        for i in range(13):
            d=(hoy+dt.timedelta(i)).strftime('%Y%m%d');j.append((f'https://site.api.espn.com/apis/site/v2/sports/soccer/{e}/scoreboard?dates={d}',f'{DD}espn_{e}_{d}.json'))
    subprocess.run(['xargs','-P','6','-L1','sh','-c','curl -sf --compressed -m 25 "$0" -o "$1"'],input='\n'.join(f'"{a}" "{b}"' for a,b in j),text=True)
if '--sin-bajar' not in sys.argv: bloque_usa.bajar(hoy);ncaa.bajar(hoy);jugadores_bajar.bajar(hoy);champions.bajar(hoy);mlb_bajar.bajar(hoy);mx.bajar();mx.convertir()
N={'América':'Club America','Atlético de San Luis':'Atl. San Luis','FC Juárez':'Juarez','Guadalajara':'Guadalajara Chivas','León':'Club Leon','Pumas UNAM':'UNAM Pumas','Querétaro':'Queretaro','Santos':'Santos Laguna','Tijuana':'Club Tijuana','AFC Bournemouth':'Bournemouth','Brighton & Hove Albion':'Brighton','Coventry City':'Coventry','Hull City':'Hull','Ipswich Town':'Ipswich','Leeds United':'Leeds','Manchester City':'Man City','Manchester United':'Man United','Newcastle United':'Newcastle','Nottingham Forest':"Nott'm Forest",'Tottenham Hotspur':'Tottenham','Alavés':'Alaves','Athletic Club':'Ath Bilbao','Atlético Madrid':'Ath Madrid','Celta Vigo':'Celta','Espanyol':'Espanol','Deportivo':'La Coruna','Málaga':'Malaga','Racing Santander':'Santander','Rayo Vallecano':'Vallecano','Real Betis':'Betis','Real Sociedad':'Sociedad','AC Milan':'Milan','AS Roma':'Roma','Internazionale':'Inter','1. FC Union Berlin':'Union Berlin','Bayer Leverkusen':'Leverkusen','Borussia Dortmund':'Dortmund','Borussia Mönchengladbach':"M'gladbach",'Eintracht Frankfurt':'Ein Frankfurt','FC Augsburg':'Augsburg','FC Cologne':'FC Koln','Hamburg SV':'Hamburg','SC Freiburg':'Freiburg','SC Paderborn 07':'Paderborn','SV Elversberg':'Elversberg','TSG Hoffenheim':'Hoffenheim','VfB Stuttgart':'Stuttgart','AJ Auxerre':'Auxerre','AS Monaco':'Monaco','Le Havre AC':'Le Havre','Paris Saint-Germain':'Paris SG','Stade Rennais':'Rennes'}
def dec(s):
    try: v=float(s)
    except: return None
    return round(1+(v/100 if v>0 else 100/-v),3)
def dk(c):
    """cuotas de DraftKings que trae ESPN"""
    cs=[];mov=None;o=(c.get('odds') or [None])[0] or {};ml=o.get('moneyline')
    if ml:
        v=lambda k:[dec(((ml.get(s) or {}).get(k) or {}).get('odds')) for s in('home','draw','away')]
        cl=v('close');mov=v('open')
        if None in mov or mov==cl: mov=None
        tt=o.get('total') or {};ln=o.get('overUnder');g=[dec(((tt.get(s) or {}).get('close') or {}).get('odds')) for s in('over','under')]
        if None not in cl: cs.append(['DraftKings',cl,g if ln==2.5 and None not in g else None])
        else: mov=None
    return cs,mov
fx={}
for r in csv.DictReader(open(FD+'fixtures.csv',encoding='utf-8-sig')):
    if r['Div'] in L: fx[(r['HomeTeam'],r['AwayTeam'])]=r
P=[];Q={}
for l,e in E.items():
    ms=cargar(l);S=[m for m in ms if m['_s']=='2627'];eq=sorted({m['HomeTeam'] for m in S}|{m['AwayTeam'] for m in S})
    prev={m['HomeTeam'] for m in ms if m['_s']=='2526'}
    fit=ajustar(ms,hoy.toordinal()+1,sorted(set(eq)|prev),prev,200,.6,2)
    for t in eq:
        g=[(m['gh'],m['ga'],f(m.get('HxG')),f(m.get('AxG'))) if m['HomeTeam']==t else (m['ga'],m['gh'],f(m.get('AxG')),f(m.get('HxG'))) for m in S if t in(m['HomeTeam'],m['AwayTeam'])]
        x=np.array(g,float);k=~np.isnan(x).any(1);x=x[k]
        Q[t]=dict(n=len(x),g=[round(float(v),2) for v in x.sum(0)],r=''.join('G' if a>b else 'E' if a==b else 'P' for a,b,_,_ in g[-5:]))
    for fn in sorted(glob.glob(f'{DD}espn_{e}_2*.json')):
        for ev in json.load(open(fn)).get('events',[]):
            if ev['status']['type']['state']!='pre': continue
            c=ev['competitions'][0];h,a=[next(z['team']['displayName'] for z in c['competitors'] if z['homeAway']==s) for s in('home','away')]
            H,A=N.get(h,h),N.get(a,a);lh,la=lam(fit,H,A);cs,mov=dk(c)
            r=fx.get((H,A))
            if r:
                for nm,p in [('Bet365','B365'),('Betfair (casa)','BFD'),('BetVictor','BV'),('Bwin','BW'),('Paddy Power','PP'),('Sky Bet','SKB')]:
                    v=[f(r.get(p+z)) for z in 'HDA'];g=[f(r.get(p+z)) for z in('>2.5','<2.5')]
                    if not any(np.isnan(v)): cs.append([nm,v,None if any(np.isnan(g)) else g])
            P.append(dict(id=ev['id'],l=l,t=ev['date'],h=h,a=a,H=H,A=A,m=[round(lh,3),round(la,3)],c=cs,mov=mov))
# Champions: mismo cálculo de goles, pero con equipos de ligas distintas en una sola escala
EU=champions.europeos({**N,**champions.NX});champions.csvs(EU);CM=champions.Mod(champions.domesticos(),EU,hoy.toordinal()+1);NC={**N,**champions.NX}
_t=max((m['_s'] for m in EU if m['_l']=='CL'),default='');_c=[m for m in EU if m['_l']=='CL' and m['_s']==_t]
for t in {m[k] for m in _c for k in('HomeTeam','AwayTeam')}:
    g=[(m['gh'],m['ga']) if m['HomeTeam']==t else (m['ga'],m['gh']) for m in _c if t in(m['HomeTeam'],m['AwayTeam'])];Q['CL:'+t]=dict(n=0,g=[0,0,0,0],r=''.join('G' if a>b else 'E' if a==b else 'P' for a,b in g[-5:]))
_a=dt.datetime.now(dt.timezone.utc);_ls,_lj=[(_a+dt.timedelta(x)).strftime('%Y-%m-%dT%H:%MZ') for x in(32,14)]
for fn in sorted(glob.glob(DD+'uefa_uefa.champions_*.json'))[-3:]:
    for ev in json.load(open(fn))['events']:
        if ev['status']['type']['state']!='pre' or ev['date']>_ls: continue
        c=ev['competitions'][0];h,a=[next(z['team']['displayName'] for z in c['competitors'] if z['homeAway']==s) for s in('home','away')]
        if 'TBD' in h+a or 'Winner' in h+a: continue   # cruce sin definir
        lh,la=CM.lam(NC.get(h,h),NC.get(a,a),bool(c.get('neutralSite')));cs,mov=dk(c);x=dict(id=ev['id'],l='CL',t=ev['date'],h=h,a=a,H='CL:'+h,A='CL:'+a,m=[round(lh,3),round(la,3)],c=cs,mov=mov)
        if ev['date']>_lj: x['lej']=1
        P.append(x)
PU,JU=bloque_usa.usa(hoy);P+=PU;L={**LX,'nfl':'NFL','nba':'NBA','nhl':'NHL','mlb':'MLB','ncf':'NCAA americano','ncb':'NCAA básquet'}
local.poner(P);TE=equipos.poner(P,N,'--sin-bajar' not in sys.argv or not os.path.isdir('/home/user/modelo/h2h'));P.sort(key=lambda p:p['t'])
J=json.load(open('/home/user/modelo/prueba.json'));RE=resultados.resultados();
if '--sin-bajar' not in sys.argv: cuotas_usa.bajar()
_O=aprende.repasa();json.dump(_O,open('/home/user/modelo/repaso.json','w'));AP=aprende.aprende(_O);subprocess.run([sys.executable,'/home/user/modelo/aprende_jug.py'],check=True)
import time
if not os.path.exists('/home/user/modelo/sim.json') or time.time()-os.path.getmtime('/home/user/modelo/sim.json')>7*86400: subprocess.run([sys.executable,'/home/user/modelo/sim_ajuste.py'],check=True)   # una vez por semana
EQ,LG_=logos.equipos(P+[r for r in RE])
_sm=subprocess.Popen([sys.executable,'/home/user/modelo/semaforo.py'],stdout=subprocess.DEVNULL)   # en paralelo
JP=bloque_jug.jug([p for p in P if p['l'] not in bloque_usa.NC]);PR,TR,AJ=historial.historial(P,RE,N,AP);assert _sm.wait(120)==0;SM=json.load(open('/home/user/modelo/semaforo.json'));parlays.hechos(RE,json.load(open('/home/user/modelo/registro.json')))
for _f in AJ:
    for _s,_v in AJ[_f].items():
        if _v['usa']: JP[_f][_s]['t']=_v['t']
# hora real de las lesiones: la descarga más vieja de las que se usan
_gl=min([dt.datetime.fromisoformat(json.load(open(f'/home/user/modelo/us/inj_{l}.json'))['timestamp'].replace('Z','+00:00')) for l in('nfl','nba','nhl','mlb')]+[dt.datetime.fromtimestamp(os.path.getmtime('/home/user/modelo/datos/fpl.json'),dt.timezone.utc)]).strftime('%Y-%m-%dT%H:%MZ')
SI={f:{s:v['b'] for s,v in x.items() if v['usa']} for f,x in json.load(open('/home/user/modelo/sim.json')).items()}
PA_=json.load(open('/home/user/modelo/prueba_parlay.json'));_h=[m for m in EU if m['_l']=='CL' and not m['nt']];PA_['loc']['CL']=[round(sum(m['gh']>m['ga'] for m in _h)/len(_h),3),round(sum(m['gh']==m['ga'] for m in _h)/len(_h),3),len(_h),2023]
JP['ncf']=JP['ncb']={}   # sin jugadores
for _l in bloque_usa.NC: _r=[r for r in bloque_usa.leer(_l) if not r['n']];PA_['loc'][_l]=[round(sum(r['gh']>r['ga'] for r in _r)/len(_r),3),0,len(_r),2023]
_jg,_jt=parlays.paraPagina();D=dict(jg=_jg,jt=_jt,n3=json.load(open('/home/user/modelo/niveles.json')),si=SI,gl=_gl,sm=SM,ph=parlays.leer(),pr=PR,tr=TR,ap=AP,aj={f:{s:[v['n'],int(v['usa'])] for s,v in x.items()} for f,x in AJ.items()},gen=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),ligas=L,p=P,q=Q,b=J,u=JU,j=JP,e=EQ,t=TE,pa=PA_,lg=LG_)
s=json.dumps(D,ensure_ascii=False,separators=(',',':'),default=float).replace('</','<\\/').replace('NaN','null')
if os.path.exists('/home/user/modelo/plantilla.html'):
    open('/home/user/modelo/pagina.html','w').write(open('/home/user/modelo/plantilla.html').read().replace('/*DATOS*/null',s))
print(len(P),'partidos',sum(bool(p['c']) for p in P),'con cuotas',sum(len(p['c'])>2 for p in P),'con 3+ casas',sum(bool(p['c'] and p['c'][0][2]) for p in P),'con goles 2.5',len(s))

# versión en archivo: todo dentro, y se actualiza sola al abrirla fuera de claude.ai
import base64
R_='/home/user/modelo/';h=open(R_+'pagina.html').read()
h=h.replace('url(logos.webp)','url(data:image/webp;base64,'+base64.b64encode(open(R_+'logos.webp','rb').read()).decode()+')')
i=lambda f:json.dumps(json.load(open(R_+f)),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
h=h.replace('<script id="datos">','<script>window.JUG='+i('jugadores.json')+';window.RES='+i('resultados.json')+'</script><script id="datos">')
# se guardan los parlays de hoy y se vuelve a escribir la página con el historial al día
open(R_+'analizador-en-vivo.html','w').write(h);j_=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'),default=float).replace('</','<\\/').replace('NaN','null')
_a='"ph":'+j_(D['ph'])+',"pr":';_b='"ph":'+j_(parlays.guardar(R_+'analizador-en-vivo.html'))+',"pr":'
_p=open(R_+'pagina.html').read();assert _p.count(_a)==1 and h.count(_a)==1;_p=_p.replace(_a,_b);h=h.replace(_a,_b)
_c='"jg":'+j_(D['jg'])+',"jt":'+j_(D['jt'])+',"n3":';_g,_t=parlays.paraPagina();_d='"jg":'+j_(_g)+',"jt":'+j_(_t)+',"n3":';assert _p.count(_c)==1 and h.count(_c)==1;open(R_+'pagina.html','w').write(_p.replace(_c,_d));h=h.replace(_c,_d)
open(R_+'analizador-en-vivo.html','w').write(h);print('archivo en vivo',len(h)//1000,'KB')
# versión instalable como app en el teléfono (carpeta app/)
a=open(R_+'analizador-en-vivo.html').read()
a=a.replace('content="width=device-width,initial-scale=1"','content="width=device-width,initial-scale=1,viewport-fit=cover"',1)
a=a.replace('</head>','''<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icono-180.png"><link rel="icon" href="icono-192.png"><meta name="theme-color" content="#eceadf"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Apuestas"><meta name="apple-mobile-web-app-status-bar-style" content="default"><style>#cab .w{padding-top:calc(12px + env(safe-area-inset-top,0px))}.w{padding-bottom:calc(20px + env(safe-area-inset-bottom,0px))}#cab .w{padding-bottom:12px}@media(max-width:899px){.det #atras{margin-top:env(safe-area-inset-top,0px)}}</style></head>''',1)
a=a.replace('</body>',"<script>navigator.serviceWorker?.register('sw.js').catch(()=>{})</script></body>",1)
open(R_+'app/index.html','w').write(a);print('app lista')

subprocess.run([sys.executable,R_+'sitio.py',*[x for x in sys.argv[1:] if x.startswith('https://')]],check=True)
