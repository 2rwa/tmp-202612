#!/usr/bin/env python3
"""Compare the two published 2024 Hokkaido food tables. No source file is modified.
Usage: python3 check_hokkaido.py path/to/csv/directory --out hokkaido-flags.csv
Accepts plain .csv or .csv.gz. Absence, zero and a suspect percent row are distinct.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal as D
import gzip
from pathlib import Path
import re

def read(root,kind):
    src=root/f'hokkaido-food-shipments-2024-{kind}.csv'
    if not src.is_file(): src=src.with_suffix('.csv.gz')
    with (gzip.open if src.suffix=='.gz' else open)(src,'rt',encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)

def collect(root,kind,flags):
    out={}
    for row in read(root,kind):
        tab=row['sheet']
        key=(row['year'],re.sub(r'[12]$','',tab),''.join(row['item_ja'].split()),row['destination_raw'])
        num=int(row['source_row'])
        val=D(row['reported_total']) if row['reported_total'].strip() else None
        # Frozen source version only: compare monthly table and neighbouring regions at exactly these rows.
        if (kind=='mode' and row['year']=='2024' and tab in {'空知2','石狩2'} and
            (num,key[2],key[3]) in {(354,'チーズ','道内'),(356,'生クリーム','道外'),(358,'生クリーム','計')}):
            flags.append(['suspect_percent',*key,None,None,num,val,None])
            continue
        if key in out:raise ValueError(f'duplicate {kind} key: {key}')
        out[key]=num,val
    return out

def run(root,dest):
    flags=[]
    mo=collect(root,'monthly',flags)
    md=collect(root,'mode',flags)
    for k in sorted(mo.keys()|md.keys()):
        i,m=mo.get(k,(None,None)); j,d=md.get(k,(None,None))
        if m is None and (d is None or d==0) and k not in mo:continue # unpaired source zeros are not imputations
        diff=None if d is None or m is None else d-m
        if diff is not None and abs(diff)<=D('0.1'):continue
        flags.append(['missing_total' if diff is None else 'source_difference',*k,i,m,j,d,diff])
    with dest.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('flag year area item destination monthly_row monthly_total_t mode_row mode_total_raw mode_minus_monthly_t'.split())
        w.writerows(flags)
    print('matched keys',len(md.keys()&mo.keys()),'mode keys',len(md),'monthly keys',len(mo),'flags',dict(Counter(z[0] for z in flags)))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    ap.add_argument('--out',type=Path,default=Path('hokkaido-flags.csv'))
    args=ap.parse_args()
    run(args.root,args.out)
