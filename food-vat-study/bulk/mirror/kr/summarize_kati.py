#!/usr/bin/env python3
"""Independent, unweighted diagnostics. No publication of KATI raw values."""
from collections import defaultdict
from statistics import median
from decimal import Decimal as D
from pathlib import Path
import argparse
from kati import BASE,write
from compare_kati import load

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--kati',type=Path,default=BASE/'private/kati')
    p.add_argument('--out',type=Path,default=BASE/'private/kati')
    p.add_argument('--end',default='2026-10')
    a=p.parse_args()
    panel=defaultdict(dict)
    for r in load(a.kati/'mirror-window.csv'):
        if r['ending_month']==a.end and r['months'] in ('1','3','6'):
            k=r['hs6'];m=int(r['months'])
            if k in panel[m]:raise ValueError('duplicate row')
            panel[m][k]=r
    same=sorted(panel[6].keys()&panel[3].keys()&panel[1].keys())
    if not same:raise ValueError('No six-month balanced window')
    a.out.mkdir(exist_ok=True,parents=True);tag=a.end.replace('-','')
    summary=[]
    for m in (1,3,6):
        gaps=[abs(D(panel[m][k]['kr_minus_jp_pp'])) for k in same]
        summary.append((a.end,m,len(gaps),median(gaps),sum(g>D('20') for g in gaps)))
    write(a.out/f'korea-japan-gap-{tag}.csv','ending_month months hs6_balanced median_abs_kg_yoy_gap_pp n_above_20_pp',summary)
    cols='ending_month hs6 months kr_kg_yoy_pct jp_kg_yoy_pct kr_minus_jp_pp'
    rows=[[panel[m][k][col] for col in cols.split()] for k in ('121221','190230','200599','210390','210500') for m in (1,3,6) if k in panel[m]]
    write(a.out/f'korea-japan-yoy-{tag}.csv',cols,rows)
    print(summary)
if __name__=='__main__':main()
