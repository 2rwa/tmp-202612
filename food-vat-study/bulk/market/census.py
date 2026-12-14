#!/usr/bin/env python3
"""National Economic Census, establishments by restaurant genre; missing remains blank."""
import argparse,csv,hashlib,io,re,zipfile
from pathlib import Path
from urllib.request import urlopen
import openpyxl
URL='https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040067944&fileKind=0'
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--archive',type=Path,default=Path('000040067944.xlsx'));p.add_argument('--out',type=Path,default=Path('census-foodservice.csv'))
a=p.parse_args()
if not a.archive.exists():
 with urlopen(URL,timeout=45) as r: b=r.read(8*1024**2+1)
 if len(b)>8*1024**2 or not zipfile.is_zipfile(io.BytesIO(b)):raise ValueError('not complete workbook')
 a.archive.write_bytes(b)
b=a.archive.read_bytes()
w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
s=w['b3_003_1']
out=[]
dims={'0_総数','1_単独事業所','2_本所・本社・本店','3_支所・支社・支店'}
for i,r in enumerate(s.values,1):
 if i==7: assert r[5:8]==('事業所','人','百万円')
 if i<9 or r[0]!='00_全国' or not isinstance(r[3],str):continue
 code,_,label=r[3].partition('_')
 if not re.fullmatch('M2|7[67][A-Z0-9]?',code):continue
 assert r[4] in dims
 vals=[v if isinstance(v,int) else None for v in r[5:8]]
 out.append((code,label,r[1],r[4],*vals,i,URL,hashlib.sha256(b).hexdigest(),'2021-06','2020'))
d={(r[0],r[3]):r for r in out}
assert len(d)==len(out)
assert d['765','0_総数'][4:7]==(89748,449220,1656520)
assert d['76E','0_総数'][4]==5288
for code in {r[0] for r in out}:
 for j in (4,5):
  subtotal=[d[code,t][j] for t in dims if t!='0_総数']
  if None not in subtotal and d[code,'0_総数'][j] is not None: assert d[code,'0_総数'][j]==sum(subtotal)
with a.out.open('w',encoding='utf-8',newline='') as f:
 wr=csv.writer(f,lineterminator='\n')
 wr.writerow(['industry_code','genre','hierarchy','establishment_scope','establishments','employees','sales_million_yen','xlsx_row','source_url','sha256','survey_month','sales_reference_year']);wr.writerows(out)
print(len(out))
for r in out:
 if r[3]=='0_総数':print(r[0],r[1],r[4],r[6])
