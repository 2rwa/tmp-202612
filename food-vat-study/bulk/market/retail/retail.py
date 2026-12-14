#!/usr/bin/env python3
"""Extract factual national retail/service baselines (Python 3.10+, pdftotext)."""
import argparse, csv, hashlib, re, subprocess, sys, time, unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from urllib.request import Request, HTTPRedirectHandler, build_opener

JF="https://www.jfnet.or.jp/industry_report/"
SM="https://www.super.or.jp/?page_id=2646"
HOSTS={"www.jfnet.or.jp","www.super.or.jp"}
MONTH=r"20\d{2}-(?:0[1-9]|1[0-2])"
SECTIONS=[
 ("whole","", "全体"), ("fast_food","", "合計"), ("fast_food","western","洋風"),
 ("fast_food","japanese","和風"), ("fast_food","noodles","麺類"),
 ("fast_food","rice_rotating_sushi","持ち帰り米飯/回転寿司"), ("fast_food","other","その他"),
 ("family","", "合計"), ("family","western","洋風"), ("family","japanese","和風"),
 ("family","chinese","中華"), ("family","yakiniku","焼き肉"), ("pub_izakaya","", "合計"),
 ("pub_izakaya","beer_hall","パブ・ビアホール"), ("pub_izakaya","izakaya","居酒屋"),
 ("dinner","", "ディナーレストラン(計)"), ("cafe","", "喫茶(計)"),("other","", "その他(計)"),
]
PRODUCTS={"総売上高":"total","食品合計":"total_food","生鮮3部門合計":"fresh",
          "青果":"fruit_veg","水産":"seafood","畜産":"meat","惣菜":"deli","日配":"daily",
          "一般食品":"grocery","非食品":"nonfood","その他":"other"}

def txt(s): return unicodedata.normalize("NFKC",s)
def require(ok, detail):
    if not ok: raise ValueError(detail)
def digest(b): return hashlib.sha256(b).hexdigest()
def write(path, headers, data):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(headers.split()); w.writerows(data)
def check(u):
    p=urlsplit(u)
    require(p.scheme=='https' and p.netloc in HOSTS and not p.fragment, "unexpected source URL "+u)
class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        check(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(u,p,offline):
    check(u)
    if p.is_file(): return p.read_bytes()
    if offline: raise FileNotFoundError(str(p))
    time.sleep(0.35)
    q=Request(u,headers={"User-Agent":"PublicStatisticsResearch/1.0","Accept-Encoding":"identity"})
    for n in range(2):
        try:
            with build_opener(OfficialRedirect).open(q,timeout=32) as r:
                maximum=8<<20; x=r.read(maximum+1)
                require(len(x)<=maximum,"response too large")
                require(x.startswith(b'%PDF-') if p.suffix=='.pdf' else b'</html>' in x.lower(),
                        "unexpected response format")
            tmp=p.with_suffix('.part'); tmp.write_bytes(x); tmp.replace(p)
            return x
        except OSError:
            if n: raise
            time.sleep(1.5)
class Links(HTMLParser):
    def __init__(self): super().__init__(); self.a=[]; self.url=None
    def handle_starttag(self,tag,attrs):
        if tag=='a': self.url=dict(attrs).get('href'); self.p=[]
    def handle_data(self,d):
        if self.url:self.p.append(d)
    def handle_endtag(self,tag):
        if tag=='a' and self.url:self.a.append((self.url,txt("".join(self.p)).strip()));self.url=None
def index(url,cache,name,offline):
    p=Links(); p.feed(fetch(url,cache/name,offline).decode('utf-8')); return p.a
def parse_period(y,m): return f'{int(y):04d}-{int(m):02d}'
def prev_month(p):
    y,m=map(int,p.split('-'));return parse_period(y, m-1) if m>1 else parse_period(y-1,12)
def discover(start,end,cache,offline):
    docs={}
    sm=index(SM,cache,'super.html',offline)
    for url,t in sm:
        if 'スーパーマーケット販売統計調査' not in t or not url.endswith('.pdf'):continue
        m=re.search(r'(20\d\d)年\s*(\d\d?)月\s*実績\s*速報',t)
        if not m: continue
        p=parse_period(*m.groups())
        if start<=p<=end or start<=prev_month(p)<=end:
            k=('supermarket',p)
            require(k not in docs, f'duplicate official listing {k}')
            docs[k]=(urljoin(SM,url),SM)
    for y in range(int(start[:4]),int(end[:4])+1):
        for page_no in (1,2):
            ix=JF+('' if page_no==1 else f'page/{page_no}/')+f'?c=29&y={y}'
            links=index(ix,cache,f'jf-monthly-{y}-{page_no}.html',offline)
            for url,a in links:
                m=re.search(r'/getujidata-(20\d{2})-(\d{1,2})(?:-\d+)?\.pdf$',url)
                if not m: continue
                p=parse_period(*m.groups())
                if int(p[:4])==y and start<=p<=end:
                    k=('foodservice',p)
                    require(k not in docs, f'duplicate official listing {k}')
                    docs[k]=(urljoin(JF,url),ix)
            if not any(f'/page/2/?c=29&y={y}' in url for url,t in links): break
    return [(*k,*v) for k,v in sorted(docs.items())]
def parse_foodservice(pages, period):
    y,m=map(int,period.split('-'))
    require(re.search(rf'{y}年[\s　]*(?:0?{m})月度',pages[0]),f'JF report period mismatch {period}')
    candidates=[]
    for pno,page in enumerate(pages,1):
        if not ('全店データ' in page and '事業社数' in page and '客単価' in page): continue
        entries=[]
        for s in page.splitlines():
            ns=list(re.finditer(r'\(\s*N\s*=\s*([\d,]+)\s*\)',s,flags=re.I))
            percentages=re.findall(r'\b(\d{1,3}\.\d)\s*%',s)
            if len(ns)==2 and len(percentages)==4:
                entries.append((s[:ns[0].start()],*[int(x.group(1).replace(',','')) for x in ns],*percentages))
        if len(entries)==18:candidates.append((pno,entries))
    require(len(candidates)==1, f'JF main table missing or ambiguous {period}, got {[len(z[1]) for z in candidates]}')
    pno,rows=candidates[0]
    for (family,spec,label),(raw_label,*v) in zip(SECTIONS,rows,strict=True):
        raw_label=re.sub(r'\s+','',raw_label)
        if label not in raw_label and '合計'!=label and label not in ('麺類','パブ・ビアホール'):
            raise ValueError(f'JF table order differs {period}: {raw_label} expected {label}')
        # Some rows with letters split across lines have no label on the numeric line.
        check_deviation=abs(Decimal(v[2])-(Decimal(v[4])*Decimal(v[5])/100))
        require(check_deviation<Decimal('0.30'),f'JF sales/customers/average check {period} {family}/{spec}: {check_deviation}')
        yield (period,family,spec,*v,pno)
def parse_supermarkets(pages, pubmonth):
    result={}
    pv=prev_month(pubmonth)
    for pno,page in enumerate(pages,1):
        m=re.search(r'(20\d\d)\s*年\s*(\d\d?)\s*月\s*実績\s*(速報|確報)\s*版',page)
        if not m or '全店売上高' not in page or '構成比' not in page or not re.search(r'総\s*売\s*上\s*高',page): continue
        period=parse_period(*m.groups()[:2]); status={'速報':'preliminary','確報':'final'}[m[3]]
        expected=pubmonth if status=='preliminary' else pv
        if period!=expected:continue
        rows={}
        for s in page.splitlines():
            s=s.strip().replace('％','%')
            n=re.fullmatch(r'([^\d]+?(?:3[^\d]+)?)\s+(\d[\d,]*)\s+(\d+\.\d)%\s+(\d+\.\d)%\s+(\d+\.\d)%',s)
            if not n:continue
            k=PRODUCTS.get(re.sub(r'\s+','',n[1]))
            if not k or k in rows:continue
            rows[k]=(int(n[2].replace(',','')),n[3],n[4],n[5])
        required=set(PRODUCTS.values())-{'other'}
        require(required<=set(rows),f'SM missing rows {period} {status}: {required-set(rows)}')
        def total(k):return rows[k][0]
        require(abs(total('fresh')-sum(total(j) for j in ['fruit_veg','seafood','meat']))<=3, f'SM fresh sum {period}')
        require(abs(total('total_food')-sum(total(j) for j in ['fresh','daily','grocery','deli']))<=3, f'SM food sum {period}')
        lo=abs(total('total')-sum(total(j) for j in ('total_food','nonfood','other') if j in rows))
        require('other' not in rows or lo<=max(3,total('total')/10000), f'SM all sum {period}')
        require(status not in result,f'SM duplicate vintage {period} {status}')
        result[status]=[(period,status,k,*v,pno) for k,v in rows.items()]
    require(set(result)=={'preliminary','final'},f'SM vintage missing {pubmonth}: {result.keys()}')
    return [r for v in result.values() for r in v]
def work(rec,cache,offline):
    src,period,url,index_url=rec
    p=cache/(src+'-'+period+'.pdf'); ba=b''
    try:
        ba=fetch(url,p,offline)
        raw=subprocess.run(['pdftotext','-layout',str(p),'-'],check=True,capture_output=True,timeout=25).stdout
        pages=[txt(k) for k in raw.decode('utf-8').split('\f')]
        rows=list(parse_foodservice(pages,period) if src=='foodservice' else parse_supermarkets(pages,period))
        return rec,len(ba),digest(ba),rows,''
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        return rec,len(ba),digest(ba) if ba else '',[],str(e)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--from-month',default='2025-01')
    ap.add_argument('--to-month',default='2026-10')
    ap.add_argument('--workers',type=int,choices=[1,2,3,4],default=3)
    ap.add_argument('--cache',type=Path,default=Path('raw'))
    ap.add_argument('--out',type=Path,default=Path('data'))
    ap.add_argument('--offline',action='store_true')
    ap.add_argument('--manifest',type=Path,help='optionally replay known source list instead of rediscovery')
    a=ap.parse_args()
    require(re.fullmatch(MONTH,a.from_month) and re.fullmatch(MONTH,a.to_month) and a.from_month<=a.to_month,'date')
    a.cache.mkdir(parents=True,exist_ok=True); a.out.mkdir(parents=True,exist_ok=True)
    expected={}
    if a.manifest:
        with a.manifest.open(encoding='utf-8-sig',newline='') as f:
            docs=[]
            for row in csv.DictReader(f):
                key=tuple(row[k] for k in ['series','run_month','url','index_url'])
                require(key not in expected,'duplicate source in manifest')
                expected[key]=row.get('sha256','')
                docs.append(key)
    else:docs=discover(a.from_month,a.to_month,a.cache,a.offline)
    require(len(docs)>0,'no publication links from official lists')
    wrk=[]
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for result in pool.map(lambda r:work(r,a.cache,a.offline),docs):
            rec,n,sha,rows,error=result
            if error:print(rec[0],rec[1],error,file=sys.stderr,flush=True)
            wrk.append(result)
    jf=[]; sm=[]; info=[]
    for (series,p,u,ix),n,h,rows,err in wrk:
        wanted=expected.get((series,p,u,ix),'')
        if not err and wanted and wanted!=h:
            err='source SHA-256 differs from manifest'
            rows=[]
            print(series,p,err,file=sys.stderr)
        info.append((series,p,u,ix,n,h,len(rows),'failed' if err else 'ok',err))
        if series=='foodservice':jf.extend([(*r,u) for r in rows])
        else:sm.extend([(*r,u) for r in rows if a.from_month<=r[0]<=a.to_month])
    jf.sort();sm.sort()
    counts=Counter((r[0],r[1],r[2]) for r in sm)
    require(max(counts.values(),default=0)<=1, 'duplicate supermarket period/outlet/vintage')
    chosen={}
    for r in sm:
        k=(r[0],r[2])
        if k not in chosen or r[1]=='final':chosen[k]=r
    smcols='month vintage product_group all_store_10000jpy share_pct all_store_yoy_100 comparable_store_yoy_100 pdf_page source_url'
    write(a.out/'foodservice-monthly.csv','month outlet_group subtype companies_reported stores_reported sales_yoy_100 stores_yoy_100 customers_yoy_100 ticket_yoy_100 pdf_page source_url',jf)
    write(a.out/'supermarket-vintages.csv',smcols,sm)
    write(a.out/'supermarket-monthly.csv',smcols,[chosen[k] for k in sorted(chosen)])
    write(a.out/'retail-sources.csv','series run_month url index_url bytes sha256 rows status error',info)
    warnings=[]
    y,m=map(int,a.from_month.split('-'))
    jm={r[0] for r in jf}; smm={r[0] for r in sm}
    while (p:=parse_period(y,m))<=a.to_month:
        for label,good in [('foodservice',jm),('supermarket',smm)]:
            if p not in good:warnings.append((label,p,'no matching extracted monthly report'))
        y,m=(y+1,1) if m==12 else (y,m+1)
    write(a.out/'coverage-gaps.csv','series month issue',warnings)
    print(f'official PDFs {len(wrk)}; accepted {sum(i[-2]=='ok' for i in info)}; jfa rows {len(jf)}; '
          f'supermarket {len(chosen)} distinct month/category rows ({len(sm)} vintage rows); gaps {len(warnings)}')
    return int(bool(warnings or any(i[-1] for i in info)))
if __name__=='__main__': raise SystemExit(main())
