#!/usr/bin/env python3
"""Extract factual JF national foodservice market-size estimates (2021–23).
Run pdftotext -f 4 -l 4 -layout source.pdf market.txt first.
"""
from pathlib import Path
import argparse,csv,re,hashlib,unicodedata
SOURCE='https://www.jfnet.or.jp/wp/wp-content/uploads/2025/01/2024-1-1.pdf#page=4'
a=argparse.ArgumentParser(description=__doc__)
a.add_argument('--text',type=Path,default=Path('market.txt'));a.add_argument('--out',type=Path,default=Path('jf-market.csv'));a.add_argument('--pdf',type=Path,default=Path('jfm.pdf'))
x=a.parse_args()
data=x.text.read_text()
assert '外食産業市場規模推計値' in data and '実    数 （億円）' in data and '(2021)' in data
rs=[]
for line in data.splitlines():
 m=re.search(r'^(.*?)[ \t]{2,}([0-9,]+)\s+([0-9,]+)\s+([0-9,]+)\s+',line)
 if not m or not m[1].strip():continue
 name=re.sub(r'\s+','',unicodedata.normalize('NFKC',m[1]))
 level=len(m[1])-len(m[1].lstrip())
 rs.append((name,level,*[int(m[k].replace(',','')) for k in (2,3,4)]))
assert len(rs)==28 and len({r[0] for r in rs})==28, len(rs)
d={k:v for k,_,*v in rs}
for i in range(3):
 assert abs(d['外食産業計'][i]-d['給食主体部門'][i]-d['料飲主体部門'][i])<=1
 assert abs(d['外食産業'][i]-d['外食産業計'][i]-d['弁当給食を除く'][i])<=1
assert d['外食産業計'][2]==241512 and d['食堂・レストラン'][2]==94810
digest=hashlib.sha256(x.pdf.read_bytes()).hexdigest()
with x.out.open('w',encoding='utf-8',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['year','jf_class','indent_in_source','market_100m_yen_incl_tax','source','pdf_sha256'])
 w.writerows((y,n,level,v,SOURCE,digest) for n,level,*vs in rs for y,v in zip(range(2021,2024),vs))
print(len(rs)*3)
