from pathlib import Path
import json,copy,subprocess,sys,hashlib
tests=Path(__file__).resolve().parent
p=tests.parent/'plugins/insightmed'
r=p/'references'
script=p/'scripts/证据链v0.9.7.py'
def read(path,stem):
    return json.loads((path/(stem+'v0.9.7.json')).read_text())
def call(op,data,*args,reject=False):
    proc=subprocess.run([sys.executable,'-B',str(script),op,*args],input=json.dumps(data),text=True,capture_output=True)
    if proc.returncode!=int(reject) or reject and not proc.stderr.startswith('拒绝'):
        raise RuntimeError((op,proc.stderr))
    if not reject:return json.loads(proc.stdout)
d=read(r,'模拟网络')
f=read(r,'模拟观察')
pin=read(r,'模拟回执')['receipt']
if sys.flags.optimize:raise RuntimeError('请勿禁用断言')
assert call('freeze',f)['receipt']==pin
assert call('pins',read(r,'模拟主张'))['C1']==d['reviews'][0]['claimHash']
g=call('graph',d,pin)
assert g['nodes']['C1']['support']==['G1'] and g['nodes']['C1']['status']=='方向冲突'
assert g['nodes']['C2']['status']=='仅有背景或待核对' and g['nodes']['H']['status']=='缺直接证据'
assert g['sensitivity']=={'G1':dict(loseKnownSupport=['C1'],dependent=['H'])}
print('PASS freeze, pins, merge, opposite, adjacent, gap, sensitivity')
for name,path,value in [
 ('篡改观察',['frozen','observations',0,'direction'],'down'),
 ('篡改来源',['frozen','sources',0,'excerpt'],'changed'),
 ('篡改主张',['atoms',0,'text'],'changed'),('错引',['reviews',0,'observation'],'absent'),
 ('反向冒充支持',['reviews',2,'verdict'],'SUPPORTED'),('重复复核',['reviews',1,'observation'],'O1'),
 ('相邻升级',['reviews',3,'verdict'],'SUPPORTED'),('替换复核摘要',['reviews',1,'claimHash'],'changed'),
 ('循环',['atoms',0,'requires'],['H']),('游离',['atoms',2,'requires'],['C1']),('缺前提',['atoms',2,'requires'],['missing'])]:
    x=copy.deepcopy(d)
    obj=x
    for k in path[:-1]:obj=obj[k]
    obj[path[-1]]=value
    call('graph',x,pin,reject=True)
    print('PASS reject',name)
call('freeze',dict(f,claims=[]),reject=True)
call('graph',d,'0'*64,reject=True)
call('freeze',dict(f,parent='bad'),reject=True)
print('PASS reject claims during freeze, wrong receipt, invalid parent')
for field,value in [('direction','inconclusive'),('direction','equivalent'),('axes',dict(f['observations'][0]['axes'],time='later'))]:
    x=copy.deepcopy(d)
    x['frozen']['observations'][0][field]=value
    call('graph',x,call('freeze',x['frozen'])['receipt'],reject=True)
print('PASS reject null, equivalence, timing mismatch')
x=copy.deepcopy(d)
x['frozen']['sources'][2]['state']='withdrawn'
new=call('freeze',x['frozen'])['receipt']
assert call('graph',x,new)['nodes']['C1']['excluded']==['O3']
print('PASS exclude withdrawn')
pred=read(tests,'揭盲前判断')
gold=read(tests,'参考标签')
assert hashlib.sha256((tests/'揭盲前判断v0.9.7.json').read_bytes()).hexdigest()=='326a27d6e5ad5537d4dc62b72bdff280bd661f680d451e7ce237f66d62a18f4f'
score=call('score',dict(gold=gold,predictions=pred))
assert (score['labels'],score['strict'],score['total'])==(8,7,8)
print('SciFact',json.dumps(score,ensure_ascii=False))
pred.pop('1-31715818')
assert call('score',dict(gold=gold,predictions=pred))['missing']==1
print('PASS missing retained')
