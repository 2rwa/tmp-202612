#!/usr/bin/env python3
"""Collect explicitly linked, read-only official monthly MOF trade workbooks."""
from pathlib import Path
import argparse, concurrent.futures, csv, hashlib, io, time, urllib.request, zipfile
BASE="https://service.mof.gov.tw/public/Data/statistic/trade/monthly"
TABLES=("9033","9080")
from parse_tw_mof import MAP_DETAIL, MAP_PRINCIPAL, OPEN_URL, QUERY, principal, selected, verify_map, CATEGORIES
def supplemental(base):
    checks=[
      ("open28538.csv",OPEN_URL,principal),
      ("selected.csv",QUERY,selected),
      ("mapping-principal.ods",MAP_PRINCIPAL,
        lambda p: verify_map(p,{n:h.removeprefix("HS").replace("-","~") for n,(_,h) in CATEGORIES.items()})),
      ("mapping-detail.ods",MAP_DETAIL,lambda p: verify_map(p,{"活、生鮮或冷藏、冷凍魚":"0301~0304"})),
    ]
    for name,url,validate in checks:
        p=base/name
        if p.is_file():
            validate(p); continue
        tmp=p.with_suffix(p.suffix+".part")
        for i in range(3):
            try:
                with urllib.request.urlopen(url,timeout=25) as f: tmp.write_bytes(f.read())
                validate(tmp)
                tmp.replace(p)
                break
            except (OSError, ValueError, AssertionError, IndexError, zipfile.BadZipFile) as ex:
                if i==2: raise RuntimeError(f"supplemental download failed: {url}") from ex
                time.sleep(1+i)

def get(year,month,table,cache):
    roc=f"{year-1911}{month:02}"
    url=f"{BASE}/{roc}/{table}_{roc}.xlsx"
    dest=cache/f"{year:04}-{month:02}-{table}.xlsx"
    if dest.is_file():
        blob=dest.read_bytes()
        if not zipfile.is_zipfile(io.BytesIO(blob)):
            dest.unlink()
    if not dest.is_file():
        for i in range(3):
            try:
                with urllib.request.urlopen(url, timeout=22) as f: blob=f.read()
                with zipfile.ZipFile(io.BytesIO(blob)) as z:
                    if "xl/worksheets/sheet1.xml" not in z.namelist():
                        raise ValueError("not an OOXML worksheet")
                dest.write_bytes(blob)
                time.sleep(.3)
                break
            except (OSError, ValueError, zipfile.BadZipFile) as ex:
                time.sleep((1,3,0)[i])
                if i==2:
                    return (f"{year:04}-{month:02}",table,url,"",0,"",repr(ex))
    return (f"{year:04}-{month:02}",table,url,dest.name,len(blob),hashlib.sha256(blob).hexdigest(),"")
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,default=Path("."))
    ap.add_argument("--start",default="2024-01")
    ap.add_argument("--end",default="2026-10")
    a=ap.parse_args()
    cache=a.output/"mof-original"
    cache.mkdir(parents=True,exist_ok=True)
    supplemental(a.output)
    tasks=[(y,m,t,cache) for y in range(int(a.start[:4]),int(a.end[:4])+1) for m in range(1,13)
           for t in TABLES if a.start <= f"{y:04}-{m:02}" <= a.end]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:
        rows=list(e.map(lambda p:get(*p),tasks))
    with open(a.output/"tw-mof-manifest.csv","w",encoding="utf-8",newline="") as f:
        w=csv.writer(f); w.writerow(["period","table","url","file","bytes","sha256","error"]); w.writerows(rows)
    failed=[r for r in rows if r[-1]]
    print(f"MOF XLSX verified: {len(rows)-len(failed)}/{len(rows)}, {sum(r[4] for r in rows):,} bytes")
    if failed:
        for r in failed: print(*r,sep=" ")
        raise SystemExit(1)
if __name__=="__main__": main()
