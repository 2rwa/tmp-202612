#!/usr/bin/env python3
"""Join two margins via commodity; never infer a commodity-by-route-by-mode cube.
python3 freight_check.py <CSV directory> > freight-profile-3d.csv
"""
import csv,sys
from pathlib import Path
from collections import Counter
from decimal import Decimal as D
src=Path(sys.argv[1])
national={}
with (src/'freight-national-3d.csv').open(encoding='utf-8-sig',newline='') as f:
    for r in csv.DictReader(f):
        if r['unit']=='t' and '小計' not in r['item'] and r['item']!='合計':
            national[r['item']]=r
within,across,checks,positive=Counter(),Counter(),Counter(),Counter()
with (src/'freight-od-item-3d-t.csv').open(encoding='utf-8-sig',newline='') as f:
    for r in csv.DictReader(f):
        for pref,val in list(r.items())[3:]:
            name=r['item']
            assert national[name]['class']==r['class']
            tonnes=D(val)
            (within if pref==r['origin'] else across)[name]+=tonnes
            checks[name]+=1
            positive[name]+=int(tonnes>0)
assert len(national)==85 and set(checks)==set(national) and set(checks.values())=={47**2}
fields={'rail_pct':'鉄道（小計）','truck_incl_ferry_pct':'トラック（小計）','of_total_ferry_already_in_truck_pct':'フェリー',
        'marine_ex_ferry_pct':'海運（小計）','air_pct':'航空','other_pct':'その他'}
cw=csv.writer(sys.stdout,lineterminator='\n')
cw.writerow(['class','item','national_t','within_pref_t','cross_pref_t','positive_od_pairs','cross_pref_pct',*fields])
for name,r in national.items():
    total=D(r['合計'])
    assert abs(total-within[name]-across[name])<D('0.01'),name
    def pct(q):return round(q*100/total,6) if total else ''
    cw.writerow([r['class'],name,total,within[name],across[name],positive[name],pct(across[name]),*[pct(D(r[x])) for x in fields.values()]])
