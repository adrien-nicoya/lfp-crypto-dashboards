import json, html, sys, os
R=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/data/R.json'))
OUT=sys.argv[1]
NB=' '
def n(x): return f"{round(x):,}".replace(',',NB)
def eur(x): return n(x)+' €'
def pct(a,b,d=1): return (f"{a/b*100:.{d}f}".replace('.',',')+' %') if b else '—'
def e2(x): return f"{x:.2f}".replace('.',',')+' €'
COL={'One-click':'#d97706','Ads Meta':'#056cf2','Liste Saturnin':'#0d9488','Google Ads':'#dc2626','Ataraxia':'#7c3aed','Autres / non tracké':'#94a3b8','Hors liste':'#cbd5e1'}
HL='One-click (Crypto & Macros + Capital)'
INS_F=R['inscrits']; INS=5866; OC=INS-INS_F; P=R['rdv_persons']; V=R['ventes']; CA=R['ca']; BK=R['rdv_bookings']
META=115576.19; GADS=9500
tab={t['canal']:t for t in R['tab']}
tab['Hors liste']['ins']=OC
def kpi(l,v,note='',hot=False,sm=False):
    return f'<div class="kpi{" hot" if hot else ""}"><div class="k-lbl">{l}</div><div class="k-val{" sm" if sm else ""}">{v}</div><div class="k-note">{note}</div></div>'
def bars(items,fmt):
    m=max(x[1] for x in items); tot=sum(x[1] for x in items)
    return ''.join(f'<div class="bar"><span class="bl">{html.escape(k)}</span><span class="bt"><i style="width:{v/m*100:.1f}%;background:{c}"></i></span><span class="bv">{fmt(v)} <em>· {pct(v,tot)}</em></span></div>' for k,v,c in items)
lab=lambda k: HL if k=='Hors liste' else k

syn=''.join([kpi('Inscrits',n(INS),f'dont {n(OC)} en one-click'),kpi('Personnes en RDV',n(P),f'{n(BK)} réservations Calendly'),
 kpi('Taux de RDV / inscrits',pct(P,INS),f"{n(R['rdv_inscrits'])} inscrits ont pris RDV"),kpi('Ventes',n(V)),
 kpi('CA total',eur(CA),'montants TTC',hot=True),kpi('Taux de closing',pct(V,P),f'{V} ventes / {n(P)} personnes'),
 kpi('Cash par call',eur(CA/P),'CA / personnes en RDV',hot=True),kpi('Panier moyen',eur(CA/V),'CA / ventes')])

order=['Ads Meta','Liste Saturnin','Google Ads','Ataraxia','Autres / non tracké']
ins_bars=bars(sorted([(k,tab[k]['ins'],COL[k]) for k in order]+[(HL,OC,'#d97706')],key=lambda x:-x[1]),n)

lives=[('J1 · dim. 22 nov.',1054,'21h09',None),('J2 · lun. 23 nov.',763,'21h10',1054),('J3 · mar. 24 nov.',757,'21h26',763)]
aud=''.join(f'<tr><td>{l}</td><td>{n(p)}</td><td>{h}</td><td>{pct(p,INS)}</td><td>{pct(p,prev) if prev else "—"}</td></tr>' for l,p,h,prev in lives)

d=R['day']; days=[('J1 · dim. 22 nov.','2026-11-22'),('J2 · lun. 23 nov.','2026-11-23'),('J3 · mar. 24 nov.','2026-11-24')]
rows=''; s3=0
for l,k in days:
    j,so=d[k]['jour'],d[k]['soir']; s3+=j+so
    rows+=f'<tr><td>{l}</td><td>{n(j)}</td><td>{n(so)}</td><td><b>{n(j+so)}</b></td></tr>'
rows+=f'<tr><td>Après le J3</td><td>—</td><td>—</td><td><b>{n(BK-s3)}</b></td></tr><tr class="tot"><td>Total</td><td></td><td></td><td>{n(BK)}</td></tr>'
pd_=R['pday']; p3=sum(pd_.get(k,0) for _,k in days)

def crow(k,t,cls=''):
    i,r,vv,c=t['ins'],t['rdv'],t['ventes'],t['ca']
    return f'<tr{cls}><td>{lab(k)}</td><td>{n(i)}</td><td>{n(r)}</td><td>{pct(r,i)}</td><td>{vv}</td><td>{pct(vv,r)}</td><td>{eur(c)}</td><td>{eur(c/r) if r else "—"}</td><td>{eur(c/vv) if vv else "—"}</td></tr>'
ctab=''.join(crow(k,tab[k]) for k in order+['Hors liste'])
ctab+=f'<tr class="tot"><td>Total</td><td>{n(INS)}</td><td>{n(P)}</td><td>{pct(P,INS)}</td><td>{V}</td><td>{pct(V,P)}</td><td>{eur(CA)}</td><td>{eur(CA/P)}</td><td>{eur(CA/V)}</td></tr>'
def adrow(lbl,b,t):
    return f"<tr><td>{lbl}</td><td>{eur(b)}</td><td>{eur(t['ca'])}</td><td>{t['ca']/b:.2f}".replace('.',',')+f" ×</td><td>{e2(b/t['ins'])}</td><td>{eur(b/t['rdv'])}</td><td>{eur(b/t['ventes'])}</td></tr>"
meta=adrow('Ads Meta',META,tab['Ads Meta'])+adrow('Google Ads',GADS,tab['Google Ads'])
m=tab['Ads Meta']; g=tab['Google Ads']
tot=dict(ca=m['ca']+g['ca'],ins=m['ins']+g['ins'],rdv=m['rdv']+g['rdv'],ventes=m['ventes']+g['ventes'])
meta+=adrow('Total publicité',META+GADS,tot).replace('<tr>','<tr class="tot">',1)
ca_items=sorted([(lab(k),tab[k]['ca'],COL.get(k,'#d97706') if k!='Hors liste' else '#d97706') for k in order+['Hors liste'] if tab[k]['ca']>0],key=lambda x:-x[1])
ca_bars=bars(ca_items,eur)

ns=R['nosale']; nsn=R['nosale_n']
prod=''.join(f"<tr><td>{html.escape(p['Offre'])}</td><td>{eur(p['prix'])}</td><td>{p['n']}</td><td>{pct(p['n'],V)}</td><td>{eur(p['ca'])}</td><td>{pct(p['ca'],CA)}</td></tr>" for p in R['prod'])
prod+=f'<tr class="tot"><td>Total</td><td>{eur(CA/V)}</td><td>{V}</td><td>100 %</td><td>{eur(CA)}</td><td>100 %</td></tr>'
pay=''.join(f"<tr><td>{p['Paiement']}</td><td>{p['n']}</td><td>{pct(p['n'],V)}</td><td>{eur(p['ca'])}</td><td>{pct(p['ca'],CA)}</td></tr>" for p in sorted(R['pay'],key=lambda x:-x['n']))
cl=sorted(R['closers'],key=lambda x:-x['ca'])
clos=''.join(f"<tr><td>{html.escape(c['name'])}</td><td>{c['rdv']}</td><td>{c['ventes']}</td><td>{pct(c['ventes'],c['rdv'])}</td><td>{eur(c['ca'])}</td><td>{eur(c['ca']/c['ventes']) if c['ventes'] else '—'}</td><td>{eur(c['ca']/c['rdv']) if c['rdv'] else '—'}</td></tr>" for c in cl)
q=[x for x in R['q'] if not x['q'].startswith('Où en êtes')]
qt=sum(x['rdv'] for x in q); best=max(q,key=lambda x:x['ca']/x['rdv'])
QL={"Je souhaite être accompagné.":"Je souhaite être accompagné","J'ai investi, mais j'ai perdu de l'argent.":"J'ai investi, mais j'ai perdu de l'argent","Je n'ai pas su vendre au bon moment.":"Je n'ai pas su vendre au bon moment","Je suis déjà membre Cryptos Exponentielles.":"Je suis déjà membre Cryptos Exponentielles"}
qrows=''.join(f"<tr{' class=\"hi\"' if x is best else ''}><td>{html.escape(QL.get(x['q'],x['q']))}</td><td>{x['rdv']}</td><td>{pct(x['rdv'],qt)}</td><td>{x['ventes']}</td><td>{pct(x['ventes'],x['rdv'])}</td><td>{eur(x['ca'])}</td><td><b>{eur(x['ca']/x['rdv'])}</b></td></tr>" for x in sorted(q,key=lambda x:-x['rdv']))
nq=P-qt

tpl=open(os.path.dirname(os.path.abspath(__file__))+'/tpl.html').read()
for k,vv in dict(SYN=syn,INSBARS=ins_bars,AUD=aud,RDVROWS=rows,CTAB=ctab,META=meta,CABARS=ca_bars,PROD=prod,PAY=pay,CLOS=clos,QROWS=qrows,
  INS=n(INS),P=n(P),RDVPCT=pct(P,INS),RDVINS=n(R['rdv_inscrits']),HLN=n(tab['Hors liste']['rdv']),BYPH=n(R['rdv_by_phone']),
  V=str(V),CA=eur(CA),CLOSING=pct(V,P),CPC=eur(CA/P),PANIER=eur(CA/V),
  P1=n(pd_['2026-11-22']),P2=n(pd_['2026-11-23']),P3=n(pd_['2026-11-24']),PAFTER=n(P-p3),
  NSN=n(nsn),NSP=n(ns.get('RDV passé',0)),NSA=n(ns.get('Annulé',0)),NSV=n(ns.get('À venir',0)),CANCEL=n(R['rdv_cancel']),NQ=str(nq),
  HLCA=eur(tab['Hors liste']['ca']),HLV=str(tab['Hors liste']['ventes'])).items():
    tpl=tpl.replace('{{'+k+'}}',vv)
assert '{{' not in tpl, tpl[tpl.index('{{'):tpl.index('{{')+30]
open(OUT,'w').write(tpl); print('ok',OUT)
