#!/usr/bin/env python3
"""Normalize 47 prefectural MAFF historical workbooks, retaining missing and timing caveats.
python3 regional_output.py --manifest domestic-sources.csv --cache raw --out regional --fetch
Requires xlrd. Missing files are listed in regional-sources.csv and trigger nonzero exit.
"""
from pathlib import Path
import csv, re, argparse, hashlib, time
from urllib.request import urlopen
import xlrd

ap=argparse.ArgumentParser()
ap.add_argument('--cache',type=Path,default=Path('raw'))
ap.add_argument('--out',type=Path,default=Path('regional'))
ap.add_argument('--manifest',type=Path,default=Path('domestic-sources.csv'))
ap.add_argument('--fetch',action='store_true')
ap.add_argument('--national',type=Path,default=Path('out/farm-output-national.csv'))
opt=ap.parse_args()
opt.cache.mkdir(exist_ok=True,parents=True)
opt.out.mkdir(exist_ok=True,parents=True)
rows,sources=[],[]
header='農業産出額 耕種小計 米 麦類 雑穀 豆類 いも類 野菜 果実 花き 工芸農作物 その他作物 畜産小計 肉用牛 乳用牛 生乳 豚 鶏 鶏卵 養蚕 その他畜産物 加工農産物 生産農業所得'.split()
def tab(f,header,data):
    with (opt.out/f).open('w',encoding='utf-8',newline='') as dest:
        w=csv.writer(dest,lineterminator='\n')
        w.writerow(header)
        w.writerows(data)
def grab(sid):
    url='https://www.e-stat.go.jp/stat-search/file-download?statInfId='+sid+'&fileKind=0'
    p=opt.cache/(sid+'.dat')
    if p.with_suffix('.xls').exists() and not p.exists():p=p.with_suffix('.xls')
    if not p.exists() and opt.fetch:
        with urlopen(url,timeout=100) as r: b=r.read(2_000_001)
        if len(b)>2_000_000 or not b.startswith(b'\xd0\xcf\x11\xe0'): raise ValueError('Not .xls')
        p.write_bytes(b)
        time.sleep(1)
    return p.read_bytes()
with opt.manifest.open(encoding='utf-8-sig',newline='') as f:
    manifests=[r for r in csv.DictReader(f)if r['series']=='farm_output_prefs']
assert len(manifests)==len({x['statInfId'] for x in manifests})==47
for ix,x in enumerate(manifests,1):
    sid=x['statInfId']
    assert re.fullmatch(r'[0-9]{12}',sid)
    try:
        b=grab(sid)
    except OSError as e:
        sources.append([sid,x['title'],x['url'],'missing:'+type(e).__name__,'','','','',''])
        continue
    w=xlrd.open_workbook(file_contents=b)
    s=w.sheet_by_index(0)
    pf=s.cell_value(3,0).replace('　','').strip()
    assert pf in x['title'] and s.ncols==24 and s.row_values(8)[1:]==['億円']*23,(sid,pf)
    assert s.cell_value(6,3).strip()=='米' and s.cell_value(6,8).strip()=='野菜' and s.cell_value(4,23).strip()=='生産農業所得'
    selected=[]
    for i in range(9,s.nrows):
        r=s.row_values(i)
        year=re.search(r'\((\d{4})\)',r[0])
        if not year:continue
        selected.append([sid,pf,int(year[1]),i+1,*[j.strip() if isinstance(j,str) else int(j) if int(j)==j else j for j in r[1:]]])
    first=1973 if pf=='沖縄' else 1960
    assert [v[2] for v in selected]==list(range(first,2025)),(pf,selected[0],selected[-1])
    rows.extend(selected)
    sources.append([sid,x['title'],x['url'],'ok',first,2024,len(selected),len(b),hashlib.sha256(b).hexdigest()])
tab('regional-sources.csv',['statInfId','title','url','status','start','end','rows','bytes','sha256'],sources)
tab('farm-output-prefs.csv',['statInfId','prefecture_short','year','excel_row',*header],rows)
print(len(sources),'indexed,',sum(x[3]=='ok' for x in sources),'retrieved,',len(rows),'rows,',sum(isinstance(x,(int,float))for row in rows for x in row[4:]),'numeric cells')
if any(x[3]!='ok' for x in sources):raise SystemExit('Some prefectures missing; see regional-sources.csv')
assert len(rows)==3042
assert sorted(((r[4],r[1]) for r in rows if r[2]==2024),reverse=True)[:5]==[(14817,'北海道'),(5689,'鹿児島'),(5494,'茨城'),(4533,'千葉'),(4119,'青森')]

# Matched universe: include only years with all 47 prefectures.
if opt.national.is_file():
    compare=[]
    with opt.national.open(encoding='utf-8-sig', newline='') as f:
        for n in csv.DictReader(f):
            year=int(n['year'])
            yr=[r for r in rows if r[2]==year]
            if len(yr)!=47:continue
            total=sum(r[4] for r in yr)
            nat=int(n['農業総産出額'])
            compare.append([year,47,total,nat,total-nat,round(100*(total-nat)/nat,4)])
    assert len(compare)==52
    tab('farm-output-reconciliation.csv',['year','n_prefs','sum_pref_output_100m_yen','national_output_100m_yen','difference_100m_yen','difference_pct_of_national'],compare)
    print('Latest matched-year:',compare[-1])
