"""No deja subir una página rota: si algo falla aquí, se queda la versión anterior."""
import json,datetime as dt,sys
R='/home/user/modelo/';v=open(R+'web/index.html').read();i=v.index('window.DATA=')+12
D=json.loads(v[i:v.index('</script>',i)].replace('<\\/','</'));ah=dt.datetime.now(dt.timezone.utc);e=[]
f=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00'))
if (ah-f(D['gen'])).total_seconds()>3600: e.append('la página no es de ahora')
if (ah-f(D['gl'])).total_seconds()>6*3600: e.append('las lesiones no se actualizaron')
if len(D['p'])<15: e.append(f"solo hay {len(D['p'])} partidos")
if not any(p['c'] for p in D['p']): e.append('no hay cuotas')
r=json.load(open(R+'web/resultados.json'))['r']
if len(r)<20: e.append(f'solo hay {len(r)} resultados')
if len(json.load(open(R+'web/jugadores.json')))<5: e.append('faltan jugadores')
print('partidos',len(D['p']),'con cuotas',sum(bool(p['c']) for p in D['p']),'resultados',len(r),'parlays',len(D['ph']),'errores',e);sys.exit(bool(e))
