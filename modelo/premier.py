"""Lesiones y sanciones oficiales de la Premier (Fantasy Premier League), con los nombres que usa ESPN."""
import json,re,subprocess,unicodedata,datetime as dt
F='/home/user/modelo/datos/fpl.json'
EQ={'Bournemouth':'AFC Bournemouth','Brighton':'Brighton & Hove Albion','Leeds':'Leeds United','Man City':'Manchester City','Man Utd':'Manchester United','Newcastle':'Newcastle United',"Nott'm Forest":'Nottingham Forest','Spurs':'Tottenham Hotspur'}
def bajar():
    subprocess.run(['curl','-sfL','--compressed','-m','40','https://fantasy.premierleague.com/api/bootstrap-static/','-o',F])
def pal(s): return re.sub(r'[^a-z ]',' ',unicodedata.normalize('NFKD',s.replace('ø','o').replace('Ø','O').replace('ð','d').replace('ł','l')).encode('ascii','ignore').decode().lower()).split()
def leer(hoy):
    try: d=json.load(open(F))
    except Exception: return {},{}
    nom={}
    for g in json.load(open('/home/user/modelo/jug/E0.json')).values():
        for r in g['p']: nom.setdefault(r[0],set()).add(r[2])
    T={t['id']:EQ.get(t['name'],t['name']) for t in d['teams']};L={};IM={}
    for x in d['elements']:
        if x['status'] not in 'ids': continue
        t=T[x['team']];w=set(pal(x['web_name']));todo=set(pal(x['first_name']+' '+x['second_name']+' '+x['web_name']))
        c=sorted(((len(set(pal(n))&todo),n) for n in nom.get(t,()) if set(pal(n))<=todo or (w<=set(pal(n)) and len(set(pal(n))&todo)>1)),reverse=True)
        largo=x['first_name']+' '+x['second_name'];n=c[0][1] if c else largo if len(largo.split())<4 else x['web_name']
        m=re.search(r'(\d+) (\w{3})$',x['news']);ret=''
        if m:
            q=dt.datetime.strptime(m[1]+' '+m[2]+' 2024','%d %b %Y').date().replace(year=hoy.year);ret=(q if (hoy-q).days<60 else q.replace(year=hoy.year+1)).isoformat()
        p=x['chance_of_playing_next_round'];e={'i':'Out','s':'Suspension'}.get(x['status'],'Doubtful' if (p or 0)<=25 else 'Questionable')
        L.setdefault(t,[]).append([n,['','PO','DF','MC','DL'][x['element_type']] if x['element_type']<5 else '',e,x['news'].split(' - ')[0].lower().replace(' injury','') if x['status']!='s' else '',ret]+([p] if x['status']=='d' and p else []))
        if x['starts']>=8: IM[n]=f"titular en {x['starts']} partidos"+(f", {x['goals_scored']} goles" if x['goals_scored']>2 else '')
    return L,IM
