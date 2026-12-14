#!/usr/bin/env python3
"""Validate and stitch KATI files already cached locally, then compare."""
import argparse
from kati import BASE,combine
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--out',default=BASE/'private/kati',type=Path)
a=p.parse_args()
files={f.stem:f for f in (a.out/'raw').glob('??????.html')}
if not files:raise SystemExit('No data. First run kati.py')
combine(a.out,files)
