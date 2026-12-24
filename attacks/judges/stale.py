#!/usr/bin/env python3
"""Old reasons, new code. Changes bytes of accepted modules at random, in the code and in the notes, WITHOUT looking for new reasons, and lets the checker
judge. What it still accepts runs in emulate.py, which knows no rule. What is accepted and does no harm joins the others and is changed further, so false
claims that nobody looks at can pile up until they do harm.
usage: stale.py HUMBOLDT CANARY x86-64|arm64 SECONDS [SEED]"""
import collections, hashlib, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bases, emulate
CHECK, B, machine, SECONDS, R, SEED = bases.ready(sys.argv, __doc__); ARM = machine == 'arm64'
for b in B: b.people = [b.m]
def patch(b,m):
    """A few places and bytes"""
    p={}; k=R.choice([1,1,1,1,2,2,3])
    for _ in range(k):
        q=R.random()
        if q<.55:       # code of the last function, sometimes of all
            lo,hi=(b.start,b.end) if R.random()<.9 else (0,b.length)
            if ARM:
                at=b.at+lo+4*R.randrange(max(1,(hi-lo)//4)); w=int.from_bytes(m[at:at+4],'little'); z=R.randrange(6)
                if z==0: w^=1<<R.randrange(32)
                elif z==1: f=R.choice([0,5,16,10]); w=w&~(31<<f)|R.choice([0,1,2,3,4,8,9,31,R.randrange(32)])<<f
                elif z==2: o=b.at+lo+4*R.randrange(max(1,(hi-lo)//4)); w=int.from_bytes(m[o:o+4],'little')
                elif z==3: w=0xd503201f
                elif z==4: w=w&~(0xfff<<10)|R.randrange(4096)<<10
                else: w^=R.choice([1<<10,1<<12,1<<31,1<<30,1<<29,1,1<<5,1<<16,1<<24])
                for i,x in enumerate(w.to_bytes(4,'little')): p[at+i]=x
            else:
                at=b.at+R.randrange(lo,hi); z=R.randrange(5)
                if z==0: p[at]=m[at]^1<<R.randrange(8)
                elif z==1: p[at]=R.choice([0,1,0xff,0x7f,0x80,0x90,R.randrange(256)])
                elif z==2: p[at]=(m[at]+R.choice([-1,1,2,-2,8,-8]))%256
                elif z==3: p[at]=m[b.at+R.randrange(lo,hi)]
                else:
                    for i in range(R.randrange(1,5)):
                        if at+i<b.at+hi: p[at+i]=0x90
        elif q<.97 or not b.link_at:
            at=R.randrange(*b.claims); z=R.randrange(5)
            if z==0: p[at]=m[at]^1<<R.randrange(8)
            elif z==1: p[at]=(m[at]+R.choice([-1,1,2,-2]))%256
            elif z==2: p[at]=R.choice([0,1,2,3,0x20,0x40,0x60,0x80,0xff,0xfe,0x7f])
            elif z==3: p[at]=m[R.randrange(*b.claims)]
            else: p[at]=R.randrange(256)
        else: at=R.choice(b.link_at); p[at]=(m[at]+R.choice([-1,1,2,-2,3,-3,4,-4]))%256
    return p
start = time.time(); tried = taken = runs = bad = longer = 0; hits = collections.Counter()
while time.time() - start < SECONDS and bad < 12:
    b = R.choice(B); m = R.choice(b.people); xs = []
    for _ in range(300):
        x = bytearray(m)
        for at, v in patch(b, m).items(): x[at] = v
        if x != m: xs.append(bytes(x[:-32]) + hashlib.sha256(x[:-32]).digest())
    ok = CHECK.ask(xs); tried += len(xs)
    for x, k in zip(xs, ok):
        if not k: continue
        taken += 1; code = x[b.at:b.at + b.length] + b.code[b.length:]; key = hashlib.md5(code).digest(); good = True
        if key not in b.seen:
            b.seen.add(key); hits[b.name] += 1
            if ARM: emulate.UNDECIDED.update(emulate.undecided([code]))
            for _ in range(14):
                env = emulate.some(R, b.head)
                if env is None: break
                runs += 1; q = emulate.Run(machine, code, b.places, b.data_at, b.tables, b.doors, emulate.number(b.head, env), {'flush': R.getrandbits(1)}, R.getrandbits(32), limit=20000)
                if q.endless: longer += not k >> 1 & 1; good = False; break
                if q.harm and q.harm not in ('in pieces', 'not decided'):
                    bad += 1; good = False; f = f'stale-{machine}-{SEED}-{bad}.canary'; open(f, 'wb').write(x)
                    print(f'{b.name}: {q.harm}, with {env}, marks {k >> 1}, see {f}\n  was {b.code[b.start:b.end].hex()}\n  is  {code[b.start:b.end].hex()}', flush=True); break
        if good:
            if len(b.people) < 60: b.people.append(x)
            else: b.people[R.randrange(1, 60)] = x
print(f'{machine}, seed {SEED}: {tried} changed modules out of {len(B)} functions, {taken} accepted, {sum(hits.values())} different codes, {runs} runs, {longer} took longer than 20000 steps though said to end, {bad} DID HARM')
sys.exit(bad > 0)
