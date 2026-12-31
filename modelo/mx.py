"""Liga MX: pasa el histórico de football-data (new/MEX.csv, desde 2012) al mismo formato por temporada que las ligas europeas."""
import csv,subprocess,os
FD='/home/user/modelo/fd/'
def bajar(): subprocess.run(['curl','-sfL','-m','40','https://football-data.co.uk/new/MEX.csv','-o',FD+'MEX.csv'])
def convertir():
    S={}
    for r in csv.DictReader(open(FD+'MEX.csv',encoding='utf-8-sig')):
        if not r.get('HG') or not r.get('Home'): continue
        a,b=r['Season'].split('/');o=dict(Div='MX',Date=r['Date'],Time=r['Time'],HomeTeam=r['Home'].strip(),AwayTeam=r['Away'].strip(),FTHG=r['HG'],FTAG=r['AG'])
        for k in('Avg','Max','B365','PS'):   # solo publica cuotas de cierre
            for z in 'HDA': o[f'{k}{z}']=o[f'{k}C{z}']=r.get(f'{k}C{z}','') or ''
        S.setdefault(a[2:]+b[2:],[]).append(o)
    for s,v in S.items():
        with open(f'{FD}{s}_MX.csv','w',newline='') as f: w=csv.DictWriter(f,list(v[0]));w.writeheader();w.writerows(v)
    return {s:len(v) for s,v in S.items()}
if __name__=='__main__': bajar();print(convertir())
