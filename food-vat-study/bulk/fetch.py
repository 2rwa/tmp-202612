#!/usr/bin/env python3
"""Fetch a declared collection of public statistical tables. Python 3.9+ only."""
import argparse, csv, hashlib, json, re, tempfile, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError, URLError

OFFICIAL = {'www.stat.go.jp','www.e-stat.go.jp','www.maff.go.jp','www.mlit.go.jp',
            'www.customs.go.jp','www.7andi.com','www.yamazakipan.co.jp','www.lifecorp.jp',
            'www.toridoll.com','www.saizeriya.co.jp'}
PAT = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,149}')
KINDS = {'xlsx','xls','csv','tsv','zip','html','pdf','json'}
RETRY = {429,500,502,503,504}

def check(url):
    p = urlsplit(url)
    if p.scheme != 'https' or p.netloc not in OFFICIAL or p.fragment:
        raise ValueError(f'URL outside source policy: {url}')

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def magic(kind, data, content_type):
    data = data.lstrip(b'\xef\xbb\xbf\x00\t\r\n ').lower()
    if kind in {'xlsx','zip'}: return data.startswith(b'pk')
    if kind == 'xls': return data.startswith(b'\xd0\xcf\x11\xe0')
    if kind == 'pdf': return data.startswith(b'%pdf-')
    if kind == 'html': return data.startswith((b'<!doctype html',b'<html',b'<!--'))
    if kind == 'json': return data.startswith((b'{',b'['))
    return len(data) > 0 and 'text/html' not in content_type and not data.startswith(b'<') and (b',' in data or b'\t' in data)

def fetch(row, out, limit):
    target = out / 'raw' / (row['id']+'.'+row['kind'])
    result = dict(row, status='', http='', bytes='', sha256='', resolved_url='', error='')
    req = Request(row['url'], headers={'User-Agent':'PublicStatisticsCollector/1.0','Accept-Encoding':'identity'})
    for attempt in range(3):
        try:
            with build_opener(SafeRedirect).open(req, timeout=30) as r:
                result.update(http=r.status, resolved_url=r.geturl())
                typ=r.headers.get('Content-Type','').lower()
                data=r.read(4096)
                if not magic(row['kind'], data, typ):
                    raise ValueError(f'unexpected file format ({typ})')
                digest=hashlib.sha256()
                count=0
                with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as tmp:
                    temp=Path(tmp.name)
                    try:
                        while data:
                            count+=len(data)
                            if count > limit: raise ValueError('response exceeds per-file limit')
                            digest.update(data); tmp.write(data)
                            data=r.read(1<<17)
                        tmp.close()
                        if target.exists() and not target.is_file():
                            raise ValueError('destination is not a file')
                        temp.replace(target)
                    finally:
                        temp.unlink(missing_ok=True)
                result.update(status='ok',bytes=count,sha256=digest.hexdigest(),error='')
                return result
        except HTTPError as exc:
            result.update(http=exc.code,error=str(exc),resolved_url=exc.url)
            if exc.code not in RETRY: break
            retry=exc.headers.get('Retry-After','')
            if retry and (not retry.isdigit() or int(retry)>30): break
            if attempt<2: time.sleep(max(int(retry or 0),2**(attempt+1)))
        except (TimeoutError, URLError, OSError, ValueError) as exc:
            result.update(error=str(exc))
            if isinstance(exc, ValueError): break
            if attempt<2: time.sleep(2**(attempt+1))
    result['status']='failed'
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path); p.add_argument('output',type=Path)
    p.add_argument('--workers',type=int,default=3,choices=range(1,5))
    p.add_argument('--max-mib',type=int,default=32,choices=range(1,129))
    args=p.parse_args()
    fields=['id','sector','period','kind','url','description']
    with args.manifest.open(newline='',encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames != fields: p.error('manifest schema: '+','.join(fields))
        rows=list(reader)
    if not rows: p.error('empty manifest')
    used=set()
    for row in rows:
        if (None in row or any(not row[k] for k in fields) or not PAT.fullmatch(row['id'])
            or row['kind'] not in KINDS or row['id'] in used): p.error(f'invalid row: {row}')
        used.add(row['id'])
        check(row['url'])
    (args.output/'raw').mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results=list(pool.map(lambda row: fetch(row,args.output,args.max_mib<<20),rows))
    with (args.output/'coverage.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields+['status','http','bytes','sha256','resolved_url','error'])
        writer.writeheader(); writer.writerows(results)
    totals=Counter(r['status'] for r in results)
    print(json.dumps(dict(requested=len(rows),succeeded=totals['ok'],failed=totals['failed'],bytes=sum(int(r['bytes'] or 0) for r in results))))
    return 1 if totals['failed'] else 0

if __name__=='__main__': raise SystemExit(main())
