#!/usr/bin/env python3
"""Audit the derived CSVs without fetching or redistributing source documents."""
from decimal import Decimal as D
from pathlib import Path
import csv, sys
folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'data'
def load(name):
    with (folder/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

monthly=load('monthly.csv')
annual=load('annual.csv')
checks=load('checks.csv')
assert all(r['status'] in ('ok','changed') for r in checks)
assert sum(int(r['observations']) for r in checks)==len(monthly)+len(annual)
seen=set()
for r in annual+monthly:
    key=tuple(r[k] for k in ('ticker','scope','frequency','period_end','metric'))
    assert key not in seen and D(r['value']).is_finite(),key
    seen.add(key)
a={r['period_end']:int(r['value']) for r in annual if r['ticker']=='3382' and r['metric']=='期末店舗数'}
m={r['period_end']:int(r['value']) for r in monthly if r['ticker']=='3382' and r['metric']=='店舗数'}
assert a and all(m[p]==n for p,n in a.items()),'monthly and annual store counts differ'
print(f'Seven Japan annual/February stores reconciled: {len(a)}')
triples={}
for r in monthly:
    if r['unit']=='yoy_100':
        k=(r['ticker'],r['scope'],r['period_end'])
        triples.setdefault(k,{})[r['metric']]=r
checked=0
flags=[]
for k,v in sorted(triples.items()):
    if not {'売上高','客数','客単価'}<=v.keys(): continue
    checked+=1
    sales,visits,ticket=[D(v[s]['value']) for s in ('売上高','客数','客単価')]
    gap=sales-visits*ticket/100
    if abs(gap)>D('0.3'):
        flags.append([*k,sales,visits,ticket,gap,v['売上高']['url']])
with (folder/'review.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['ticker','scope','period_end','sales_100','visits_100','ticket_100','residual_pp','url'])
    w.writerows(flags)
print(f'{checked} comparable triples; {len(flags)} residuals over 0.3 pp. Values NOT imputed or replaced.')
