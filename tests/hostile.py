#!/usr/bin/env python3
"""Hostile messages for the tool server and damaged object files for the command. Nothing may crash or hang.
usage: hostile.py CANARY OBJECT.o [NUMBER]"""
import subprocess, random, json, os, sys, collections
import tempfile
C = os.path.abspath(sys.argv[1]); R = random.Random(5); d = tempfile.mkdtemp(); bad = 0
# hostile lines to the tool server
def serve(lines, t=60):
    p=subprocess.run([C,'mcp'],input='\n'.join(lines)+'\n',capture_output=True,text=True,timeout=t)
    return p
def call(name,args,i=1): return json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
L=[('deep lists','['*200000), ('deep in a call', '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"call","arguments":{"name":"canary_sum_u32","arguments":'+'['*100000+']'*100000+'}}}'),
   ('zero of 10^15', call('call',{"name":"canary_sum_u32","arguments":[{"zero":10**15},10**15]})), ('zero of 10^10', call('call',{"name":"canary_sum_u32","arguments":[{"zero":10**10},10**10]})),
   ('negative length', call('call',{"name":"canary_sum_u32","arguments":[[],-1]})), ('huge number', call('call',{"name":"canary_sum_u32","arguments":[[1],"99999999999999999999999999"]})),
   ('no arguments', call('call',{"name":"canary_sum_u32"})), ('null', 'null'), ('list', '[]'), ('name a number', call('call',{"name":5,"arguments":[]})), ('odd unicode', call('functions',{"find":"\ud800\u0000é"})),
   ('object not base64', call('adopt',{"object":"%%%","contracts":{"functions":[]}})), ('contracts empty', call('adopt',{"object":"AAAA","contracts":{}})), ('graph far', call('graph',{"at":-2**70}))]
for what,l in L:
    p=serve([l,'{"jsonrpc":"2.0","id":9,"method":"ping"}'])
    ok='"id":9' in p.stdout
    if not ok or p.returncode: bad += 1; print('the server did not go on after:', what, p.returncode, p.stderr[:200])
# damaged object files
b=open(sys.argv[2],'rb').read(); j=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/corpus/corpus.json')); j['functions']=j['functions'][:2]; json.dump(j,open(d+'/two.json','w'))
st=collections.Counter()
for k in range(int(sys.argv[3]) if len(sys.argv)>3 else 500):
    c=bytearray(b)
    for _ in range(R.choice([1,1,2,5,20])):
        i=R.choice([R.randrange(64),len(c)-1-R.randrange(min(len(c),64*60)),R.randrange(len(c))]); c[i]=R.choice([0,255,1,128,R.randrange(256)])
    if R.random()<.1: c=c[:R.randrange(len(c))]
    open(d+'/x.o','wb').write(c)
    p=subprocess.run([C,'adopt',d+'/x.o',d+'/two.json','--limit','20000'],capture_output=True,text=True,timeout=60)
    s='panic' if 'panicked' in p.stderr else p.returncode
    st[s]+=1
    if s not in (0,1): bad += 1; print(s,p.stderr[:300])
print(f'{len(L)} hostile messages, {sum(st.values())} damaged object files ({st[0]} still fine), {bad} crashes')
sys.exit(bad > 0)
