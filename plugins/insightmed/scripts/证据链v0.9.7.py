"""Local stdin/stdout tools. Receipts must be retained separately by the caller."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

base = runpy.run_path(str(Path(__file__).with_name('证据核验v0.9.7.py')))
med=runpy.run_path(str(Path(__file__).with_name("医学判读v0.9.7.py")))
check, shape, parse, text, array = [base[x] for x in ('check','shape','parse','text','array')]
AXES = 'population donor recipient intervention comparison endpoint time design experimentalUnit'
DIRECT = {'SUPPORTED','CONTRADICTED'}
OTHER = {'PARTIAL','MISREPRESENTED','NOT_FOUND','UNCERTAIN'}


def digest(obj):
    data = json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    return hashlib.sha256(data.encode()).hexdigest()


def index(rows):
    ids = {}
    for x in array(rows):
        check(isinstance(x,dict) and text(x.get('id')) and x['id'] not in ids,'编号重复或缺失')
        ids[x['id']] = x
    return ids


def freeze(d):
    shape(d,'version reason','parent policy searches sources observations')
    check(d['version'] in ('0.9.6','0.9.7'),'版本错误')
    log=base['search_log'](d)
    if d['parent'] is not None:
        check(text(d['parent']) and base['re'].fullmatch('[a-f0-9]{64}',d['parent']),'前版摘要格式错误')
    # Reuse the strict source parser. No applicant claim is passed to extraction.
    base['audit'](dict(version=d['version'],snapshot='source-only',policy=d['policy'],searches=d['searches'],
                       sources=d['sources'],claims=[dict(id='check',text='validation',status='pending',links=[])]))
    sources=index(d['sources'])
    obs=index(d['observations'])
    check(obs,'无观察')
    seen=set()
    for o in obs.values():
        shape(o,'id source anchor quote effect uncertainty direction','axes test' if 'test' in o else 'axes')
        if 'test' in o:
            check(d['version']=='0.9.7' and o['test'] is not None,'检验对象缺失或无效版本')
            med['interval'](o)
        shape(o['axes'],AXES)
        check(o['source'] in sources and o['direction'] in ['up','down','inconclusive','equivalent','noninferior','unknown','other'],'观察来源或方向无效')
        s=sources[o['source']]
        check(text(s['excerpt']) and o['quote'] in s['excerpt'],'原文片段不匹配')
        key=(o['source'],digest(o['axes']),o['direction'],o['quote'])
        check(key not in seen,'重复观察')
        seen.add(key)
    return dict(receipt=digest(d),sourceCount=len(sources),observationCount=len(obs),log=log)


def graph(d, pin):
    shape(d,'root','frozen atoms reviews goal' if 'goal' in d else 'frozen atoms reviews')
    f=d['frozen']
    receipt=freeze(f)
    check(receipt['receipt']==pin,'冻结摘要与先前保留值不同')
    src,obs,atoms=[index(x) for x in (f['sources'],f['observations'],d['atoms'])]
    check(d['root'] in atoms,'无根主张')
    nodes={}
    seen=set()
    for k,c in atoms.items():
        shape(c,'id text direction','axes requires margin' if 'margin' in c else 'axes requires')
        if 'margin' in c:
            check(c['direction'] in ('equivalent','noninferior') and med['num'](c['margin'])>0,'预设界值错误')
        shape(c['axes'],AXES)
        check(c['direction'] in ['up','down','equivalent','other','difference','interaction','noninferior','inconclusive','unknown'],'主张方向无效')
        req=array(c['requires'])
        check(all(text(a) and a in atoms for a in req) and len(set(req))==len(req),'依赖丢失或重复')
        check(c['text'] not in seen,'主张重复')
        seen.add(c['text'])
        nodes[k]=dict(text=c['text'],requires=req,links=[],support=[],oppose=[],unknown=[],context=[],excluded=[])
    ordered=[]
    stack=set()
    def visit(k):
        check(k not in stack,'环形依赖')
        if k in ordered:return
        stack.add(k)
        for child in atoms[k]['requires']: visit(child)
        stack.remove(k)
        ordered.append(k)
    visit(d['root'])
    check(len(ordered)==len(atoms),'存在游离节点')
    linked=set()
    reviewed=set()
    for r in array(d['reviews']):
        shape(r,'atom observation verdict reason reviewer claimHash scope')
        k,i,v=r['atom'],r['observation'],r['verdict']
        check(k in atoms and i in obs and v in DIRECT|OTHER and r['scope'] in ['direct','adjacent','unknown'],'关系值无效')
        check((k,i) not in reviewed,'重复审核')
        reviewed.add((k,i))
        c,o,n=atoms[k],obs[i],nodes[k]
        check(r['claimHash']==digest(c),'主张已改变，请重审')
        s=src[o['source']]
        linked.add(i)
        diffs=[a for a in c['axes'] if c['axes'][a]!=o['axes'][a]]
        rel=med['compare'](c,o)
        n['links'].append(dict(r,comparison=rel,directionCheck=med['direction'](c,o),source=s['id'],publication=s['publication'],anchor=o['anchor'],differences=diffs))
        if s['state']!='active':
            n['excluded'].append(i)
            continue
        if v not in DIRECT:
            n['context'].append(i)
            continue
        check(all(v in med['SAFE'] for v in rel.values()) and r['scope']=='direct' and s['kind']=='study' and s['depth'] in ['full','abstract'],'模型、设计或来源不匹配')
        check(not any(x in ['未报告','未核实','未说明','待确认'] for x in o['axes'].values()),'直接关系缺少维度')
        check(med['direction'](c,o)==v,'方向、统计证据或检验类型不支持该判定')
        role='support' if v=='SUPPORTED' else 'oppose'
        group=s['unit']
        if group is None:n['unknown'].append([i,role])
        if group and group not in n[role]:n[role].append(group)
    for k in ordered:
        n=nodes[k]
        n['blockedBy']=[a for a in n['requires'] if nodes[a]['status']!='有直接报告']
        n['overlap']=sorted(set(n['support']) & set(n['oppose']))
        pos=bool(n['support']) or any(r=='support' for _,r in n['unknown'])
        neg=bool(n['oppose']) or any(r=='oppose' for _,r in n['unknown'])
        n['status']=('方向冲突' if pos and neg else '存在反证' if neg else
                     '仅有背景或待核对' if not pos and n['context'] else '缺直接证据' if not pos else
                     '必要环节未解决' if n['blockedBy'] else '独立性未核实' if not n['support'] else '有直接报告')
        n['singleGroupRisk']=len(n['support'])==1
    gaps=[k for k in ordered if nodes[k]['status']!='有直接报告']
    impact={}
    for group in sorted({n['support'][0] for n in nodes.values() if n['singleGroupRisk']}):
        lost=[k for k in ordered if nodes[k]['support']==[group]]
        affected=set(lost)
        for k in ordered:
            if affected.intersection(nodes[k]['requires']):
                affected.add(k)
        impact[group]=dict(loseKnownSupport=lost,dependent=sorted(affected-set(lost)))
    warnings=[]
    if not any(n['support'] or n['oppose'] or n['unknown'] for n in nodes.values()):
        warnings.append('全图无直接关系。须检查术语、方向、证据深度与范围，不能推断无效。')
    target=med['target'](d.get('goal',dict(mode='free',required={})),d['atoms'])
    if target['status']=='BLOCKED':
        warnings.append('本分支无锁定比较，不能代表原课题')
        check(target['mode']!='locked','锁定目标缺失')
    return dict(goal=target,warnings=warnings,freeze=receipt,root=d['root'],nodes=nodes,gaps=gaps,sensitivity=impact,
        unlinked=sorted(set(obs)-linked),reviewDigest=digest(d),scope='按填报的必要依赖与审核意见整理。不得自动推出因果、独立重复或最终结论。')


def score(d):
    shape(d,'','gold predictions')
    gold=index(d['gold'])
    pred=d['predictions']
    check(gold and isinstance(pred,dict) and set(pred)<=set(gold),'无标准样本或额外预测')
    labels={'SUPPORT','CONTRADICT','NEI'}
    by={}
    for k,g in gold.items():
        shape(g,'id label','rationales')
        lab=g['label']
        refs=array(g['rationales'])
        check(lab in labels and (lab=='NEI')==(not refs),'标签与依据不符')
        got,why=array(pred.get(k,['MISSING',[]]))
        check((k not in pred or got in labels) and isinstance(why,list),'预测格式错误')
        for section in refs+[why]:
            check(all(type(i)==int and i>=0 for i in array(section)) and len(section)==len(set(section)),'句号无效')
        check(all(refs),'标准依据为空')
        ok=got==lab
        exact=ok and (not why if not refs else any(set(why)==set(z) for z in refs))
        by[k]=dict(gold=lab,got=got,label=ok,exact=exact)
    return dict(total=len(by),missing=len(gold)-len(pred),labels=sum(x['label'] for x in by.values()),
                strict=sum(x['exact'] for x in by.values()),cases=by)


def main():
    args=sys.argv[1:]
    check(args and args[0] in ('freeze','pins','graph','score','screen'),'需要 freeze/pins/graph/score')
    op=args[0]
    check(len(args)==(2 if op in ('graph','screen') else 1),'graph 须提供先前保留的摘要')
    d=parse(sys.stdin.read())
    if op=='freeze':return freeze(d)
    if op=='pins':return {k:digest(c) for k,c in index(d).items()}
    if op=='screen':
        shape(d,'','frozen atoms goal')
        check(freeze(d['frozen'])['receipt']==args[1],'冻结摘要不符')
        check(index(d['atoms']),'无主张')
        for c in d['atoms']:shape(c['axes'],AXES)
        return med['screen'](d['frozen'],d['atoms'],d['goal'])
    if op=='graph':return graph(d,args[1])
    return score(d)


if __name__=='__main__':
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,RecursionError) as err:
        sys.exit('拒绝 '+str(err))
