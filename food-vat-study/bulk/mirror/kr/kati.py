#!/usr/bin/env python3
"""Download only the public KATI monthly product table, export, Japan. No login."""
from pathlib import Path
from urllib import request,parse,error
from decimal import Decimal
from datetime import datetime,timezone
import re,csv,hashlib,json,time,argparse,sys
URL='https://www.kati.net/statistics/monthlyPerformanceByProduct.do'
BASE=Path(__file__).resolve().parent
def params(t):
    return {'ieStandard':'E','useTodt':'','productType':'P','nationSearchType':'4',
            'nations':','.join(str(ord(c)) for c in 'JP'),'basisYear':t[:4],'basisMonth':t[4:],
            'basisYearMonth':t,'period':'2','showComparisonBasisMonth':'true','unit':'Kg',
            'productRowEnabled':'true','classification':'0','comCnt':'1'}
def get(t,folder,offline):
    p=folder/(t+'.html')
    if p.exists():return p
    if offline:raise ValueError('no cache')
    time.sleep(1.25)
    with request.urlopen(URL,parse.urlencode(params(t)).encode(),timeout=55) as f:
        payload=f.read(5*1024*1024)
    if len(payload)>=5*1024*1024:raise ValueError('size limit')
    decode(t,payload)
    p.write_bytes(payload)
    return p
def num(x):
    z=Decimal(x.replace(',',''))
    if not z.is_finite() or z<0:raise ValueError('amount')
    return z
def decode(t,payload):
    html=payload.decode('utf8')
    if re.findall(r'name="nations" value="([A-Z]{2})"',html)!=['JP'] or f'name="basisYearMonth" type="hidden" value="{t}"' not in html or 'value="Kg" checked="checked"' not in html or 'value="E" checked="checked"' not in html:raise ValueError('query mismatch')
    text=next((x for x in html.splitlines() if 'var data = [{id: ' in x),'')
    rows=[dict(re.findall(r'(\w+): "([^"]*)"',x)) for x in re.findall(r'\{([^{}]+)\}',text)]
    if len(rows)<2 or len(rows)!=text.count('{id:') or rows[0]['agname']!='농수산식품-계':raise ValueError('invalid table')
    if len(set(x['hscd'] for x in rows))!=len(rows):raise ValueError('duplicate HSK')
    for x in rows[1:]:
        if not re.fullmatch('[0-9]{10}',x['hscd']) or x['fdnf'] not in ('식품','비식품'):raise ValueError('classification')
    summary=[];out={}
    for suffix,period in [('_m',t),('_y1_m',str(int(t)-100))]:
        date=period[:4]+'-'+period[4:]
        key1='e_cur_amt'+suffix;key2='e_cur_wgt'+suffix
        v=sum(num(x[key1]) for x in rows[1:]);w=sum(num(x[key2]) for x in rows[1:])
        dv=v-num(rows[0][key1]);dw=w-num(rows[0][key2])
        if dv!=0 or abs(dw)>Decimal('0.05')*len(rows):raise ValueError('check totals')
        summary.append((date,t,len(rows)-1,v,dv,w,dw))
        for x in rows[1:]:
            k=x['hscd'];v=num(x[key1]);w=num(x[key2])
            out[date,k]=[date,'KOR','JPN','X',k,k[:6],x['agcd'],x['agname'],x['fdnf'],v,w,round(v/w,6) if w else '',t]
    return out,summary
def write(p,header,rows):
    with p.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(rows)
def combine(out,files):
    result={};audit=[];sources=[];actual=set()
    for t,p in sorted(files.items(),reverse=True):
        d=p.read_bytes();rows,summary=decode(t,d)
        sources.append([t,URL,parse.urlencode(params(t)),datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat(),hashlib.sha256(d).hexdigest(),len(rows)//2])
        for info in summary:
            m=info[0]
            if m in actual:continue
            audit.append(info);actual.add(m)
            result.update({key:row for key,row in rows.items() if key[0]==m})
    write(out/'kati-hsk.csv','month reporter partner flow hsk10 hs6 ag_code name_ko kati_class fob_usd net_kg fob_usd_kg source_month',[result[k] for k in sorted(result)])
    write(out/'kati-qa.csv','month source_month hsk_count detail_usd detail_minus_total_usd detail_kg detail_minus_total_kg',sorted(audit))
    write(out/'kati-manifest.csv','source_month source_url post_form accessed_utc html_sha256 hsk_count',sources)
    print('months',len(actual),'rows',len(result),'nonzero USD',sum(row[9]>0 for row in result.values()),flush=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=BASE/'private'/'kati')
    p.add_argument('--months',default='202610,202609,202608,202607,202606,202605,202604,202603,202602,202601,202512,202511,202410,202409,202408,202407,202406,202405,202404,202403,202402,202401')
    p.add_argument('--offline',action='store_true')
    a=p.parse_args();raw=a.out/'raw';raw.mkdir(exist_ok=True,parents=True);files={};errors=[]
    for t in dict.fromkeys(a.months.split(',')):
        if not re.fullmatch(r'20[0-9]{2}(0[1-9]|1[0-2])',t):raise ValueError('yyyymm')
        try:
            f=get(t,raw,a.offline);rows,qa=decode(t,f.read_bytes());files[t]=f
            print(qa,flush=True)
        except Exception as e:
            print(t,str(e),flush=True);errors.append(t)
            if len(errors)>=2 or getattr(e,'code',None) in (401,403,429):break
    if files:combine(a.out,files)
    if errors:sys.exit(1)
if __name__=='__main__':main()
