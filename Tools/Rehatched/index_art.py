"""Rebuild import selection, dimensions, source hashes and installed art metadata.
Run after repacking art. No internet access or engine is required.
"""
from pathlib import Path
from PIL import Image
from hashlib import sha256
import json,re,collections,argparse
HERE=Path(__file__).resolve().parent
PLUGIN=HERE.parents[1]/'Plugins/BackyardMMO'
A=PLUGIN/'SourceAssets'
D=PLUGIN/'Content/Data'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def obj(p):
 def safe(s):
  s=re.sub('[^A-Za-z0-9_]','_',s)
  return ('T_'+s if s[0].isdigit() else s)
 parts=[safe(t) for t in p.with_suffix('').parts]
 return '/BackyardMMO/Art/'+'/'.join(parts)+'.'+parts[-1]
def index():
 groups=read(HERE/'image-sets.json')
 logical=read(HERE/'logical-size.json')
 art={v:k for k,ls in groups.items() for v in ls}
 previous=read(D/'asset-manifest.json')
 entries={r['source']:r for r in previous['assets']}
 allfiles={p.relative_to(A).as_posix():p for p in A.rglob('*') if p.is_file()}
 missing=(art.keys()|entries.keys())-allfiles.keys()
 if missing:raise ValueError('Missing inputs '+str(sorted(missing)))
 runtime=set(art)
 for name,file in sorted(allfiles.items()):
  ext=file.suffix.lower()
  if ext=='.wav':runtime.add(name)
  if name not in entries:
   if name not in art:raise ValueError('Unclassified new input '+name)
   entries[name]={'source':name,'objectPath':obj(Path(name)),'importable':True}
  row=entries[name]
  digest=sha256(file.read_bytes()).hexdigest()
  if name in art:
   with Image.open(file) as im:
    row.update(width=im.width,height=im.height,logicalWidth=logical[name][0],logicalHeight=logical[name][1],mode=im.mode)
   row['artSet']=art[name]
  elif row.get('sha256')!=digest:raise ValueError('Unregistered change to '+name)
  row.update(bytes=file.stat().st_size,sha256=digest,runtime=name in runtime)
 previous['assets']=[entries[k]for k in sorted(entries)]
 write(D/'asset-manifest.json',previous)
 # Record both old Flash provenance and installed output data. Do not rewrite
 # the server catalogue, economy or game rules to reflect display-only changes.
 def update(o,name=None):
  if isinstance(o,list):
   for x in o:update(x)
  if not isinstance(o,dict):return
  key=o.get('texture') or o.get('path') or name
  if isinstance(key,str) and key in art and 'sha256' in o:
   e=entries[key]
   if o['sha256']!=e['sha256']:
    o.setdefault('originalSourceSha256',o['sha256'])
   for k in ('sha256','bytes','width','height','mode'):
    if k in o:o[k]=e[k]
  for k,v in list(o.items()):update(v,k)
 for f in [*D.glob('*-art.json'),*D.glob('*-art-provenance.json')]:
  if f.stem in ('champions-art','rehatched-unit-art'):continue # keep server reference tables byte-exact
  data=read(f);before=json.dumps(data);update(data)
  if json.dumps(data)!=before:
   if 'originalPixelsModified' in data:data['originalPixelsModified']=True
   data['releaseArt']='Rehatched NXT 0.5.3. Source traces describe historical input. The installed texture hashes and dimensions are in asset-manifest.json.'
   if 'policy' in data and type(data['policy']) is str:data['policy']=data['releaseArt']
   write(f,data)
 report=read(D/'conversion-report.json')
 report.update(assetFiles=len(entries),importableAssets=sum(r['importable'] for r in entries.values()),sourceBytes=sum(r['bytes']for r in entries.values()),runtimeAssets=len(runtime),runtimeTextures=len(art),runtimeWaves=len(runtime)-len(art))
 write(D/'conversion-report.json',report)
 print('Runtime',len(art),'textures +',len(runtime)-len(art),'NXT WAV files.',len(entries)-len(runtime),'reference/source files.')
if __name__=='__main__':index()
