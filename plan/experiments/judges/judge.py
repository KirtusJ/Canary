# judge.py FILE.canary C-FILE : code and data of a module into memory, its functions as C pointers f[i]
import sys,struct,subprocess
f,c=sys.argv[1:3]; b=open(f,'rb').read(); m=b[4]
D,F,T,L,code,data,notes,names=struct.unpack_from('<8I',b,8); up=lambda x:(x+63)//64*64
r=64+4*D; at=up(r+16*F+24*T+8*L); img=b[at:at+up(code)+data]
pl=[struct.unpack_from('<I',b,r+16*i)[0] for i in range(F)]
q=b[up(at+up(code)+data):]; nm=[]; k=up(up(at+up(code)+data)+notes)
for i in range(F):
    n=b[k]; nm.append(b[k+1:k+1+n].decode()); k+=1+n; z=b[k]; k+=1
    for _ in range(z): k+=1+b[k]
s='#include <stdint.h>\nstatic const unsigned char IMAGE[]={'+','.join(map(str,img))+'};\n'+'\n'.join('#define AT_%s %d'%x for x in zip(nm,pl))+'\n#include "%s"\n'%c
open('t/judge.c','w').write(s)
o='t/judge%d'%m; cc=['gcc'] if m==1 else ['aarch64-linux-gnu-gcc','-static']
subprocess.run(cc+['-O1','-ffp-contract=off','-I.','-w','t/judge.c','-o',o,'-lm'],check=True)
r=subprocess.run(([] if m==1 else ['qemu-aarch64'])+[o]); print(['x86-64','ARM64'][m-1],'ends with',r.returncode)
