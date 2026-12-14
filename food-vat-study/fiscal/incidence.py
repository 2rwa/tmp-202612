#!/usr/bin/env python3
"""Mechanical allocation of Japan's illustrative food VAT revenue loss, not budgets."""
from decimal import Decimal as D
from pathlib import Path
import argparse,csv
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--gross',type=D,default=D('4.3'),help='national plus local loss, trillion yen')
p.add_argument('--out',type=Path,default=Path('fiscal-allocation.csv'))
a=p.parse_args()
if a.gross<0: p.error('gross loss must be nonnegative')
national=a.gross*D('.78')
local_tax=a.gross*D('.22')
local_grant=national*D('.195')
local_subtotal=local_tax+local_grant
net=national-local_grant
assert national+local_tax==a.gross and net+local_subtotal==a.gross
rows=[
 ('national_local_consolidated','total',a.gross),
 ('national_tax_before_allocation','gross_split',national),
 ('direct_local_consumption_tax','gross_split',local_tax),
 ('local_allocation_tax_from_national_vat','reallocation_from_national',local_grant),
 ('local_total_gross_exposure','net_split_before_compensation',local_subtotal),
 ('national_after_standard_allocation','net_split_before_compensation',net),
]
with a.out.open('w',encoding='utf-8',newline='') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['item','combination_group','mechanical_loss_trillion_jpy','share_of_combined'])
 for id,g,v in rows:w.writerow([id,g,format(v,'f'),format(v/a.gross,'f') if a.gross else ''])
