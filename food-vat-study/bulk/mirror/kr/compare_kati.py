#!/usr/bin/env python3
"""Join public Japan HS9 to Korean KATI HSK10 at HS6 without adding the two flows."""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal as D
import csv,io,gzip,hashlib,argparse
from kati import write,BASE
MONTHS="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
# KATI's English food description and HS codes differ from Japanese tax scope.
def load(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
def div(x,y):
    return round(x/y,6) if x!='' and y else ''
def pct(x,y):
    return round((x/y-1)*100,4) if x!='' and y else ''
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--japan',type=Path,required=True)
    p.add_argument('--kati',type=Path,default=BASE/'private/kati')
    a=p.parse_args()
    ko=defaultdict(list);jp=defaultdict(list);k10={}
    for r in load(a.kati/'kati-hsk.csv'):
        m=r['month'];k=r['hs6'];h=r['hsk10']
        if r['reporter']!='KOR' or r['partner']!='JPN' or r['flow']!='X' or (m,h) in k10 or not h.startswith(k):raise ValueError('KATI keys')
        k10[m,h]=r
        if 1<=int(k[:2])<=24:ko[m,k].append(r)
    months={m for m,k in ko}
    inputs={};seen=set()
    for f in load(a.japan/'manifest.csv'):
        if f['flow']!='import' or not any(m.startswith(f['year']) for m in months):continue
        file=a.japan/'original'/('{year}-import-s{section}-{estat_id}.csv.gz'.format(**f))
        data=gzip.decompress(file.read_bytes())
        if f['status']!='ok' or hashlib.sha256(data).hexdigest()!=f['sha256']:raise ValueError('invalid Japan table')
        y=f['year']
        for i in range(int(f['through_month'])):
            m=f'{y}-{i+1:02}'
            if (m,f['section']) in inputs:raise ValueError('duplicate Japan section')
            inputs[m,f['section']]=f['estat_id']
        for row in csv.DictReader(io.StringIO(data.decode('utf-8-sig'))):
            if row['Country']!='103':continue
            h=row['HS'].strip("'")
            if not h.isdigit() or len(h)!=9:continue
            if (y,h) in seen or row['Exp or Imp']!='2' or row['Year']!=y:raise ValueError('duplicate/mismatched Japan data')
            seen.add((y,h))
            for i,mo in enumerate(MONTHS[:int(f['through_month'])]):
                m=f'{y}-{i+1:02}';k=h[:6]
                if m not in months:continue
                val=D(row['Value-'+mo]);qty=D(row['Quantity2-'+mo]);unit=row['Unit2'].strip()
                if val or qty:jp[m,k].append((val,qty,unit,f['estat_id']))
    panel=[];kpis=[];rollup={}
    for m,k in sorted(set(ko)|set(jp)):
        kr=ko.get((m,k),[]);ja=jp.get((m,k),[])
        v=sum(D(r['fob_usd']) for r in kr) if kr else ''
        w=sum(D(r['net_kg']) for r in kr) if kr else ''
        if not v and not w and not ja:continue
        jv=sum(r[0] for r in ja) if ja else ''
        jw=sum(q*(1000 if u=='MT' else 1) for _,q,u,_ in ja) if ja and all(r[2] in ('MT','KG') for r in ja) else ''
        ratio=div(w,jw) if w else ''
        status='weight_pair' if ratio!='' else 'no_kr_values' if not v and not w else 'jp_unavailable' if not all((m,str(i)) in inputs for i in (1,2,3,4)) else 'no_jp_values' if not ja else 'weight_unavailable'
        rollup[m,k]=(v,w,jv,jw)
        panel.append([m,k,v,w,div(v,w),jv,jw,div(jv*1000,jw) if ja else '',ratio,status,len(kr),len(ja),';'.join(sorted({r[2] for r in ja})),kr[0]['source_month'] if kr else '',ja[0][3] if ja else ''])
    for (m,k),(v,w,jv,jw) in sorted(rollup.items()):
        m0=str(int(m[:4])-1)+m[4:]
        if (m0,k) not in rollup:continue
        z,u,jz,ju=rollup[m0,k]
        kpis.append([m,k,pct(v,z),pct(w,u),pct(div(v,w),div(z,u)),pct(jv,jz),pct(jw,ju),pct(div(jv,jw),div(jz,ju))])
    write(a.kati/'mirror-hs6.csv','month hs6 export_fob_usd export_kg export_usd_per_kg import_cif_1000jpy import_kg import_jpy_per_kg kr_over_jp_kg status kr_hsk_rows jp_hs9_active_rows jp_units source_month estat_id',panel)
    write(a.kati/'mirror-yoy.csv','month hs6 kr_value_pct kr_kg_pct kr_unit_value_pct jp_value_pct jp_kg_pct jp_unit_value_pct',kpis)
    # Ensure all months exist on both sides and both years, including Jan/Dec rollover.
    windows=[]
    for (m,k),values in sorted(rollup.items()):
        stop=int(m[:4])*12+int(m[-2:])-1
        for span in (1,3,6,12):
            ids=[(f"{i//12:04}-{i%12+1:02}",k) for i in range(stop-span+1,stop+1)]
            prev=[(str(int(t[:4])-1)+t[4:],k) for t,_ in ids]
            if any(key not in rollup or not all(rollup[key]) for key in ids+prev):continue
            kr,jp=[pct(sum(rollup[x][j] for x in ids),sum(rollup[x][j] for x in prev)) for j in (1,3)]
            windows.append([m,k,span,kr,jp,kr-jp])
    write(a.kati/'mirror-window.csv','ending_month hs6 months kr_kg_yoy_pct jp_kg_yoy_pct kr_minus_jp_pp',windows)
    print('mirror rows',len(panel),'comparable weight rows',sum(x[9]=='weight_pair' for x in panel),'HS6 YoY',len(kpis))
if __name__=='__main__': main()
