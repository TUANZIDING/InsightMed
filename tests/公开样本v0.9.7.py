"""Read SciFact release from stdin, display short dev pairs or score frozen labels."""
import sys,io,tarfile,json,hashlib
from pathlib import Path
blob=sys.stdin.buffer.read()
if hashlib.sha256(blob).hexdigest()!='11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be': raise ValueError('unexpected release')
with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as z:
 def rows(name):
  return [json.loads(l) for l in z.extractfile('data/'+name+'.jsonl')]
 claims=rows('claims_dev')
 corpus={str(d['doc_id']):d['abstract'] for d in rows('corpus')}
pairs=[]
for c in claims:
 for k in c['cited_doc_ids']:
  doc=str(k)
  if len(' '.join(corpus[doc]))<=1000:
   pairs.append((str(c['id'])+'-'+doc,c['claim'],corpus[doc],c['evidence'].get(doc,[])))
   break
 if len(pairs)==8:break
if len(sys.argv)==1:
 for key,c,doc,_ in pairs:
  print(key,c,*enumerate(doc))
else:
 predictions=json.loads(Path(sys.argv[1]).read_text())
 assert list(predictions)==[p[0] for p in pairs]
 for k,c,doc,gold in pairs:
  label=gold[0]['label'] if gold else 'NEI'
  print(json.dumps(dict(id=k,label=label,rationales=[item['sentences'] for item in gold],prediction=predictions[k])))
