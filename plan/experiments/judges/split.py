import sys,os
b=open(sys.argv[1],'rb').read(); d=sys.argv[2]; os.makedirs(d,exist_ok=True); i=0
while i<len(b):
    j=b.index(b'\n',i); n=int.from_bytes(b[j+1:j+5],'little'); open(f'{d}/{b[i:j].decode()}.bin','wb').write(b[j+5:j+5+n]); print(b[i:j].decode(),n,end='  '); i=j+5+n
print()
