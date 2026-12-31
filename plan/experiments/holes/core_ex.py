import random,struct,subprocess
random.seed(5); M=(1<<64)-1; n=0; recs=[]; want=[]
for _ in range(60000):
    sums=[]; reason=[]; k=random.randint(1,8)
    for i in range(9):
        parts=[]
        for _ in range(random.choice([1,1,1,2,7])):
            v=random.choice([-(1<<96),(1<<96)-1,(1<<95),-(1<<95),random.randint(-(1<<96),(1<<96)-1),random.randint(-9,9),1<<96,-(1<<96)-1 if random.random()<.1 else 0])
            parts.append((random.choice([256,256,256,3,7]),v))
        sums.append(parts); reason.append((i,random.choice([1,(1<<30)-1,1<<29,random.randint(1,(1<<30)-1),0,2]) if i<=k else 0))
    ok=all(-(1<<96)<=v<(1<<96) for (i,t) in reason if t for _,v in sums[i]); acc={}
    for i,t in reason:
        for x,v in sums[i]: acc[x]=acc.get(x,0)+(v*t if i==0 else -v*t)
    mu=reason[0][1]
    true=all(acc.get(x,0)==0 for x in (3,7)) and acc.get(256,0)>-mu
    r=[]
    for p in sums:
        w=[len(p)]
        for x,v in p: v&=(1<<128)-1; w+=[x,v&M,v>>64]
        r+=w+[0]*(24-len(w))
    for i,t in reason: r+=[i,t]
    recs.append(struct.pack('<%dQ'%len(r),*r)); want.append(true)
open('ex.bin','wb').write(b''.join(recs)); open('ex.want','w').write(''.join('1' if w else '0' for w in want))
