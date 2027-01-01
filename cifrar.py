"""Contraseña de la página y del historial.
  python3 cifrar.py claves   revisa que existan las dos claves
  python3 cifrar.py abrir    historial.bin -> parlays.json, registro.json y jugadas.json
  python3 cifrar.py guardar  al revés, solo si cambió algo
  python3 cifrar.py pagina   deja web/ cifrada con la contraseña
CLAVE es la contraseña que escriben las personas; HISTORIAL es la llave fija del historial (así se puede cambiar CLAVE sin perderlo)."""
import base64,gzip,hashlib,hmac,json,os,sys,unicodedata
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
R='/home/user/modelo/';W=R+'web/';A=os.path.dirname(os.path.abspath(__file__))+'/';B=R+'historial.bin';F=('parlays.json','registro.json','jugadas.json')
C=unicodedata.normalize('NFC',os.environ.get('CLAVE','')).strip();H=os.environ.get('HISTORIAL','').strip()
def mal(t): print('::error::'+t);sys.exit(1)
if len(C)<12: mal('Falta el secreto CLAVE, o tiene menos de 12 letras. La página no se publicó.')
try: L=base64.b64decode(H,validate=True);assert len(L)==32
except Exception: mal('Falta el secreto HISTORIAL o está mal copiado. La página no se publicó.')
def cif(k,b): n=os.urandom(12);return n+AESGCM(k).encrypt(n,gzip.compress(b,9,mtime=0),None)
def des(k,b): return gzip.decompress(AESGCM(k).decrypt(b[:12],b[12:],None))
def junta(): return json.dumps({f:open(R+f,encoding='utf-8').read() for f in F},ensure_ascii=False).encode()
def abrir():
    try: d=json.loads(des(L,open(B,'rb').read()))
    except Exception: mal('El secreto HISTORIAL no abre el historial. Revisa que esté bien copiado.')
    return d
q=sys.argv[1]
if q=='claves': abrir();print('claves bien')
elif q=='abrir':
    for f,t in abrir().items():
        assert f in F;open(R+f,'w',encoding='utf-8').write(t)
elif q=='guardar':
    n=junta()
    if os.path.exists(B) and json.loads(n)==abrir(): print('historial sin cambios')
    else: open(B,'wb').write(cif(L,n));print('historial guardado')
elif q=='pagina':
    sal=hmac.new(L,b'sal de la pagina',hashlib.sha256).digest()[:16];k=hashlib.pbkdf2_hmac('sha256',C.encode(),sal,600000,32)
    h=open(W+'index.html',encoding='utf-8').read();i=h.index('<link rel="manifest"');cab=h[i:h.index('</head>',i)]
    u=h.index('property="og:image" content="')+29;url=h[u:h.index('portada.png',u)]
    t=open(A+'candado.html',encoding='utf-8').read()
    for a,b in(('%URL%',url),('%CAB%',cab),('%SAL%',base64.b64encode(sal).decode()),('%DATOS%',base64.b64encode(cif(k,h.encode())).decode())): assert t.count(a)==1;t=t.replace(a,b)
    open(W+'index.html','w',encoding='utf-8').write(t)
    for f in('jugadores.json','resultados.json'):
        b=open(W+f,'rb').read();open(W+f,'wb').write(cif(k,b))
    ok={'index.html','jugadores.json','resultados.json','logos.webp','icono-180.png','icono-192.png','icono-512.png','manifest.webmanifest','portada.png','sw.js'}
    if set(os.listdir(W))-ok: mal('Hay archivos sin cifrar que no esperaba.')
    if 'window.DATA' in t: mal('La página no quedó cifrada.')
    print('página cifrada',len(t)//1000,'KB')
