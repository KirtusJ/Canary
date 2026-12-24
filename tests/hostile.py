#!/usr/bin/env python3
"""Hostile messages for the tool server and damaged object files for the command. Nothing may crash or hang.
usage: hostile.py CANARY OBJECT.o [NUMBER]"""
import subprocess, random, json, os, sys, collections
import tempfile
JUMP, KIND, RETURN, GO = ('b', b'\x02', b'\xc0\x03\x5f\xd6', b'\0\0\0\x14') if os.uname().machine == 'aarch64' else ('jmp', b'\x01', b'\xc3', b'\xe9\0\0\0\0')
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
# a chain of calls as long as the file: in a module that holds, and in an object file with contracts
import hashlib, base64
def number(v):
    b = b""
    while v > 127: b += bytes([v & 127 | 128]); v >>= 7
    return b + bytes([v])
def text(b): return number(len(b)) + b
n = 40000
m = b"CN01" + KIND + number(n)
for i in range(n):
    # contract: no inputs, no free names, no result, nothing needed or given. Then code, data, calls, no stack, not said to end.
    m += text(b"f%d" % i) + bytes(5) + b"\x01" + (text(RETURN) + bytes(2) if i == 0 else text(GO) + b"\0\x01\0" + number(i - 1)) + bytes(9) + text(b"" if i == 0 else b"\x01\0")
open(d + '/chain.canary', 'wb').write(m + hashlib.sha256(m).digest())
p = subprocess.run([C, 'call', d + '/chain.canary', f'f{n - 1}'], capture_output=True, text=True, timeout=300)
if p.returncode or p.stdout != '{}\n': bad += 1; print('a long chain of calls in a module:', p.returncode, p.stderr[:200])
n = 10000
open(d + '/chain.s', 'w').write(''.join(f'.section .text.f{i},"ax"\n.globl f{i}\n.type f{i},%function\nf{i}: {"ret" if i == 0 else f"{JUMP} f{i - 1}"}\n.size f{i},.-f{i}\n' for i in range(n)))
subprocess.check_call(['cc', '-c', d + '/chain.s', '-o', d + '/chain.o'])
p = serve([call('adopt', {"object": base64.b64encode(open(d + '/chain.o', 'rb').read()).decode(), "contracts": {"functions": [{"name": f"f{i}", "in": []} for i in reversed(range(n))]}}), '{"jsonrpc":"2.0","id":9,"method":"ping"}'], 300)
if '"id":9' not in p.stdout or p.returncode: bad += 1; print('a long chain of calls in an object file:', p.returncode, p.stderr[:200])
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
print(f'{len(L) + 2} hostile messages and modules, {sum(st.values())} damaged object files ({st[0]} still fine), {bad} crashes')
sys.exit(bad > 0)
