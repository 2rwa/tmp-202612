#!/usr/bin/env python3
import csv, hashlib, re, sys
from pathlib import Path
from urllib.request import urlretrieve
from collections import Counter
from openpyxl import load_workbook

root = Path(sys.argv[1]) if len(sys.argv)>1 else Path(".")
raw=root/"raw"; out=root/"out"
raw.mkdir(parents=True,exist_ok=True); out.mkdir(parents=True,exist_ok=True)
base="https://www.customs.go.jp/toukei/suii/html/data/"
urls={"cpi.csv":"https://www.stat.go.jp/data/cpi/2025/csv/zmi2025aa.csv",
      "hokkaido.xlsx":"https://www.hkd.mlit.go.jp/ky/ki/chousa/ud49g70000004d46-att/slo5pa000000k5hj.xlsx",
      "hokkaido-mode.xlsx":"https://www.hkd.mlit.go.jp/ky/ki/chousa/ud49g70000004d46-att/slo5pa000000k5hg.xlsx"}
tables={"000040409811":"all_households_item", "000040409804":"all_households_purpose",
        "000040409548":"two_or_more_item", "000040409845":"one_person_item"}
for k in tables: urls[k+".xlsx"]="https://www.e-stat.go.jp/stat-search/file-download?statInfId="+k+"&fileKind=0"
countries={"001":"US","004":"CN","005":"KR"}
for k in countries:
 for d,p in [("trade","d62ma"),("export","d52ma")]: urls[d+"-"+k+".csv"]=base+p+k+".csv"
for name,url in urls.items():
 if not (raw/name).exists(): urlretrieve(url,raw/name)

counts={}
def save(name,head,rows):
 with (out/name).open("w",encoding="utf-8",newline="") as f:
  w=csv.writer(f,lineterminator="\n");w.writerow(head)
  n=0
  for row in rows:
   assert len(row)==len(head),(name,row,head)
   w.writerow(row);n+=1
  assert n>0,name
 counts[name]=n

def rows_csv(name):
 with (raw/name).open(encoding="cp932",newline="") as f: return list(csv.reader(f))
def value(x):
 if x is None: return ""
 if isinstance(x,float): return format(x,".15g")
 return str(x).strip()

c=rows_csv("cpi.csv")
cmonths=[r for r in c[6:] if re.fullmatch(r"20\d{4}",r[0])]
assert len(cmonths)>=22 and len(c[0])>=790 and c[2][1]=="0001"
assert next(r for r in cmonths if r[0]=="202610")[1]=="103.052"
ch=["item_code","item_ja","item_en","serial","weight_unrounded","weight_per_10000"]
save("cpi-national-items-2025base.csv",ch+[r[0] for r in cmonths],
     ([c[h][j] for h in [2,0,1,3,4,5]]+[row[j] for row in cmonths] for j in range(1,len(c[0]))))

for tid,label in tables.items():
 rows=[]
 w=load_workbook(raw/(tid+".xlsx"),read_only=True,data_only=True)
 for ws in w:
  if tid=="000040409548" and "支出金額" not in ws.title: continue
  cs=list(ws.values)
  for i,r in enumerate(cs,1):
   if len(r)<19 or not (isinstance(r[8],int) and r[8]//1000000==2025 and r[11]): continue
   if tid=="000040409811":
    groups=[("all",13,[15,16,17,18,19],14),("worker",20,[22,23,24,25,26],21)]
   else: groups=[("worker" if "勤労" in ws.title else "all",13,[14,15,16,17,18],None)]
   for g,avg,q,freq in groups:
    rows.append([tid,ws.title,i,g,value(r[0]),value(r[1]),value(r[7]),value(r[9]),value(r[10]),value(r[11]),value(r[12]),
                 value(r[avg]),*[value(r[j]) for j in q],value(r[freq]) if freq is not None else ""])
 if tid=="000040409811":
  a=next(r for r in rows if r[2]==22 and r[3]=="all")
  assert a[11:17]==["928725","550628","796884","911320","1042079","1342714"],a
 save("household-"+label+"-2025.csv",
      ["estat_id","sheet","source_row","population","source_table_code","source_period_code","source_row_code","source_level","item_code","item_ja","unit","average","income_q1","income_q2","income_q3","income_q4","income_q5","purchase_frequency_aux"],rows)

for d in ["trade","export"]:
 for code,cc in countries.items():
  name=d+"-"+code+".csv";r=rows_csv(name)
  assert "Years/Months" in r[6][0],(name,r[6][0])
  data=[]
  for line,row in enumerate(r[7:],8):
   m=re.fullmatch(r"(20\d\d|19\d\d)/(\d\d)",row[0].strip())
   if not m or int(m[1])<2015 or row[1].strip() in ("","-","…","..."): continue
   # Customs broad headline groups are overlapping, not tax categories.
   for j in range(1,len(r[2])):
    if r[5][j] not in ("金額","数量"): continue
    idx=j-1 if j>1 and r[5][j-1]=="数量" and r[5][j]=="金額" else j
    if idx!=1 and r[4][idx] not in ("'0'+'1'","'0'","'1'","'007'","'003'","'009'","'01103'","'01101'","'4'"): continue
    v=row[j].strip()
    if v in ("","-","…","..."): continue
    data.append([row[0].strip(),cc,"import" if d=="trade" else "export",line,j+1,r[2][idx],r[3][idx],r[4][idx],r[5][j],r[6][j],v])
  assert data and data[0][0]=="2015/01" and data[-1][0]>="2026/09",name
  save(d+"-"+cc.lower()+"-monthly.csv",["month","partner_iso2","direction","source_row","source_column","release_category_ja","commodity_ja","commodity_code_raw","measure_ja","unit_raw","value_raw"],data)

w=load_workbook(raw/"hokkaido.xlsx",read_only=True,data_only=True)
observ=[]
for ws in w:
 item=None
 for i,row in enumerate(ws.iter_rows(max_col=16,values_only=True),1):
  cat,sub,direction,*months=row
  if value(direction) not in ("道内","道外","計","合計"): 
   continue
  if cat is not None or sub is not None: item=" / ".join(value(z) for z in (cat,sub) if value(z))
  if not item or any(y in item for y in ("花","切枝","切葉")) or not any(isinstance(x,(int,float)) for x in months[:12]):continue
  observ.append([2024,ws.title,i,item,value(direction),*[value(x) for x in months[:12]],value(months[12])])
assert sum("道外"==r[4] for r in observ)>100
save("hokkaido-food-shipments-2024-monthly.csv",["year","sheet","source_row","item_ja","destination_raw"]+
     ["month_"+str(i).zfill(2) for i in range(1,13)]+["reported_total"],observ)

# Mode breakdown, retaining the sheet and row to trace overlapping subtotals.
w=load_workbook(raw/"hokkaido-mode.xlsx",read_only=True,data_only=True)
mode=[]
# Six mislabelled ratio rows in this release, established by comparing the
# slots to both the other worksheets and the independent monthly workbook.
mode_sha=hashlib.sha256((raw/"hokkaido-mode.xlsx").read_bytes()).hexdigest()
bad={(sheet,i) for sheet in ("空知2","石狩2") for i in (354,356,358)} if mode_sha=="a6b0f2c5dd71959c8c238e85d2e3b94fc58a56889368afaeafc20a13281afc51" else set()
excluded=[]
for ws in w:
 item=None
 for i,r in enumerate(ws.iter_rows(max_col=8,values_only=True),1):
  cat,sub,direction,*v=r
  if value(direction) not in ("道内","道外","計","合計"): continue
  if cat is not None or sub is not None: item=" / ".join(value(z) for z in (cat,sub) if value(z))
  if not item or any(y in item for y in ("花","切枝","切葉")) or not any(isinstance(x,(int,float)) for x in v):continue
  record=[2024,ws.title,i,item,value(direction),*[value(x) for x in v]]
  if (ws.title,i) in bad:
   excluded.append(record)
   continue
  mode.append(record)
assert len(excluded)==len(bad)
assert len({(r[1],r[3],r[4]) for r in mode})==len(mode), "mode duplicate keys: audit workbook rather than choose the first row"
assert next(z for z in mode if z[1].startswith("全道") and z[2]==8)[5:]==["80232.2","155621.3","8944.9","0","244798.4"]
save("hokkaido-food-shipments-2024-mode.csv",["year","sheet","source_row","item_ja","destination_raw","rail","truck_and_ferry","coastal_shipping","air","reported_total"],mode)
save("hokkaido-mode-quarantined-2024.csv",["year","sheet","source_row","item_ja","source_label","rail_value_raw","truck_and_ferry_value_raw","coastal_shipping_value_raw","air_value_raw","reported_total_raw","reason"],([*r,"percentage row labelled as destination in the source"] for r in excluded))
save("sources.csv",["file","source_url","source_bytes","sha256"],([n,u,(raw/n).stat().st_size,hashlib.sha256((raw/n).read_bytes()).hexdigest()] for n,u in urls.items()))
save("inventory.csv",["file","data_rows","bytes","sha256"],([n,k,(out/n).stat().st_size,hashlib.sha256((out/n).read_bytes()).hexdigest()] for n,k in list(counts.items())))
print(counts)
