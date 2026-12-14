#!/usr/bin/env python3
"""Stats NZ monthly export HS10 and Japan Customs mirror HS6 (Python stdlib)."""
import argparse,csv,concurrent.futures,gzip,hashlib,html,io,json,re,zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from urllib.request import build_opener,HTTPRedirectHandler
INDEX='https://www.stats.govt.nz/large-datasets/csv-files-for-download/overseas-merchandise-trade-datasets/'
HOSTS={'www.stats.govt.nz','www3.stats.govt.nz'}

def check(url):
 p=urlsplit(url)
 if p.scheme!='https' or p.netloc not in HOSTS: raise ValueError(url)

class Safe(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,url):
  check(url);return super().redirect_request(req,fp,code,msg,headers,url)

def fetch(url,p,offline):
 check(url)
 if not p.exists():
  if offline: raise FileNotFoundError(p.name)
  with build_opener(Safe()).open(url,timeout=24) as r: b=r.read(20*1024**2+1)
  if len(b)>20*1024**2 or not b: raise ValueError('outside file size range')
  if p.suffix=='.zip' and not b.startswith(b'PK'): raise ValueError('not ZIP')
  if p.suffix=='.csv' and not b.lstrip(b'\xef\xbb\xbf').startswith(b'Month,'): raise ValueError('not Stats NZ CSV')
  tmp=p.with_suffix('.tmp');tmp.write_bytes(b);tmp.replace(p)
 return p.read_bytes()

def walk(x):
 if isinstance(x,str):yield x
 if isinstance(x,dict):
  for v in x.values():yield from walk(v)
 if isinstance(x,list):
  for v in x:yield from walk(v)

def sources(payload,years):
 text=payload.decode('utf-8')
 j=json.loads(html.unescape(re.search(r'id="pageViewData"\s+data-value="([^"]+)',text)[1]))
 month='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
 by_key={}
 for block in walk(j):
  if 'Exports_HS10_by_Country' not in block:continue
  for h in re.findall(r'href="([^"]+)"',block):
   m=re.search(r'/([A-Z][a-z]{2})_(20\d\d)_Exports_HS10_by_Country\.csv$',h)
   y=re.search(r'/(20\d\d)_Exports_HS10_by_Country\.zip$',h)
   if m and int(m[2]) in years:by_key[f'{m[2]}-{month.index(m[1])+1:02d}']=urljoin(INDEX,h)
   if y and int(y[1]) in years:by_key[y[1]]=urljoin(INDEX,h)
 return sorted(by_key.items())

def write(p,head,seq):
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(head);w.writerows(seq)

def parse(b,p,key):
 if p.suffix=='.zip':
  z=zipfile.ZipFile(io.BytesIO(b)); files=[x for x in z.infolist() if x.filename.lower().endswith('.csv')]
  if not files or sum(f.file_size for f in files)>200*1024**2: raise ValueError('archive structure')
  seq=(z.read(f) for f in files)
 else:seq=[b]
 seen=set(); out=[]
 for payload in seq:
  rr=csv.DictReader(io.StringIO(payload.decode('utf-8-sig')))
  for row in rr:
   if row['Country']!='Japan':continue
   hs=row['Harmonised System Code'].strip("'")
   if not re.fullmatch(r'\d{10}',hs) or not 1<=int(hs[:2])<=24:continue
   code=row['Month']; period=code[:4]+'-'+code[4:]
   if not period.startswith(key) or not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])',period): raise ValueError('invalid period')
   if (period,hs) in seen: raise ValueError('duplicate monthly HS10')
   seen.add((period,hs))
   fields=['Exports ($NZD fob)','Exports Qty','Re-exports ($NZD fob)','Re-exports Qty','Total Exports ($NZD fob)','Total Exports Qty']
   n=[int(row[k].replace(',','')) if row[k] else None for k in fields]
   for k in range(2):
    if None not in (n[k],n[k+2],n[k+4]) and n[k]+n[k+2]!=n[k+4]: raise ValueError('provenance totals do not reconcile')
   out.append((period,hs,row['Unit Qty'],*n,row['Status'],key))
 if not out:raise ValueError('no Japanese destination records')
 return out

def quantity(x,unit):
 if x is None:return None
 return {'KGM':1,'TNE':1000,'KG':1,'MT':1000}.get(unit,0)*x if unit in {'KGM','TNE','KG','MT'} else None

def mirror(rows,jp):
 # Each published observation is a separate side; do not add exports + imports.
 nz=defaultdict(lambda:[0,0,0,0,0])
 for m,h,u,v,q,rv,rq,t,tq,status,key in rows:
  z=nz[(m,h[:6])]
  z[0]+=v or 0;z[1]+=rv or 0;z[2]+=1
  kg=quantity(q,u)
  if kg is not None:z[3]+=kg; z[4]+=1
 coverage={r[0] for r in rows}
 jpagg=defaultdict(lambda:[0,0,0,0])
 if jp:
  for p in sorted(jp.glob('*-import-*.csv.gz')):
   with gzip.open(p,'rt',newline='',encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
     h=r['HS'].strip("'")
     if r['Country']!='606' or not h.isdigit():continue
     year=int(r['Year'])
     for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),1):
      key=(f'{year}-{i:02d}',h[:6])
      if key[0] not in coverage or not 1<=int(h[:2])<=24:continue
      v=int(r['Value-'+m]); q1=int(r['Quantity1-'+m]);q2=int(r['Quantity2-'+m])
      if not (v or q1 or q2):continue
      z=jpagg[key]; z[0]+=v;z[1]+=1
      kg=quantity(q1,r['Unit1'])
      if kg is None: kg=quantity(q2,r['Unit2'])
      if kg is not None:z[2]+=kg;z[3]+=1
 for k in sorted(nz.keys() | jpagg.keys()):
  z=nz.get(k); j=jpagg.get(k)
  lhs=[z[0],z[1],z[3] if z[2]==z[4] else None,z[2],z[4]] if z else [None]*5
  rhs=[j[0],j[2] if j[1]==j[3] else None,j[1],j[3]] if j else [None]*4
  yield [*k,*lhs,*rhs,'both' if z and j else 'nz_only' if z else 'jp_only']

def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--years',default='2026');a.add_argument('--out',type=Path,default=Path('out'));a.add_argument('--cache',type=Path,default=Path('raw'));a.add_argument('--japan-original',type=Path);a.add_argument('--offline',action='store_true')
 x=a.parse_args(); x.out.mkdir(parents=True,exist_ok=True);x.cache.mkdir(parents=True,exist_ok=True)
 todo=sources(fetch(INDEX,x.cache/'index.html',x.offline),set(map(int,x.years.split(','))))
 if not todo: raise ValueError('empty source list')
 def load(i):
  k,u=i; p=x.cache/(k+Path(urlsplit(u).path).suffix)
  try:
   b=fetch(u,p,x.offline);v=parse(b,p,k)
   return [k,u,len(b),hashlib.sha256(b).hexdigest(),len(v),'ok',''],v
  except (OSError,ValueError,zipfile.BadZipFile) as e:
   return [k,u,'','','','failed',str(e)], []
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e: out=list(e.map(load,todo))
 data=sorted(r for m,v in out for r in v)
 if len({r[:2] for r in data})!=len(data): raise ValueError('duplicate across sources')
 write(x.out/'coverage.csv',['period','url','bytes','sha256','rows','status','error'],[m for m,_ in out])
 write(x.out/'nz-japan-hs10.csv',['month','hs10','quantity_unit','domestic_fob_nzd','domestic_qty','reexport_fob_nzd','reexport_qty','total_fob_nzd','total_qty','vintage','source_period'],data)
 write(x.out/'nz-japan-mirror-hs6.csv',['month','hs6','nz_domestic_fob_nzd','nz_reexports_fob_nzd','nz_domestic_kg','nz_hs10_rows','nz_weight_rows','jp_cif_1000yen','jp_import_kg','jp_hs9_rows','jp_weight_rows','observation_status'],mirror(data,x.japan_original))
 print('sources',len(todo),'passed',sum(m[5]=='ok' for m,_ in out),'data_rows',len(data),'months',len({r[0] for r in data}))
 return int(any(m[5]!='ok' for m,_ in out))

if __name__=='__main__': raise SystemExit(main())
