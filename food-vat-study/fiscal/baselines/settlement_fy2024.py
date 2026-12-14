"""Rebuild Japan FY2024 figures. e-Stat CP932 CSV, table 04+06+36 prefectures, 04 municipalities. Never add prefectural and municipal figures as independent taxes."""
import urllib.request, pathlib, csv, hashlib, sys
from collections import Counter
root=pathlib.Path(__file__).resolve().parent
raw=root/'raw'
raw.mkdir(exist_ok=True)
def write(n,header,rows):
 with (root/n).open('w',encoding='utf-8',newline='') as f:
  wr=csv.writer(f,lineterminator='\n')
  wr.writerow(header)
  wr.writerows(rows)
def src(id):
 return 'https://www.e-stat.go.jp/stat-search/file-download?statInfId='+id+'&fileKind=1'
def selected(id):
 return raw/(id+('.row01.csv' if id=='000040375638' else '.csv'))
def read(id):
 p=selected(id)
 if not p.exists():
  with urllib.request.urlopen(src(id),timeout=600) as response:
   if id=='000040375638':
    # The first complete block (row 01) has 3,062 entities + national total and a header.
    # Other blocks repeat columns with different metrics; do not include them.
    d=b''.join(response.readline() for _ in range(3064))
   else:
    d=response.read()
  assert d.startswith('決算年度'.encode('cp932'))
  p.write_bytes(d)
 with p.open('r',encoding='cp932',newline='') as f:
  for r in csv.reader(f):
   if r[0]=='決算年度': continue
   assert r[0]=='2024'
   yield r
def prefect(id,n,field,c):
 a=[r for r in read(id) if int(r[8])==n]
 assert len(a)==48 and all(field in r[9] for r in a)
 v={r[2]:int(r[c]) for r in a if r[2].isdigit()}
 assert len(v)==47 and sum(v.values())==int(next(r[c] for r in a if not r[2].isdigit()))
 return v
P='000040374261'
T='000040374263'
S='000040374313'
M='000040375638'
names={r[2]:r[3] for r in read(P) if r[2].isdigit()}
tax=prefect(T,14,'地方消費税',19)
cashin=prefect(S,3,'地方消費税清算金',15)
cashout=prefect(S,15,'地方消費税清算金',15)
lta=prefect(P,1,'決算額',24)
general=prefect(P,1,'決算額',25)
special=prefect(P,1,'決算額',20)
cols=['決算年度','県名','団体コード','地方消費税_清算前収入済_千円','清算金収入_千円','清算金支出_千円','清算差引_千円','収入済額プラス清算差引_千円','地方交付税_千円','うち普通交付税_千円','地方特例交付金等_千円']
rows=[]
for k in sorted(names):
 net=cashin[k]-cashout[k]
 rows.append([2024,names[k],k,tax[k],cashin[k],cashout[k],net,tax[k]+net,lta[k],general[k],special[k]])
print('全県計', [sum(r[i] for r in rows) for i in range(3,len(cols))])
print('神奈川',rows[13])
write('prefecture_fy2024.csv',cols,rows)
ids=[(P,'都道府県04 決算額 011,015,016'),(T,'都道府県06 行14 収入済額合計010'),(S,'都道府県36 行03,15 合計006')]
if '--municipal' in sys.argv:
 mu=[r for r in read(M) if int(r[8])==1]
 print(Counter(r[5] for r in mu))
 towns=[r for r in mu if r[2].isdigit() and r[5] not in ('6','7') and r[4]]
 assert len(towns)==len(set(r[2] for r in towns))==1741
 data=[[2024,r[3],r[4],r[2].zfill(6),r[5],int(r[22]),int(r[32]),int(r[33]),int(r[28])] for r in towns]
 assert sum(d[5] for d in data)==int(next(r[22] for r in mu if '合計(全国)' in r[2]))
 print('市区町村計', len(data),sum(d[5] for d in data))
 write('municipalities_fy2024.csv',['決算年度','県名','市区町村','団体コード','団体区分','地方消費税交付金_千円','地方交付税_千円','うち普通交付税_千円','地方特例交付金等_千円'],data)
 assert len(mu)==3063 and len([d for d in data if d[4]=='1'])==20
 write('prefecture_municipal_receipts_fy2024.csv',['決算年度','都道府県','都道府県コード','市区町村数','地方消費税交付金_市区町村計_千円','市区町村計_うち政令市計_千円'],[[2024,names[k],k[:2],sum(d[3][:2]==k[:2] for d in data),sum(d[5] for d in data if d[3][:2]==k[:2]),sum(d[5] for d in data if d[3][:2]==k[:2] and d[4]=='1')] for k in sorted(names)])
 ids.append((M,'市町村04 行01決算額 013,023,024,019（先頭3064行のSHA256）'))
write('sources_fy2024.csv',['総務省地方財政状況調査','取得先','SHA256'],[[desc,src(i),hashlib.sha256(selected(i).read_bytes()).hexdigest()] for i,desc in ids])
