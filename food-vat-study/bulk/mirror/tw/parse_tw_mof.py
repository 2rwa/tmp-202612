#!/usr/bin/env python3
"""Extract MOF Taipei-to-Japan monthly trade values; optionally pair JP import official data."""
import argparse, calendar, collections, csv, gzip, hashlib, re, xml.etree.ElementTree as ET, zipfile
from decimal import Decimal
from pathlib import Path
BASE="https://service.mof.gov.tw/public/Data/statistic/trade/monthly"
QUERY=("https://web02.mof.gov.tw/njswww/webMain.aspx?sys=220&ym=11301&ymt=11510&"
       "kind=21&type=1&funid=i9203&cycle=41&outmode=2&compmode=00&outkind=1&fld5=1&cod00=1&cod01=1")
OPEN_URL=("https://web02.mof.gov.tw/njswww/webMain.aspx?codspc0=0%2C20%2C&compmode=00&cycle=41&fld3=1&funid=op8201&kind=21&outkind=12&outmode=12&sys=220&type=4&utf=1&ym=9000")
MAP_PRINCIPAL=(BASE+"/%E5%87%BA%E5%8F%A3%E4%B8%BB%E8%A6%81%E8%B2%A8%E5%93%8120230707.ods")
MAP_DETAIL=(BASE+"/%E5%87%BA%E5%8F%A3%E8%B2%A8%E5%93%81%E7%B4%B0%E5%88%86%E9%A1%9E20230707.ods")
CATEGORIES={
    "活動物；動物產品":("animals_animal_products","HS01-05"),
    "水產品":("aquatic_products","HS03"),
    "植物產品":("vegetable_products","HS06-14"),
    "動植物油脂":("animal_and_vegetable_fats_oils","HS15"),
    "調製食品；飲料及菸酒":("prepared_food_beverages_tobacco","HS16-24"),
}
def sheet(path, index=1):
    with zipfile.ZipFile(path) as z:
        strings=["".join(t.text or "" for t in r.findall(".//{*}t"))
                 for r in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        rows=ET.fromstring(z.read(f"xl/worksheets/sheet{index}.xml")).find(".//{*}sheetData")
    cells={}
    for row in rows:
        for c in row:
            val=c.findtext("{*}v")
            if val is not None:
                cells[c.attrib["r"]]=strings[int(val)] if c.get("t")=="s" else val
    return cells
def selected(path):
    with path.open(encoding="cp950",newline="") as f:
        r=csv.reader(f); assert "日本" in next(r)[1]; assert "冷凍魚" in next(r)[2]
        data={}
        for row in r:
            if row and (m:=re.fullmatch(r"(\d+)年\s*(\d+)月",row[0])):
                period=f"{int(m[1])+1911:04}-{int(m[2]):02}"
                if period in data: raise ValueError(f"duplicate {period}")
                data[period]=(int(row[1]),int(row[2]))
    return data
def principal(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        r=csv.reader(f)
        header=next(r)
        keys=["總計",*(x for x in CATEGORIES if x!="水產品")]
        assert [get_label(re.sub(r"\(千美元\)$","",x)) for x in header[1:6]]==keys
        data={}
        for row in r:
            if row and (m:=re.fullmatch(r"(\d+)年\s*(\d+)月",row[0])):
                period=f"{int(m[1])+1911:04}-{int(m[2]):02}"
                if period in data: raise ValueError(f"duplicate {period}")
                data[period]=dict(zip(keys,[int(x) for x in row[1:6]],strict=True))
    return data
def verify_map(path, labels):
    with zipfile.ZipFile(path) as z:
        x=ET.fromstring(z.read("content.xml"))
    ref={}
    for row in x.findall('.//{*}spreadsheet/{*}table/{*}table-row'):
        v=[' '.join(''.join(p.itertext()) for p in t.findall('.//{*}p')) for t in row][:2]
        if len(v)==2: ref[get_label(v[0])]=v[1]
    assert all(ref[n]==h for n,h in labels.items()), (path,ref)
def months(start,end):
    for y in range(int(start[:4]),int(end[:4])+1):
        for m in range(1,13):
            ym=f"{y:04}-{m:02}"
            if start<=ym<=end: yield ym
def write(path, names, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f); w.writerow(names); w.writerows(rows)
def get_label(c):
    return re.sub(r'^\s*(?:\d+\.|\(\d+\))\s*','',c).strip()
def extract(base,start,end):
    out=[]; path=base/"mof-original"
    raw=base/"selected.csv"
    own=selected(raw) if raw.is_file() else {}
    run_manifest=[]
    if own:
        coverage=len(set(months(start,end)) & set(own))
        run_manifest.append(("selected-series",QUERY,raw.name,raw.stat().st_size,hashlib.sha256(raw.read_bytes()).hexdigest(),coverage))
    openraw=base/"open28538.csv"
    principal_monthly=principal(openraw) if openraw.is_file() else {}
    if principal_monthly:
        run_manifest.append(("open_28538",OPEN_URL,openraw.name,openraw.stat().st_size,hashlib.sha256(openraw.read_bytes()).hexdigest(),len(principal_monthly)))
    for file,url,labels in (
      ("mapping-principal.ods",MAP_PRINCIPAL,{n:h.removeprefix("HS").replace("-","~") for n,(_,h) in CATEGORIES.items()}),
      ("mapping-detail.ods",MAP_DETAIL,{"活、生鮮或冷藏、冷凍魚":"0301~0304"})):
        fp=base/file
        verify_map(fp,labels)
        run_manifest.append(("classification",url,file,fp.stat().st_size,hashlib.sha256(fp.read_bytes()).hexdigest(),""))
    for ym in months(start,end):
        y,m=map(int,ym.split("-")); roc=f"{y-1911}{m:02}"
        def add(c, scope, label, val, ytd, url, audit, status):
            out.append((ym,"TW","JP","export","FOB",c,scope,label,val,ytd,"",status,url,audit))
        table8=path/f"{ym}-9080.xlsx"
        if table8.is_file():
            x=sheet(table8)
            assert x["D7"]==f"{m}月" and str(y) in x["K4"] and "Thousand" in x["N4"]
            assert "冷凍魚" in x["D5"]; jp=[int(k[1:]) for k,v in x.items() if k.startswith("N") and v.strip()=="Japan"]
            assert len(jp)==1
            j=jp[0]; total=int(x[f"B{j}"]); fish=int(x[f"D{j}"])
            def status(idx,value):
                # Snapshots and refreshed database are separate revisions.
                if ym not in own: return "workbook_snapshot"
                return "workbook_snapshot_database_" + ("agrees" if own[ym][idx]==value else "different_vintage")
            url=f"{BASE}/{roc}/9080_{roc}.xlsx"
            add("all_goods","","總計",total,int(x[f"C{j}"]),url,f"sheet 1 B{j}/C{j}",status(0,total))
            add("live_fresh_chilled_frozen_fish","HS0301-0304","活、生鮮或冷藏、冷凍魚",fish,int(x[f"E{j}"]),url,f"sheet 1 D{j}/E{j}",status(1,fish))
        elif ym in own:
            total,fish=own[ym]
            add("all_goods","","總計",total,"",QUERY,"月次・總計","refreshed_database")
            add("live_fresh_chilled_frozen_fish","HS0301-0304","活、生鮮或冷藏、冷凍魚",fish,"",QUERY,"月次・魚類","refreshed_database")
        if ym in principal_monthly:
            latest=principal_monthly[ym]
            prior=[principal_monthly.get(f"{y:04}-{i:02}") for i in range(1,m+1)]
            for label in latest:
                if label=="總計":
                    if ym in own or table8.is_file(): continue
                    category,scope="all_goods",""
                else: category,scope=CATEGORIES[label]
                ytd=sum(r[label] for r in prior) if all(r is not None for r in prior) else ""
                add(category,scope,label,latest[label],ytd,OPEN_URL,"period row; YTD derived","refreshed_database")
        table33=path/f"{ym}-9033.xlsx"
        if table33.is_file():
            x=sheet(table33)
            assert x["C6"]==f"{m}月" and str(y) in x["B4"] and "Million" in x["H4"]
            found=set()
            for k,v in x.items():
                if not re.fullmatch(r"A\d+",k) or (label:=get_label(v)) not in CATEGORIES:
                    continue
                idx=k[1:]; category,scope=CATEGORIES[label]
                found.add(category)
                if label in principal_monthly.get(ym,{}): continue
                add(category,scope,label,int(Decimal(x["C"+idx])*1000),int(Decimal(x["F"+idx])*1000),
                    f"{BASE}/{roc}/9033_{roc}.xlsx",f"sheet 1 C{idx}/F{idx}","workbook_snapshot_rounded_100k_USD")
                found.add(category)
            assert len(found)==len(CATEGORIES), (ym,found)
    cols="period reporter partner flow value_basis commodity_group matched_hs_scope label_zh value_1000_USD year_to_date_1000_USD net_weight_kg series_status source_url source_locator".split()
    assert len({(r[0],r[5]) for r in out})==len(out)
    write(base/"tw-mof-monthly.csv",cols,out)
    write(base/"tw-mof-query-manifest.csv","table url file bytes sha256 months".split(),run_manifest)
    return out
def pair(base,taiwan,jp):
    conv={1:"animals_animal_products",2:"vegetable_products",3:"animal_and_vegetable_fats_oils",4:"prepared_food_beverages_tobacco"}
    jp_data=collections.defaultdict(lambda:[0,0,0,0,0])
    with (jp.parent/"manifest.csv").open(encoding="utf-8-sig",newline="") as f:
        through={(int(r["year"]),int(r["section"])):int(r["through_month"])
                 for r in csv.DictReader(f) if r["flow"]=="import"}
    for path in sorted(jp.glob("*-import-s[1234]-*.csv.gz")):
        name=path.name
        year=int(name[:4]); sec=int(name.split("-")[2][-1])
        with gzip.open(path,"rt",encoding="utf-8-sig",newline="") as f:
            for row in csv.DictReader(f):
                if row["Country"].strip()!="106": continue
                for month in range(1,through[(year,sec)]+1):
                    mi=calendar.month_abbr[month]
                    if not row.get("Value-"+mi) or row["Value-"+mi].strip() in ("***","-"): continue
                    v=int(row["Value-"+mi]); hs=row["HS"].strip(" '")
                    cats=[conv[sec]]
                    if hs[:2]=="03": cats.append("aquatic_products")
                    if hs[:4] in ("0301","0302","0303","0304"): cats.append("live_fresh_chilled_frozen_fish")
                    # Quantities from lines actually reported in kg. Other units excluded.
                    q=[row[f"Quantity{i}-{mi}"].strip() for i in (1,2) if row[f"Unit{i}"].strip()=="KG"]
                    for cat in cats:
                        a=jp_data[f"{year:04}-{month:02}",cat]
                        a[0]+=v; a[3]+=1
                        if len(q)==1 and q[0].isdigit():
                            a[1]+=int(q[0]); a[2]+=v
                        elif v:
                            a[4]+=v
    pairs=[]
    for row in taiwan:
        key=(row[0],row[5]); jp_row=jp_data.get(key)
        if jp_row:
            yen,kg,covered,n,bad=jp_row
            assert yen==covered+bad
            scope=row[6]
            role="partition" if key[1] in conv.values() else "subset_do_not_add"
            parent="" if role=="partition" else ("HS03" if scope=="HS0301-0304" else "HS01-05")
            pairs.append((*key,scope,row[8],yen,kg,covered,bad,n,row[12],role,parent))
    write(base/"tw-jp-scope-matched.csv",
          "period commodity_group matched_hs_scope TW_exports_FOB_1000_USD JP_imports_CIF_1000_JPY JP_sum_kg_reported_lines JP_value_with_kg_1000_JPY JP_value_without_kg_1000_JPY JP_product_rows TW_source_url aggregation_role parent_hs_scope".split(),pairs)
    return len(pairs)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,default=Path("."))
    ap.add_argument("--start",default="2024-01")
    ap.add_argument("--end",default="2026-10")
    ap.add_argument("--jp-original",type=Path)
    a=ap.parse_args()
    tw=extract(a.output,a.start,a.end)
    print("TW observations:",len(tw), "; coverage:",collections.Counter(r[5] for r in tw))
    if a.jp_original: print("TW-JP scope matches:",pair(a.output,tw,a.jp_original))
if __name__=="__main__": main()
