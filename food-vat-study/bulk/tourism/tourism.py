#!/usr/bin/env python3
"""Normalize published JTA/JNTO workbooks (Python 3.10+, openpyxl and xlrd)."""
import argparse, csv, hashlib, io, re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
import xlrd

ML='https://www.mlit.go.jp/kankocho/content/'
JN='https://www.jnto.go.jp/statistics/data/_files/20261118_1615-5.xlsx'
SP={'2025-Q3':'002025520.xls','2025-Q4':'002025521.xls','2026-Q1':'002025522.xlsx',
    '2026-Q2':'002025524.xlsx','2026-Q3':'002027756.xlsx'}
LODG={'002048265.xlsx':'prefecture_lodging_timeseries','002048264.xlsx':'2026-09_second_preliminary',
      '002048262.xlsx':'2026-10_first_preliminary'}
SRC={v:(ML+v,'spending_and_refund_'+q) for q,v in SP.items()}
SRC.update({v:(ML+v,s) for v,s in LODG.items()})
SRC['jnto-oct.xlsx']=(JN,'jnto_2026-11-18_visitors')
TOP=['宿泊費','飲食費','交通費','娯楽等サービス費','買物代','その他']

def put(path, header, rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(header.split()); w.writerows(rows)

def get(src,p,offline):
    if not p.exists():
        if offline:raise FileNotFoundError(p)
        with urlopen(src,timeout=40) as r:
            if urlsplit(r.geturl()).netloc not in {'www.mlit.go.jp','www.jnto.go.jp'}:
                raise ValueError('unexpected redirect')
            data=r.read((12<<20)+1)
        if len(data)>12<<20 or not data.startswith((b'PK',b'\xd0\xcf\x11\xe0')):
            raise ValueError('invalid archive file')
        p.write_bytes(data)
    return p.read_bytes()

def openbook(p):
    return xlrd.open_workbook(file_contents=p,on_demand=True) if p.startswith(b'\xd0\xcf') else load_workbook(io.BytesIO(p),read_only=True,data_only=True)
def matrix(w,key):
    if hasattr(w,'sheet_by_name'):
        s=w.sheet_by_name(key)
        return [s.row_values(i) for i in range(s.nrows)]
    return list(w[key].values)
def clean(v):return str(v).replace('\u3000',' ').replace('･','・').strip() if v is not None else ''
def number(v):return isinstance(v,(int,float)) and not isinstance(v,bool)
def num(v):return v if number(v) else ''
def cell(r,c):return get_column_letter(c+1)+str(r+1)
def verify(c,msg):
    if not c:raise ValueError(msg)

def spending(w,period,src):
    rows=matrix(w,'参考2')
    head=clean(rows[3][1])
    year,q=period.split('-Q')
    quarter={'1':'1-3','2':'4-6','3':'7-9','4':'10-12'}[q]
    verify(f'{year}年{quarter}月期' in head,head)
    vintage='final' if '確報' in head else 'first_preliminary' if '1次速報' in head else 'second_preliminary'
    verify('パッケージツアー参加費内訳含む' in clean(rows[1][1]),'wrong expenditure table')
    fields=[(j,clean(v)) for j,v in enumerate(rows[4]) if j>=4 and clean(v)]
    verify(len(fields)==(22 if year=="2025" else 25) and fields[0][1]=='全国籍・地域','unexpected countries')
    sums=defaultdict(float)
    overall={}
    spends=[]
    for i,r in enumerate(rows[6:],6):
        parent,detail=clean(r[2]),clean(r[3])
        label=detail or parent or ('旅行消費総額' if i==6 else '')
        if not label:continue
        layer='total' if i==6 else 'detail' if detail else 'major'
        for j,country in fields:
            v,share=num(r[j]),num(r[j+1])
            if v!='':
                verify(v>=0 and number(share) and 0<=share<=100,'invalid amount/share')
                if i==6: overall[country]=v
                if layer=='major' and label in TOP: sums[country]+=v
            spends.append((period,vintage,country,layer,label,v,share,'参考2',cell(i,j),src))
    for c,t in overall.items():
        verify(abs(sums[c]-t)<0.01,(period,c,sums[c],t))
    rr=matrix(w,'表5-1')
    verify(clean(rr[3][1])==head,'refund period mismatch')
    verify(fields==[(j,clean(v)) for j,v in enumerate(rr[4]) if j>=4 and clean(v)],'refund market mismatch')
    refs=[]
    for i,r in enumerate(rr[6:],6):
        label=clean(r[2]) or clean(r[1])
        if not label:continue
        measure=('mean_tax_excluded_jpy_for_claimants' if '購入総額' in label
                 else 'tax_free_any' if '実施率' in label
                 else 'all_respondents' if i==6
                 else 'no_procedure' if label=='消費税免税手続きをしていない'
                 else 'self_reported_item_or_reason')
        unit='JPY' if measure.startswith('mean_') else 'pct'
        for j,country in fields:
            n,x=num(r[j]),num(r[j+1])
            verify(x=='' or x>=0 and (unit=='JPY' or x<=100.01),(period,label,country))
            refs.append((period,vintage,country,measure,label,n,x,unit,'表5-1',cell(i,j+1),src))
    for j,country in fields:
        n0,num_any,nno=[num(rr[i][j]) for i in (6,7,24)]
        if all(number(v) for v in (n0,num_any,nno)):
            verify(n0==num_any+nno,(period,country,'respondents partition'))
            ra,rn=[num(rr[i][j+1]) for i in (7,24)]
            if number(ra) and number(rn):verify(abs(ra+rn-100)<1e-3,(period,country,'weighted partition'))
    return spends,refs

def era(t):
    m=re.fullmatch(r'(平成|令和)(\d+|元)年',str(t)); verify(m,t)
    return {'平成':1988,'令和':2018}[m[1]]+(1 if m[2]=='元' else int(m[2]))
def area(t):
    n=''.join(clean(t).split())
    if n=='全国':return '00',n
    m=re.fullmatch(r'(\d\d)(.+)',n)
    return m.groups() if m else (None,None)
def lodging(w,src):
    out=[]
    cross=defaultdict(dict)
    for k,nat in [('1','all'),('2','japanese'),('3','nonresident_foreigners')]:
        for sh,scheme in [(f'旧{k}-2','employees_pre_2026'),(f'{k}-1','rooms_2026_onwards')]:
            rows=matrix(w,sh)
            y=None;months=[]
            for j in range(1,len(rows[3])):
                if rows[2][j]: y=era(rows[2][j])
                if (m:=re.fullmatch(r'(\d\d?)月',str(rows[3][j]))):
                    months.append((j,f'{y}-{int(m[1]):02d}'))
            verify(len(months)==(180 if sh.startswith('旧') else 12),sh)
            areas=set()
            for i,r in enumerate(rows[4:],4):
                code,reg=area(r[0])
                if code is None:continue
                areas.add(code)
                for j,p in months:
                    v=num(r[j])
                    if v=='':
                        if p<'2026-10':out.append((p,code,reg,nat,'',scheme,sh,cell(i,j),src))
                        continue
                    verify(v>=0 and int(v)==v,(sh,p,code))
                    out.append((p,code,reg,nat,int(v),scheme,sh,cell(i,j),src))
                    cross[(p,code)][nat]=v
            verify(areas=={f'{i:02d}' for i in range(48)},(sh,areas))
    checked=0
    for key,r in cross.items():
        if key[0]>='2026-01' and len(r)==3:
            verify(abs(r['all']-r['japanese']-r['nonresident_foreigners'])<=20,(key,r))
            checked+=1
    verify(checked==432,checked)
    return out

def detail_pref(w,src):
    rows=matrix(w,'第4表(9月)')
    verify('令和8年9月' in clean(rows[6][0]),'unexpected prefecture month')
    out=[]
    for i,r in enumerate(rows[6:],6):
        code,reg=('00','全国') if i==6 else area(r[0])
        if code is None:continue
        for prefix,start in [('all',1),('nonresident_foreigners',8)]:
            for j in range(start,start+7):
                label='全宿泊施設' if j==start else clean(rows[4][j]).replace('\n','')
                if label:
                    out.append(('2026-09',code,reg,prefix,label,num(r[j]),'第4表(9月)',cell(i,j),src))
    verify(len(out)==48*14,len(out))
    return out

def october(w,src):
    sh='第1表(10月)';r=matrix(w,sh)[6]
    verify(r[:3]==('令和8年10月',56839400,16267180),r[:3])
    n=[]
    for j,k in [(1,'all'),(2,'nonresident_foreigners')]:n.append(('2026-10','00','全国',k,r[j],'first_preliminary',sh,cell(6,j),src))
    return n
def arrivals(w,src):
    out=[]
    for k in [str(y) for y in range(2019,2027)]:
        s=w[k]
        h=next(s.iter_rows(min_row=4,max_row=4,values_only=True))
        month_cols=[(int(m[1]),j) for j,v in enumerate(h) if (m:=re.fullmatch(r'(\d{1,2})月',str(v)))]
        verify([k for k,_ in month_cols]==list(range(1,13)),(k,h))
        for idx,row in enumerate(s.iter_rows(min_row=5,max_row=58,max_col=month_cols[-1][1]+2),5):
            label=clean(row[0].value)
            if not label and month_cols[0][1]>1: label=clean(row[1].value)
            if label.startswith(('注','＊')): continue
            if not label: continue
            level='total' if label=='総数' else 'region_total' if label.endswith('計') or label in ('中東地域','北欧地域') else 'market'
            for mo,j in month_cols:
                c=row[j];val=num(c.value);yoy=num(row[j+1].value)
                if val=='':continue
                verify(int(val)==val and val>=0,(k,idx,mo,val))
                stage='estimate' if c.font.i else 'non_estimate_in_published_workbook'
                out.append((f'{k}-{mo:02d}',label,level,int(val),yoy,stage,k,cell(idx-1,j),src))
    verify(any(x[:6]==('2026-10','総数','total',3912500,0.41000645703709254,'estimate') for x in out),'JNTO Oct consensus check')
    return out

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--cache',type=Path,default=Path('raw')); a.add_argument('--out',type=Path,default=Path('data'))
    a.add_argument('--offline',action='store_true')
    x=a.parse_args()
    x.cache.mkdir(parents=True,exist_ok=True); x.out.mkdir(parents=True,exist_ok=True)
    wb={}; mm=[]
    for p,(url,label) in SRC.items():
        b=get(url,x.cache/p,x.offline)
        wb[p]=openbook(b);mm.append((p,label,len(b),hashlib.sha256(b).hexdigest(),url))
    ss=[];ff=[]
    for q,p in SP.items():s,f=spending(wb[p],q,SRC[p][0]);ss+=s;ff+=f
    outs=[
    ('inbound-spending-quarter.csv','quarter vintage market category_level category yen_per_general_visitor share_pct sheet cell source_url',ss),
    ('inbound-taxfree-quarter.csv','quarter vintage market measure item respondent_count value unit sheet cell source_url',ff),
    ('lodging-prefecture-month.csv','month pref_code prefecture group person_nights series_method sheet cell source_url',lodging(wb['002048265.xlsx'],SRC['002048265.xlsx'][0])),
    ('lodging-prefecture-detail-2026-09.csv','month pref_code prefecture group property_type person_nights sheet cell source_url',detail_pref(wb['002048264.xlsx'],SRC['002048264.xlsx'][0])),
    ('lodging-national-2026-10.csv','month pref_code prefecture group person_nights vintage sheet cell source_url',october(wb['002048262.xlsx'],SRC['002048262.xlsx'][0])),
    ('jnto-visitors-month.csv','month market level persons yoy_pct stage source_sheet cell source_url',arrivals(wb['jnto-oct.xlsx'],JN)),
    ('tourism-sources.csv','cache_name dataset bytes sha256 source_url',mm)]
    for fn,fields,rs in outs:
        put(x.out/fn,fields,rs);print(fn,len(rs),sum(1 for row in rs if '' in row))
if __name__=='__main__':main()
