import random,struct,subprocess
from fractions import Fraction as Q
R=random.Random(5); T=[]
def near(q,p,lo):   # nearest with p digits, ties to even
    if q==0: return Q(0)
    e=0
    while q/Q(2)**e>=2**p: e+=1
    while q/Q(2)**e<2**(p-1): e-=1
    x=q/Q(2)**e; n=x.numerator//x.denominator; r=x-n
    if r>Q(1,2) or r==Q(1,2) and n&1: n+=1
    return n*Q(2)**e
for i in range(600):
    k=R.randrange(12); a=R.choice([0,1,R.randrange(100),R.randrange(10**6),R.randrange(1<<62) if k==0 else 5,16777217,9007199254740993]); d=''.join(R.choice('0123456789') for _ in range(k))
    if len(str(a))+k>17: d=''
    T.append((R.choice(['','-'])+str(a)+('.'+d if d else ''),R.choice(['f32','f64'])))
open('t/dec.txt','w').write('\n'.join('fn c%d() -> %s\n    return %s'%(i,t,s) for i,(s,t) in enumerate(T))+'\n')
subprocess.run(['./humboldt','run','rows.hb','t/dec.txt','=1','--output','t/dec'],check=True)
b=open('t/dec','rb').read(); D,F=struct.unpack_from('<2I',b,8); up=lambda x:(x+63)//64*64; c=up(64+16*F); wrong=0
for i,(s,t) in enumerate(T):
    p=c+struct.unpack_from('<I',b,64+16*i)[0]
    if b[p]==0xb8: v=struct.unpack_from('<I',b,p+1)[0]
    elif b[p:p+2]==b'\x48\xb8': v=struct.unpack_from('<Q',b,p+2)[0]
    else: assert b[p:p+3]==b'\x66\x0f\xef',(s,b[p:p+9].hex()); v=0
    w=t=='f64'; q=near(abs(Q(s)),53 if w else 24,0)*(-1 if s[0]=='-' else 1); x=struct.unpack('<d' if w else '<f',struct.pack('<Q' if w else '<I',v))[0]
    if Q(x)!=q or w and x!=float(s): wrong+=1; print(s,t,x,float(q))
print(len(T),'numbers',wrong,'wrong')
