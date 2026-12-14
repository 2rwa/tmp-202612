#!/usr/bin/env python3
"""Build seed manifest from the official Customs monthly download index."""
import csv,re,sys
from html.parser import HTMLParser
from urllib.request import urlopen
from pathlib import Path

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.hrefs=[]
    def handle_starttag(self, tag, attrs):
        if tag=='a' and (href:=dict(attrs).get('href')):
            self.hrefs.append(href)

customs='https://www.customs.go.jp/toukei/suii/html/'
parser=Links()
with urlopen(customs+'time.htm',timeout=20) as r:
    parser.feed(r.read().decode('cp932'))
table=re.compile(r'data/(d(?:[56]1ma|[56]2ma\d{3})\.csv)')
rows=[]
for path in sorted(set(parser.hrefs)):
    match=table.fullmatch(path)
    if match:
        number=match[1][:-4]
        direction='imports' if number[1]=='6' else 'exports'
        rows.append((number,'trade_monthly','see-source','csv',customs+path,
                     f'財務省 貿易統計 主要商品別 月別 {direction} {number}'))
assert len(rows)>=18, 'Unexpected drop in source coverage'
for label,base in [('zmi2020aa',2020),('tmi2025aa',2025),('zmi2025aa',2025)]:
    rows.append((label,'cpi',f'{base}-base','csv',f'https://www.stat.go.jp/data/cpi/{base}/csv/{label}.csv',
                 '総務省 消費者物価指数 中分類・品目別'))
for n, period, name in [
 ('000040040991','2021','全国貨物純流動調査 品類品目・代表輸送機関 重量'),
 ('000040040992','2021','全国貨物純流動調査 品類品目・代表輸送機関 件数'),
 ('000040419961','2020-base','農林水産省 農業物価指数 月次'),
 ('000040409548','2025','総務省 家計調査 年次'),
 ('000040409804','2025','総務省 家計調査 年次'),
 ('000040409811','2025','総務省 家計調査 年次'),
 ('000040409845','2025','総務省 家計調査 年次')]:
    rows.append((n,'official_tables',period,'xlsx',f'https://www.e-stat.go.jp/stat-search/file-download?statInfId={n}&fileKind=0',name))
with Path(sys.argv[1] if len(sys.argv)>1 else 'sources.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f);w.writerow(['id','sector','period','kind','url','description']);w.writerows(rows)
