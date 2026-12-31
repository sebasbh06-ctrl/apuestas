"""Estado de un lesionado para un partido concreto. ESPN a veces etiqueta «Out» a quien se decide antes del partido
(details.fantasyStatus = GTD): si su regreso estimado es para ese día o antes, está en duda, no es baja."""
import datetime as dt
from zoneinfo import ZoneInfo
def dia(t): return dt.datetime.fromisoformat(t.replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).date().isoformat()   # fecha local del partido, no la UTC
def estado(i,t):
    d=i.get('details') or {};r=d.get('returnDate','')
    return 'Questionable' if i['status']=='Out' and (d.get('fantasyStatus') or {}).get('description')=='GTD' and r and r<=dia(t) else i['status']
