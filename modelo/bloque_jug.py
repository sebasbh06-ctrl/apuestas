"""Proyecciones de jugadores para los próximos partidos -> jugadores.json"""
from jugadores import *
FAM=lambda l:l if l in ST else 'fut'
def jug(P):
    J=json.load(open('/home/user/modelo/prueba_jug.json'));E={};INJ={}
    for l in('nfl','nba','nhl','mlb'):
        INJ[l]={i['athlete']['displayName']:i for t in json.load(open(f'/home/user/modelo/us/inj_{l}.json')).get('injuries',[]) for i in t['injuries']}
    import premier,lesiones,datetime as dt;INJ['E0']={r[0]:r for v in premier.leer(dt.date.today())[0].values() for r in v};INJ['CL']=INJ['E0']
    out=[];falta=set()
    for l in {p['l'] for p in P}:
        E[l]=Est(FAM(l),*J[FAM(l)]['par'])
        for g in historia(l): E[l].ver(g)
    if any(FAM(p['l'])=='fut' for p in P): pass
    for p in P:
        l=p['l'];e=E[l];f=FAM(l);R=[]
        for ti,(t,o) in enumerate(((p['h'],p['a']),(p['a'],p['h']))):
            if t not in e.TG: falta.add(t);continue
            u=e.TG[t];ac=set().union(*u[-2:])
            if f=='fut': ac={i for i in set().union(*u[-3:]) if sum(r['x']==1 for r in e.H[i][-5:])>=2}
            if l=='mlb':
                if p.get('lej'): continue   # aún no se sabe quién juega
                ac=set().union(*u[-3:]);ac={i for i in ac if not e.H[i][-1].get('pit')}|{(p.get('ab') or [['',''],['','']])[ti][0]}-{''}
                ac={i for i in ac if e.H.get(i)}
            for i in ac:
                h=e.H[i];r=h[-1]
                if r['t']!=t or len(h)<3: continue
                s=INJ.get(l,{}).get(r['n'],'')
                if isinstance(s,dict): s=lesiones.estado(s,p['t'])
                if isinstance(s,list): s='Questionable' if s[4] and s[4]<=p['t'][:10] else s[2]
                if s in('Out','Injured Reserve','Doubtful','Suspension'): continue
                D={}
                for st,(_,mi,_) in ST[f].items():
                    if st=='po' and (not r.get('qb') or i!=(p.get('ab') or [['',''],['','']])[ti][0]) or st!='po' and l=='mlb' and r.get('pit'): continue
                    if st=='pa' and (not r.get('qb') or i!=max((k for k in u[-1] if e.H[k][-1].get('qb')),key=lambda k:e.H[k][-1]['s']['pa'],default=None)): continue
                    b=e.base(i,st)
                    if b is None: continue
                    v=e.riv(o,st);m=b*v
                    if m>=mi: D[st]=[round(m,3 if m<1 else 1 if m>=10 else 2),round(e.media(i,st),2),round(v,2),[int(x['s'][st]) for x in h[-5:]]]
                if D: R.append([r['n'],ti,int(s in('Questionable','Day-To-Day')),len(h),D])
            for st in ST[f]:   # los 7 primeros de cada equipo
                q=sorted((x for x in R if x[1]==ti and st in x[4]),key=lambda x:-x[4][st][0])
                for x in q[7:]: del x[4][st]
        R=[x for x in R if x[4]]
        if R: out.append(dict(id=p['id'],j=R))
    open('/home/user/modelo/jugadores.json','w').write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in out)+'\n]')
    print('jugadores: partidos',len(out),'sin equipo',falta,os.path.getsize('/home/user/modelo/jugadores.json')//1000,'KB')
    return {f:{st:dict(n=ST[f][st][0],yd=int(st in YD),**{k:(round(q[k],3) if isinstance(q[k],float) else q[k]) for k in('mae','mae_media','mae_todos','dist','top') },N=q['n']) for st,q in v['st'].items()} for f,v in J.items()}
