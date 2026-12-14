"""Extract Kobe Bussan parent-only series and chain shipments, FY2022–26.
Python 3.10+, lxml. Input HTML files stay private; do not publish these.
"""
import csv, re, hashlib
from pathlib import Path
from lxml import html
from urllib.request import urlopen
import argparse
ap=argparse.ArgumentParser()
ap.add_argument("--cache",type=Path,default=Path.home()/".cache/food-vat-kobe")
ap.add_argument("--out",type=Path,default=Path("data"))
opt=ap.parse_args()
opt.cache.mkdir(exist_ok=True,parents=True,mode=0o700)
opt.out.mkdir(exist_ok=True,parents=True)
output=[]
sources=[]
for fiscal in range(2022,2027):
    url='https://www.kobebussan.co.jp/ir/' + ('monthly.php' if fiscal==2026 else f'monthly_bk.php?mth_id={fiscal}')
    src=opt.cache/('monthly.html' if fiscal==2026 else f'{fiscal}.html')
    if not src.exists():
        with urlopen(url, timeout=40) as response:
            content=response.read(2_000_000)
        assert content and len(content)<2_000_000
        src.write_bytes(content)
    htmlraw=src.read_bytes()
    tree=html.fromstring(htmlraw.decode('utf-8'))
    assert tree.xpath('//h3')[0].text.strip()==f'{fiscal}年10月期', f'rolling page moved; use archived HTML for {fiscal}'
    tables=tree.xpath('//table')
    assert len(tables)==6
    start=len(output)
    for idx,t in enumerate(tables):
        rows=[[c.text_content().strip() for c in x.xpath('./th|./td')] for x in t.xpath('.//tr') if x.text_content().strip()]
        halves=[3,3,3,3,10,4][idx]
        assert len(rows)==halves*2,(fiscal,idx,len(rows))
        for j in range(2):
            i=halves*j
            for k,c in enumerate(rows[i][1:7]):
                mm=int(c.removesuffix('月'))
                yyyy=fiscal-int(mm in (11,12))
                period=f'{yyyy}-{mm:02d}'
                assert mm==[11,12,1,2,3,4,5,6,7,8,9,10][j*6+k]
                def emit(n,scope,name,unit):
                    r=rows[i+n]
                    col=len(r)-(7+j)+k
                    raw=r[col]
                    value=raw.replace(',','').replace('▲','-').replace('△','-')
                    if value in ['','-','－','―']:return None
                    assert re.fullmatch(r'-?\d+(\.\d+)?',value),(fiscal,period,name,raw)
                    output.append([3038,'神戸物産:'+scope,'M',period,name,unit,value,raw,src.name,f'T{idx+1}R{i+n+1}C{col+1}',url])
                    return float(value)
                if idx<4:
                    metric=rows[i+1][0]
                    assert metric in ['売上高','売上総利益','営業利益','経常利益'],metric
                    emit(1,'単体',metric,'mnJPY')
                    emit(2,'単体',metric+'前年比','yoy_100')
                elif idx==4:
                    stores=[emit(n,'業務スーパー',rows[i+n][0],'stores') for n in (7,8,9)]
                    assert stores[0]+stores[1]==stores[2],(fiscal,period,stores)
                else:
                    for n,scope in enumerate(['直轄エリア既存店','直轄エリア全店','全国全店'],1):
                        emit(n,scope,'店舗への商品出荷額前年比','yoy_100')
    sources.append([src.name,url,hashlib.sha256(htmlraw).hexdigest(),len(output)-start])
assert len(output)==len({tuple(x[:5]) for x in output})
for name,columns,rows in [('kobe-monthly','ticker scope frequency period_end metric unit value source_value source locator url',output),('kobe-sources','filename url sha256 observations',sources)]:
    with open(opt.out/(name+'.csv'),'w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns.split());w.writerows(rows)
print(len(output),len(sources))
