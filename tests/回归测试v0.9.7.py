"""Offline synthetic test cases only."""
from pathlib import Path
import subprocess, json, sys, copy

root=Path(__file__).resolve().parents[1]
p=root/'plugins/insightmed'
script=p/'scripts/证据核验v0.9.7.py'
market=json.loads((root/'.agents/plugins/marketplace.json').read_text())['plugins'][0]
manifest=json.loads((p/'.codex-plugin/plugin.json').read_text())
if not (root/market['source']['path']==p and market['name']==manifest['name']=='insightmed' and manifest['version']=='0.9.7'):
    raise RuntimeError('manifest')
skills=sorted((p/manifest['skills']).glob('*/SKILL.md'))
if len(skills)!=20: raise RuntimeError('skill count')
subprocess.run(['ruby','-ryaml','-e',r"""
ARGV.each do |f|
  text=File.read(f)
  head=YAML.safe_load(text.split(/^---$/,3)[1])
  dir=File.dirname(f)
  name=File.basename(dir)
  raise f unless head["name"]==name && head["description"].length>10
  ui=YAML.safe_load(File.read(dir+"/agents/openai.yaml"))
  raise f unless ui["policy"]["allow_implicit_invocation"]==false && ui["interface"]["default_prompt"].include?("$"+name)
end
""",*skills],check=True)
import re
for f in p.rglob('*.md'):
    for rel in re.findall(r'\]\(([^)]+)\)',f.read_text()):
        dest=(f.parent/rel).resolve()
        if not dest.is_relative_to(p) or not dest.is_file(): raise RuntimeError(rel)
print('PASS manifest, 20 skills, YAML and links')
count=0
def test(name,obj,ok=True,cmd='audit',expect=None):
    global count
    raw=obj if isinstance(obj,str) else json.dumps(obj)
    r=subprocess.run([sys.executable,'-B',str(script),cmd,'-'],input=raw,text=True,capture_output=True)
    if r.returncode!=int(not ok) or (not ok and not r.stderr.startswith('拒绝')): raise RuntimeError((name,r))
    if ok and expect and not expect(json.loads(r.stdout)): raise RuntimeError((name,r.stdout))
    count+=1
    print('PASS', name)
x=json.loads((p/'references/合成样例v0.9.7.json').read_text())
test('共同样本与未知反证',x,expect=lambda a:a['claims']['C1']['supportGroups']==1 and a['claims']['C1']['conflict'] and a['claims']['C1']['unknown']==['S3'])
def variant(k,key,v):
    d=copy.deepcopy(x)
    c=d['claims'][0]
    [d,d['sources'][0],c,c['links'][0],d['sources'][1],c['links'][2]][k][key]=v
    return d
for label,k,key,v in [
('文献号冒充独立单位',1,'unit','PMID:12345'),('拆分研究',1,'unit','G2'),('重复来源',1,'id','S2'),
('重复出版物',1,'publication','test-B'),('撤回伪字段',3,'withdrawn',True),('缺乏主张依据',2,'links',[]),
('非法状态',2,'status','proven'),('未知引用',3,'source','S9'),('跳过阅读',3,'used','full'),
('标题代摘要',1,'depth','title'),('相邻证据升级',3,'scope','adjacent'),('摘录不符',3,'quote','another'),
('缺定位',3,'anchor',''),('无依据',1,'basis',None),('未做语义核对',3,'verdict','unchecked'),
('部分匹配',3,'verdict','partial'),('日期错误',1,'date','2026-02-31'),('未来日期',1,'date','2999-01-01'),
('错误版本',0,'version','0.9.0'),('缺检索日志',0,'policy',dict(mode='protected',authorization=None,allowed=[]))]:
    test(label,variant(k,key,v),False)
for k in ['resource','method','database']: test(k,variant(1,'kind',k),False)
for raw in ['{}','{"a":1,"a":2}',json.dumps(x).replace('"S1"', 'NaN',1),json.dumps(x).replace('"S1"', 'Infinity',1)]:
    test('非法输入',raw,False)
for k in [1,3]:
    test('撤回来源或关系',variant(k,'state','withdrawn'),expect=lambda a:len(a['excluded'])==1 and a['unlinked']==['S1'])
d=variant(1,'state','withdrawn')
d['sources'][1]['state']='pending'
test('失去全部支持',d,False)
d['claims'][0]['status']='hypothesis'
test('仅反对',d,expect=lambda a:a['claims']['C1']['supportGroups']==0)
d=variant(2,'status','inference')
for l in d['claims'][0]['links']:l.update(role='context',used='unknown',verdict='unchecked')
test('未读背景不能作推断',d,False)
test('篡改主张后沿用旧审核',variant(2,'text','未经审核的扩大结论'),False)
test('改动关系未重新审核',variant(3,'role','oppose'),False)
for axis in ['donor','recipient','comparison','endpoint','time','direction']:
    d=copy.deepcopy(x)
    d['claims'][0]['links'][0]['review']['observed'][axis]='相邻条件'
    test('错配 '+axis,d,False)
d=variant(3,'role','oppose')
d['claims'][0]['links'][0]['review']['role']='oppose'
test('同组矛盾',d,expect=lambda a:a['claims']['C1']['sharedAcrossRoles']==['G1'])
protected=dict(mode='protected',authorization=None,allowed=[])
public=dict(mode='public',authorization='模拟授权记录',allowed=['public example'])
for mode,q,ok in [(x['policy'],'trial',False),(protected,'trial AND bias',True),(protected,'trial AND bias AND aging',False),
(protected,'trial OR private',False),(protected,'trial\nprivate',False),(public,'public example',True),(public,'public example extra',False),
(dict(public,authorization=None),'public example',False)]:
    test(mode['mode']+' preflight '+repr(q),dict(policy=mode,query=q),ok,'preflight')
r=dict(database='模拟',result='failed',date='2025-01-01',query='trial',filters='无',hits=None,screening='未筛选',access='模拟失败')
test('失败记录',dict(x,policy=protected,searches=[r]),expect=lambda a:a['search']['failures']==1)
test('失败冒充零命中',dict(x,policy=protected,searches=[dict(r,hits=0)]),False)
test('成功日志',dict(x,policy=protected,searches=[dict(r,hits=1,result='ok',access='模拟成功',screening='模拟入选')]))
test('本地禁止检索',dict(x,searches=[r]),False)
print('CLI cases passed',count)
