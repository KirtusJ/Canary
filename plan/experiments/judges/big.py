# Exact judge for the heart: Python's whole numbers have no limit.
import random,struct,sys
random.seed(int(sys.argv[2])); out=open(sys.argv[1],'wb'); M=(1<<64)-1; yes=0
def rec(parts):
    w=[len(parts)]
    for n,k in parts: w+=[n,k&M,(k>>64)&M]
    return w+[0]*(24-len(w))
def big():
    b=random.choice([1,2,8,60,64,66,95,96,97,98,99,126]); v=random.getrandbits(b)
    if random.random()<.4: v=(1<<b)-1-random.getrandbits(2)
    return max(-(1<<127),min((1<<127)-1,v*random.choice([1,-1])))
for i in range(120000):
    names=random.sample(range(256),2); nf=random.randint(1,8)
    facts=[]
    for _ in range(nf):
        facts.append([(n,big()) for n in random.sample(names,random.randint(0,2))]+[(256,big())])
        if random.random()<.1: facts[-1].append(facts[-1][0])     # a name twice
    lam=[random.choice([1,2,3,(1<<30)-1,random.getrandbits(30)|1]) for _ in facts]
    mu=random.choice([1,1,2,(1<<30)-1,random.getrandbits(30)|1])
    mode=random.random()
    if mode<.5 : goal=[(256,random.choice([-1,0,1,big()]))]
    else:                              # a goal that really follows, or just not
        t={}
        for f,l in zip(facts,lam):
            for n,k in f: t[n]=t.get(n,0)+l*k
        mu=1; c=t.pop(256,0)+random.choice([-1,0,0,1])
        goal=[(n,k) for n,k in t.items() if k]+[(256,c)]
        if any(not -(1<<127)<=k<(1<<127) for _,k in goal): goal=[(256,-1)]
    t={}
    for n,k in goal: t[n]=t.get(n,0)+mu*k
    for f,l in zip(facts,lam):
        for n,k in f: t[n]=t.get(n,0)-l*k
    rest=t.pop(256,0); holds=int(all(v==0 for v in t.values()) and rest>-mu)
    if i==0: # the reviewer's case: 2^97-1 >= 0, twice, gives -1 >= 0
        goal=[(256,-1)];mu=1;facts=[[(256,(1<<97)-1)]]*2;lam=[(1<<30)-1]*2;holds=0
    yes+=holds
    w=[holds]+rec(goal)
    for j in range(8): w+=rec(facts[j]) if j<len(facts) else [0]*24
    w+=[0,mu]
    for j in range(8): w+=[1+j,lam[j]] if j<len(facts) else [0,0]
    out.write(struct.pack('<%dQ'%len(w),*w))
print(yes,'of 120000 are true')
