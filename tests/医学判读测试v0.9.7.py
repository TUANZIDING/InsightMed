"""Offline, synthetic scenarios. No project materials needed."""
from pathlib import Path
import runpy,json,copy,subprocess,sys
if sys.flags.optimize:raise RuntimeError('请勿禁用断言')
p=Path(__file__).resolve().parents[1]/'plugins/insightmed'
script=p/'scripts/证据链v0.9.7.py'
m=runpy.run_path(str(script));med=m['med']
d=json.loads((p/'references/模拟网络v0.9.7.json').read_text())
rel=med['relation']
for a,b,c,e in [
('population','大鼠肌前体细胞','大鼠MPC','alias'),
('population','大鼠肌前体细胞','小鼠MPC','unresolved'),
('time','处理后48小时','处理后48 h','format'),
('time','处理后48小时','48 h','anchorMissing'),
('time','处理后48小时','照射后48 h','unresolved'),
('time','48小时','72 h','unresolved'),
('recipient','受照MPC','未受照MPC','unresolved'),
('recipient','受照MPC','10 Gy受照MPC','narrower'),
('recipient','10 Gy受照MPC','受照MPC','broader'),
('comparison','受照来源EV','受照MPC加Rad-EVs','localLabel'),
('experimentalUnit','制备批次未报告','制备批次未报告','unknown'),
('endpoint','融合指数','存活率','unresolved')]:
    assert rel(a,b,c)==e
print('PASS 12 field scenarios')
def invoke(op,x,pin,ok=True):
    z=subprocess.run([sys.executable,'-B',str(script),op,pin],input=json.dumps(x),capture_output=True,text=True)
    assert z.returncode==int(not ok) and (ok or z.stderr.startswith('拒绝')),z
    return json.loads(z.stdout) if ok else {}
def trial(claim,obs,test,ok=True,margin=None):
    x=copy.deepcopy(d);x['reviews']=x['reviews'][:1]
    c=x['atoms'][0];o=x['frozen']['observations'][0]
    c.update(direction=claim)
    if margin:c['margin']=margin
    c['axes']['population']='大鼠MPC'
    o['axes']['population']='大鼠肌前体细胞'
    o.update(direction=obs)
    if test:o['test']=test
    x['reviews'][0]['claimHash']=m['digest'](c)
    z=invoke('graph',x,m['digest'](x['frozen']),ok)
    if ok:assert z['nodes']['C1']['support']==['G1']
v=dict(kind='difference',low='1',high='2',null='0',margin=None,basis='合成预设区间')
trial('up','up',None)
trial('difference','up',v)
trial('difference','down',dict(v,low='-3',high='-1'))
trial('difference','up',None,False)
trial('difference','inconclusive',dict(v,low='-1'),False)
trial('interaction','up',v,False)
trial('interaction','up',dict(v,kind='interaction'))
trial('interaction','up',dict(v,kind='interaction',low='-1'),False)
eq=dict(v,kind='equivalent',margin='3')
trial('equivalent','equivalent',eq,True,'3')
trial('equivalent','equivalent',eq,False,'4')
trial('equivalent','equivalent',dict(eq,high='3'),False,'3')
trial('equivalent','inconclusive',None,False,'3')
trial('noninferior','noninferior',dict(eq,kind='noninferior',high='6'),True,'3')
trial('noninferior','noninferior',dict(eq,kind='noninferior',low='-3'),False,'3')
trial('other','up',v,False)
trial('unknown','up',v,False)
print('PASS 16 direction and interval cases')
pin=m['digest'](d['frozen'])
goal=dict(mode='dual',required=dict(intervention=['处理甲'],comparison=['处理乙']))
packet=dict(goal=goal,frozen=d['frozen'],atoms=d['atoms'])
assert invoke('screen',packet,pin)['goal']['status']=='BLOCKED'
assert invoke('graph',dict(d,goal=goal),pin)['goal']['status']=='BLOCKED'
invoke('graph',dict(d,goal=dict(goal,mode='locked')),pin,False)
goal['required']['comparison']=['共同基线']
assert invoke('screen',packet,pin)['goal']['status']=='COVERED'
invoke('screen',packet,'0'*64,False)
invoke('screen',dict(packet,goal={'mode':'dual','required':{}}),pin,False)
assert med['target'](dict(mode='free',required={}),d['atoms'])['status']=='FREE'
x=copy.deepcopy(packet)
for s in x['frozen']['sources']:s.update(study=None,unit=None,basis=None)
for c in x['atoms']:c['axes']['time']='另一时间'
o=x['frozen']['observations'][0]
o['effect']='供体未混池，技术重复，批次关系未报告'
z=invoke('screen',x,m['digest'](x['frozen']))
assert z['compatible']==0 and len(z['warnings'])==2
assert z['independence'][0]['signals']==dict(technical=['O1'],separate=['O1'],incomplete=['O1'],shared=[])
print('PASS goal coverage, blocked, locked, free, pin, empty, zero match and independence alerts')
