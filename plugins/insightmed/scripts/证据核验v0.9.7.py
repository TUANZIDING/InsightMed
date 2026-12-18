"""Offline, strict JSON preflight and evidence audit. Never sends a query."""
import datetime
import json
import re
import sys
from pathlib import Path

DEPTH = ['unknown', 'title', 'abstract', 'full']
# Limited offline vocabulary. Never derive this list from private material.
TERMS = set('skeletal muscle|extracellular vesicles|radiation injury|regeneration|donor age|myogenesis|adverse effects|replication|trial|bias|systematic review|null results|differentiation|aging|dose response|outcomes|measurement|blood pressure|cardiovascular risk|inflammation|cell survival|methodology|confounding|heterogeneity'.split('|'))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique(items):
    result = dict(items)
    check(len(items) == len(result), '重复字段')
    return result


def invalid(_):
    raise ValueError('非法数字')


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid, parse_float=invalid)


def text(v):
    return isinstance(v, str) and v.strip() == v and bool(v) and v.casefold() not in {
        'unknown', 'n/a', 'none', 'null', '未知', '待核实', '待查', '待定', '待填写', '?', '-'}


def shape(o, keys, other=''):
    check(isinstance(o, dict) and set(o) == set((keys+' '+other).split()), '字段不完整或包含未定义字段，要求 '+keys+' '+other)
    for k in keys.split():
        check(text(o[k]), '空值或占位符 '+k)


def date(v):
    d = datetime.date.fromisoformat(v)
    check(d.isoformat() == v and d <= datetime.date.today(), '日期错误或未来日期')


def array(v):
    check(isinstance(v, list), '应为数组')
    return v


def policy(p):
    shape(p, 'mode', 'authorization allowed')
    mode = p['mode']
    check(mode in ('local', 'protected', 'public'), '未知模式')
    allowed = array(p['allowed'])
    if mode == 'public':
        check(text(p['authorization']) and allowed and all(map(text, allowed)), '公开模式缺少授权定位或逐条清单')
    else:
        check(p['authorization'] is None and not allowed, '请勿在受限模式加入授权覆盖')
    return mode


def preflight(p, q):
    mode = policy(p)
    check(mode != 'local' and text(q), '禁止联网或检索式无效')
    if mode == 'public':
        check(q in p['allowed'], '超出批准的原文检索式')
    else:
        terms = q.split(' AND ')
        check(1 <= len(terms) <= 2 and len(set(terms)) == len(terms) and set(terms) <= TERMS,
              '超出保护词表或组合过多，禁止发送')
    return {'mode': mode, 'result':'仅通过本地格式检查，仍须核实授权及累计披露风险'}


def search_log(d):
    mode = policy(d['policy'])
    rows = array(d['searches'])
    check((mode == 'local') == (not rows), '无检索请用 local，联网必须提供日志')
    for r in rows:
        shape(r, 'database date query filters result screening access', 'hits')
        date(r['date'])
        preflight(d['policy'], r['query'])
        n = r['hits']
        check(n is None or (type(n) is int and n >= 0), '命中数无效')
        check(r['result'] in ['ok','failed'] and (r['result']=='ok' or n is None), '失败不得记为零命中')
    return {'mode':mode,'entries':len(rows),'failures':sum(r['result']=='failed' for r in rows)}


def check_review(a, c, s):
    v=a['review']
    shape(v,'claim publication role','target observed')
    check((v['claim'],v['publication'],v['role'])==(c['text'],s['publication'],a['role']), '主张或引用发生变化，必须重审')
    keys='donor recipient comparison endpoint time direction'
    for k in ['target','observed']:
        shape(v[k],keys)
    if a['role']!='context':
        check(v['target']==v['observed'], '直接证据需逐维匹配，差异应降级或重审')
        check(all(x.casefold() not in ['未报告','未说明','待确认','未核对','unspecified'] for x in v['observed'].values()),'直接证据缺维度')


def audit(d):
    shape(d,'version snapshot','policy searches sources claims')
    check(d['version'] in ('0.9.6','0.9.7'),'版本错误，请显式迁移旧包')
    log = search_log(d)
    sources, groups, studies, publications = {}, {}, {}, {}
    for s in array(d['sources']):
        shape(s,'id publication locator date kind state','depth unit basis study excerpt')
        date(s['date'])
        sid, u = s['id'], s['unit']
        check(sid not in sources and s['depth'] in DEPTH, '重复来源或阅读深度无效')
        check(s['kind'] in ('study','method','resource','database') and s['state'] in ('active','withdrawn','pending'), '来源类型或状态无效')
        check(s['excerpt'] is None or text(s['excerpt']), '摘录无效')
        check(s['study'] is None or text(s['study']), '研究标识无效')
        if u is None:
            check(s['basis'] is None, '未知单位的依据应为 null')
        else:
            check(text(u) and re.fullmatch(r'G[1-9][0-9]*',u) and text(s['basis']) and text(s['study']), '组须为 G正整数并提供研究和共享依据')
            check(u.casefold() not in [s['publication'].casefold(),sid.casefold()], '组不能等于文献或来源 ID')
            key = s['study'].casefold()
            check(studies.setdefault(key,u)==u, '同一研究被拆为多个独立组')
            check(groups.setdefault(u,s['basis'])==s['basis'], '同一组依据不一致')
        pub = re.sub(r'^(https?://(dx\.)?doi.org/|doi:|pmid:)\s*','',s['publication'].casefold())
        check(pub and pub not in publications, '重复出版物，请合并')
        publications[pub]=sid
        sources[sid]=s
    claims, linked, excluded, review = {},set(),[],[]
    for c in array(d['claims']):
        shape(c,'id text status','links')
        cid=c['id']
        check(cid not in claims and c['status'] in ('observation','inference','hypothesis','pending'), '主张重复或类型非法')
        ids, seen, unknown, roles = set(),set(),set(),set()
        counted={'support':set(),'oppose':set()}
        usable=False
        for a in array(c['links']):
            shape(a,'source role scope state anchor','used quote verdict rationale review')
            sid,role=a['source'],a['role']
            check(sid in sources and role in ('support','oppose','context') and a['scope'] in ('direct','adjacent','unknown'), '关系错误')
            check(a['state'] in ('active','withdrawn','pending') and a['verdict'] in ('match','partial','mismatch','unchecked'), '状态或核对结论无效')
            s=sources[sid]
            check(a['used'] in DEPTH and DEPTH.index(a['used'])<=DEPTH.index(s['depth']), '超出阅读深度')
            if s['state']!='active' or a['state']!='active':
                excluded.append([cid,sid,role,s['state'],a['state']])
                continue
            check((sid,role) not in seen,'重复有效关系')
            seen.add((sid,role))
            ids.add(sid)
            linked.add(sid)
            if a['verdict'] in ('unchecked','mismatch') or a['used'] not in ('abstract','full'):
                check(role=='context','未读或不符的来源不得直接计入')
                review.append([cid,sid])
                continue
            check(text(a['quote']) and text(s['excerpt']) and a['quote'] in s['excerpt'] and text(a['rationale']), '引文未匹配摘录或缺少理由')
            check_review(a,c,s)
            if role=='context':
                usable |= s['kind']=='study' and a['scope']!='unknown'
                continue
            check(a['verdict']=='match' and s['kind']=='study' and a['scope']=='direct','仅可作背景')
            usable=True
            roles.add(role)
            if s['unit'] is None:
                unknown.add(sid)
            else:
                counted[role].add(s['unit'])
        if c['status']=='observation':
            check('support' in roles,'观察缺少有效直接支持')
        if c['status']=='inference':
            check(usable,'推断缺少可用研究依据')
        claims[cid]=dict(linked=len(ids), conflict=len(roles)==2, unknown=sorted(unknown),
           supportGroups=len(counted['support']),opposeGroups=len(counted['oppose']),
           sharedAcrossRoles=sorted(counted['support'] & counted['oppose']))
    check(claims,'无主张')
    return dict(search=log,claims=claims,excluded=excluded,review=review,
        unlinked=sorted(set(sources)-linked),scope='结构与局部摘录匹配通过。授权、完整原文、语义和组别仍需复核。')


def main():
    check(len(sys.argv)==3 and sys.argv[1] in ('audit','preflight'), '用法 preflight|audit 文件路径或 -')
    data=parse(sys.stdin.read() if sys.argv[2]=='-' else Path(sys.argv[2]).read_text(encoding='utf8'))
    if sys.argv[1]=='preflight':
        shape(data,'query','policy')
        return preflight(data['policy'],data['query'])
    return audit(data)


if __name__=='__main__':
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except (ValueError, OSError, RecursionError) as error:
        sys.exit('拒绝 '+str(error))
