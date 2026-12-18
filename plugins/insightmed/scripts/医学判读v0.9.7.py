"""Conservative, field-specific comparisons. Does not mutate any input."""
import re
import unicodedata
from collections import Counter
from decimal import Decimal

AXES='population donor recipient intervention comparison endpoint time design experimentalUnit'.split()
MISSING=re.compile('未报告|未核实|未说明|待确认|不明确|未确定|未给出|未注明|信息不足|不详|未提供|未知|unknown',re.I)
# Only curated whole labels can be treated as equivalent. Context-dependent abbreviations stay separate.
ALIASES={
 'population':[('大鼠MPC','大鼠肌前体细胞'),('小鼠MPC','小鼠肌前体细胞')],
 'recipient':[('受照肌前体细胞','受照MPC'),('未受照肌前体细胞','未受照MPC')],
 'donor':[('未照射大鼠MPC','未受照大鼠肌前体细胞'),('受照大鼠MPC','受照大鼠肌前体细胞')],
 'endpoint':[('细胞存活率','存活率'),('肌管融合指数','myotube fusion index')],
 'time':[]
}
# These require explicit review; never license direct inference.
NARROW={
 'recipient':[('受照肌前体细胞','10 Gy受照MPC')],
 'donor':[('未受照或受照大鼠肌前体细胞','未受照大鼠肌前体细胞')],
 'population':[('大鼠MPC','大鼠比目鱼肌前体细胞')],
 'endpoint':[('细胞存活率','AO/PI存活率'),('峰值粒径','EV峰值粒径'),('增殖','BrdU增殖读数')]
}
LOCAL={'intervention':[('未受照来源EV','NoRad-EVs'),('受照来源EV','Rad-EVs')],
       'comparison':[('受照来源EV','受照MPC加Rad-EVs'),('未受照来源EV','受照MPC加NoRad-EVs')]}
SAFE={'exact','alias','format'}

def clean(s):
    return ' '.join(unicodedata.normalize('NFC',s).split())

def canonical(axis,s):
    z=clean(s)
    if axis=='time':
        m=re.fullmatch(r'(处理后|照射后|受照后|分化后)?\s*(\d+)\s*(?:h|小时|hours?)',z)
        if m:return (m[1] or '')+str(int(m[2]))+' h'
    for row in ALIASES.get(axis,[]):
        if z in row:return row[0]
    return z

def relation(axis,target,observed):
    if MISSING.search(target) or MISSING.search(observed):return 'unknown'
    if target==observed:return 'exact'
    a,b=canonical(axis,target),canonical(axis,observed)
    if a==b:return 'format' if axis=='time' or clean(target)==clean(observed) else 'alias'
    if axis=='time' and re.fullmatch(r'处理后\d+ h',a) and a[3:]==b:return 'anchorMissing'
    if (a,b) in NARROW.get(axis,[]):return 'narrower'
    if (b,a) in NARROW.get(axis,[]):return 'broader'
    if any({a,b}==set(x) for x in LOCAL.get(axis,[])):return 'localLabel'
    if axis in ('design','experimentalUnit'):return 'designReview'
    return 'unresolved'

def compare(c,o):
    return {k:relation(k,c['axes'][k],o['axes'][k]) for k in AXES}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def num(x):
    require(isinstance(x,str) and re.fullmatch(r'-?[0-9]{1,30}(?:\.[0-9]{1,30})?',x),'数值须为有限十进制字符串')
    return Decimal(x)

def interval(o):
    t=o.get('test')
    if t is None:return None
    require(isinstance(t,dict) and set(t)=={'kind','low','high','null','margin','basis'},'检验字段错误')
    require(isinstance(t['basis'],str) and t['basis'].strip() and not MISSING.search(t['basis']),'缺检验及预设依据')
    kind=t['kind']
    require(kind in ('difference','interaction','equivalent','noninferior'),'检验类型错误')
    lo,hi,z=map(num,(t['low'],t['high'],t['null']))
    require(lo<=hi,'区间颠倒')
    if kind in ('difference','interaction'):
        require(t['margin'] is None,'不需要界值')
        sign='up' if lo>z else 'down' if hi<z else 'inconclusive'
        require(o['direction']==sign,'方向与区间不符')
        return kind,sign
    bound=num(t['margin'])
    require(bound>0 and z==0,'界值须为正且使用零中心差值')
    ok=lo > -bound and (kind=='noninferior' or hi<bound)
    sign=kind if ok else 'inconclusive'
    require(o['direction']==sign,'界值与判定不一致')
    return kind,sign

def direction(c,o):
    a,b=c['direction'],o['direction']
    t=interval(o)
    if a in ('other','unknown','inconclusive') or b in ('other','unknown','inconclusive'):return 'REVIEW'
    if a in ('difference','interaction','equivalent','noninferior'):
        if not t or t[0]!=a:return 'REVIEW'
        if a in ('equivalent','noninferior'):
            if 'margin' not in c or num(c['margin'])!=num(o['test']['margin']):return 'REVIEW'
        return 'SUPPORTED' if b in ('up','down',a) else 'REVIEW'
    if t and t[0]!='difference':return 'REVIEW'
    if a in ('up','down') and b in ('up','down'):
        return 'SUPPORTED' if a==b else 'CONTRADICTED'
    return 'REVIEW'

def target(goal,atoms):
    require(isinstance(goal,dict) and set(goal)=={'mode','required'},'目标格式错误')
    mode=goal['mode']; terms=goal['required']
    require(mode in ('free','locked','dual') and isinstance(terms,dict),'目标模式错误')
    require((mode=='free')==(not terms),'自由探索无锁定条件，其他模式须给条件')
    for k,v in terms.items():
        require(k in AXES and isinstance(v,list) and v and all(isinstance(t,str) and t.strip()==t and t and not MISSING.search(t) for t in v),'目标条件错误')
    matches=[]; alternatives=[]; missing={}
    for c in atoms:
        # Exact allowed values per role avoid false matches such as 受照 vs 未受照.
        gap=[k for k,v in terms.items() if not any(relation(k,t,c['axes'][k]) in SAFE for t in v)]
        if gap or mode=='free':
            alternatives.append(c['id'])
            if gap:missing[c['id']]=gap
        else:matches.append(c['id'])
    return dict(mode=mode,primary=matches,exploration=alternatives,missing=missing,
                status='FREE' if mode=='free' else 'COVERED' if matches else 'BLOCKED')

def provenance(rows):
    # Return locators for manual review only. Negative and positive language can coexist.
    signals={'separate':r'未混池|分别处理|独立处理|not pooled|independently processed',
             'technical':r'技术重复|technical replicat',
             'shared':r'(?<!未)混池|共享对照|共享样本|同一批',
             'incomplete':r'未报告|未由此确定|不明确|未说明|未核实'}
    return {k:[o['id'] for o in rows if re.search(p,' '.join([o['quote'],o['effect'],o['uncertainty'],o['axes']['experimentalUnit']]),re.I)] for k,p in signals.items()}


def screen(f,atoms,goal):
    totals=Counter();pairs=Counter();best=[];raw=0
    for c in atoms:
        rows=[]
        for o in f['observations']:
            rel=compare(c,o)
            raw+=int(c['axes']==o['axes'])
            ok=sum(v in SAFE for v in rel.values())
            totals.update(rel.values())
            pairs[ok]+=1
            rows.append((ok,o['id'],rel))
        n=max(r[0] for r in rows)
        best.append(dict(atom=c['id'],matches=n,examples=[dict(observation=i,axes=r) for a,i,r in rows if a==n][:2]))
    groups=[]; flags=[]
    for s in f['sources']:
        group=s['unit'] if s['state']=='active' else None
        if group:groups.append(group)
        rows=[o for o in f['observations'] if o['source']==s['id']]
        leads=[o['id'] for o in rows if re.search('独立|未混池|混合|配对|技术重复|同一批|生物学重复',o['effect']+' '+o['axes']['experimentalUnit'])]
        flags.append(dict(source=s['id'],study=s['study'],group=group,state=s['state'],basis=s['basis'],leads=leads,signals=provenance(rows),
                          status='excluded' if s['state']!='active' else 'declared' if group else 'verify'))
    warnings=[]
    if not pairs[9]:warnings.append('零完整匹配：复核术语、时间锚、设计及未报告单位，禁止推定全领域无证据')
    if not groups:warnings.append('无已登记共享组：独立组敏感性不可评价')
    goal_result=target(goal,atoms)
    if goal_result['status']=='BLOCKED':warnings.append('未覆盖锁定目标：禁止将探索分支作为原课题结论')
    return dict(count=sum(pairs.values()),rawExact=raw,compatible=pairs[9],fields=dict(totals),
                distribution=dict(pairs),best=best,goal=goal_result,independence=flags,
                declaredGroups=len(set(groups)),warnings=warnings)
