#!/usr/bin/env python3
"""Join legitimately saved UN Comtrade monthly exports to Japanese HS9 import files.
Writes local outputs only; check source terms before any publication.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode

PREVIEW = "https://comtradeapi.un.org/public/v1/preview/C/M/HS"
REPORTERS = {"USA": (842,"304"), "BRA": (76,"410"), "CAN": (124,"302"),
             "KOR": (410,"103"), "CHN": (156,"105"), "AUS": (36,"601"), "THA": (764,"111")}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
HS_DEFAULT = "0207,0901,1001,1006"
COLS = "period origin_iso3 destination_iso3 hs4 japanese_import_value japanese_currency_unit japanese_valuation japanese_quantity2_native_total japanese_unit2 japanese_quantity_kg japanese_stat_ids japanese_vintages un_export_primary_value un_export_fob_value un_currency_unit un_valuation un_q1 un_q1_unit un_q1_estimated un_net_weight_kg un_net_weight_estimated un_is_reported un_is_aggregate un_hs_version japan_kg_div_un_kg_if_not_estimated status".split()

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def parse_month(p):
    require(re.fullmatch(r"20\d\d(?:0[1-9]|1[0-2])",p),"period must be YYYYMM")
    return int(p[:4]),int(p[4:])

def url(period,origin,hs):
    parse_month(period)
    filters = dict(period=period,reporterCode=",".join(str(REPORTERS[x][0]) for x in origin),
                   cmdCode=",".join(hs),flowCode="X",partnerCode=392,partner2Code=0,
                   customsCode="C00",motCode=0,maxRecords=500,includeDesc="true")
    return PREVIEW + "?" + urlencode(filters)

def load_json(p,period,origins,hs):
    raw=p.read_bytes()
    data=json.loads(raw,parse_float=Decimal)
    items=data.get("data")
    require(isinstance(items,list) and data.get("count")==len(items) and len(items)<500,
            "not a complete UN Comtrade preview")
    found={}
    for r in items:
        require((r["typeCode"],r["freqCode"],r["period"],r["flowCode"],r["partnerCode"],
                 r["partner2Code"],r["customsCode"],r["motCode"],r["aggrLevel"])==
                ("C","M",period,"X",392,0,"C00",0,4),f"bad export dimensions in {p.name}")
        org,code = r["reporterISO"],r["cmdCode"]
        require(org in origins and code in hs and r["reporterCode"]==REPORTERS[org][0],
                f"unrequested reporter or heading in {p.name}")
        require((org,code) not in found,f"duplicate UN row {org} {code} {period}")
        require(r.get("classificationSearchCode")=="HS",f"unexpected classification in {p.name}")
        found[org,code] = r
    return found,hashlib.sha256(raw).hexdigest()

def load_japan(directory,periods,origins,headings):
    with (directory/"manifest.csv").open(encoding="utf-8-sig",newline="") as f:
        manifest=list(csv.DictReader(f))
    year_months=defaultdict(list)
    for p in periods:
        yr,month=parse_month(p)
        year_months[str(yr)].append((p,month))
    coun={REPORTERS[x][1]:x for x in origins}
    data={}
    sources={}
    for item in manifest:
        y=item["year"]
        if item["flow"]!="import" or y not in year_months:
            continue
        first,last={1:(1,5),2:(6,14),3:(15,15),4:(16,24)}[int(item["section"])]
        relevant={h for h in headings if first<=int(h[:2])<=last}
        applicable=[(p,m) for p,m in year_months[y] if str(item.get("through_month","")).isdigit()
                    and m<=int(item["through_month"])]
        if item["status"]!="ok" or not applicable or not relevant:
            continue
        ident=item["estat_id"]
        path=directory/"original"/f'{y}-import-s{item["section"]}-{ident}.csv.gz'
        raw=gzip.decompress(path.read_bytes())
        require(hashlib.sha256(raw).hexdigest()==item["sha256"],f"Japanese original SHA mismatch {path.name}")
        for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
            code=r["HS"].strip("'")
            h=code[:4]
            if h not in relevant or not code.isdigit() or r["Country"] not in coun:
                continue
            org=coun[r["Country"]]
            require((r["Year"],r["Exp or Imp"])==(y,"2"),f"unexpected trade flow/year in {path.name}")
            for p,m in applicable:
                mo=MONTHS[m-1]
                val = int(r["Value-"+mo])
                qty = int(r["Quantity2-"+mo])
                unit=r["Unit2"].strip()
                if not (val or qty):
                    continue
                key=(p,org,h)
                if key not in data:
                    data[key]=[0,defaultdict(int)]
                data[key][0]+=val
                data[key][1][unit]+=qty
        for p,_ in applicable:
            for h in relevant:
                key=(p,h)
                require(key not in sources,"duplicate Japanese year/section release")
                sources[key]=(ident,item["vintage"],item["source_url"])
    return data,sources

def run(args,origins,headings,periods):
    jdata,jfiles=load_japan(args.japan,periods,origins,headings)
    args.out.mkdir(parents=True,exist_ok=True)
    hits=defaultdict(int)
    manifest=[]
    with (args.out/"mirror.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(COLS)
        for p in periods:
            u=args.un/f"{p}.json"
            un={}
            site=url(p,origins,headings)
            if u.is_file():
                un,sha=load_json(u,p,origins,headings)
                manifest.append([p,site,u.name,sha,len(un),"read"])
            else:
                manifest.append([p,site,"","","","no saved preview"])
            for org in origins:
                for h in headings:
                    j=jdata.get((p,org,h))
                    s=jfiles.get((p,h))
                    row=un.get((org,h))
                    if j is None:
                        val=qraw=unit=kg=""
                    else:
                        val,q=j
                        qraw,unit=(next(iter(q.values())),next(iter(q))) if len(q)==1 else ("","")
                        kg=sum(qty*{"KG":1,"MT":1000}[native_unit] for native_unit,qty in q.items()) if set(q)<= {"KG","MT"} else ""
                    unvals=[row[k] for k in ("primaryValue","fobvalue","qty","qtyUnitAbbr","isQtyEstimated",
                                             "netWgt","isNetWgtEstimated","isReported","isAggregate","classificationCode")] if row else [""]*10
                    unkg = unvals[5]
                    ratio=(Decimal(kg)/unkg).quantize(Decimal("0.000001")) if (kg!="" and unkg and unvals[6] is False) else ""
                    status=("matched" if j is not None and row else "no observations on either side" if j is None and not row
                            else "no JP observation" if j is None else "no UN observation")
                    if s is None:
                        status="JP publication unavailable"
                    elif not u.is_file():
                        status="UN preview not saved"
                    hits[status]+=1
                    w.writerow([p,org,"JPN",h,val,"1000JPY","CIF",qraw,unit,kg,
                                *(s[:2] if s else ["",""]),*unvals[:2],"USD","FOB",*unvals[2:],ratio,status])
    with (args.out/"mirror-source-log.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["period","preview_url","local_name","sha256","rows","status"])
        w.writerows(manifest)
    print(dict(sorted(hits.items())))

def split_arg(s):
    return list(dict.fromkeys(s.split(",")))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin",default="USA,BRA,CAN")
    parser.add_argument("--hs4",default=HS_DEFAULT)
    parser.add_argument("--period",default="202501,202502,202503,202504,202505,202506")
    parser.add_argument("--un",type=Path,default=Path("local"))
    parser.add_argument("--japan",type=Path,default=Path("../worker-trade/final"))
    parser.add_argument("--out",type=Path,default=Path("local/output"))
    parser.add_argument("--urls",action="store_true",help="Print official manual preview queries. No network requests.")
    args=parser.parse_args()
    o,h,p=map(split_arg,(args.origin,args.hs4,args.period))
    require(all(x in REPORTERS for x in o),"unsupported ISO3 code")
    require(all(re.fullmatch(r"[0-9]{4}",x) and 1<=int(x[:2])<=24 for x in h),"HS4 in chapter 01–24 required")
    if args.urls:
        for period in p:
            print(period,url(period,o,h))
    else:
        run(args,o,h,p)
