#!/usr/bin/env python3
"""e-Stat: downloadable sources to analysis-ready files (openpyxl, xlrd).
python3 normalize_domestic.py --cache raw --out out
Input: <statInfId>.dat or .xlsx; --fetch retrieves missing source files directly.
"""
import csv, hashlib, io, itertools, argparse, re, time
from pathlib import Path
from urllib.request import urlopen
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

ap = argparse.ArgumentParser()
ap.add_argument('--cache', default='raw', type=Path)
ap.add_argument('--out', default='out', type=Path)
ap.add_argument('--fetch', action='store_true')
opt = ap.parse_args()
for p in (opt.cache,opt.out): p.mkdir(exist_ok=True,parents=True)
sources,inventory = [],[]
base = 'https://www.e-stat.go.jp/stat-search/file-download?statInfId={}&fileKind=0'

def book(code):
    if isinstance(code,int): code='00004004%04d'%code
    path=opt.cache/(code+'.dat')
    if not path.exists() and path.with_suffix('.xlsx').exists(): path=path.with_suffix('.xlsx')
    if not path.exists() and opt.fetch:
        with urlopen(base.format(code),timeout=120) as r: b=r.read(32*1024**2+1)
        if len(b)>32*1024**2 or not b.startswith((b'PK',b'\xd0\xcf\x11\xe0')): raise ValueError(code)
        path.write_bytes(b)
        time.sleep(1)
    b=path.read_bytes()
    if b.startswith(b'\xd0\xcf'):
        import xlrd
        w=xlrd.open_workbook(file_contents=b)
        sources.append([code,base.format(code),len(b),hashlib.sha256(b).hexdigest(),w.nsheets])
        return w
    w=load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    sources.append([code,base.format(code),len(b),hashlib.sha256(b).hexdigest(),len(w.sheetnames)])
    return w

def write(name,head,rows,meta,source,unit):
    dest=opt.out/(name+'.csv')
    nr=obs=nonzero=0
    assert len(head)==len(set(head))
    with dest.open('w',encoding='utf-8',newline='') as f:
        cw=csv.writer(f,lineterminator='\n')
        cw.writerow(head)
        for row in rows:
            assert len(row)==len(head),(name,row)
            cw.writerow([format(t,'.15g') if isinstance(t,float) else t for t in row])
            nr+=1
            for t in row[meta:]:
                if isinstance(t,(int,float)):
                    obs+=1
                    if t != 0: nonzero+=1
    assert nr>0
    print(name,nr,obs,nonzero,flush=True)
    inventory.append([dest.name,nr,obs,nonzero,unit,source,hashlib.sha256(dest.read_bytes()).hexdigest()])

def stats_file(name,head,rows):
    with (opt.out/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        cw=csv.writer(f,lineterminator='\n')
        cw.writerow(head)
        cw.writerows(rows)

def clean(s): return str(s).strip()
def farm():
    code='000040419961'
    w=book(code)
    dic=[]
    for sheet,name,unit in [('1(2)ｱ','produce-index','2020=100'),('2(2)ｱ','inputs-index','2020=100'),
                            ('1(3)','produce-yen','JPY'),('2(3)','inputs-yen','JPY')]:
        s=next(t for t in w if t.title.startswith(sheet))
        d=list(s.values)
        lev=next(i for i,r in enumerate(d) if r[5]=='階層')
        h=next(i for i,r in enumerate(d) if r[2]=='時間軸コード')
        keys=[]
        for j in range(6,len(d[h])):
            if not d[lev+1][j]:continue
            letter=get_column_letter(j+1)
            keys.append((j,letter))
            labels=list(dict.fromkeys(clean(r[j]) for r in d[lev+1:h-2] if r[j]))
            dic.append(['farm-'+name+'.csv',letter,s.title,d[lev][j],'/'.join(labels),d[h-2][j],d[h-1][j],unit])
        rows=[]
        for q,r in enumerate(d[h+1:],h+2):
            if not r[2]:continue
            tc=clean(r[2])
            assert re.fullmatch(r'\d{10}',tc),(s.title,q,tc)
            period=tc[:4]+(('-'+tc[-2:]) if r[1]=='月' else ('年度' if '年度' in r[3] else '年'))
            rows.append([q,tc,r[0],r[1],period,r[3],*[r[j] for j,k in keys]])
        assert len({r[1] for r in rows})==len(rows)
        write('farm-'+name,['excel_row','time_code','status','period_type','period','period_ja',*[k for j,k in keys]],rows,6,code,unit)
    stats_file('farm-key',['file','column','sheet','level','category_path','grade','quantity_unit','value_unit'],dic)

def freight():
    dw = list(book(991).worksheets[0].values)
    dc = list(book(992).worksheets[0].values)
    modes = [clean(k) for k in dw[3][2:]]
    assert dw[3]==dc[3] and len(modes)==17
    items = [clean(r[1]) for r in dw[5:]]
    classes = {clean(r[1]):clean(r[0]) for r in dw[5:]}
    assert len(items)==len(classes)==95
    assert abs(dw[6][-1]-130265.3774)<0.001 and abs(dw[6][16]-0.114)<0.001
    for w in (dw,dc):
        assert [clean(r[1]) for r in w[5:]]==items
        for row in w[5:]:
            assert abs(row[11]-sum(row[j] for j in (5,9,10)))<0.001
            assert abs(row[-1]-sum(row[j] for j in (4,11,15,16,17)))<0.001
    write('freight-national-3d',['unit','class','item',*modes],
          ([u,clean(r[0]),clean(r[1]),*r[2:]] for u,d in [('t',dw),('shipments',dc)] for r in d[5:]),3,'000040040991;000040040992','t or shipments, 3 days')
    prefs=None
    for n,unit,ref in [(1178,'t',dw),(1179,'shipments',dc)]:
        d=list(book(n).worksheets[0].values)
        assert [clean(i) for i in d[1][1::17]]==items
        assert [clean(i) for i in d[4][1:]]==modes*95
        if prefs is None:prefs=[clean(r[0]) for r in d[6:53]]
        assert [clean(r[0]) for r in d[6:53]]==prefs
        assert len(prefs)==47 and prefs[0]=='北海道' and prefs[-1]=='沖縄県'
        assert all(abs(t-r)<.001 for t,r in zip(d[53][1:],itertools.chain.from_iterable(r[2:] for r in ref[5:]),strict=True))
        write('freight-origin-item-3d-'+unit,['origin','class','item',*modes],
              ([clean(r[0]),classes[item],item,*r[1+17*j:18+17*j]] for r in d[6:53] for j,item in enumerate(items)),3,'00004004%04d'%n,unit+', 3 days')
    def mat(s,unit='（トン）'):
        r=list(s.values)
        assert r[1][0]=='着都道府県' and list(r[1][1:48])==prefs
        assert r[2][0]=='発都道府県' and r[2][1]==unit
        assert [d[0] for d in r[3:50]]==prefs and r[50][0]=='合計'
        return [list(d[1:48]) for d in r[3:50]],r[50][48]
    # All class-by-item panels share the same origin × destination ordering.
    w=book(1153)
    assert w.sheetnames==[i for i in items if '小計' not in i and i!='合計']
    def rows():
        for s in w:
            m,t=mat(s)
            assert abs(t-dw[5+items.index(s.title)][-1])<0.001,(s.title,t)
            for pref,r in zip(prefs,m):
                yield [classes[s.title],s.title,pref,*r]
    write('freight-od-item-3d-t',['class','item','origin',*prefs],rows(),3,'000040041153','t, 3 days')
    for n,u,attr,period in [(997,'t','class','annual'),(1152,'shipments','class','3d'),(996,'t','mode','3d')]:
        w=book(n)
        def rows():
            for s in w:
                m,t=mat(s,'（トン）' if u=='t' else '（件）')
                for pref,r in zip(prefs,m):yield [s.title,pref,*r]
        write('freight-od-'+attr+'-'+period+'-'+u,[attr,'origin',*prefs],rows(),2,'00004004%04d'%n,u+', '+period)
    def cube():
        for n,mode in enumerate(modes,1502):
            w=book(n)
            assert len(w.sheetnames)==9
            for s in w:
                assert '代表輸送機関：'+mode+'－' in s['A1'].value,(mode,s['A1'].value)
                m,t=mat(s)
                for pref,r in zip(prefs,m): yield [mode,s.title,pref,*r]
    write('freight-od-mode-class-3d-t',['mode','class','origin',*prefs],cube(),3,'000040041502..000040041518','t, 3 days')

def production():
    code='000040426619'
    s=book(code).sheet_by_index(0)
    assert s.ncols==29 and s.cell_value(3,0)=='全国'
    assert s.row_values(8)[1:]==['億円']*27+['％']
    heads='農業総産出額 耕種計 米 麦類 雑穀 豆類 いも類 野菜小計 果菜類 葉茎菜類 根菜類 果実 花き 工芸農作物 その他作物 畜産計 肉用牛 乳用牛 生乳 豚 鶏 鶏卵 ブロイラー 養蚕 その他畜産物 加工農産物 生産農業所得 生産農業所得割合_pct'.split()
    rows=[]
    for i in range(9,s.nrows):
        r=s.row_values(i)
        yr=re.search(r'\((\d{4})\)',r[0])
        if yr:rows.append([int(yr[1]),i+1,*[x.strip() if isinstance(x,str) else x for x in r[1:]]])
    assert [r[0] for r in rows]==list(range(1955,2025)) and rows[-1][-2]==39649
    write('farm-output-national',['year','excel_row',*heads],rows,2,code,'JPY 100 million except pct')

farm()
production()
freight()
stats_file('domestic-raw',['statInfId','url','bytes','sha256','sheet_count'],sources)
stats_file('domestic-inventory',['file','rows','numeric_cells','nonzero_numeric','unit','statInfId','sha256'],inventory)
