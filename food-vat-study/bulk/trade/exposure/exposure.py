#!/usr/bin/env python3
"""Compare like months: country concentration by HS4, no tax eligibility assigned."""
import argparse
import csv
import gzip
import hashlib
import io
from collections import Counter,defaultdict
from pathlib import Path

MONTHS="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

def run(data,out):
    with (data/"manifest.csv").open(encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    with (data/"countries.csv").open(encoding="utf-8-sig") as f:
        country={r["country_code"]:r["country_ja"] for r in csv.DictReader(f)}
    if not rows or any(r["status"]!="ok" for r in rows):
        raise ValueError("Input incomplete")
    through=min(int(r["through_month"]) for r in rows)
    amounts=defaultdict(Counter)
    quantities=defaultdict(Counter)
    skipped=Counter()
    for item in rows:
        year,flow=item["year"],item["flow"]
        p=data/"original"/f'{year}-{flow}-s{item["section"]}-{item["estat_id"]}.csv.gz'
        payload=gzip.decompress(p.read_bytes())
        if hashlib.sha256(payload).hexdigest()!=item["sha256"]:
            raise ValueError(f"input changed: {p.name}")
        for row in csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))):
            code=row["HS"].strip("'")
            if not code.isdigit():
                skipped[(year,flow)]+=1
                continue
            key=(year,flow,code[:4])
            amount=sum(int(row["Value-"+mo]) for mo in MONTHS[:through])
            qty=sum(int(row["Quantity2-"+mo]) for mo in MONTHS[:through])
            if amount or qty:
                amounts[key][row["Country"]]+=amount
                quantities[key][row["Unit2"].strip()]+=qty
    with out.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["year","flow","hs4","through_month","value_1000yen","unit2","quantity2",
                    "yen_per_unit2","positive_partner_codes","hhi_10000","top3_share_pct",
                    *[f"top{i}_{field}" for i in [1,2,3] for field in ("code","name","share_pct")]])
        for key,c in sorted(amounts.items()):
            total=sum(c.values())
            if not total:
                continue
            if len(quantities[key])==1 and "" not in quantities[key]:
                unit,qty=next(iter(quantities[key].items()))
            else:
                unit=qty=""
            lead=sorted(((k,v) for k,v in c.items() if v>0),key=lambda x:(-x[1],x[0]))[:3]
            lead3=sum(v for _,v in lead)/total
            hhi=sum((v/total)**2 for v in c.values())
            w.writerow([*key,through,total,unit,qty,round(total*1000/qty,6) if qty else "",
                        sum(v>0 for v in c.values()),round(hhi*10000,3),round(lead3*100,4),
                        *[x for k,v in lead for x in (k,country[k],round(100*v/total,4))],
                        *([""]*(3*(3-len(lead))))])
    print("through month",through,"masked rows excluded",sum(skipped.values()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    run(a.data,a.out)
