import pandas as pd, re, json, sys
import os
D=os.path.dirname(os.path.abspath(__file__))+'/data/'
def ph(x):
    d=re.sub(r'\D','',str(x))
    if d.startswith('0033'): d=d[4:]
    elif d.startswith('33'): d=d[2:]
    elif d.startswith('0'): d=d[1:]
    return d[-9:] if len(d)>=9 else None
SRC={'Meta':'Ads Meta','Liste Crypto':'Liste Saturnin','Google':'Google Ads','Ataraxia':'Ataraxia','Autres':'Autres / non tracké','Organique':'Autres / non tracké'}
ins=pd.read_csv(D+'inscrits.csv'); ins['em']=ins.email.str.lower().str.strip(); ins['ph']=ins.phone.map(ph)
ins=ins.drop_duplicates('em'); ins['canal']=ins.source.map(SRC)
em2c=dict(zip(ins.em,ins.canal)); ph2c={p:c for p,c in zip(ins.ph,ins.canal) if isinstance(p,str)}
c=pd.read_csv(D+'ev/event-data-from-20261122-to-20261207.csv')
c['em']=c['Invitee Email'].str.lower().str.strip(); c['ph']=c['Response 1'].map(ph)
c['created']=pd.to_datetime(c['Event Created Date & Time']); c['start']=pd.to_datetime(c['Start Date & Time'])
NAMES={'Aude':'Aude Thirion','Adrien Roman - LFP':'Adrien Roman','johan vernat':'Johan Vernat','Amaury de Vitton':'Amaury De Vitton'}
c['closer']=c['User Name'].replace(NAMES)
c['q']=c['Response 2'].str.replace('⁠','').str.strip()
v=pd.read_excel(D+'ventes.xlsx','Clients CRY Challenge',header=3).dropna(subset=['N°'])
v['em']=v.Email.str.lower().str.strip(); v['ph']=v['Téléphone'].map(ph)
v['ca']=v['Montant TTC'].astype(str).str.replace(' ','').str.replace('\xa0','').str.replace(' ','').str.replace('€','').str.replace(',','.').astype(float)
def canal(em,p):
    if em in em2c: return em2c[em],'em'
    if isinstance(p,str) and p in ph2c: return ph2c[p],'ph'
    return 'Hors liste',None
# persons in calendly
pers=c.sort_values('created').groupby('em').agg(ph=('ph','first'),first=('created','min'),q=('q','first'),n=('em','size')).reset_index()
pers[['canal','how']]=pers.apply(lambda r: pd.Series(canal(r.em,r.ph)),axis=1)
v[['canal','how']]=v.apply(lambda r: pd.Series(canal(r.em,r.ph)),axis=1)
# sale linked to calendly person: by email, else phone
pem=set(pers.em); pph={p:e for p,e in zip(pers.ph,pers.em) if isinstance(p,str)}
v['pem']=[e if e in pem else (pph.get(p) if isinstance(p,str) else None) for e,p in zip(v.em,v.ph)]
R={}
R['inscrits']=len(ins); R['ins_canal']=ins.canal.value_counts().to_dict()
R['rdv_bookings']=len(c); R['rdv_persons']=len(pers); R['rdv_cancel']=int(c.Canceled.sum())
R['rdv_inscrits']=int((pers.canal!='Hors liste').sum()); R['rdv_by_phone']=int((pers.how=='ph').sum())
R['ventes']=len(v); R['ca']=v.ca.sum(); R['ventes_sans_rdv']=int(v.pem.isna().sum())
R['ventes_ph']=int((v.how=='ph').sum())
# per canal
tab=[]
for k in ['Ads Meta','Liste Saturnin','Google Ads','Ataraxia','Autres / non tracké','Hors liste']:
    tab.append(dict(canal=k,ins=R['ins_canal'].get(k,0),rdv=int((pers.canal==k).sum()),ventes=int((v.canal==k).sum()),ca=float(v[v.canal==k].ca.sum())))
R['tab']=tab
# per day
def slot(t): 
    d=t.normalize(); return d.strftime('%Y-%m-%d'), 'soir' if t.hour>=20 else 'jour'
c['d'],c['s']=zip(*c.created.map(slot))
R['day']=c.groupby(['d','s']).size().unstack(fill_value=0).to_dict('index')
pers['d']=pers['first'].dt.strftime('%Y-%m-%d')
R['pday']=pers.d.value_counts().sort_index().to_dict()
# statut RDV
now=pd.Timestamp('2026-12-07 12:44')
act=c[~c.Canceled]
R['act']=len(act); R['passes']=int((act.start<=now).sum()); R['avenir']=int((act.start>now).sum())
R['avenir_max']=str(act.start.max())
# persons without sale: status
sold=set(v.pem.dropna())
def st(g):
    a=g[~g.Canceled]
    if len(a)==0: return 'Annulé'
    return 'À venir' if (a.start>now).any() else 'RDV passé'
ps=c.groupby('em').apply(st)
R['nosale']=ps[~ps.index.isin(sold)].value_counts().to_dict(); R['nosale_n']=int((~ps.index.isin(sold)).sum())
# products & payment
R['prod']=v.groupby('Offre').agg(n=('ca','size'),ca=('ca','sum'),prix=('ca','max')).sort_values('ca',ascending=False).reset_index().to_dict('records')
R['pay']=v.groupby('Paiement').agg(n=('ca','size'),ca=('ca','sum')).reset_index().to_dict('records')
# closers
cl=c.groupby('closer').em.nunique()
vs=v.groupby('Sales').agg(n=('ca','size'),ca=('ca','sum'))
R['closers']=[dict(name=k,rdv=int(cl.get(k,0)),ventes=int(vs.n.get(k,0)),ca=float(vs.ca.get(k,0))) for k in sorted(set(cl.index)|set(vs.index))]
# lead quality
pers['sold']=pers.em.isin(sold)
vca=v.groupby('pem').ca.sum()
pers['ca']=pers.em.map(vca).fillna(0)
R['q']=pers.groupby('q').agg(rdv=('em','size'),ventes=('sold','sum'),ca=('ca','sum')).reset_index().to_dict('records')
R['ventes_dates']=(v['Date vente'].min(),v['Date vente'].max())
json.dump(R,open(''+D+'R.json','w'),default=str,ensure_ascii=False,indent=1)
print(json.dumps(R,default=str,ensure_ascii=False,indent=1))
