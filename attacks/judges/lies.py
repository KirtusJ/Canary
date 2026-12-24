#!/usr/bin/env python3
"""Well-formed lies. Changes what an accepted module claims at its links, lets the checker judge, and compares every claim that is still accepted with
the truth, in an emulated run. A claim that is accepted and false once is a hole, whether harm follows or not. (The hole of December 24, 2026 in the checker of
0.2 was found by Claude 2 in the text. This program finds it within a minute.)
usage: lies.py HUMBOLDT CANARY x86-64|arm64 SECONDS [SEED]"""
import collections, copy, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bases, emulate, links
CHECK, B, machine, SECONDS, R, SEED = bases.ready(sys.argv, __doc__); ARM = machine == 'arm64'; M = 2**64 - 1
B = [b for b in B if b.links]
for b in B: b.people = [links.Module(b.m)]
def norm(c,t):
    d={}
    for i,a in t: d[i]=d.get(i,0)+a
    return (c,tuple(sorted((i,a) for i,a in d.items() if a))[:6])
def small(): return R.choice([0,0,1,-1,2,-2,3,4,-4,7,8,-8,15,16,-16,32,64,255,-255])
def some_sum(b,g,k):
    q=R.random(); f=b.frame+len(g.tables)+len(g.parts); n=f+len(k.names)
    if q<.3: return (abs(small()),())
    pool=[x for r in k.regs if r[3] for x in [r[3]]]+[x[4] for x in k.stack]+[x for x in k.facts]
    if q<.55 and pool: c,t=R.choice(pool); return norm(c+small(),t)
    t=[(R.choice([R.randrange(n),R.randrange(f,n) if n>f else R.randrange(n),R.randrange(1+(12 if ARM else 6),f) if f>1+(12 if ARM else 6) else R.randrange(n)]),R.choice([1,1,1,-1,2,4,8,-1])) for _ in range(R.choice([1,1,2,3]))]
    return norm(small(),t)
W=[64,64,32,32,16,8]
def lie(b,m):
    g=m.functions[-1] if R.random()<.95 else R.choice(m.functions)
    if not g.links: g=m.functions[-1]
    k=R.choice(g.links); q=R.random()
    if q<.22:           # a register nobody spoke of
        free=[r for r in range(16 if not ARM else 31) if r not in {x[0] for x in k.regs} and not (r==4 and not ARM)]
        if free:
            w=R.choice(W); k.regs.append([R.choice(free),w,int(w<64 and R.random()<.5),some_sum(b,g,k)]); k.regs.sort(key=lambda x:x[0]); return 'register'
    if q<.42 and k.regs:
        x=R.choice(k.regs); z=R.randrange(6)
        if x[3] is None or z==0: x[3]=some_sum(b,g,k); x[2]&=x[1]<64
        elif z==1: x[3]=norm(x[3][0]+small(),x[3][1])
        elif z==2: x[1]=R.choice(W); x[2]=int(x[1]<64 and R.random()<.5)
        elif z==3: x[2]^=x[1]<64
        elif z==4: k.regs.remove(x)
        else: x[3]=norm(x[3][0],[(i,a*R.choice([1,2,-1])) for i,a in x[3][1]])
        return 'register changed'
    if q<.52 and k.names:
        i=R.randrange(len(k.names)); _,lo,hi=k.names[i]; z=R.randrange(3)
        if z==0: lo=min(hi,lo+R.choice([1,2,8]))
        elif z==1: hi=max(lo,R.choice([hi-1,hi//2,lo+1,255,2**32-1])); 
        else: hi=lo
        k.names[i]=(0,lo,max(lo,hi)); return 'range'
    if q<.74:
        z=R.randrange(4)
        if k.facts and z==0: i=R.randrange(len(k.facts)); c,t=k.facts[i]; k.facts[i]=(c-abs(small())-1,t); return 'fact stronger'
        if k.facts and z==1: i=R.randrange(len(k.facts)); c,t=k.facts[i]; k.facts[i]=(-c,tuple((j,-a) for j,a in t)); return 'fact turned'
        k.facts.insert(R.choice([0,len(k.facts)]),some_sum(b,g,k)); return 'fact'
    if q<.82:
        if k.stack and R.random()<.6:
            x=R.choice(k.stack); z=R.randrange(4)
            if z==0: x[0]=max(0,x[0]+R.choice([8,-8,4,-4,16]))
            elif z==1: x[1]^=1; x[2],x[3]=(32,1) if x[1] else (64,0)
            else: x[4]=some_sum(b,g,k)
            k.stack.sort(key=lambda x:-x[0])
        else: k.stack.append([R.choice([8,16,24,32,k.depth or 8]),0,64,0,some_sum(b,g,k)]); k.stack.sort(key=lambda x:-x[0])
        return 'stack'
    if q<.86 and g.order: i=R.randrange(g.order); c,t=k.order[i]; k.order[i]=some_sum(b,g,k) if R.random()<.5 else norm(c+small(),t); return 'order'
    if q<.88: k.depth=max(0,k.depth+R.choice([8,16,-8,-16])); return 'depth'
    if q<.90 and g.parts: i=R.randrange(len(g.parts)); x,s=g.parts[i]; g.parts[i]=(x,max(1,min(63,s+R.choice([1,-1])))); return 'part'
    if q<.92: g.block=(max(0,g.block[0]+R.choice([0,16,-16])),max(0,g.block[1]+R.choice([0,16,-16,32]))); return 'block'
    if q<.94: k.names.append((0,0,R.choice([0,1,255,M]))); return 'name'
    a=bytearray(g.answers)
    for _ in range(R.choice([1,1,2])):
        z=R.randrange(3); i=R.randrange(len(a)+1)
        if z==0 and i<len(a): a[i]=R.choice([0,1,2,255,254,a[i]^1<<R.randrange(8)])
        elif z==1: a[i:i]=bytes([R.choice([0,0,1,2,255])])
        elif i<len(a): del a[i]
    g.answers=bytes(a); return 'answers'
start = time.time(); tried = taken = runs = visits = bad = 0; by = collections.Counter(); got = collections.Counter()
while time.time() - start < SECONDS and bad < 8:
    b = R.choice(B); parent = R.choice(b.people); ms = []
    for _ in range(200):
        m = copy.deepcopy(parent); what = [lie(b, m) for _ in range(R.choice([1, 1, 1, 2, 2, 3]))]
        try: ms.append((m, m.bytes(), what))
        except (ValueError, OverflowError): pass
    ok = CHECK.ask([x[1] for x in ms]); tried += len(ms)
    for (m, x, what), k in zip(ms, ok):
        by.update(what)
        if not k: continue
        taken += 1; got.update(what); good = True
        for _ in range(8):
            env = emulate.some(R, b.head)
            if env is None: break
            q = links.Watch(m, machine, b.code, b.places, b.data_at, b.tables, b.doors, emulate.number(b.head, env), {'flush': R.getrandbits(1)}, R.getrandbits(32)); runs += 1; visits += q.visits
            if q.lies:
                bad += 1; good = False; f = f'lie-{machine}-{SEED}-{bad}.canary'; open(f, 'wb').write(x); print(f'{b.name}: {what}: {q.lies} | {env} | {f}'[:900], flush=True); break
        if good:
            if len(b.people) < 40: b.people.append(m)
            else: b.people[R.randrange(1, 40)] = m
print(f'{machine}, seed {SEED}: {tried} lies about {len(B)} functions, {taken} accepted, {runs} runs, {visits} visits to links, {bad} FALSE CLAIMS BELIEVED' if bad else f'{machine}, seed {SEED}: {tried} lies about {len(B)} functions, {taken} accepted, {runs} runs, {visits} visits to links, no false claim believed')
print('accepted of', ', '.join(f'{w} {got[w]}/{by[w]}' for w in by)); sys.exit(bad > 0)
