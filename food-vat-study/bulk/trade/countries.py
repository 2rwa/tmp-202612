#!/usr/bin/env python3
"""Materialize MOF partner code lookup and optionally test chapter-country.csv coverage."""
import argparse
import csv
from html import unescape
import hashlib
from pathlib import Path
import re
from urllib.request import urlopen

URL="https://www.customs.go.jp/toukei/sankou/dgorder/a1.htm"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("trade"))
    p.add_argument("--source",type=Path,help="Optional cached MOF a1.htm file")
    args=p.parse_args()
    if args.source:
        data=args.source.read_bytes()
    else:
        with urlopen(URL,timeout=60) as resp:
            data=resp.read(1024*1024+1)
    if len(data)>1024*1024:
        raise ValueError("unexpected file size")
    labels={}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",data.decode("cp932"),re.S|re.I):
        cells=[unescape(re.sub("<[^>]+>","",cell)).strip()
               for cell in re.findall(r"<td\b[^>]*>(.*?)</td>",row,re.S|re.I)]
        if len(cells)>=2 and re.fullmatch("[0-9]{3}",cells[0]):
            code,name=cells[:2]
            if code in labels:
                raise ValueError("duplicate country code")
            if "削除" not in name:
                labels[code]=name
    if len(labels)<200 or [labels.get(x) for x in ("103","105","304")]!=["大韓民国","中華人民共和国","アメリカ合衆国"]:
        raise ValueError("reference code check failed")
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/"countries.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["country_code","country_ja"])
        w.writerows(sorted(labels.items()))
    with (args.out/"countries-source.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["source_url","source_bytes","source_sha256","codes"])
        w.writerow([URL,len(data),hashlib.sha256(data).hexdigest(),len(labels)])
    table=args.out/"chapter-country.csv"
    if table.exists():
        with table.open(encoding="utf-8",newline="") as f:
            missing={r["country_code"] for r in csv.DictReader(f)} - labels.keys()
        if missing:
            raise ValueError(f"codes missing in current MOF list: {sorted(missing)}")
    print(f"{len(labels)} MOF codes (includes special regions, excludes deleted codes)")
if __name__=="__main__":
    main()
