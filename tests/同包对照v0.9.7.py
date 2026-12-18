"""Read-only comparison on explicitly selected files. Prints only aggregate and internal IDs."""
from pathlib import Path
from collections import Counter
import json,runpy,sys,hashlib
if len(sys.argv)!=9:sys.exit('需要旧插件目录、冻结包、回执、主张、绑定、关系、分支回执、目标文件')
old=Path(sys.argv[1])
new=Path(__file__).resolve().parents[1]/'plugins/insightmed'
def engine(folder,v):return runpy.run_path(str(folder/'scripts'/('证据链v'+v+'.py')))
a=engine(old,'0.9.6');b=engine(new,'0.9.7')
paths=[Path(f) for f in sys.argv[2:]]
def read():return [p.read_bytes() for p in paths]
raw=read()
f,pin,atoms,pins,reviews,branches,goal=[b['parse'](v) for v in raw]
def ensure(ok):
    if not ok:raise ValueError('对照输入与基线不符')
for m in [a,b]:
    ensure(m['freeze'](f)==pin)
    ensure({v['id']:m['digest'](v) for v in atoms}==pins)
summary=b['med']['screen'](f,atoms,goal)
record={}
seen=set()
for k,z in branches.items():
    ids=set(z['nodes'])
    d=dict(root=k,atoms=[v for v in atoms if v['id'] in ids],reviews=[v for v in reviews if v['atom'] in ids],frozen=f)
    x,y=[m['graph'](d,pin['receipt']) for m in [a,b]]
    ensure(x==z and y['reviewDigest']==x['reviewDigest'])
    seen.update((v['atom'],v['observation']) for v in d['reviews'])
    for i,n in y['nodes'].items():
        record[i]=(x['nodes'][i]['status'],n['status'])
ensure(set(record)==set(pins) and len(seen)==len(reviews))
print('receipt',pin['receipt'])
print('frozen sources, observations, atoms, links, branches:',len(f['sources']),len(f['observations']),len(atoms),len(reviews),len(branches))
print('v096 -> v097',dict(Counter(record.values())))
print('candidate pairs, exact before, compatible after:',summary['count'],summary['rawExact'],summary['compatible'])
print('all fields:',summary['fields'])
print('goal:',summary['goal']['status'],len(summary['goal']['primary']))
print('independence:',dict(Counter(z['status'] for z in summary['independence'])))
print('review leads:',[(z['source'],z['leads']) for z in summary['independence'] if z['leads']])
print('independence signals:',[(z['source'],z['signals']) for z in summary['independence'] if any(z['signals'].values())])
print('warnings:',summary['warnings'])
direct=[]
for v in reviews:
    if v['scope']!='direct':continue
    c=next(t for t in atoms if t['id']==v['atom'])
    o=next(t for t in f['observations'] if t['id']==v['observation'])
    rel=b['med']['compare'](c,o)
    direct.append(rel)
    print(c['id'],o['id'],rel)
print('direct-scope fields',dict(Counter(k for rel in direct for k in rel.values())))
ensure(raw==read())
print('inputs unchanged')
