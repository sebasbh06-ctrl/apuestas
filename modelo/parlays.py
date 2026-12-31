"""Historial oficial de parlays (parlays.json): abre la página ya armada, toma los parlays que sugiere ahora y marca los resultados.
Nunca borra: si algo falla, conserva el archivo anterior."""
import json,os,subprocess
R='/home/user/modelo/';F=R+'parlays.json';clave=lambda c:'|'.join(sorted(z['k'] for z in c['l']))
JS='''const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({locale:'es-MX',timezoneId:'America/Mexico_City'});
p.on('pageerror',e=>{console.error(e.message);process.exit(1)});await p.route(/^https?:/,r=>r.abort());await p.goto('file://'+process.argv[1]);await p.waitForFunction(()=>!document.querySelector('#tpc').textContent.includes('Revisando'));
console.log(JSON.stringify(await p.evaluate(()=>sugeridos())));await b.close()})()'''
def leer(): return json.load(open(F)) if os.path.exists(F) else []
def guardar(html):
    a=leer();o=subprocess.run(['node','-e',JS,html],capture_output=True,text=True,timeout=60)
    if o.returncode: raise SystemExit('parlays: '+o.stderr[-500:])
    n=json.loads(o.stdout);assert {clave(c) for c in a}<={clave(c) for c in n},'se perdería un parlay'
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
