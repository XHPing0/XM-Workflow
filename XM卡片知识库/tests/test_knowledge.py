"""Offline regression tests. Use tools/run.py to select XM's Python environment."""
import ast
import hashlib
import json
import re
import sys
import unittest
from functools import cache
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator as Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import build
import extract
import manual
import rules
from extract import read, PROJECT, PANELS, scan

M = read('manifest.json')
CARDS = {k:read(row['file']) for k,row in M['cards'].items()}
CASES = read('reports/scenarios.json')
PAN = read('reports/panels.json')
RT = read('reports/roundtrip.json')
COV = read('reports/coverage.json')

@cache
def file_lines(file):
    return (PROJECT/file).read_text(encoding='utf-8-sig').splitlines()

def walk(doc):
    if isinstance(doc,dict):
        for val in doc.values():
            yield from walk(val)
    elif isinstance(doc,list):
        for val in doc:
            yield from walk(val)
    elif isinstance(doc,str):
        yield doc

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError('重复 JSON 键 '+k)
        out[k]=v
    return out

class KnowledgeTests(unittest.TestCase):
    maxDiff=1200

    def test_shapes(self):
        for f in ROOT.rglob('*.json'):
            json.loads(f.read_text('utf-8-sig'),object_pairs_hook=unique,parse_constant=lambda s:self.fail(s))
        for name,files in [('manifest',['manifest.json']),('card',list((ROOT/'cards').glob('*.json'))),
                           ('rule',list((ROOT/'rules').glob('*.json'))),('scenario',list((ROOT/'examples').glob('*.json')))]:
            schema=read('schemas/'+name+'.schema.json')
            Validator.check_schema(schema)
            check=Validator(schema)
            for f in files:
                for err in check.iter_errors(read(f)):
                    self.fail(f'{f} {err.json_path} {err.message}')

    def test_coverage(self):
        self.assertEqual(set(PANELS),set(CARDS))
        self.assertEqual(set(CARDS),set(PAN))
        self.assertEqual({f.stem for f in (ROOT/'cards').glob('*.json')},set(CARDS))
        self.assertEqual(set(CARDS),set(read('rules/ports.json')['cards']))
        for t,c in CARDS.items():
            sites,enum=scan(t)
            keys=set(c['fields'])
            self.assertEqual(keys,{k for k,v in sites.items() if 'save' in v})
            self.assertEqual(t,c['type'])
            for k,vals in enum.items():
                self.assertEqual(c['fields'][k]['enum'],vals)
            for test in PAN[t]['checks']:
                self.assertTrue(test['ok'],test)
                self.assertFalse(set(test.get('changes',{}))-keys)
            for k,v in PAN[t]['defaults'].items():
                f=c['fields'][k]
                self.assertEqual(f.get('uiDefault',f.get('uiSample')),v)
            for k,v in PAN[t]['enums'].items():
                if k=='成员':
                    self.assertEqual(set(v)-set(c['fields'][k].get('exclude',[])),set(c['fields'][k]['itemEnum']))
                elif '.' in k:
                    a,b=k.split('.')
                    self.assertEqual(v,c['fields'][a]['children'][b]['enum'])
                else:
                    self.assertEqual(v,c['fields'][k]['enum'])
        nav=CARDS['录制']['fields']['寻路设定']['children']
        for k,v in PAN['录制']['pathfinder']['defaults'].items():
            self.assertEqual(nav[k]['engineDefault'],v)
            self.assertEqual(nav[k]['uiDefault'],v)
        for k,v in PAN['录制']['pathfinder']['enums'].items():
            self.assertEqual(nav[k]['enum'],v)

    def test_references(self):
        for name in M['reports']:
            self.assertTrue((ROOT/name).is_file())
        for doc in list(CARDS.values())+[read(i['file']) for i in M['rules']+M['scenarios']]+[read('reports/differences.json')]:
            for value in walk(doc):
                if re.fullmatch(r'.+\.py:\d+',value):
                    path,n=value.rsplit(':',1)
                    self.assertTrue((PROJECT/path).resolve().is_relative_to(PROJECT))
                    self.assertTrue(1<=int(n)<=len(file_lines(path)),value)
                elif re.fullmatch(r'(?:reports|rules|cards|examples)/[^ ]+\.json',value):
                    self.assertTrue((ROOT/value).is_file(),value)
        for file in ROOT.rglob('*.md'):
            for link in re.findall(r'\]\(([^)]+)\)',file.read_text('utf-8')):
                self.assertTrue((file.parent/link).is_file(),link)
        for name,h in COV['sources'].items():
            self.assertIn(Path(name).parts[0],{'XM源码','XM工作流编辑器','xm_mcp'},name)
            self.assertEqual(h,hashlib.sha256((PROJECT/name).read_bytes()).hexdigest(),name)

    def test_rule_anchors(self):
        # Only the requested method is eligible. Moving it recalculates the line.
        body='class A:\n    def save(self):\n        return 1\nclass B:\n    def save(self):\n        return 2\n'
        def resolve(text,site):
            file=Path('anchor_fixture.py')
            with patch.object(extract,'tree',return_value=ast.parse(text)), \
                    patch.object(extract,'source_lines',return_value=text.splitlines()):
                return extract.source_line(file,site)
        self.assertEqual(resolve(body,'B.save:return'),6)
        self.assertEqual(resolve('\n\n'+body,'B.save:return'),8)
        with self.assertRaises(ValueError):
            resolve(body,'B.renamed')
        with self.assertRaises(ValueError):
            resolve(body+'        return 3\n','B.save:return')
        with self.assertRaises(ValueError):
            resolve(body+body,'B.save')
        for item in M['rules']:
            sites=read(item['file'])['sources']
            self.assertEqual(len(sites),len(set(sites)),item['file'])
            for site in sites:
                self.assertIn(site.rsplit(':',1)[0],COV['sources'],site)

    def params(self,t,p):
        fields=CARDS[t]['fields']
        self.assertFalse(set(p)-set(fields),(t,p))
        for key,x in p.items():
            f=fields[key]
            self.assertTrue(Validator({'type':f['type']}).is_valid(x),(t,key,x))
            if 'enum' in f:
                self.assertIn(x,f['enum'])
            self.assertNotIn(x,f.get('exclude',[]))
            if 'uiRange' in f and x!='':
                self.assertTrue(f['uiRange'][0]<=float(x)<=f['uiRange'][1])
            if key in ('目标条件','基础条件','录制配置','循环设置'):
                self.assertFalse(set(x)-set(f['children']))
        if t in ('顺序','组合'):
            self.assertEqual(len(p['成员']),len(p['成员设置']))
            for member,values in zip(p['成员'],p['成员设置']):
                self.assertIn(member,fields['成员']['itemEnum'])
                self.params(member,values)

    def test_examples(self):
        self.assertEqual({r['file'] for r in RT if r['ok']},{s['file'] for s in M['scenarios']})
        self.assertEqual({s['file'] for s in M['scenarios']},{p.relative_to(ROOT).as_posix() for p in (ROOT/'examples').glob('*.json')})
        for item in M['scenarios']:
            d=read(item['file'])
            graph=d['graph']
            ids={x['id']:x for x in graph['nodes']}
            self.assertEqual(len(ids),len(graph['nodes']))
            self.assertEqual(sum(n['type']=='启停' for n in ids.values()),1)
            for node in ids.values():
                self.params(node['type'],node['params'])
            for e in graph['edges']:
                for side,kind in [('from','outputs'),('to','inputs')]:
                    n=ids[e[side]['node']]
                    port=e[side]['port']
                    match=re.fullmatch(r'#(\d+) (参数|条件)',port)
                    if match:
                        member=n['params']['成员'][int(match[1])-1]
                        self.assertIn(match[2],CARDS[member]['ports']['common'][kind])
                    elif kind=="outputs" and n["type"]=="调用" and port.startswith("结果·"):
                        self.assertIn(port[3:],n["params"]["results"])
                    elif kind=="outputs" and n["type"]=="场景" and port.startswith("场景·"):
                        self.assertIn(port[3:],{r["branch_id"] for r in n["params"]["candidates"]})
                        names = {s["scene_id"] for s in graph["settings"]["scenes"]}
                        for row in n["params"]["candidates"]:
                            self.assertIn(row["scene_id"],names)
                    else:
                        self.assertIn(port,CARDS[n['type']]['ports']['common'][kind])
                term=e['params'].get('循环设置',{}).get('终止',{})
                if term.get('启用'):
                    self.assertIn(int(term['节点']),ids)
            for case in d['validation']['cases']:
                self.assertEqual(case['expected_actions'],case['actual_actions'])
        self.assertTrue(all(v['ok'] for v in CASES['checks']))
        self.assertEqual(sum(len(read(row['file'])['validation']['cases']) for row in M['scenarios']),CASES['simulations'])

    def test_snippets(self):
        for k,c in CARDS.items():
            for name in ('minimal','typical'):
                self.params(k,c['examples'][name])
                self.assertTrue(c['snippetCompilation'][name]['compiled'])
                self.assertFalse(c['snippetCompilation'][name]['issues'])
            self.assertTrue(c['examples']['invalid']['reason'])

    def test_exclusions(self):
        self.assertIn('参数',CARDS['变化']['ports']['common']['outputs'])
        self.assertIn('变化',CARDS['组合']['fields']['成员']['itemEnum'])
        self.assertIn('出现',CARDS['变化']['fields']['目标状态']['allowedEnum'])
        self.assertIn('目标出现',CARDS['变化']['fields']['目标状态']['allowedEnum'])
        self.assertNotIn(0,CARDS['变化']['fields']['最小位移px'].get('exclude', []))
        self.assertIn('参数',CARDS['延迟']['ports']['common']['inputs'])
        for c in CARDS.values():
            self.assertFalse({'真','假'} & set(c['fields']))
        diagnostics=read('rules/connections.json')['diagnostics']
        codes={d['code'] for d in diagnostics if d['cause'] and d['fix']}
        self.assertEqual(len(codes),len(diagnostics))
        self.assertTrue({'unknown_source_port','invalid_member_type_for_container'}<=codes)

    def test_regeneration(self):
        def same(name,data):
            if isinstance(data,str):
                self.assertEqual((ROOT/name).read_text('utf-8'),data,name)
            else:
                self.assertEqual(read(name),json.loads(json.dumps(data)),name)
        for name,r in rules.build().items():
            same('rules/'+name+'.json',r)
        with patch.object(build,'write',same),patch.object(manual,'write',same):
            build.make()
            manual.render()

if __name__=='__main__':
    unittest.main(verbosity=2)

