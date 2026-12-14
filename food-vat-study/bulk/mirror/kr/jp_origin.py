#!/usr/bin/env python3
"""Japan-only source composition; grouped totals are alternative views, never summed."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,gzip,hashlib,argparse,io
from compare_kati import MONTHS,load
from kati import write,BASE
def main():
    p=argparse.ArgumentParser();p.add_argument('--japan',type=Path,required=True)
    p.add_argument('--out',type=Path,default=BASE/'private/kati')
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    codes=('121221','190230','200599','210390','210500')
    weights=defaultdict(Counter);values=defaultdict(Counter);sources={};seen=set()
    for f in load(a.japan/'manifest.csv'):
        if f['flow']!='import' or f['section'] not in ('2','4'):continue
        path=a.japan/'original'/('{year}-import-s{section}-{estat_id}.csv.gz'.format(**f))
        data=gzip.decompress(path.read_bytes())
        if f['status']!='ok' or hashlib.sha256(data).hexdigest()!=f['sha256']:raise ValueError(f['estat_id'])
        y=f['year']
        for r in csv.DictReader(io.StringIO(data.decode('utf8'))):
            code=r['HS'].strip("'");k=code[:6]
            if k not in codes or not code.isdigit() or len(code)!=9:continue
            ident=(y,code,r['Country'])
            if ident in seen:raise ValueError('duplicate')
            seen.add(ident)
            origin={'103':'KOR','105':'CHN'}.get(r['Country'],'other')
            unit=r['Unit2'].strip()
            for i,mo in enumerate(MONTHS[:int(f['through_month'])]):
                key=(f'{y}-{i+1:02}',k)
                value=int(r['Value-'+mo]);qty=int(r['Quantity2-'+mo])
                if not (value or qty):continue
                if unit not in ('KG','MT'):raise ValueError(f'unconvertible unit {unit}')
                values[key][origin]+=value;weights[key][origin]+=qty*(1000 if unit=='MT' else 1)
                sources[key]=f['estat_id']
    rows=[]
    for key in sorted(values):
        rows.append([*key,*(table[key].get(o,'') for table in [weights,values] for o in ('KOR','CHN','other')),sources[key]])
    write(a.out/'jp-origin-monthly.csv','month hs6 kor_kg chn_kg other_kg kor_cif_1000jpy chn_cif_1000jpy other_cif_1000jpy estat_id',rows)
if __name__=='__main__':main()
