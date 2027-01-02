"""Historial oficial de parlays (parlays.json): abre la página ya armada, toma los parlays que sugiere ahora y marca los resultados.
Nunca borra: si algo falla, conserva el archivo anterior."""
import json,os,subprocess,datetime as dt
R='/home/user/modelo/';F=R+'parlays.json';clave=lambda c:'|'.join(sorted(z['k'] for z in c['l']))
JS='''const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({locale:'es-MX',timezoneId:'America/Mexico_City'});
p.on('pageerror',e=>{console.error(e.message);process.exit(1)});await p.route(/^https?:/,r=>r.abort());await p.goto('file://'+process.argv[1]);await p.waitForFunction(()=>!document.querySelector('#tpc').textContent.includes('Revisando'));
console.log(JSON.stringify(await p.evaluate(()=>({j:jugadas(),p:sugeridos()}))));await b.close()})()'''
def leer(): return json.load(open(F)) if os.path.exists(F) else []
FJ=R+'jugadas.json';QUIT=('ncf','ncb')
# jugadas y parlay de cada partido: se ponen al día hasta que empieza y luego solo se les marca el resultado
def leerJ(): return json.load(open(FJ)) if os.path.exists(FJ) else {}
def guardarJ(n):
    a=leerJ();m={**a,**n};json.dump(m,open(FJ+'.tmp','w'),ensure_ascii=False,separators=(',',':'));os.replace(FJ+'.tmp',FJ);print('partidos con jugadas guardadas',len(m),'nuevos',len(m)-len(a))
def paraPagina():
    """los últimos 12 días y lo que viene, más la cuenta de todos los parlays ya calificados"""
    a=leerJ();lim=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(12)).strftime('%Y-%m-%dT%H:%MZ');c=dict(n=0,ok=0,esp=0.)
    for x in a.values():
        r=[z.get('r') for z in x.get('p',{}).get('l',[])]
        if r and all(v in(0,1) for v in r): c['n']+=1;c['ok']+=all(r);c['esp']+=x['p']['q']
    c['esp']=round(c['esp'],2);return {i:x for i,x in a.items() if x['l'] and x['l'][0]['t']>lim and x['l'][0]['l'] not in QUIT},c
def guardar(html):
    a=leer();o=subprocess.run(['node','-e',JS,html],capture_output=True,text=True,timeout=150)
    if o.returncode: raise SystemExit('parlays: '+o.stderr[-500:])
    n=json.loads(o.stdout);guardarJ(n['j']);n=n['p'];v={clave(c) for c in n};n+=[c for c in a if clave(c) not in v and any(z['l'] in QUIT for z in c['l'])]   # ligas que ya no se muestran: se conservan guardados
    assert {clave(c) for c in a}<={clave(c) for c in n},'se perdería un parlay'
    json.dump(n,open(F+'.tmp','w'),ensure_ascii=False,separators=(',',':'));os.replace(F+'.tmp',F)
    r=[z.get('r') for c in n for z in c['l']];print('parlays',len(n),'nuevos',len(n)-len(a),'selecciones acertadas',r.count(1),'falladas',r.count(0),'pendientes',r.count(None));return n
def hechos(RE,G):
    """en resultados.json, lo que hizo cada jugador en los partidos que la página tuvo como próximos"""
    import jugadores as jg,usa
    W={};k=0
    for r in RE:
        if r['st']=='post' and r['id'] in G: W.setdefault((r['l'],r['h'],r['a']),[]).append((r['t'],r))
    for l in {c[0] for c in W}:
        fa=l if l in usa.US else 'fut'
        for g in jg.partidos(l):
            r=jg.junto(g['t'],W.get((l,g['h'],g['a']),[]))
            if r: r['x']={j['n']:{s:round(v,1) for s in jg.ST[fa] if (v:=j['s'].get(s,0))} for j in g['J']};k+=1
    s=json.load(open(R+'resultados.json'));open(R+'resultados.json','w').write('{"gen":"%s","r":[\n'%s['gen']+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in RE)+'\n]}')
    print('partidos con lo que hizo cada jugador',k)
