import subprocess, json, base64, os, sys
U='wukong22lzc'; REPO='footprint-2026'
def gh(args, data=None):
    cmd=['gh','api']+args
    p=subprocess.run(cmd, input=json.dumps(data).encode() if data is not None else None, capture_output=True)
    if p.returncode!=0: return None, p.stderr.decode()[:300]
    out=p.stdout.decode().strip()
    try: return json.loads(out), None
    except Exception: return out, None
# create repo (ignore if exists)
r,e=gh(['/user/repos','-f','name='+REPO,'-f','description=2026 city footprint map','-F','private=false','-F','has_wiki=false','-F','has_projects=false'])
print('repo', 'exists' if e and 'already exists' in e else ('ok' if r else e))
# get existing ref
ref,e=gh(['/repos/%s/%s/git/ref/heads/main'%(U,REPO)])
parent=None
if ref and isinstance(ref,dict) and ref.get('object'): parent=ref['object']['sha']
print('parent',parent)
# upload blobs
tree=[]
files=[]
for root,_,fs in os.walk('.'):
    for f in fs:
        p=os.path.relpath(os.path.join(root,f),'.')
        if f in ('data_raw.json',) or f.startswith('.') or p.startswith('img/..'): continue
        files.append(p)
print(len(files),'files')
for p in sorted(files):
    b=base64.b64encode(open(p,'rb').read()).decode()
    r,e=gh(['/repos/%s/%s/git/blobs'%(U,REPO),'-X','POST','--input','-'], {'content':b,'encoding':'base64'})
    if not r or not isinstance(r,dict) or 'sha' not in r: print('blob fail',p,e); sys.exit(1)
    tree.append({'path':p.replace(os.sep,'/'),'mode':'100644','type':'blob','sha':r['sha']})
payload={'tree':tree}
if parent: payload['base_tree']=gh(['/repos/%s/%s/git/commits/%s'%(U,REPO,parent)])[0]['tree']['sha']
t,e=gh(['/repos/%s/%s/git/trees'%(U,REPO),'-X','POST','--input','-'],payload)
print('tree', 'ok' if t else e)
msg='2026 city footprint page: 11 cities, 32 photos'
c,e=gh(['/repos/%s/%s/git/commits'%(U,REPO),'-X','POST','--input','-'],{'message':msg,'tree':t['sha'],'parents':[parent] if parent else []})
print('commit', 'ok' if c else e)
if parent:
    r,e=gh(['/repos/%s/%s/git/refs/heads/main'%(U,REPO),'-X','PATCH','-f','sha='+c['sha']])
else:
    r,e=gh(['/repos/%s/%s/git/refs'%(U,REPO),'-X','POST','-f','ref=refs/heads/main','-f','sha='+c['sha']])
print('ref', 'ok' if r else e)
# pages
r,e=gh(['/repos/%s/%s/pages'%(U,REPO)])
if r and isinstance(r,dict) and r.get('html_url'):
    print('pages existing', r['html_url'])
else:
    r,e=gh(['/repos/%s/%s/pages'%(U,REPO),'-X','POST','-f','source[branch]=main','-f','source[path]=/'])
    print('pages create', (r or {}).get('html_url') if r else e)
