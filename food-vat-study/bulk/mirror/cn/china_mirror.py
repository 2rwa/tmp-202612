#!/usr/bin/env python3
"""Compare a local China-reporter file and Japan HS9 import files at month × HS6.

Offline only. No capture of CAPTCHA-protected GACC or changing publication scope.
"""
import argparse
import csv
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.parse import urlencode

JP_COUNTRY = "105"
GACC_PARTNER = "116"
UN_REPORTER, UN_PARTNER = 156, 392
UN_PREVIEW = "https://comtradeapi.un.org/public/v1/preview/C/M/HS"
GACC_SOURCE = "https://stats.customs.gov.cn/"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SECTIONS = ((1,5), (6,14), (15,15), (16,24))
NATIVE_VOLUME = {"KG": ("kg", 1), "MT": ("kg", 1000), "G": ("kg", Decimal("0.001")),
                 "千克": ("kg", 1), "公斤": ("kg", 1), "克": ("kg", Decimal("0.001")),
                 "吨": ("kg", 1000), "公吨": ("kg", 1000)}
DEFAULT_HS = "030617,071080,160232,160419"
DEFAULT_PERIOD = "202409,202410,202411,202412"
MISSING = frozenset(("", "-", "--", "…", "NA", "N/A"))
FIELDS = ("period hs6 japan_import_cif_value_1000jpy japan_native_qty2_by_unit japan_import_kg "
          "japan_stat_id japan_source_sha256 japan_vintage china_source china_export_fob_value "
          "china_currency china_export_kg china_kg_estimated china_native_qty1_by_unit "
          "china_native_qty2_by_unit china_hs_vintage china_source_file china_source_sha256 "
          "china_source_url japan_kg_div_china_kg status").split()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def month(value):
    s = str(value).strip()
    m = re.fullmatch(r"(20[0-9]{2})(?:[-/.年]?)\s*(0?[1-9]|1[0-2])月?", s)
    require(m is not None, f"not a separate calendar month: {value!r}")
    return m[1] + m[2].zfill(2)


def amount(s, allow_missing=False):
    if s is None or str(s).strip().upper() in MISSING:
        require(allow_missing, f"missing amount: {s!r}")
        return None
    try:
        v = Decimal(str(s).replace(",", "").strip())
    except InvalidOperation as e:
        raise ValueError(f"invalid amount: {s!r}") from e
    require(v.is_finite() and v >= 0, f"invalid amount: {s!r}")
    return v


def keyed(obj):
    return ";".join(f"{k}={v}" for k, v in sorted(obj.items()) if v is not None)


def sum_weight(values):
    # Unknown source rows or units invalidate the aggregate rather than being filled with 0.
    if not values:
        return None
    if any(q is None or u.upper() not in NATIVE_VOLUME for q, u in values):
        return None
    return sum(q * NATIVE_VOLUME[u.upper()][1] for q,u in values)


def source(path):
    raw = path.read_bytes()
    return raw, hashlib.sha256(raw).hexdigest()


def preview_url(p, hs):
    return UN_PREVIEW + "?" + urlencode(dict(reporterCode=UN_REPORTER, partnerCode=UN_PARTNER,
        period=p, flowCode="X", cmdCode=hs, partner2Code=0, customsCode="C00", motCode=0,
        maxRecords=500, includeDesc="true"))


def jp_load(directory, periods, codes):
    with (directory / "manifest.csv").open(encoding="utf-8-sig", newline="") as f:
        manifests=list(csv.DictReader(f))
    periods_by_year=defaultdict(list)
    for p in periods:
        periods_by_year[p[:4]].append(p)
    values, publication = {}, {}
    for part in manifests:
        year, section = part["year"], int(part["section"])
        if year not in periods_by_year or part["flow"]!="import" or part["status"]!="ok":
            continue
        possible=[p for p in periods_by_year[year] if int(p[4:])<=int(part["through_month"])]
        chfrom,chto=SECTIONS[section-1]
        targets={h for h in codes if chfrom<=int(h[:2])<=chto}
        if not possible or not targets:
            continue
        stat_id=part["estat_id"]
        fpath=directory/"original"/f"{year}-import-s{section}-{stat_id}.csv.gz"
        raw=gzip.decompress(fpath.read_bytes())
        digest=hashlib.sha256(raw).hexdigest()
        require(digest==part["sha256"], f"JP original SHA mismatch {stat_id}")
        for p in possible:
            for hs in targets:
                require((p,hs) not in publication, f"JP duplicate publication {p} {hs}")
                publication[p,hs]=[stat_id,digest,part["vintage"]]
        seen=set()
        for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
            code = r["HS"].strip().strip("'")
            if r["Country"]!=JP_COUNTRY or not re.fullmatch(r"[0-9]{9}",code) or code[:6] not in targets:
                continue
            require(r["Year"]==year and r["Exp or Imp"]=="2",f"unexpected JP source row in {stat_id}")
            require(code not in seen, f"duplicate JP code {code} in {stat_id}")
            seen.add(code)
            for p in possible:
                mo=MONTHS[int(p[4:])-1]
                value, q2=amount(r["Value-"+mo]),amount(r["Quantity2-"+mo])
                if value==0 and q2==0:
                    continue
                total,v,units=values.setdefault((p,code[:6]),[0,[],defaultdict(int)])
                values[p,code[:6]][0]=total+value
                unit=r["Unit2"].strip().upper()
                v.append((q2,unit))
                if unit:
                    units[unit]+=q2
    return {k:(v[0],keyed(v[2]),sum_weight(v[1])) for k,v in values.items()},publication


def un_load(directory, periods, codes):
    records, logs={},[]
    for p in periods:
        for hs in codes:
            path=directory/f"{p}-{hs}.json"
            url=preview_url(p,hs)
            if not path.is_file():
                logs.append([p,hs,"UN Comtrade",url,"","","not saved"])
                continue
            raw,digest=source(path)
            payload=json.loads(raw,parse_float=Decimal)
            rows=payload.get("data")
            require(isinstance(rows,list) and payload.get("count")==len(rows) and not payload.get("error") and len(rows)<=1,
                    f"not a complete single-HS6 UN response: {path.name}")
            logs.append([p,hs,"UN Comtrade",url,path.name,digest,"observed" if rows else "no observation in saved preview"])
            if not rows:
                continue
            r,=rows
            expected=("C","M",p,UN_REPORTER,UN_PARTNER,"X",hs,"HS",0,"C00",0)
            names="typeCode freqCode period reporterCode partnerCode flowCode cmdCode classificationSearchCode partner2Code customsCode motCode".split()
            require(tuple(r[k] for k in names)==expected,f"mismatched UN row in {path.name}")
            require(r["isOriginalClassification"] is True and r["classificationCode"]=="H6",
                    f"UN row must be native HS2022: {path.name}")
            estimate=r.get("isNetWgtEstimated")
            qty = amount(r.get("qty"),True)
            alt = amount(r.get("altQty"),True)
            q1u=r.get("qtyUnitAbbr") or str(r.get("qtyUnitCode") or "")
            q2u=r.get("altQtyUnitAbbr") or str(r.get("altQtyUnitCode") or "")
            # A zero Comtrade net weight is not a positive physical quantity for this ratio.
            net=amount(r.get("netWgt"),True)
            records[p,hs]=["UN Comtrade",amount(r.get("fobvalue"),True),"USD",net,estimate,
                           keyed({q1u:qty}),keyed({q2u:alt}),"H6",path.name,digest,url]
    return records,logs


def gacc_load(path, col_map, periods, codes, currency):
    raw, digest=source(path)
    decoded=""
    for e in ("utf-8-sig","gb18030"):
        try:
            decoded=raw.decode(e)
            break
        except UnicodeDecodeError:
            continue
    require(bool(decoded),"expected UTF-8-BOM or GB18030 GACC CSV")
    lines=decoded.splitlines(keepends=True)
    required={"month","hs","partner","value"}
    supplied=set(col_map)
    require(supplied>=required and supplied<=required|{"qty1","unit1","qty2","unit2","flow"},
            "column map requires month, hs, partner, value; optionally qty1/unit1, qty2/unit2, flow")
    require(all((k in supplied)==(u in supplied) for k,u in [("qty1","unit1"),("qty2","unit2")]),
            "configure quantity and unit as a pair")
    # An explicitly configured schema is preferable to guessing from screenshots or mislabeled columns.
    require(len(set(col_map.values()))==len(col_map),"GACC column map has duplicate names")
    start=next((i for i,l in enumerate(lines[:40]) if set(col_map.values())<=set(s.strip() for s in next(csv.reader([l])))),None)
    require(start is not None,"GACC CSV header did not match the configured mapping")
    reader=csv.DictReader(io.StringIO("".join(lines[start:])))
    reader.fieldnames = [s.strip() for s in reader.fieldnames]
    require(len(set(reader.fieldnames))==len(reader.fieldnames),"duplicate GACC CSV header")
    bucket=defaultdict(list)
    seen=set()
    for row in reader:
        require(None not in row and all(row[v] is not None for v in col_map.values()),"malformed GACC CSV record")
        def val(k):
            return row[col_map[k]].strip()
        p=month(val("month"))
        hs=val("hs").strip("'")
        require(bool(re.fullmatch(r"[0-9]{6}(?:[0-9]{2})?",hs)),f"expected GACC HS6 or HS8: {hs!r}")
        require(val("partner").strip("'")==GACC_PARTNER,"input must be bilateral with GACC partner code 116 (Japan)")
        if "flow" in col_map:
            require(val("flow").lower() in {"出口","export","exports","x"},"GACC data must be exports only")
        if p not in periods or hs[:6] not in codes:
            continue
        require((p,hs) not in seen,f"GACC duplicate {p} {hs}")
        seen.add((p,hs))
        value=amount(val("value"),True)
        q1,u1=(amount(val("qty1"),True),val("unit1")) if "qty1" in col_map else (None,"")
        q2,u2=(amount(val("qty2"),True),val("unit2")) if "qty2" in col_map else (None,"")
        bucket[p,hs[:6]].append((hs,value,q1,u1,q2,u2))
    records,logs={},[]
    for p in periods:
        for hs in codes:
            details=bucket[p,hs]
            logs.append([p,hs,"China GACC",GACC_SOURCE,path.name,digest,"observed" if details else "no observation in provided export"])
            if not details:
                continue
            require(len({len(d[0]) for d in details})==1,
                    f"refusing to add a GACC HS6 total to HS8 details: {p} {hs}")
            q1parts,q2parts,kgparts=defaultdict(int),defaultdict(int),[]
            incomplete1,incomplete2=set(),set()
            for _,_,q1,u1,q2,u2 in details:
                if u1 and q1 is not None:
                    q1parts[u1]+=q1
                elif u1:
                    incomplete1.add(u1)
                if u2 and q2 is not None:
                    q2parts[u2]+=q2
                elif u2:
                    incomplete2.add(u2)
                # Alternative units are two representations of one shipment; count at most one.
                selected=next(((q,u) for q,u in [(q1,u1),(q2,u2)]
                               if u.upper() in NATIVE_VOLUME and q is not None),(None,""))
                kgparts.append(selected)
            for unit in incomplete1:
                q1parts.pop(unit,None)
            for unit in incomplete2:
                q2parts.pop(unit,None)
            vs=[d[1] for d in details]
            value=sum(vs) if all(v is not None for v in vs) else None
            weight=sum_weight(kgparts)
            records[p,hs]=["China GACC",value,currency,weight,None,keyed(q1parts),keyed(q2parts),
                          f"declared national tariff lines {p[:4]}",path.name,digest,GACC_SOURCE]
    return records,logs


def run(args,p,h):
    jp,pub=jp_load(args.japan,p,h)
    if args.un:
        cn,logs=un_load(args.un,p,h)
    else:
        cn,logs=gacc_load(args.gacc,json.loads(args.gacc_columns.read_text(encoding="utf-8-sig")),
                          p,h,args.gacc_currency)
    lookup={(x[0],x[1]):x[-1] for x in logs}
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/"china-mirror.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(FIELDS)
        for m in p:
            for hs in h:
                j=jp.get((m,hs))
                c=cn.get((m,hs))
                s=pub.get((m,hs))
                ratio=None
                state="matched observations"
                if s is None:
                    state="Japan file not available for period"
                elif c is None:
                    state=lookup[m,hs]
                elif j is None:
                    state="Japan row not observed"
                elif j[2] is not None and c[3] and (c[0]=="China GACC" or c[4] is False):
                    ratio=(j[2]/c[3]).quantize(Decimal("0.000001"))
                w.writerow([m,hs,*(j or [""]*3),*(s or [""]*3),*(c or [""]*11),ratio,state])
    with (args.out/"china-mirror-source-log.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["period","hs6","source","url","local_file","sha256","status"])
        w.writerows(logs)
    print(f"{len(cn)} China observations; {len(set(cn).intersection(jp))} matched observations; "
          f"{len(p)*len(h)} comparison slots")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--period",default=DEFAULT_PERIOD)
    parser.add_argument("--hs6",default=DEFAULT_HS)
    parser.add_argument("--japan",type=Path,required=False)
    parser.add_argument("--un",type=Path,help="Directory with manually retrieved YYYYMM-HS6.json files")
    parser.add_argument("--gacc",type=Path,help="Manually exported GACC CSV, value in whole currency units only")
    parser.add_argument("--gacc-columns",type=Path,help="JSON mapping exact GACC column names")
    parser.add_argument("--gacc-currency",choices=["USD","CNY"])
    parser.add_argument("--out",type=Path,default=Path("local/compared"))
    parser.add_argument("--urls",action="store_true")
    args=parser.parse_args()
    p = list(dict.fromkeys(month(x) for x in args.period.split(",")))
    h = list(dict.fromkeys(x.strip() for x in args.hs6.split(",")))
    require(all(re.fullmatch(r"[0-9]{6}",x) and 1<=int(x[:2])<=24 for x in h),"expected HS6 in chapters 01–24")
    if args.urls:
        for m in p:
            for code in h:
                print(f"{m}-{code}.json",preview_url(m,code))
        return
    require(args.japan is not None,"--japan is required")
    require((args.un is None)!=(args.gacc is None),"specify only one of --un and --gacc")
    require(args.gacc is None or (args.gacc_columns is not None and args.gacc_currency is not None),
            "--gacc requires --gacc-columns and --gacc-currency")
    run(args,p,h)


if __name__=="__main__":
    main()
