"""Arma la página web (carpeta web/ y pagina-web.zip) a partir de pagina.html; sirve en cualquier alojamiento de archivos."""
import os,sys,shutil,zipfile
R='/home/user/modelo/';W=R+'web/';URL=next((x for x in sys.argv[1:] if x.startswith('https://')),'');os.makedirs(W,exist_ok=True)
h=open(R+'pagina.html').read()
def r(a,b):
    global h
    assert h.count(a)==1,(h.count(a),a[:80]);h=h.replace(a,b)
i=h.index('<meta name="claude:search"');j=h.index('>',i)+1
T='Pronósticos de fútbol, NFL, NBA, MLB, NHL y NCAA con marcadores en vivo, comparación de momios y parlays.'
h=h[:i]+f'''<meta name="robots" content="noindex,nofollow"><meta name="description" content="{T}"><meta property="og:type" content="website"><meta property="og:locale" content="es_MX"><meta property="og:title" content="Analizador de apuestas"><meta property="og:description" content="{T}"><meta property="og:image" content="{URL}portada.png"><meta name="twitter:card" content="summary_large_image">'''+h[j:]
r('content="width=device-width,initial-scale=1"','content="width=device-width,initial-scale=1,viewport-fit=cover"')
a=open(R+'app/index.html').read();k=a.index('<link rel="manifest"');cab=a[k:a.index('</head>',k)]
h=h.replace('</head>',cab+'</head>',1)
# lo que elige cada visitante (monto, casas, filtros) se queda guardado en su navegador
r('H=window.claude?.hot;',"H=window.claude?.hot||{ready:f=>{let d=null;try{d=JSON.parse(localStorage.getItem('apuestas'))}catch{}try{f(d)}catch{G=G0;try{localStorage.removeItem('apuestas')}catch{}f(null)}},snapshot:g=>{const s=()=>{try{localStorage.setItem('apuestas',JSON.stringify(g()))}catch{}};addEventListener('pagehide',s);document.addEventListener('visibilitychange',()=>{if(document.hidden)s()})}};")
r('const ini=d=>','const G0=JSON.parse(JSON.stringify(G)),ini=d=>')
r('Los logos pertenecen a sus equipos.','Los logos pertenecen a sus equipos. Página independiente, sin relación con las ligas, los equipos ni las casas de apuestas.')
h=h.replace('</body>',"<script>try{localStorage.removeItem('apuestas-llave')}catch{}navigator.serviceWorker?.register('sw.js').catch(()=>{})</script></body>",1)
open(W+'index.html','w').write(h)
for f in('jugadores.json','resultados.json','logos.webp'): shutil.copy(R+f,W+f)
for f in('icono-180.png','icono-192.png','icono-512.png','manifest.webmanifest','portada.png'): shutil.copy(R+'app/'+f,W+f)
s=open(R+'app/sw.js').read();x="['./','manifest.webmanifest','icono-192.png']";assert x in s
open(W+'sw.js','w').write(s.replace(x,"['./','manifest.webmanifest','icono-192.png','jugadores.json','resultados.json','logos.webp']"))
with zipfile.ZipFile(R+'pagina-web.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(W)): z.write(W+f,f)
print('web',len(os.listdir(W)),'archivos, zip',os.path.getsize(R+'pagina-web.zip')//1000,'KB')
