#!/usr/bin/env python3
"""Discover public e-Stat freight and farm download links without an API key.
Usage: python3 discover_domestic.py [--cache raw] [--out domestic-sources.csv]
Requires lxml. Only official index pages are read; actual files are processed separately.
"""
from pathlib import Path
import csv, re, argparse, time
from urllib.parse import urljoin, urlparse, parse_qs
from urllib.request import urlopen
from lxml.html import fromstring

estat = 'https://www.e-stat.go.jp'
download = estat+'/stat-search/file-download?statInfId={}&fileKind=0'
pages = {f'freight-0000011031{i:02d}': estat+'/stat-search/files?cycle=0&layout=datalist&month=0&page=1&tclass1=0000011031%02d&toukei=00600620&tstat=000001103136&year=20210'%i for i in range(38,44)}
pages.update({'L000001478947': estat+'/stat-search/files?page=1&layout=datalist&lid=000001478947',
              'L000001478948': estat+'/stat-search/files?layout=datalist&lid=000001478948&page=1',
              'L000001485296': estat+'/stat-search/files?page=1&layout=datalist&lid=000001485296',
              'noubukka':'https://www.maff.go.jp/j/tokei/kouhyou/noubukka/'})
def clean(v):
    return ' '.join(v.text_content().split())
def read_index(url, file):
    if not file.exists():
        with urlopen(url,timeout=90) as r:
            b = r.read(5_000_001)
        if len(b)>5_000_000 or b'<html' not in b.lower(): raise ValueError(url)
        file.write_bytes(b)
        time.sleep(1)
    return fromstring(file.read_text(encoding='utf-8'))
def parse(doc, page, url):
    group = ('freight_2021' if page.startswith('freight') else
             'farm_output_national' if page=='L000001478947' else
             'farm_output_prefs' if page=='L000001478948' else
             'farm_prices_2025' if page=='L000001485296' else 'farm_prices_monthly')
    if page=='noubukka':
        links=doc.xpath('//a[contains(@href,"e-stat.go.jp/stat-search/files/data?sinfid=")]')
        for link in links:
            sid=parse_qs(urlparse(link.get('href')).query)['sinfid'][0]
            if not re.fullmatch(r'[0-9]{12}',sid): raise ValueError(sid)
            parent=link.getprevious().tail.strip('〔 ')
            yield (group,sid,'','農業物価指数 令和2年基準 '+parent,'','EXCEL',download.format(sid),url)
        return
    for article in doc.xpath('//article[contains(@class,"stat-dataset_list-item")]'):
        for link in article.xpath('.//a[contains(@href,"file-download?statInfId=")]'):
            if link.get('data-file_type') not in ('EXCEL','CSV','ZIP'):continue
            href=link.get('href')
            if not re.fullmatch(r'/stat-search/file-download\?statInfId=\d{12}&fileKind=\d+',href): raise ValueError(href)
            sid=parse_qs(urlparse(href).query)['statInfId'][0]
            title=article.xpath('.//a[@data-value=$v]',v=sid)
            if not title: raise ValueError(sid)
            box=clean(article)
            num=re.search(r'表番号\s*(\S+)',box)
            date=re.search(r'\b\d{4}-\d\d-\d\d\b',box)
            yield (group,sid,num.group(1) if num else '',re.sub(r"^表番号\s*\S+\s*", "", box.split('調査年月')[0]).strip(),date.group() if date else '',link.get('data-file_type'),urljoin(estat,href),url)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--cache',default='raw',type=Path)
    ap.add_argument('--out',default=Path('domestic-sources.csv'),type=Path)
    cfg=ap.parse_args()
    cfg.cache.mkdir(exist_ok=True,parents=True)
    fail=[]
    rows={}
    for page,url in pages.items():
        try:
            data=list(parse(read_index(url,cfg.cache/(page+'.html')),page,url))
            if not data: raise ValueError('No file links')
            for row in data: rows[row[6]]=row
            print(page,len(data))
        except Exception as e:fail.append((page,url,str(e)))
    with cfg.out.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['series','statInfId','table','title','release_date','format','url','index_url'])
        w.writerows(rows.values())
    if fail: raise SystemExit(str(fail))
if __name__=='__main__': main()
