"""Freeze only pure calculations from the backtests for an unprivileged offline worker."""
import ast
import hashlib
import io
from pathlib import Path
import sys
import tarfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BT=ROOT/'docs/backtests'
ENGINE=ROOT/'deployed/pilot/engine'


def extract(path,names):
    text=path.read_text(encoding='utf-8-sig')
    definitions={n.name:n for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    lines=text.splitlines()
    return '\n\n'.join('\n'.join(lines[min([n.lineno]+[d.lineno for d in n.decorator_list])-1:n.end_lineno])
                      for n in [definitions[k] for k in names.split()])+'\n'


def build():
    src="""from dataclasses import dataclass, replace
from types import SimpleNamespace as NS
import math
import pandas as pd
import numpy as np
import gen5

DAY=86400
END=2**40
CAP=10000.
PLANS={'R075_35':(.0075,.10,'35')}
HALF_CENT=.005
EPS=1e-7
WINDOW=24
HISTORY=720
@dataclass
class Plan:
    risk:float=.02
    limit:float=.5
PLAN=Plan()
"""
    for path,names in [(ROOT/'gen516.py','update Counter'),(ROOT/'gen512.py','factors'),
                       (ROOT/'shadow/strategy_killer.py','assess'),
                       (ENGINE/'modules/head_trader.py','performance')]:
        src+=extract(path,names)+'\n'
    src+='head_trader=NS(performance=performance)\nstrategy_killer=NS(assess=assess)\nref=NS(Counter=Counter,NS=NS,gen5=gen5,replace=replace)\n'
    for mod,names in [('520','Policy Stop widths'),('522','gate'),('523','make_tape m15_trade'),
                      ('526','signals'),('528','performance equity_series play'),('529','features')]:
        src+=extract(BT/('gen'+mod+'.py'),names)+'\n'
    # A terminal placeholder carries just the live bar open. Never treat it as a closed candle.
    anchor='        exit_at=ts+seconds-10'
    assert src.count(anchor)==1 and src.count("if reason=='target' else m.slip")==1
    src=src.replace(anchor,"""        if j+1==len(t) and ts<end:
            fill,reason=opening,'open'
            break
"""+anchor).replace("if reason=='target' else m.slip","if reason in ('target','open') else m.slip")
    return src


def bundle(dest):
    files={'lab/frozen.py':build().encode(),'lab/gen5.py':(ROOT/'gen5.py').read_bytes(),
           'btc_shadow_feed.py':(ROOT/'btc_shadow_feed.py').read_bytes(),
           'lab/study.py':(HERE/'study.py').read_bytes()}
    for module in '__init__ public_data funding review regimes robustness independent meta expected'.split():
        path=ENGINE/'quantlab'/(module+'.py')
        files['lab/'+path.relative_to(ROOT).as_posix()]=path.read_bytes()
    for n in ['worker.py','oracle-btc-529.service','oracle-btc-529.timer','install.sh']:
        files[n]=(HERE/n).read_bytes()
    with tarfile.open(dest,'w:gz') as tar:
        for name,data in files.items():
            data=data.replace(b'\r\n',b'\n')
            if name.endswith('.py'):
                compile(data,name,'exec')
            item=tarfile.TarInfo(name)
            item.size=len(data)
            item.mode=0o644
            tar.addfile(item,io.BytesIO(data))
    print(hashlib.sha256(Path(dest).read_bytes()).hexdigest())


if __name__=='__main__':
    bundle(sys.argv[1])
