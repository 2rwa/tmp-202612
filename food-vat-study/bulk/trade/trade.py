#!/usr/bin/env python3
"""Read public MOF/e-Stat commodity-by-country CSVs, sections I–IV (not tax-defined food).

python3 trade.py --years 2024,2025,2026 --out trade
python3 trade.py --years 2024,2025,2026 --out replay --manifest trade/manifest.csv
Use --offline and --cache to replay local raw files. Python 3.9+, stdlib only.
"""
import argparse
import csv
import gzip
import hashlib
import io
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from datetime import date
from collections import defaultdict

BASE = "https://www.e-stat.go.jp/stat-search/"
INDEX = BASE + "files?layout=dataset&page={page}&tclass1=000001013180&tclass2={code}&toukei=00350300&tstat=000001013141"
GET = BASE + "file-download?statInfId={}&fileKind=1"
FLOWS = {"export": ("輸出","000001013181","1"), "import": ("輸入","000001013182","2")}
BOUNDS = {1:(1,5), 2:(6,14), 3:(15,15), 4:(16,24)}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
HEADER = ["Exp or Imp","Year","HS","Country","Unit1","Unit2"] + [
    metric + "-" + period for period in ["Year"] + MONTHS for metric in ("Quantity1","Quantity2","Value")]
INDEX_COLS = "year flow section through_month vintage published estat_id table_ja listing_url".split()
META = INDEX_COLS + "source_url raw_bytes sha256 rows masked_rows partner_codes item_codes active_value_months value_1000yen status".split()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, header, rows):
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w",encoding="utf-8",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    temp.replace(path)


class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://www.e-stat.go.jp/"):
            raise ValueError("unexpected redirect outside e-Stat")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url, path, offline, refresh=False, expected=""):
    if path.exists() and (offline or not refresh):
        b = path.read_bytes()
    else:
        if offline:
            raise FileNotFoundError("not cached: "+path.name)
        time.sleep(1)
        with urllib.request.build_opener(LocalOnly).open(url,timeout=90) as r:
            limit = 16*1024*1024
            b = r.read(limit+1)
            require(len(b) <= limit, "oversized source")
            if r.headers.get("Content-Length"):
                require(int(r.headers["Content-Length"]) == len(b), "truncated source")
        if path.suffix == ".html":
            require(b"</html>" in b.lower(), "incomplete catalogue")
        else:
            require(b.lstrip(b"\xef\xbb\xbf").startswith(b"Exp or Imp,Year,HS,Country"), "not a commodity CSV")
        require(not expected or digest(b)==expected, "different source vintage, SHA-256 mismatch")
        temp=path.with_suffix(path.suffix+".part")
        temp.write_bytes(b)
        temp.replace(path)
    require(not expected or digest(b)==expected, "cached source SHA-256 mismatch")
    return b


def catalogue(html, url, flow):
    # Read IDs only from actual CSV anchors; never assume sequential statInfIds.
    for block in re.findall(r"<article\b[^>]*>(.*?)</article>",html,re.S):
        a = re.findall(r'class="stat-separator">([^<]+)',block)
        link = re.search(r"file-download\?statInfId=(\d{12})&(?:amp;)?fileKind=1\b",block)
        published = re.search(r"公開（更新）日[^<]*</span>\s*(\d{4}-\d{2}-\d{2})",block)
        if len(a)<3 or not link or not published or "品別国別表" not in a[-1]:
            continue
        vintage, number, name = a[-3:]
        m = re.match(r"(20\d{2})年(?:(\d{1,2})月)?分?",name)
        part = re.fullmatch(r"\d{2}-(?:\d{2}-)?(0[1-4])",number)
        if not (m and part and FLOWS[flow][0] in name):
            continue
        year, through, section = int(m[1]), int(m[2] or 12), int(part[1])
        require(1<=through<=12, "invalid release period")
        yield (year,flow,section,through,vintage,published[1],link[1],name,url)


def discover(args, periods, cache):
    found = {}
    if args.manifest:
        with args.manifest.open(encoding="utf-8-sig",newline="") as f:
            for r in csv.DictReader(f):
                key = (int(r["year"]),r["flow"],int(r["section"]))
                if key not in periods or not r["estat_id"]:
                    continue
                require(key not in found, "duplicate manifest key")
                require(re.fullmatch(r"\d{12}",r["estat_id"]), "invalid ID")
                require(1<=int(r["through_month"])<=12, "invalid month")
                found[key]=(*key,int(r["through_month"]),*[r[c] for c in INDEX_COLS[4:]],r["sha256"])
        return found
    for flow, (_,code,_) in FLOWS.items():
        for page in range(1,args.max_pages+1):
            url = INDEX.format(page=page,code=code)
            path = cache/(code+("" if page==1 else "-"+str(page))+".html")
            try:
                payload = fetch(url,path,args.offline,refresh=True)
                records = list(catalogue(payload.decode("utf-8"),url,flow))
                require(records, "no catalogue entries for sections 1–4")
            except (OSError,ValueError) as err:
                print("listing error",url,err,file=sys.stderr)
                break
            for r in records:
                key = r[:3]
                if key in periods and (key not in found or (r[3],r[5])>(found[key][3],found[key][5])):
                    found[key]=(*r,"")
            if all(k in found for k in periods if k[1]==flow) or min(r[0] for r in records)<min(args.years):
                break
    return found


def parse(data, rec):
    year,flow,section,through = rec[:4]
    first,last = BOUNDS[section]
    rows = csv.reader(io.StringIO(data.decode("utf-8-sig"),newline=""),strict=True)
    require(next(rows,None)==HEADER, "header mismatch")
    seen = set()
    result = []
    active = masked = total = 0
    for i,row in enumerate(rows,2):
        require(len(row)==len(HEADER), f"wrong field count at {i}")
        require(row[:2]==[FLOWS[flow][2],str(year)],f"flow/year mismatch at {i}")
        code,partner = row[2].strip("'"),row[3]
        require(re.fullmatch(r"[0-9]{2}[A-Z0-9]{7}",code) and first<=int(code[:2])<=last, f"unexpected code {code}")
        require(re.fullmatch(r"[0-9]{3}",partner),f"unexpected country {partner}")
        require((code,partner) not in seen,f"duplicate {code}/{partner}")
        seen.add((code,partner))
        quantities = list(map(int,row[6:]))
        for n in range(3):
            require(quantities[n]==sum(quantities[3+n:3+3*through:3]),f"YTD mismatch {code}/{partner}/{n}")
        require(not any(quantities[3+through*3:]), f"data beyond published period {code}/{partner}")
        active += sum(v!=0 for v in quantities[5:3+through*3:3])
        masked += not code.isdigit()
        total += quantities[2]
        result.append((code,partner,qty_values(quantities,through)))
    require(result,"empty source")
    summary = (len(result),masked,len({p for _,p in seen}),len({c for c,_ in seen}),active,total)
    return result,summary


def qty_values(nums,through):
    return nums[5:3+through*3:3]  # Monthly values only; no YTD or quantities.


def archive(path,data):
    # gzip of original CSV bytes; unpacking reproduces the file hash in manifest.csv.
    temp = path.with_suffix(".tmp")
    with temp.open("wb") as target, gzip.GzipFile(filename="",mode="wb",fileobj=target,mtime=0) as f:
        f.write(data)
    require(digest(gzip.decompress(temp.read_bytes()))==digest(data),"archive verification failed")
    temp.replace(path)


def run(args):
    out = args.out
    cache = args.cache or (out/"raw")
    for d in (out,cache,out/"original"):
        d.mkdir(parents=True,exist_ok=True)
    target = {(y,f,s) for y in args.years for f in FLOWS for s in BOUNDS}
    discovered = discover(args,target,cache)
    manifest = []
    aggregate = defaultdict(lambda: [0]*12)
    total_rows = missing = 0
    for key in sorted(target):
        year,flow,sec = key
        rec = discovered.get(key)
        if not rec:
            manifest.append([*key,*([""]*(len(META)-4)),"not_found_in_catalogue"])
            missing += 1
            continue
        url = GET.format(rec[6])
        path = cache/(rec[6]+".csv")
        try:
            data=fetch(url,path,args.offline,refresh=args.refresh,expected=rec[-1])
            items,metrics = parse(data,rec)
            name = f"{year}-{flow}-s{sec}-{rec[6]}.csv.gz"
            archive(out/"original"/name,data)
        except (ValueError,OSError,csv.Error) as err:
            msg = f"{type(err).__name__}: {err}"
            print(*key,msg,file=sys.stderr)
            manifest.append([*rec[:-1],url,*([""]*(len(META)-len(INDEX_COLS)-2)),msg])
            missing += 1
            continue
        manifest.append([*rec[:-1],url,len(data),digest(data),*metrics,"ok"])
        total_rows+=metrics[0]
        for code,partner,values in items:
            bucket = aggregate[(year,flow,rec[3],code[:2],partner)]
            for j,v in enumerate(values):
                bucket[j] += v
        print(name, *metrics, flush=True)
    save(out/"manifest.csv",META,manifest)
    # For absent months leave null, not a false zero. Section boundaries disjoint.
    header = ["year","flow","through_month","hs2","country_code"]+[f"m{i:02d}_1000yen" for i in range(1,13)]
    save(out/"chapter-country.csv",header,([*k,*vs[:k[2]],*([""]*(12-k[2]))] for k,vs in sorted(aggregate.items())))
    require(sum(sum(v) for v in aggregate.values())==sum(m[-2] for m in manifest if m[-1]=="ok"),"aggregation mismatch")
    print(f"verified={len(target)-missing}/{len(target)} records={total_rows} chapter-country={len(aggregate)}")
    return 2 if missing else 0


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--years",default="2025,2026",help="comma-separated calendar years")
    p.add_argument("--out",type=Path,default=Path("trade"))
    p.add_argument("--manifest",type=Path,help="repeat from pinned IDs and file SHA-256")
    p.add_argument("--cache",type=Path)
    p.add_argument("--offline",action="store_true")
    p.add_argument("--refresh",action="store_true",help="refresh raw CSVs too; use a clean output directory")
    p.add_argument("--max-pages",type=int,default=8)
    a = p.parse_args()
    a.years = sorted({int(s) for s in a.years.split(",")})
    if not (a.years and 2010<=min(a.years)<=max(a.years)<=date.today().year and 1<=a.max_pages<=12):
        p.error("years must be 2010 through this year; max-pages must be 1–12")
    raise SystemExit(run(a))
