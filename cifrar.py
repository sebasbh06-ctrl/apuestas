"""El historial se guarda cifrado en el repositorio. La página es abierta.
  python3 cifrar.py claves   revisa que la llave del historial sirva
  python3 cifrar.py abrir    historial.bin -> parlays.json, registro.json y jugadas.json
  python3 cifrar.py guardar  al revés, solo si cambió algo
HISTORIAL es la llave fija del historial."""
import base64,gzip,json,os,sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
R='/home/user/modelo/';B=R+'historial.bin';F=('parlays.json','registro.json','jugadas.json')
H=os.environ.get('HISTORIAL','').strip()
def mal(t): print('::error::'+t);sys.exit(1)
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
