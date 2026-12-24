import subprocess,json,re,sys,time
C='/home/claude/now/Canary/target/release/canary'; N='/tmp/canary'
heads={}; cur=None
for l in open('/home/claude/lab/ec01/EC01/out/std.ec'):
    l=l.rstrip()
    if l.startswith('fn '): cur=re.match(r'fn (\w+)',l)[1]; heads[cur]={'h':l,'needs':[],'gives':[]}
    else:
        m=re.match(r'\s+(needs|gives) (.*)',l)
        if m: heads[cur][m[1]].append(m[2])
only=sys.argv[1:]; ok=0; skip=[]; out=[]
for n,h in heads.items():
    if only and n not in only: continue
    j=json.loads(subprocess.run([C,'show','std',n],capture_output=True,text=True).stdout); j=j if 'bytes' in j else j['functions'][0]
    if j['data'] or j['calls']: skip.append(n); continue
    t=h['h']+'\n'+''.join('  %s %s\n'%(k,', '.join(h[k])) for k in('needs','gives') if h[k]); b=j['bytes'][:2*j['code']]
    t+=''.join('  on x86-64 %s\n'%b[i:i+100] for i in range(0,len(b),100))
    s=time.time(); r=subprocess.run([N,'make','-','-o','/tmp/x.canary','--steps','6000000000'],input=t.encode(),capture_output=True); s=time.time()-s
    e=r.stderr.decode().strip().split('\n')
    if r.returncode==0: ok+=1; out.append(t)
    print('%-26s %4d B %6.2fs %s'%(n,j['code'],s,'accepted' if r.returncode==0 else ' '.join(e[:2])[:170]),flush=True)
print(ok,'accepted; left out for tables or calls:',len(skip),*skip)
