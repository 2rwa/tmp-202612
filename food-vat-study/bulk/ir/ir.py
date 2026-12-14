#!/usr/bin/env python3
"""Extract factual corporate IR series. No original releases in output.
Python 3.10+; pip install lxml openpyxl; system: curl and pdftotext.
Usage: python3 ir.py [--cache /private/cache/dir] [--out data] [--offline]
"""
import argparse, csv, decimal, hashlib, os, re, subprocess, sys, time, unicodedata
from collections import defaultdict
from pathlib import Path
from lxml import html
from openpyxl import load_workbook
from urllib.parse import urlparse

base = Path(__file__).resolve().parent
arg=argparse.ArgumentParser(description=__doc__)
arg.add_argument('--cache',type=Path,default=Path.home()/'.cache/food-vat-ir')
arg.add_argument('--out',type=Path,default=base/'data')
arg.add_argument('--offline',action='store_true')
arg.add_argument('--strict', action='store_true', help='Fail if a source differs from pinned snapshot')
args=arg.parse_args()
args.cache.mkdir(mode=0o700,parents=True,exist_ok=True)
args.out.mkdir(parents=True,exist_ok=True)
sources=list(csv.DictReader((base/'ir-sources.csv').open(encoding='utf-8')))
D=decimal.Decimal
seen=set()
records=[]
checks=[]
def norm(s):
    return ' '.join(unicodedata.normalize('NFKC',str(s)).split())

def num(v):
    if v is None: return None
    s=norm(v).replace('¥','').replace(',','').replace('△','-').replace('▲','-').replace('−','-').replace('%','').strip()
    if s in ('','-', '―','—', 'ー','–','‐','－','非開示'): return None
    if not re.fullmatch(r'[+-]?\d+(\.\d+)?',s): raise ValueError('invalid numeric cell: '+repr(v))
    return D(s)

def tables(path):
    doc=html.fromstring(path.read_text(encoding='utf-8-sig'))
    for t in doc.xpath('//table'):
        yield [[norm(cell.text_content()) for cell in r.xpath('./th|./td')] for r in t.xpath('.//tr')]

def period(year, month):
    assert 1<=month<=12
    return f'{year:04d}-{month:02d}'

def add(company, scope, p, label, unit, raw, loc, *, freq='M', mult=1, offset=0):
    n=num(raw)
    if n is None: return
    value=n*mult+offset
    if unit=='stores': assert value>=0 and value==int(value), (p,label,value)
    if unit=='yoy_100': assert 0<=value<=1000, (p,label,value)
    key=(company,scope,freq,p,label)
    if key in seen: raise ValueError('duplicate '+str(key))
    seen.add(key)
    records.append([*key,unit,format(value,'f'),str(raw),source['id'],loc,source['url']])

def seven(path):
    t=list(tables(path))[0]
    assert t[2][0]=='営業総収入' and t[15][0]=='加工食品' and t[24][0].startswith('商品荒利率') and t[40][0]=='期末社員数'
    for i,row in enumerate(t[2:],2):
        label=row[0].strip('*')
        if 15<=i<=18: label='カテゴリー売上:'+label
        if 25<=i<=28: label='商品荒利率:'+label
        unit=('pct' if '%' in label else 'kJPY' if i in (22,23) else 'stores' if 29<=i<=36 else {39:'m2',40:'persons',41:'thousand_transactions'}.get(i,'mnJPY'))
        for j,v in enumerate(row[1:],1):
            yy=int(t[1][j].removesuffix('年度'))
            add(3382,'セブン-イレブン・ジャパン',period(yy+1,2),label,unit,v,f'T1R{i+1}C{j+1}',freq='FY')
def yamazaki(path):
    for k,t in enumerate(tables(path)):
        label,unit=[('売上高','mnJPY'),('営業利益','mnJPY'),('従業員数','persons')][k]
        assert t[1][0]=='食品事業' and t[-1][0]=='合計'
        for i,row in enumerate(t[1:],1):
            for j,v in enumerate(row[1:],1):
                add(2212,'山崎製パン:'+row[0],period(int(t[0][j]),12),label,unit,v,f'T{k+1}R{i+1}C{j+1}',freq='FY')

SALES=['売上高','客数','客単価']
def life(path):
    for k,t in enumerate(tables(path)):
        if k<3:
            for i,row in enumerate(t[1:],1):
                for j,v in enumerate(row[1:],1):
                    label=t[0][j]
                    if 'E' in label: continue # estimates
                    assert re.fullmatch(r'20\d\d\.02',label)
                    unit=['mnJPY','stores','multiple' if i>=4 else 'pct'][k]
                    add(8194,'ライフ',label.replace('.','-'),row[0],unit,v,f'T{k+1}R{i+1}C{j+1}',freq='FY')
        else:
            assert len(t)==5 and 'Existing' in t[2][0] and 'consumers' in t[3][0]
            for i,row in enumerate(t[1:],1):
                for j,v in enumerate(row[-12:]):
                    label=t[0][j+2].replace(' ','')
                    m=re.fullmatch(r'([a-zA-Z]+)(20\d\d)',label)
                    month='January February March April May June July August September October November December'.split().index(m[1])+1
                    add(8194,'ライフ:'+('全店' if i==1 else '既存店'),period(int(m[2]),month),(['売上高']+SALES)[i-1],'yoy_100',v,f'T{k+1}R{i+1}M{month}')

def mcd(path):
    for k,t in enumerate(tables(path),1):
        if not re.fullmatch(r'20\d\d年',t[0][0]): continue
        assert t[0][2:]==[f'{m}月' for m in range(1,13)]
        year=int(t[0][0][:-1])
        store=t[1][0]=='開店'
        assert (store and len(t)==4) or (len(t)==5 and t[2][0]=='既存店')
        for i,row in enumerate(t[1:],1):
            for j,v in enumerate(row[-12:],1):
                add(2702,'日本マクドナルド:'+('全店' if i==1 or store else '既存店'),period(year,j),row[0] if store else (['売上高']+SALES)[i-1],'stores' if store else 'yoy_100',v,f'T{k}R{i+1}M{j}',offset=0 if store else 100)

def sukiya(path):
    hy=html.fromstring(path.read_text(encoding='utf-8')).xpath('//h2')[0].text_content()
    fy=int(re.search(r'(20\d\d)年3月期',norm(hy))[1])
    for k,t in enumerate(tables(path),1):
        assert t[1][0]=='既存店' and t[4][0]=='全店' and t[5][0]=='店舗数'
        months=[int(v[:-1]) for v in t[0][1:7]]
        for i,row in enumerate(t[1:],1):
            start=2 if i in (1,4) else 1
            for month,v in zip(months,row[start:start+6],strict=True):
                add(7550,'すき家:'+('既存店' if i<4 else '全店'),period(fy-int(month>=4),month),(SALES+['売上高','店舗数'])[i-1],'stores' if i==5 else 'yoy_100',v,f'T{k}R{i+1}M{month}')

def toridoll(path):
    book=load_workbook(path,read_only=True,data_only=True)
    assert book.sheetnames==['売上高（前年同月比）','店舗数']
    for k,sheet in enumerate(book):
        for i,row in enumerate(sheet.values,1):
            if not isinstance(row[2],int) or not 2000<=row[2]<2100 or not row[3]: continue
            p=period(row[2],int(row[3]))
            if k==0:
                for j,v in enumerate(row[4:9]):
                    scope=['国内全店','国内既存店']+['丸亀製麺既存店']*3
                    add(3397,'トリドール:'+scope[j],p,(['売上高','売上高']+SALES)[j],'yoy_100',v,f'S1{chr(69+j)}{i}',mult=100)
            else:
                for j,v in enumerate(row[4:17]):
                    scope=['連結','丸亀製麺国内','海外事業','その他国内'][j%4] if j<12 else '丸亀製麺既存店'
                    add(3397,'トリドール:'+scope,p,['開店','閉店','月末店舗数','店舗数'][j//4],'stores',v,f'S2{chr(69+j)}{i}')
    book.close()

def pdf(path):
    return subprocess.check_output(['pdftotext','-layout',str(path),'-'],text=True,encoding='utf-8')

def sai(path):
    page=pdf(path)
    year=int(re.search(r'(20\d\d)年8月期',page)[1])
    curr=0
    for i,line in enumerate(page.splitlines(),1):
        s=norm(line)
        if '全店合計' in s: curr=1
        elif '既存店計' in s: curr=2
        if not re.match(r'^\d+月 ',s): continue
        cells=s.split()
        if len(cells)<9: continue # prior-year-only row; not an observation for this FY
        assert curr!=0 and len(cells)==9
        m=int(cells[0][:-1])
        for j,v in enumerate(cells[1::2]):
            add(7581,'サイゼリヤ:'+('全店' if curr==1 else '既存店'),period(year-int(m>=9),m),(['店舗数']+SALES)[j],'yoy_100' if j else 'stores',v,f'P1Sec{curr}M{m}C{2*j+1}')

def toriki(path):
    page=pdf(path)
    assert '国内「鳥貴族」の直営店' in page
    count=0
    for i,line in enumerate(page.splitlines(),1):
        s=norm(line).replace('客 数 ','客数 ')
        if re.match(r'^(全店売上高|既存店売上高|客数|客単価) \d',s):
            cells=s.split()
            assert len(cells)==(6 if count<4 else 14)
            for j,v in enumerate(cells[1:-1]):
                m=(7+j)%12+1
                add(3193,'鳥貴族:国内直営'+('全店' if count%4==0 else '既存店'),period(2026-int(count>=4)+int(m<=7),m),(['売上高']+SALES)[count%4],'yoy_100',v,f'P1Sec2-{1+count//4}R{count%4+1}M{m}')
            count+=1
    assert count==8

def seven_m(path):
    year=int(path.stem[-4:])
    b=load_workbook(path,read_only=True,data_only=True)
    rows=list(b.worksheets[0].values)
    found=0
    for i,r in enumerate(rows):
        if not str(r[1]).startswith('セブン') or 'イレブン' not in r[1]: continue
        assert r[2]=='既存店' and ((year==2016 and '店舗数' in str(rows[i+2][:3])) or ('客単価' in str(rows[i+2][:6]) and '店舗数' in str(rows[i+4][:6])))
        cols=[(k,int(v[:-1])) for k,v in enumerate(rows[i-1]) if re.fullmatch(r'\d+月',str(v))][-6:]
        assert [m for _,m in cols]==([3,4,5,6,7,8] if not found else [9,10,11,12,1,2])
        found+=1
        for j,l in enumerate(['売上高','売上高','店舗数'] if year==2016 else SALES+['売上高','店舗数']):
            for k,m in cols:
                add(3382,'セブン-イレブン・ジャパン:'+('既存店' if j<(1 if year==2016 else 3) else '全店'),period(year-int(m>=3),m),l,'stores' if l=='店舗数' else 'yoy_100',rows[i+j][k],f'S1{chr(65+k)}{i+j+1}')
    assert found==2
    b.close()

def watami(path):
    for k,t in enumerate(tables(path),1):
        if '四半期' not in t[0][0]: continue
        if len(t)==18:
            scopes=['国内外食全業態:全店']*3
            labels=['売上高','客数','店舗数']
            for name in ['国内外食(サブウェイ除く)','サブウェイ']:
                scopes+=[name+':全店']*3+[name+':既存店']*4
                labels+=['売上高','客数','店舗数']+SALES+['店舗数']
        else:
            assert len(t) in (9,12,14)
            scopes=['国内外食:既存店']*4
            labels=SALES+['店舗数']
            if len(t)==14:
                scopes+=['和民','わたみん家']
                labels+=['売上高']*2
            scopes+=['国内外食:全店']*(len(t)-1-len(scopes))
            labels+=SALES+(['新規出店','転換出店','撤退'] if len(t)>9 else [])+['店舗数']
        for i,(s,l) in enumerate(zip(scopes,labels,strict=True),1):
            n=len(t[i])-len(t[0])+1
            assert n>0
            for j,header in enumerate(t[0][1:4]):
                y,m=map(int,header.split('.'))
                add(7522,'ワタミ:'+s,period(y,m),l,'yoy_100' if l in SALES else 'stores',t[i][n+j],f'T{k}R{i+1}M{m}')

adapters={f.__name__:f for f in (seven,seven_m,life,toridoll,toriki,yamazaki,watami,sai,mcd,sukiya)}
domains={'www.yamazakipan.co.jp','www.7andi.com','www.lifecorp.jp','www.zensho.co.jp','www.saizeriya.co.jp','www.toridoll.com','www.mcd-holdings.co.jp','www.watami.co.jp','www.release.tdnet.info'}
def acquire(source):
    path=args.cache/source['id']
    assert re.fullmatch(r'[a-z0-9]+\.(html|pdf|xlsx)',source['id'])
    u=urlparse(source['url'])
    assert u.scheme=='https' and u.hostname in domains and not u.port and not u.username
    if not path.exists():
        if args.offline: raise FileNotFoundError(path.name)
        part=path.with_suffix('.part')
        subprocess.run(['curl','-fsS','--proto','=https','--max-time','60','--max-filesize','5000000','--retry','1',source['url'],'-o',str(part)],check=True)
        part.replace(path)
        time.sleep(0.6)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=source['sha256']:
        if args.strict: raise ValueError('snapshot changed')
        print('WARNING: changed source:',source['id'],file=sys.stderr)
    return path,digest

def save(name,header,rows):
    with (args.out/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header); w.writerows(rows)

if __name__=='__main__':
    failures=0
    for source in sources:
        old=len(records)
        digest=''
        try:
            path,digest=acquire(source)
            adapters[source['parser']](path)
            if not len(records)>old: raise ValueError('no valid data')
            checks.append([source['id'],len(records)-old,'ok' if digest==source['sha256'] else 'changed',digest])
        except Exception as e:
            failures+=1
            for row in records[old:]: seen.remove(tuple(row[:5]))
            del records[old:]
            checks.append([source['id'],0,'failed:'+type(e).__name__,digest])
            import traceback
            print('ERROR',source['id'],file=sys.stderr)
            traceback.print_exc()
    save('checks.csv',['source','observations','status','retrieved_sha256'],checks)
    if failures: sys.exit(f'{failures} failed; no observations published')
    head=['ticker','scope','frequency','period_end','metric','unit','value','source_value','source','locator','url']
    for freq,name in [('FY','annual'),('M','monthly')]:
        observations=[r for r in sorted(records) if r[2]==freq]
        save(name+'.csv',head,observations)
        print(name,len(observations))
    series=defaultdict(dict)
    for c,s,f,p,l,u,v,*_ in records:
        series[(c,s,f,l,u)][p]=v
    coverage=[]
    for (c,s,f,l,u),values in sorted(series.items()):
        dates=sorted(values)
        gaps=[]
        first,last=dates[0],dates[-1]
        y,m=map(int,first.split('-'))
        while period(y,m)<=last:
            if period(y,m) not in values: gaps.append(period(y,m))
            m+=1 if f=='M' else 12
            if m>12: m-=12; y+=1
        coverage.append([c,s,f,l,u,first,last,len(values),';'.join(gaps)])
    save('coverage.csv',['ticker','scope','frequency','metric','unit','first','last','observations','gaps_within_series'],coverage)
    print(len(series),'series;',len(set(r[0] for r in records)),'tickers')
